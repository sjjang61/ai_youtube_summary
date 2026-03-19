import json
import logging
import httpx
from app.config import settings

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """당신은 YouTube 영상 내용을 분석하는 전문 요약 AI입니다.
주어진 자막 데이터를 분석하여 반드시 아래 JSON 형식으로만 응답하세요. 다른 텍스트는 포함하지 마세요.
JSON 외의 설명이나 마크다운 코드블록(```json)도 포함하지 마세요."""


def chunk_transcript(transcript: list[dict], chunk_minutes: int = 3) -> list[dict]:
    """자막을 N분 단위 구간으로 청킹"""
    chunk_seconds = chunk_minutes * 60
    chunks: list[dict] = []
    current_texts: list[str] = []
    current_start: float | None = None

    for item in transcript:
        start = item["start"]
        if current_start is None:
            current_start = start
        if start - current_start >= chunk_seconds:
            chunks.append({"start_seconds": int(current_start), "text": " ".join(current_texts)})
            current_texts = []
            current_start = start
        current_texts.append(item["text"])

    if current_texts:
        chunks.append({"start_seconds": int(current_start or 0), "text": " ".join(current_texts)})
    return chunks


def format_timestamp(seconds: int) -> str:
    m = seconds // 60
    s = seconds % 60
    return f"{m}:{s:02d}"


def _build_prompt(chunks: list[dict], language: str) -> str:
    """청크 목록을 받아 LLM 프롬프트를 생성한다.

    타임스탬프(start_seconds, timestamp_label)는 LLM에 맡기지 않는다.
    LLM이 없는 시간을 창작하는 오류를 방지하기 위해, 구간 번호만 부여하고
    백엔드에서 실제 청크 start_seconds를 덮어쓴다.
    """
    n = len(chunks)
    chunk_text = "\n\n".join(
        f"[구간 {i + 1}/{n} | {format_timestamp(c['start_seconds'])} 시작]\n{c['text']}"
        for i, c in enumerate(chunks)
    )
    lang_instruction = (
        "요약은 반드시 한국어로 작성하세요. 자막이 외국어인 경우 한국어로 번역하여 요약하세요."
        if language != "ko"
        else "요약은 한국어로 작성하세요."
    )
    return f"""다음은 YouTube 영상의 자막 데이터입니다. 총 {n}개 구간으로 나뉩니다.

# 요청 사항 — {lang_instruction}
1. overall_summary: 전체 내용 3~5문장 요약
2. report_summary: 영상을 보지 않아도 전체 내용을 파악할 수 있는 보고서 형식의 상세 요약.
   다음 구조로 작성하세요 (줄바꿈은 \\n 사용):
   - 핵심 요점 (불릿 포인트 3~7개)
   - 섹션별 상세 내용 (각 주요 구간의 핵심 내용을 2~4문장으로 상세 서술)
   - 결론 및 시사점
3. scenes: 각 구간마다 title·summary·key_quote 작성. 반드시 {n}개, 구간 순서대로.
   - title: 구간 제목
   - summary: 해당 구간 핵심 내용 (2~3문장)
   - key_quote: 해당 구간을 대표하는 핵심 문장 1개 (자막에서 직접 인용하거나 핵심을 한 문장으로 압축)

# 자막 데이터
{chunk_text}

# 응답 형식 (JSON) — scenes 배열은 반드시 {n}개
{{
  "overall_summary": "전체 요약 3~5문장",
  "report_summary": "## 핵심 요점\\n- 요점1\\n- 요점2\\n\\n## 상세 내용\\n\\n### 구간 제목\\n내용...\\n\\n## 결론\\n결론 내용",
  "scenes": [
    {{
      "title": "장면 제목",
      "summary": "해당 구간 핵심 내용",
      "key_quote": "핵심 문장 1개"
    }}
  ]
}}"""


def _parse_json(raw: str) -> dict:
    """LLM 응답에서 JSON 추출 (마크다운 코드블록 방어)"""
    raw = raw.strip()
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
        raw = raw.strip()
    return json.loads(raw)


def _call_claude(prompt: str) -> str:
    import anthropic
    client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
    response = client.messages.create(
        model=settings.claude_model,
        max_tokens=8192,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": prompt}],
    )
    return response.content[0].text


def _call_gemini(prompt: str) -> str:
    import google.generativeai as genai
    genai.configure(api_key=settings.gemini_api_key)
    model = genai.GenerativeModel(
        model_name=settings.gemini_model,
        system_instruction=SYSTEM_PROMPT,
    )
    response = model.generate_content(prompt)
    return response.text


def _call_openai(prompt: str) -> str:
    from openai import OpenAI
    client = OpenAI(api_key=settings.openai_api_key)
    response = client.chat.completions.create(
        model=settings.openai_model,
        max_tokens=4096,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
    )
    return response.choices[0].message.content


def _call_pet(prompt: str) -> str:
    pet_url = settings.pet_url.rstrip("/")
    if not pet_url:
        raise ValueError("PET_URL이 설정되지 않았습니다. .env에 PET_URL을 추가하세요.")

    pet_model_id = settings.pet_model_id
    if not pet_model_id or not pet_model_id.isdigit():
        raise ValueError(f"PET_MODEL_ID는 숫자여야 합니다. (현재값: {pet_model_id!r})")

    chat_url = pet_url if pet_url.endswith("/chat/completions") else f"{pet_url}/chat/completions"

    payload = {
        "is_production": False,
        "prompt_id": int(pet_model_id),
        "messages": [
            {"role": "user", "content": prompt},
        ],
    }

    with httpx.Client(timeout=settings.pet_timeout) as client:
        resp = client.post(
            chat_url,
            content=json.dumps(payload),
            headers={"Content-Type": "application/json"},
        )
        resp.raise_for_status()

        try:
            j = resp.json()
            content = j.get("res", {}).get("choices", [])[0].get("message", {}).get("content")
            if content is None:
                raise ValueError(f"choices[0].message.content 가 None. 응답구조: {list(j.keys())}")
            logger.info(f"[PET응답] {content}")
            return content
        except Exception as e:
            logger.warning(f"[PET응답파싱실패] {type(e).__name__}: {e} | raw={resp.text}")
            return resp.text

_PROVIDERS = {
    "claude": _call_claude,
    "gemini": _call_gemini,
    "openai": _call_openai,
    "pet": _call_pet,
}


def summarize(transcript: list[dict], chunk_minutes: int = 3, language: str = "ko") -> dict:
    """설정된 LLM_TYPE에 따라 요약 생성.

    LLM이 반환한 scenes의 타임스탬프는 신뢰하지 않는다.
    실제 청킹 결과의 start_seconds / timestamp_label 로 덮어써서
    영상 길이를 초과하거나 잘못된 시간이 저장되는 문제를 방지한다.
    """
    llm_type = settings.llm_type.lower()
    caller = _PROVIDERS.get(llm_type)
    if caller is None:
        raise ValueError(f"지원하지 않는 LLM_TYPE: '{llm_type}' (claude | gemini | openai | pet)")

    chunks = chunk_transcript(transcript, chunk_minutes)
    prompt = _build_prompt(chunks, language)
    raw = caller(prompt)
    result = _parse_json(raw)

    # LLM scenes와 실제 청크를 zip해 타임스탬프를 백엔드 값으로 확정
    llm_scenes = result.get("scenes", [])
    fixed_scenes = []
    for i, chunk in enumerate(chunks):
        if i < len(llm_scenes):
            scene = llm_scenes[i]
        else:
            # LLM이 구간 수보다 적게 반환한 경우 빈 항목으로 채움
            scene = {"title": f"구간 {i + 1}", "summary": ""}

        fixed_scenes.append({
            "start_seconds": chunk["start_seconds"],
            "timestamp_label": format_timestamp(chunk["start_seconds"]),
            "title": scene.get("title", ""),
            "summary": scene.get("summary", ""),
            "key_quote": scene.get("key_quote", ""),
        })

    result["scenes"] = fixed_scenes
    return result
