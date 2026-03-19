import yt_dlp


def fetch_channel_info(url: str) -> dict:
    """채널 메타데이터 수집 (channel_id, name, thumbnail)"""
    ydl_opts = {
        "quiet": True,
        "skip_download": True,
        "extract_flat": True,
        "playlistend": 1,
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=False)

    channel_id = info.get("channel_id") or info.get("uploader_id", "")
    if not channel_id:
        raise ValueError("채널 ID를 추출할 수 없습니다. 올바른 YouTube 채널 URL인지 확인하세요.")

    thumbnails = info.get("thumbnails") or []
    thumbnail = thumbnails[-1].get("url") if thumbnails else info.get("thumbnail")

    return {
        "channel_id": channel_id,
        "name": info.get("channel") or info.get("uploader") or "",
        "thumbnail": thumbnail,
    }


def fetch_latest_video_ids(channel_url: str, max_videos: int = 10) -> list[dict]:
    """채널의 최신 영상 목록 수집 (최신순).

    Returns:
        [{"video_id": str, "upload_date": datetime | None}, ...]
    """
    from datetime import datetime

    ydl_opts = {
        "quiet": True,
        "skip_download": True,
        "extract_flat": True,
        "playlistend": max_videos,
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(channel_url, download=False)

    entries = info.get("entries") or []
    result = []
    for e in entries:
        if not e:
            continue
        vid = e.get("id", "")
        # YouTube video ID는 정확히 11자의 영숫자+_- 조합
        # 채널 ID(UCxxx...), 플레이리스트 ID 등은 제외
        if not vid or len(vid) != 11:
            continue
        upload_date = None
        raw = e.get("upload_date")  # "YYYYMMDD" 형식
        if raw:
            try:
                upload_date = datetime.strptime(raw, "%Y%m%d")
            except ValueError:
                pass
        result.append({"video_id": vid, "upload_date": upload_date})
    return result
