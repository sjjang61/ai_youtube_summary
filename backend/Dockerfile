FROM python:3.11-slim

WORKDIR /app

# uv 설치
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

# 의존성 먼저 설치 (캐시 활용)
COPY pyproject.toml .
RUN uv sync --no-dev

# 소스 복사
COPY . .

EXPOSE 8000
