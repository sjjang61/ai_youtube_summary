import json
import re
from youtube_transcript_api import YouTubeTranscriptApi, TranscriptsDisabled
import yt_dlp

_api = YouTubeTranscriptApi()


def extract_video_id(url: str) -> str:
    """YouTube URL에서 video_id 추출"""
    patterns = [
        r"(?:v=|youtu\.be/|shorts/)([A-Za-z0-9_-]{11})",
    ]
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    raise ValueError(f"유효하지 않은 YouTube URL: {url}")


def _extract_storyboard(info: dict) -> str | None:
    """yt-dlp info에서 스토리보드 스프라이트 메타데이터를 추출해 JSON 문자열로 반환."""
    formats = info.get("formats") or []
    sb_formats = [
        f for f in formats
        if f.get("protocol") == "mhtml"
        and f.get("rows") and f.get("columns")
        and f.get("fragments")
    ]
    if not sb_formats:
        return None

    # 가장 해상도 높은 스토리보드 선택
    best = max(sb_formats, key=lambda f: f.get("width", 0))
    fragments = best.get("fragments") or []
    sprites = [frag["url"] for frag in fragments if frag.get("url")]
    if not sprites:
        return None

    rows = best.get("rows", 1)
    cols = best.get("columns", 1)
    width = best.get("width", 160)
    height = best.get("height", 90)

    # 프레임당 초 계산: 각 스프라이트의 duration / (rows*cols)
    total_frames = len(sprites) * rows * cols
    total_duration = sum(frag.get("duration", 0) for frag in fragments)
    interval = round(total_duration / total_frames, 3) if total_frames > 0 else 2.0

    return json.dumps({
        "sprites": sprites,
        "rows": rows,
        "cols": cols,
        "width": width,
        "height": height,
        "interval": interval,
    })


def fetch_metadata(video_id: str) -> dict:
    """yt-dlp로 영상 메타데이터 수집"""
    ydl_opts = {
        "quiet": True,
        "skip_download": True,
        "no_warnings": True,
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(
            f"https://www.youtube.com/watch?v={video_id}", download=False
        )
    return {
        "title": info.get("title"),
        "channel": info.get("uploader"),
        "channel_id": info.get("channel_id"),
        "duration": info.get("duration"),
        "thumbnail": info.get("thumbnail"),
        "storyboard_json": _extract_storyboard(info),
    }


def _to_dicts(fetched) -> list[dict]:
    """FetchedTranscript → dict 리스트 변환"""
    return [{"text": s.text, "start": s.start, "duration": s.duration} for s in fetched]


def fetch_transcript(video_id: str) -> tuple[list[dict], str]:
    """자막 수집 — 한국어 → 영어 → 수동자막 → 자동생성 순으로 시도.
    (transcript, language_code) 반환
    """
    try:
        transcript_list = list(_api.list(video_id))
    except TranscriptsDisabled:
        raise ValueError("이 영상은 자막이 비활성화되어 있습니다.")
    except Exception as e:
        raise ValueError(f"자막 목록 조회 실패: {e}")

    if not transcript_list:
        raise ValueError("사용 가능한 자막이 없습니다.")

    # 우선순위: 한국어 수동 → 영어 수동 → 기타 수동 → 한국어 자동 → 영어 자동 → 기타 자동
    def priority(t) -> int:
        if not t.is_generated and t.language_code.startswith("ko"):
            return 0
        if not t.is_generated and t.language_code.startswith("en"):
            return 1
        if not t.is_generated:
            return 2
        if t.language_code.startswith("ko"):
            return 3
        if t.language_code.startswith("en"):
            return 4
        return 5

    transcript_list.sort(key=priority)

    last_error: Exception | None = None
    for transcript in transcript_list:
        try:
            return _to_dicts(transcript.fetch()), transcript.language_code
        except Exception as e:
            last_error = e
            continue

    raise ValueError(f"자막 수집 실패: {last_error}")
