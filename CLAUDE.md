# YouTube 영상 요약 서비스 (YoutubeSummary)

## 프로젝트 개요

사용자가 YouTube 영상 URL을 입력하면 자막(Transcript) 데이터를 수집하고, LLM이 이를 분석하여 **전체 요약**과 **타임스탬프 기반 장면별 요약**을 제공하는 서비스다. 요약 항목 클릭 시 해당 재생 시점으로 즉시 이동 가능하며, 분석된 요약 이력은 전체 조회 페이지에서 확인할 수 있다.

---

## 핵심 컨셉

| 기능 | 설명 |
|------|------|
| **전체 요약** | 영상 전체 내용을 3~5문장으로 압축 정리 |
| **장면별 요약** | 타임스탬프 단위로 주요 내용을 분절 요약 |
| **타임점프 재생** | 요약 항목 클릭 → 해당 시점부터 YouTube 플레이어 재생 |
| **요약 이력 조회** | 이전에 분석한 영상 목록 및 요약 결과 열람 |

---

## 기술 스택

### Backend
- **Runtime**: Python 3.11+
- **패키지 관리**: `uv` (pip 대체, `pyproject.toml` 기반)
- **Framework**: FastAPI
- **ORM**: SQLAlchemy (비동기, `asyncio`)
- **DB**: MySQL 5.7
- **Cache / Queue**: Redis + Celery
- **YouTube 자막 수집**: `youtube-transcript-api`
- **LLM**: Anthropic Claude API (claude-sonnet-4-20250514)
- **영상 메타데이터**: `yt-dlp`

### Frontend
- **Framework**: React 18 + TypeScript
- **빌드 도구**: Vite
- **Routing**: React Router v6
- **상태관리**: TanStack Query (서버 상태) + Zustand (로컬 상태)
- **UI 컴포넌트**: Ant Design
- **YouTube 플레이어**: `react-youtube`
- **HTTP Client**: Axios

### Infra
- **컨테이너**: Docker / Docker Compose
- **환경 분리**: `.env` 파일 (개발 / 운영)

---

## 아키텍처

```
[사용자]
   │
   ▼
[React Frontend]
   │  POST /api/summaries        (요약 요청)
   │  GET  /api/summaries        (이력 조회)
   │  GET  /api/summaries/{id}   (상세 조회)
   ▼
[FastAPI Backend]
   │
   ├─ URL 파싱 → video_id 추출
   ├─ YouTube Transcript API → 자막 수집
   ├─ Celery Task 발행 (비동기 처리)
   │
   ▼
[Celery Worker]
   │
   ├─ 자막 청킹 (시간 구간 분할)
   ├─ Claude API 호출 → 요약 생성
   └─ MySQL 저장

[MySQL]  ←→  [Redis (Celery Broker & Result Backend)]
```

---

## 주요 기능 상세

### 1. YouTube URL 파싱

- 지원 형식
  - `https://www.youtube.com/watch?v=VIDEO_ID`
  - `https://youtu.be/VIDEO_ID`
  - `https://www.youtube.com/shorts/VIDEO_ID`
- `video_id` 추출 후 중복 요약 여부 DB 조회 → 이미 존재하면 캐시 결과 반환

### 2. 자막(Transcript) 수집

- `youtube-transcript-api` 사용
- 우선순위: 한국어 수동 자막 → 한국어 자동 자막 → 영어 자막
- 자막 없는 영상은 에러 메시지 반환 (추후 Whisper 연동 확장 가능)
- 수집 데이터 구조
  ```json
  [
    { "text": "안녕하세요", "start": 0.5, "duration": 1.2 },
    { "text": "오늘은 ...", "start": 1.7, "duration": 2.0 }
  ]
  ```

### 3. LLM 요약 처리 (Celery 비동기)

#### 3-1. 자막 청킹 전략
- 전체 자막을 **N분 단위** (기본: 3분)로 구간 분할
- 각 구간의 시작 타임스탬프(초)와 텍스트를 페어로 묶음

#### 3-2. Claude API 프롬프트 구조
```
[시스템 프롬프트]
당신은 YouTube 영상 내용을 분석하는 전문 요약 AI입니다.
주어진 자막 구간을 분석하여 JSON 형식으로 요약을 반환하세요.

[사용자 프롬프트]
다음은 YouTube 영상의 자막 데이터입니다.

# 요청 사항
1. 전체 내용 요약 (3~5문장)
2. 구간별 요약 목록 (타임스탬프 포함)

# 자막 데이터
{transcript_chunks}

# 응답 형식 (JSON)
{
  "overall_summary": "전체 요약 내용",
  "scenes": [
    {
      "start_seconds": 0,
      "timestamp_label": "0:00",
      "title": "장면 제목",
      "summary": "해당 구간 핵심 내용"
    }
  ]
}
```

#### 3-3. 처리 상태 관리
| 상태 | 설명 |
|------|------|
| `pending` | 요약 요청 접수 |
| `processing` | LLM 분석 중 |
| `completed` | 요약 완료 |
| `failed` | 처리 실패 |

### 4. 타임점프 재생

- `react-youtube` 플레이어의 `playerVars.start` 속성 활용
- 장면 요약 클릭 이벤트 → `player.seekTo(start_seconds)` 호출
- 플레이어는 상단 고정, 요약 목록은 하단 스크롤 가능 레이아웃

### 5. 요약 이력 조회

- 최근 요약 순 정렬 (created_at DESC)
- 영상 썸네일, 제목, 채널명, 전체 요약 미리보기 표시
- 페이지네이션 (기본 20개)
- 검색: 영상 제목, 채널명 키워드 검색

---

## DB 스키마

### `videos` 테이블

```sql
CREATE TABLE videos (
    id          BIGINT AUTO_INCREMENT PRIMARY KEY,
    video_id    VARCHAR(20) NOT NULL UNIQUE COMMENT 'YouTube video_id',
    url         VARCHAR(512) NOT NULL,
    title       VARCHAR(512),
    channel     VARCHAR(256),
    duration    INT COMMENT '영상 길이(초)',
    thumbnail   VARCHAR(512),
    language    VARCHAR(10) COMMENT '자막 언어',
    created_at  DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at  DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
```

### `summaries` 테이블

```sql
CREATE TABLE summaries (
    id               BIGINT AUTO_INCREMENT PRIMARY KEY,
    video_id         VARCHAR(20) NOT NULL,
    status           ENUM('pending','processing','completed','failed') DEFAULT 'pending',
    overall_summary  TEXT COMMENT '전체 요약',
    error_message    TEXT,
    created_at       DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at       DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (video_id) REFERENCES videos(video_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
```

### `scenes` 테이블

```sql
CREATE TABLE scenes (
    id              BIGINT AUTO_INCREMENT PRIMARY KEY,
    summary_id      BIGINT NOT NULL,
    start_seconds   INT NOT NULL COMMENT '구간 시작 시간(초)',
    timestamp_label VARCHAR(20) COMMENT '표시용 타임스탬프 (예: 1:23)',
    title           VARCHAR(512),
    summary         TEXT,
    scene_order     INT COMMENT '순서',
    FOREIGN KEY (summary_id) REFERENCES summaries(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
```

---

## API 명세

### POST `/api/summaries`
영상 요약 요청

**Request Body**
```json
{ "url": "https://www.youtube.com/watch?v=xxxxxx" }
```

**Response**
```json
{
  "summary_id": 1,
  "video_id": "xxxxxx",
  "status": "pending",
  "message": "요약 분석이 시작되었습니다."
}
```

---

### GET `/api/summaries/{summary_id}`
요약 상세 조회 (폴링용)

**Response**
```json
{
  "summary_id": 1,
  "status": "completed",
  "video": {
    "video_id": "xxxxxx",
    "title": "영상 제목",
    "channel": "채널명",
    "thumbnail": "https://...",
    "duration": 1234
  },
  "overall_summary": "전체 요약 내용",
  "scenes": [
    {
      "id": 1,
      "start_seconds": 0,
      "timestamp_label": "0:00",
      "title": "인트로",
      "summary": "영상 소개 및 주제 안내"
    }
  ]
}
```

---

### GET `/api/summaries`
요약 이력 목록 조회

**Query Params**: `page=1`, `size=20`, `q=검색어`

**Response**
```json
{
  "total": 100,
  "page": 1,
  "size": 20,
  "items": [
    {
      "summary_id": 1,
      "video_id": "xxxxxx",
      "title": "영상 제목",
      "channel": "채널명",
      "thumbnail": "https://...",
      "overall_summary": "요약 미리보기...",
      "created_at": "2026-03-17T12:00:00"
    }
  ]
}
```

---

## 프론트엔드 페이지 구조

```
/                     → 홈 (URL 입력 + 최근 요약 목록 미리보기)
/summary/:id          → 요약 상세 페이지 (플레이어 + 장면별 요약)
/history              → 전체 요약 이력 조회 페이지
```

### 요약 상세 페이지 레이아웃
```
┌────────────────────────────────────────┐
│  YouTube 플레이어 (상단 고정)           │
├────────────────────────────────────────┤
│  📄 전체 요약                           │
│  "이 영상은 ... 에 대한 내용입니다."    │
├────────────────────────────────────────┤
│  🎬 장면별 요약 (스크롤)               │
│  ┌──────────────────────────────────┐  │
│  │ [0:00] 인트로                    │  │
│  │ 영상 소개 및 주제 안내           │  │
│  └──────────────────────────────────┘  │
│  ┌──────────────────────────────────┐  │
│  │ [1:23] 주요 내용 1               │  │
│  │ 핵심 개념 설명...                │  │
│  └──────────────────────────────────┘  │
└────────────────────────────────────────┘
```

---

## 개발 환경 설정

### 패키지 관리 (`uv`)

백엔드 의존성은 `uv`로 관리한다. `pip install` 대신 `uv add`를 사용하고, 가상환경 생성부터 실행까지 모두 `uv` 명령어로 처리한다.

```bash
# 프로젝트 초기화
uv init backend
cd backend

# 의존성 추가
uv add fastapi uvicorn sqlalchemy aiomysql alembic
uv add celery redis
uv add youtube-transcript-api yt-dlp
uv add anthropic
uv add python-dotenv pydantic-settings

# 개발 의존성
uv add --dev pytest pytest-asyncio httpx ruff

# 실행
uv run uvicorn app.main:app --reload          # FastAPI
uv run celery -A app.worker.celery_app worker  # Celery Worker
```

#### `pyproject.toml` 구조

```toml
[project]
name = "youtube-summary-backend"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = [
    "fastapi>=0.115.0",
    "uvicorn[standard]>=0.30.0",
    "sqlalchemy[asyncio]>=2.0.0",
    "aiomysql>=0.2.0",
    "alembic>=1.13.0",
    "celery>=5.3.0",
    "redis>=5.0.0",
    "youtube-transcript-api>=0.6.0",
    "yt-dlp>=2024.1.0",
    "anthropic>=0.40.0",
    "python-dotenv>=1.0.0",
    "pydantic-settings>=2.0.0",
]

[tool.uv]
dev-dependencies = [
    "pytest>=8.0.0",
    "pytest-asyncio>=0.23.0",
    "httpx>=0.27.0",
    "ruff>=0.4.0",
]
```

### 환경변수 (`.env`)

```env
# DB
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=password
MYSQL_DATABASE=youtube_summary

# Redis
REDIS_URL=redis://localhost:6379/0

# Anthropic
ANTHROPIC_API_KEY=sk-ant-...

# App
SUMMARY_CHUNK_MINUTES=3
MAX_TRANSCRIPT_CHARS=50000
```

### Docker Compose 서비스 구성

```yaml
services:
  mysql:      # MySQL 5.7
  redis:      # Redis 7
  backend:    # FastAPI (uvicorn) — uv run 기반
  worker:     # Celery Worker — uv run 기반
  frontend:   # React (nginx, Vite 빌드 결과물)
```

---

## Backend 구현

### 디렉토리 구조

```
backend/
├── pyproject.toml
├── .python-version
├── .env
├── alembic/
│   ├── env.py
│   └── versions/
├── app/
│   ├── main.py              # FastAPI 앱 진입점, CORS, 라우터 등록
│   ├── config.py            # pydantic-settings 기반 환경변수 관리
│   ├── database.py          # AsyncEngine, AsyncSession, Base 정의
│   │
│   ├── models/              # SQLAlchemy ORM 모델
│   │   ├── video.py
│   │   ├── summary.py
│   │   └── scene.py
│   │
│   ├── schemas/             # Pydantic 요청/응답 스키마
│   │   ├── summary.py
│   │   └── video.py
│   │
│   ├── api/                 # FastAPI 라우터
│   │   └── v1/
│   │       ├── router.py    # v1 라우터 묶음
│   │       └── summaries.py # /api/v1/summaries 엔드포인트
│   │
│   ├── services/            # 비즈니스 로직
│   │   ├── youtube.py       # URL 파싱, 메타데이터 수집, 자막 수집
│   │   ├── summary.py       # 요약 생성 조율 로직
│   │   └── llm.py           # Claude API 호출, 프롬프트 관리
│   │
│   └── worker/
│       ├── celery_app.py    # Celery 인스턴스 및 설정
│       └── tasks.py         # summarize_video_task 정의
```

### 핵심 모듈 상세

#### `app/config.py`

```python
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    mysql_host: str = "localhost"
    mysql_port: int = 3306
    mysql_user: str
    mysql_password: str
    mysql_database: str
    redis_url: str = "redis://localhost:6379/0"
    anthropic_api_key: str
    summary_chunk_minutes: int = 3
    max_transcript_chars: int = 50000

    @property
    def database_url(self) -> str:
        return (
            f"mysql+aiomysql://{self.mysql_user}:{self.mysql_password}"
            f"@{self.mysql_host}:{self.mysql_port}/{self.mysql_database}"
        )

    class Config:
        env_file = ".env"

settings = Settings()
```

#### `app/database.py`

```python
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
from app.config import settings

engine = create_async_engine(settings.database_url, pool_pre_ping=True)
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)

class Base(DeclarativeBase):
    pass

async def get_db():
    async with AsyncSessionLocal() as session:
        yield session
```

#### `app/services/youtube.py`

```python
import re
from youtube_transcript_api import YouTubeTranscriptApi
import yt_dlp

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

def fetch_metadata(video_id: str) -> dict:
    """yt-dlp로 영상 메타데이터 수집"""
    ydl_opts = {"quiet": True, "skip_download": True}
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(
            f"https://www.youtube.com/watch?v={video_id}", download=False
        )
    return {
        "title": info.get("title"),
        "channel": info.get("uploader"),
        "duration": info.get("duration"),
        "thumbnail": info.get("thumbnail"),
    }

def fetch_transcript(video_id: str) -> list[dict]:
    """자막 수집 — 한국어 우선, 영어 fallback"""
    for lang in [["ko"], ["en"]]:
        try:
            transcript = YouTubeTranscriptApi.get_transcript(video_id, languages=lang)
            return transcript
        except Exception:
            continue
    raise ValueError("사용 가능한 자막이 없습니다.")
```

#### `app/services/llm.py`

```python
import json
import anthropic
from app.config import settings

client = anthropic.Anthropic(api_key=settings.anthropic_api_key)

SYSTEM_PROMPT = """당신은 YouTube 영상 내용을 분석하는 전문 요약 AI입니다.
주어진 자막 데이터를 분석하여 반드시 아래 JSON 형식으로만 응답하세요. 다른 텍스트는 포함하지 마세요."""

def chunk_transcript(transcript: list[dict], chunk_minutes: int = 3) -> list[dict]:
    """자막을 N분 단위 구간으로 청킹"""
    chunk_seconds = chunk_minutes * 60
    chunks, current_texts, current_start = [], [], None

    for item in transcript:
        start = item["start"]
        if current_start is None:
            current_start = start
        if start - current_start >= chunk_seconds:
            chunks.append({"start_seconds": int(current_start), "text": " ".join(current_texts)})
            current_texts, current_start = [], start
        current_texts.append(item["text"])

    if current_texts:
        chunks.append({"start_seconds": int(current_start), "text": " ".join(current_texts)})
    return chunks

def summarize(transcript: list[dict]) -> dict:
    """Claude API 호출로 전체 요약 + 장면별 요약 생성"""
    chunks = chunk_transcript(transcript)
    chunk_text = "\n\n".join(
        f"[{c['start_seconds']}초] {c['text']}" for c in chunks
    )
    user_prompt = f"""다음은 YouTube 영상의 자막 데이터입니다.

# 요청 사항
1. 전체 내용 요약 (3~5문장)
2. 구간별 요약 목록 (타임스탬프 포함)

# 자막 데이터
{chunk_text}

# 응답 형식 (JSON)
{{
  "overall_summary": "전체 요약 내용",
  "scenes": [
    {{
      "start_seconds": 0,
      "timestamp_label": "0:00",
      "title": "장면 제목",
      "summary": "해당 구간 핵심 내용"
    }}
  ]
}}"""

    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=4096,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_prompt}],
    )
    return json.loads(response.content[0].text)
```

#### `app/worker/tasks.py`

```python
from app.worker.celery_app import celery_app
from app.services.youtube import fetch_metadata, fetch_transcript
from app.services.llm import summarize
from app.database import AsyncSessionLocal
from app.models.summary import Summary, SummaryStatus
from app.models.scene import Scene
import asyncio

@celery_app.task(
    bind=True,
    max_retries=3,
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_backoff_max=60,
)
def summarize_video_task(self, summary_id: int, video_id: str):
    asyncio.run(_run(summary_id, video_id))

async def _run(summary_id: int, video_id: str):
    async with AsyncSessionLocal() as db:
        summary = await db.get(Summary, summary_id)
        summary.status = SummaryStatus.processing
        await db.commit()
        try:
            transcript = fetch_transcript(video_id)
            result = summarize(transcript)
            summary.overall_summary = result["overall_summary"]
            summary.status = SummaryStatus.completed
            for i, scene in enumerate(result["scenes"]):
                db.add(Scene(
                    summary_id=summary_id,
                    start_seconds=scene["start_seconds"],
                    timestamp_label=scene["timestamp_label"],
                    title=scene["title"],
                    summary=scene["summary"],
                    scene_order=i,
                ))
            await db.commit()
        except Exception as e:
            summary.status = SummaryStatus.failed
            summary.error_message = str(e)
            await db.commit()
            raise
```

#### `app/api/v1/summaries.py`

```python
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.schemas.summary import SummaryCreateRequest, SummaryCreateResponse, SummaryDetailResponse, SummaryListResponse
from app.services.youtube import extract_video_id, fetch_metadata
from app.models.video import Video
from app.models.summary import Summary, SummaryStatus
from app.worker.tasks import summarize_video_task

router = APIRouter(prefix="/summaries", tags=["summaries"])

@router.post("", response_model=SummaryCreateResponse)
async def create_summary(req: SummaryCreateRequest, db: AsyncSession = Depends(get_db)):
    video_id = extract_video_id(req.url)
    # 중복 요약 확인 (completed 상태만)
    existing = await db.execute(
        select(Summary).join(Video).where(Video.video_id == video_id, Summary.status == SummaryStatus.completed)
    )
    if row := existing.scalar_one_or_none():
        return SummaryCreateResponse(summary_id=row.id, video_id=video_id, status=row.status, message="기존 요약 결과를 반환합니다.")
    # 영상 메타데이터 수집 및 저장
    meta = fetch_metadata(video_id)
    video = Video(video_id=video_id, url=req.url, **meta)
    db.add(video)
    summary = Summary(video_id=video_id, status=SummaryStatus.pending)
    db.add(summary)
    await db.commit()
    summarize_video_task.delay(summary.id, video_id)
    return SummaryCreateResponse(summary_id=summary.id, video_id=video_id, status=summary.status, message="요약 분석이 시작되었습니다.")

@router.get("/{summary_id}", response_model=SummaryDetailResponse)
async def get_summary(summary_id: int, db: AsyncSession = Depends(get_db)):
    summary = await db.get(Summary, summary_id)
    if not summary:
        raise HTTPException(status_code=404, detail="요약 정보를 찾을 수 없습니다.")
    return summary

@router.get("", response_model=SummaryListResponse)
async def list_summaries(page: int = 1, size: int = 20, q: str = "", db: AsyncSession = Depends(get_db)):
    # 목록 조회 + 키워드 검색 (title, channel)
    ...
```

---

## Frontend 구현

### 디렉토리 구조

```
frontend/
├── package.json
├── vite.config.ts
├── tsconfig.json
├── index.html
└── src/
    ├── main.tsx             # React 앱 진입점
    ├── App.tsx              # 라우터 설정
    ├── api/
    │   └── summaries.ts     # Axios 기반 API 클라이언트
    ├── hooks/
    │   ├── useSummaryCreate.ts   # 요약 요청 + 폴링 훅
    │   └── useSummaryList.ts     # 이력 목록 조회 훅
    ├── store/
    │   └── playerStore.ts        # Zustand — 플레이어 ref 전역 관리
    ├── pages/
    │   ├── HomePage.tsx          # URL 입력 + 최근 요약 미리보기
    │   ├── SummaryPage.tsx       # 요약 상세 (플레이어 + 장면 목록)
    │   └── HistoryPage.tsx       # 전체 이력 조회
    └── components/
        ├── UrlInput.tsx          # URL 입력 폼
        ├── YoutubePlayer.tsx     # react-youtube 래퍼
        ├── OverallSummary.tsx    # 전체 요약 카드
        ├── SceneList.tsx         # 장면별 요약 목록
        ├── SceneItem.tsx         # 개별 장면 카드 (클릭 → seekTo)
        ├── SummaryCard.tsx       # 이력 목록 카드 (썸네일, 제목, 미리보기)
        └── StatusBadge.tsx       # pending / processing / completed / failed 뱃지
```

### 핵심 구현 상세

#### `src/api/summaries.ts`

```typescript
import axios from "axios";

const api = axios.create({ baseURL: "/api/v1" });

export const createSummary = (url: string) =>
  api.post<SummaryCreateResponse>("/summaries", { url });

export const getSummary = (id: number) =>
  api.get<SummaryDetailResponse>(`/summaries/${id}`);

export const listSummaries = (page = 1, size = 20, q = "") =>
  api.get<SummaryListResponse>("/summaries", { params: { page, size, q } });
```

#### `src/hooks/useSummaryCreate.ts`

요약 요청 후 `status`가 `completed` 또는 `failed`가 될 때까지 **2초 간격 폴링**을 수행한다.

```typescript
import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { createSummary, getSummary } from "@/api/summaries";

export function useSummaryCreate() {
  const [summaryId, setSummaryId] = useState<number | null>(null);
  const queryClient = useQueryClient();

  const mutation = useMutation({
    mutationFn: (url: string) => createSummary(url).then((r) => r.data),
    onSuccess: (data) => setSummaryId(data.summary_id),
  });

  const { data: summaryDetail } = useQuery({
    queryKey: ["summary", summaryId],
    queryFn: () => getSummary(summaryId!).then((r) => r.data),
    enabled: !!summaryId,
    refetchInterval: (data) =>
      data?.status === "completed" || data?.status === "failed" ? false : 2000,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["summaries"] }),
  });

  return { mutation, summaryDetail, isPending: !!summaryId && summaryDetail?.status !== "completed" };
}
```

#### `src/store/playerStore.ts`

```typescript
import { create } from "zustand";
import type { YouTubePlayer } from "react-youtube";

interface PlayerStore {
  player: YouTubePlayer | null;
  setPlayer: (player: YouTubePlayer) => void;
  seekTo: (seconds: number) => void;
}

export const usePlayerStore = create<PlayerStore>((set, get) => ({
  player: null,
  setPlayer: (player) => set({ player }),
  seekTo: (seconds) => {
    get().player?.seekTo(seconds, true);
    get().player?.playVideo();
  },
}));
```

#### `src/components/YoutubePlayer.tsx`

```tsx
import YouTube, { YouTubeProps } from "react-youtube";
import { usePlayerStore } from "@/store/playerStore";

interface Props {
  videoId: string;
}

export default function YoutubePlayer({ videoId }: Props) {
  const setPlayer = usePlayerStore((s) => s.setPlayer);

  const opts: YouTubeProps["opts"] = {
    width: "100%",
    playerVars: { autoplay: 0 },
  };

  return (
    <YouTube
      videoId={videoId}
      opts={opts}
      onReady={(e) => setPlayer(e.target)}
      className="w-full aspect-video"
    />
  );
}
```

#### `src/components/SceneItem.tsx`

```tsx
import { Card, Tag, Typography } from "antd";
import { usePlayerStore } from "@/store/playerStore";

interface Props {
  scene: Scene;
}

export default function SceneItem({ scene }: Props) {
  const seekTo = usePlayerStore((s) => s.seekTo);

  return (
    <Card
      hoverable
      onClick={() => seekTo(scene.start_seconds)}
      className="cursor-pointer"
    >
      <Tag color="blue">{scene.timestamp_label}</Tag>
      <Typography.Text strong>{scene.title}</Typography.Text>
      <Typography.Paragraph type="secondary" ellipsis={{ rows: 2 }}>
        {scene.summary}
      </Typography.Paragraph>
    </Card>
  );
}
```

#### `src/pages/SummaryPage.tsx`

```tsx
import { useParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { getSummary } from "@/api/summaries";
import YoutubePlayer from "@/components/YoutubePlayer";
import OverallSummary from "@/components/OverallSummary";
import SceneList from "@/components/SceneList";
import StatusBadge from "@/components/StatusBadge";
import { Spin, Typography } from "antd";

export default function SummaryPage() {
  const { id } = useParams<{ id: string }>();
  const { data, isLoading } = useQuery({
    queryKey: ["summary", Number(id)],
    queryFn: () => getSummary(Number(id)).then((r) => r.data),
    refetchInterval: (data) =>
      data?.status === "completed" || data?.status === "failed" ? false : 2000,
  });

  if (isLoading || !data) return <Spin fullscreen />;

  return (
    <div className="max-w-4xl mx-auto p-4 space-y-4">
      {/* 플레이어 — 상단 sticky */}
      <div className="sticky top-0 z-10 bg-white shadow">
        <YoutubePlayer videoId={data.video.video_id} />
      </div>

      <div className="flex items-center gap-2">
        <Typography.Title level={4} className="mb-0">{data.video.title}</Typography.Title>
        <StatusBadge status={data.status} />
      </div>

      {data.overall_summary && <OverallSummary summary={data.overall_summary} />}

      {data.scenes?.length > 0 && <SceneList scenes={data.scenes} />}
    </div>
  );
}
```

### 페이지별 라우팅 (`src/App.tsx`)

```tsx
import { BrowserRouter, Routes, Route } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import HomePage from "@/pages/HomePage";
import SummaryPage from "@/pages/SummaryPage";
import HistoryPage from "@/pages/HistoryPage";

const queryClient = new QueryClient();

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<HomePage />} />
          <Route path="/summary/:id" element={<SummaryPage />} />
          <Route path="/history" element={<HistoryPage />} />
        </Routes>
      </BrowserRouter>
    </QueryClientProvider>
  );
}
```

---

## 런타임 에러 자동 복구 시스템

| 에러 유형 | 처리 전략 |
|-----------|-----------|
| YouTube Transcript 수집 실패 | 언어 fallback 후 재시도 (최대 3회) |
| Claude API 타임아웃 | Exponential backoff (1s → 2s → 4s) |
| Claude API Rate Limit (429) | 60초 대기 후 재시도 |
| DB 연결 오류 | SQLAlchemy connection pool 자동 재연결 |
| Celery Task 실패 | `autoretry_for` 설정으로 자동 재시도 (최대 3회) |

```python
@celery_app.task(
    bind=True,
    max_retries=3,
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_backoff_max=60,
)
def summarize_video_task(self, summary_id: int):
    ...
```

---

## 확장 포인트

- **Whisper 연동**: 자막 없는 영상 대응 (음성 → 텍스트)
- **다국어 요약**: 영어 영상 → 한국어 요약 옵션
- **공유 기능**: 요약 페이지 URL 공유, OG 태그 설정
- **요약 북마크**: 특정 장면 저장 및 메모 기능
- **채널 구독 요약**: 특정 채널의 새 영상 자동 요약 알림