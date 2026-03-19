# YouTube 영상 요약 서비스

YouTube URL을 입력하면 AI가 자막을 분석해 **전체 요약**과 **타임스탬프 기반 장면별 요약**을 제공하는 서비스입니다.
장면 카드를 클릭하면 해당 시점으로 즉시 이동해 재생됩니다.

---

## 목차

- [주요 기능](#주요-기능)
- [시스템 아키텍처](#시스템-아키텍처)
- [기술 스택](#기술-스택)
- [프로젝트 구조](#프로젝트-구조)
- [개발 환경 설정](#개발-환경-설정)
- [실행 방법](#실행-방법)
- [API 명세](#api-명세)
- [DB 스키마](#db-스키마)

---

## 주요 기능

| 기능 | 설명 |
|------|------|
| **전체 요약** | 영상 전체 내용을 3~5문장으로 압축 정리 |
| **장면별 요약** | 타임스탬프 단위로 주요 내용을 분절 요약 |
| **타임점프 재생** | 요약 항목 클릭 → 해당 시점부터 YouTube 플레이어 재생 |
| **요약 이력 조회** | 이전에 분석한 영상 목록 및 요약 결과 열람, 키워드 검색 |
| **중복 요약 방지** | 동일 영상 재요청 시 기존 결과 즉시 반환 |

---

## 시스템 아키텍처

```
┌─────────────────────────────────────────────────────────────┐
│  사용자 브라우저                                              │
│  React (Vite) — localhost:5173 (dev) / :3000 (docker)       │
└────────────────────────┬────────────────────────────────────┘
                         │ HTTP /api/v1/...
                         ▼
┌─────────────────────────────────────────────────────────────┐
│  FastAPI Backend — localhost:8000                            │
│                                                             │
│  POST /api/v1/summaries  →  URL 파싱 & 메타데이터 수집       │
│                             └─ Celery Task 발행              │
│  GET  /api/v1/summaries/{id} →  상태 폴링 (2초 간격)         │
│  GET  /api/v1/summaries      →  이력 목록 조회               │
└──────┬────────────────────────────────┬──────────────────────┘
       │ Task 발행                       │ DB 읽기
       ▼                                ▼
┌──────────────┐              ┌─────────────────────┐
│  Redis       │              │  MySQL 5.7          │
│  (Broker &   │              │  videos             │
│   Backend)   │              │  summaries          │
└──────┬───────┘              │  scenes             │
       │ Task 수신             └─────────────────────┘
       ▼                                ▲
┌─────────────────────────────────────┐  │
│  Celery Worker                      │  │ DB 쓰기
│                                     │  │
│  1. YouTube Transcript API 자막 수집 │  │
│  2. 자막 청킹 (기본 3분 단위)        │  │
│  3. Claude API 요약 생성             │──┘
│  4. MySQL 저장 (summary + scenes)   │
└─────────────────────────────────────┘
```

### 요청 처리 흐름

```
1. POST /api/v1/summaries { url }
   └─ video_id 추출
   └─ 완료된 요약 존재? → 즉시 반환
   └─ yt-dlp 메타데이터 수집 (title, channel, thumbnail ...)
   └─ DB에 Summary(pending) 저장
   └─ Celery Task 비동기 발행 → summary_id 반환

2. Celery Worker (백그라운드)
   └─ status → processing
   └─ youtube-transcript-api 자막 수집 (한국어 → 영어 fallback)
   └─ 자막 N분 단위 청킹
   └─ Claude API 호출 → JSON 요약 반환
   └─ status → completed, scenes 저장

3. Frontend 폴링 (2초 간격)
   └─ GET /api/v1/summaries/{id}
   └─ status == completed → 페이지 렌더링
```

### 처리 상태 흐름

```
pending  →  processing  →  completed
                       ↘  failed (재시도 최대 3회)
```

---

## 기술 스택

### Backend

| 항목 | 기술 |
|------|------|
| Runtime | Python 3.11+ |
| 패키지 관리 | `uv` (`pyproject.toml` 기반) |
| API Framework | FastAPI |
| ORM | SQLAlchemy 2.0 (async) |
| DB | MySQL 5.7 |
| 비동기 큐 | Celery + Redis |
| 자막 수집 | `youtube-transcript-api` |
| 메타데이터 | `yt-dlp` |
| LLM | Anthropic Claude API (`claude-sonnet-4-20250514`) |
| DB 마이그레이션 | Alembic |

### Frontend

| 항목 | 기술 |
|------|------|
| Framework | React 18 + TypeScript |
| 빌드 도구 | Vite |
| Routing | React Router v6 |
| 서버 상태 | TanStack Query v5 |
| 클라이언트 상태 | Zustand |
| UI | Ant Design 5 |
| YouTube 플레이어 | `react-youtube` |
| HTTP Client | Axios |

### Infra

| 항목 | 기술 |
|------|------|
| 컨테이너 | Docker / Docker Compose |
| 웹서버 (prod) | Nginx |

---

## 프로젝트 구조

```
ai_youtube_summary/
├── docker-compose.yml
├── .env.example
│
├── backend/
│   ├── pyproject.toml          # uv 의존성 설정
│   ├── .python-version         # Python 3.11
│   ├── .env.example
│   ├── Dockerfile
│   ├── alembic.ini
│   ├── alembic/
│   │   ├── env.py
│   │   └── versions/
│   │       └── 0001_initial_schema.py
│   └── app/
│       ├── main.py             # FastAPI 앱, CORS, 라우터
│       ├── config.py           # 환경변수 (pydantic-settings)
│       ├── database.py         # AsyncEngine, AsyncSession
│       ├── models/
│       │   ├── video.py
│       │   ├── summary.py
│       │   └── scene.py
│       ├── schemas/
│       │   ├── video.py
│       │   └── summary.py      # 요청/응답 Pydantic 모델
│       ├── services/
│       │   ├── youtube.py      # URL 파싱, 메타데이터, 자막 수집
│       │   ├── llm.py          # Claude API, 청킹, 요약 생성
│       │   └── summary.py      # DB 조회 헬퍼
│       ├── api/v1/
│       │   ├── router.py
│       │   └── summaries.py    # /api/v1/summaries 엔드포인트
│       └── worker/
│           ├── celery_app.py   # Celery 인스턴스 설정
│           └── tasks.py        # summarize_video_task
│
└── frontend/
    ├── package.json
    ├── vite.config.ts          # @ alias, /api 프록시
    ├── tsconfig.json
    ├── index.html
    ├── Dockerfile
    ├── nginx.conf
    └── src/
        ├── main.tsx
        ├── App.tsx             # 라우터 설정
        ├── types.ts            # 공유 타입 정의
        ├── api/
        │   └── summaries.ts    # Axios API 클라이언트
        ├── store/
        │   └── playerStore.ts  # Zustand — YouTube 플레이어 ref
        ├── hooks/
        │   ├── useSummaryCreate.ts  # 요약 요청 + 폴링
        │   └── useSummaryList.ts    # 이력 목록 조회
        ├── pages/
        │   ├── HomePage.tsx         # URL 입력 + 최근 요약
        │   ├── SummaryPage.tsx      # 플레이어 + 장면별 요약
        │   └── HistoryPage.tsx      # 전체 이력 검색
        └── components/
            ├── UrlInput.tsx
            ├── YoutubePlayer.tsx
            ├── OverallSummary.tsx
            ├── SceneList.tsx
            ├── SceneItem.tsx
            ├── SummaryCard.tsx
            └── StatusBadge.tsx
```

---

## 개발 환경 설정

### 사전 요구사항

- Python 3.11+
- [uv](https://docs.astral.sh/uv/) (Python 패키지 관리)
- Node.js 20+
- Docker & Docker Compose (Docker 실행 시)
- MySQL 5.7 (로컬 실행 시)
- Redis (로컬 실행 시)

### uv 설치

```bash
# macOS / Linux
curl -LsSf https://astral.sh/uv/install.sh | sh

# Windows
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"
```

### 환경변수 설정

```bash
# 프로젝트 루트에서
cp .env.example .env

# .env 편집 — 필수 항목
ANTHROPIC_API_KEY=sk-ant-...   # Anthropic Console에서 발급
MYSQL_PASSWORD=your_password
```

`.env` 전체 항목:

```env
# DB (Docker: mysql / 로컬 개발: localhost)
MYSQL_HOST=mysql
MYSQL_PORT=3306
MYSQL_USER=appuser
MYSQL_PASSWORD=password
MYSQL_DATABASE=youtube_summary

# Redis (Docker: redis / 로컬 개발: localhost)
REDIS_HOST=redis
REDIS_PORT=6379
REDIS_DB=0
REDIS_PASSWORD=        # requirepass 비밀번호 (없으면 빈 값)

# Anthropic
ANTHROPIC_API_KEY=sk-ant-...

# App
SUMMARY_CHUNK_MINUTES=3       # 자막 청킹 단위 (분)
MAX_TRANSCRIPT_CHARS=50000     # 최대 자막 길이
```

---

## 실행 방법

### 방법 1. Docker Compose (권장)

모든 서비스(MySQL, Redis, Backend, Worker, Frontend)를 한 번에 실행합니다.

```bash
# 1. 환경변수 설정
cp .env.example .env
# .env에서 ANTHROPIC_API_KEY 입력

# 2. 빌드 및 실행
docker compose up --build

# 3. 백그라운드 실행
docker compose up --build -d

# 4. 로그 확인
docker compose logs -f backend
docker compose logs -f worker

# 5. 종료
docker compose down

# 6. 데이터 포함 전체 삭제
docker compose down -v
```

접속:
- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- API Docs (Swagger): http://localhost:8000/docs

---

### 방법 2. 로컬 개발 환경

MySQL과 Redis가 로컬에 실행 중이어야 합니다.

#### MySQL 준비

```bash
# MySQL 데이터베이스 생성
mysql -u root -p -e "CREATE DATABASE youtube_summary CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
```

#### Redis 준비

```bash
# macOS (Homebrew)
brew services start redis

# Linux
sudo systemctl start redis
```

#### Backend 실행

```bash
# 1. 환경변수 설정
cp .env.example .env
# .env 편집 — ANTHROPIC_API_KEY, MYSQL_HOST=localhost, REDIS_HOST=localhost 으로 변경

# 2. 의존성 설치
uv sync --directory backend

# 3. DB 마이그레이션
uv run --directory backend alembic upgrade head

# 4. FastAPI 서버 실행 (포트 8000)
uv run --directory backend uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# 5. Celery Worker 실행 (별도 터미널)
uv run --directory backend celery -A app.worker.celery_app worker --loglevel=info
```

#### Frontend 실행

```bash
cd frontend

# 1. 의존성 설치
npm install

# 2. 개발 서버 실행 (포트 5173)
#    /api/* 요청은 자동으로 :8000으로 프록시됨
npm run dev
```

접속:
- Frontend: http://localhost:5173
- API Docs: http://localhost:8000/docs

---

### 방법 3. Backend만 Docker, Frontend는 로컬

```bash
# DB + Redis + Backend + Worker만 Docker로 실행
docker compose up mysql redis backend worker -d

# Frontend는 로컬에서 실행
cd frontend
npm install
npm run dev
```

---

## 개발 중 유용한 명령어

### Backend

```bash
# FastAPI 서버 실행 (포트 8000)
uv run --directory backend uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Celery Worker 실행 (별도 터미널)
uv run --directory backend celery -A app.worker.celery_app worker --loglevel=info

# 의존성 추가
uv add --directory backend <패키지명>

# 개발 의존성 추가
uv add --directory backend --dev <패키지명>

# 코드 린팅
uv run --directory backend ruff check .
uv run --directory backend ruff format .

# 새 마이그레이션 생성 (모델 변경 후)
uv run --directory backend alembic revision --autogenerate -m "변경사항 설명"

# 마이그레이션 적용
uv run --directory backend alembic upgrade head

# 마이그레이션 롤백
uv run --directory backend alembic downgrade -1

# Celery Worker (verbose 모드)
uv run --directory backend celery -A app.worker.celery_app worker --loglevel=debug

# Celery 작업 현황 모니터링
uv run --directory backend celery -A app.worker.celery_app flower
```

### Frontend

```bash
cd frontend

# 개발 서버
npm run dev

# 프로덕션 빌드
npm run build

# 빌드 결과 미리보기
npm run preview

# 타입 체크
npx tsc --noEmit
```

---

## API 명세

### `POST /api/v1/summaries`

영상 요약 요청

**Request**
```json
{ "url": "https://www.youtube.com/watch?v=xxxxxx" }
```

**Response** `200 OK`
```json
{
  "summary_id": 1,
  "video_id": "xxxxxx",
  "status": "pending",
  "message": "요약 분석이 시작되었습니다."
}
```

---

### `GET /api/v1/summaries/{summary_id}`

요약 상세 조회 (폴링용)

**Response** `200 OK`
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
  ],
  "error_message": null
}
```

---

### `GET /api/v1/summaries`

요약 이력 목록 조회

**Query Params**

| 파라미터 | 기본값 | 설명 |
|---------|--------|------|
| `page` | `1` | 페이지 번호 |
| `size` | `20` | 페이지당 항목 수 |
| `q` | `""` | 영상 제목 / 채널명 검색어 |

**Response** `200 OK`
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

## DB 스키마

```sql
-- 영상 메타데이터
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

-- 요약 작업 (상태 관리)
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

-- 장면별 요약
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

## 에러 처리 및 재시도 정책

| 에러 유형 | 처리 전략 |
|-----------|-----------|
| 유효하지 않은 YouTube URL | 400 Bad Request 반환 |
| 자막 없는 영상 | 422 에러 반환 (한국어 → 영어 순서로 fallback 시도 후) |
| Claude API 타임아웃 | Exponential backoff (1s → 2s → 4s) |
| Claude API Rate Limit | 60초 대기 후 재시도 |
| DB 연결 오류 | SQLAlchemy connection pool 자동 재연결 |
| Celery Task 실패 | 자동 재시도 최대 3회 (retry_backoff 적용) |
