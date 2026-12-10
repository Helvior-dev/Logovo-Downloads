"""Shared output choices and validation for settings and queued downloads."""

import re


AUDIO_FORMATS = ("MP3", "M4A", "Opus", "Ogg", "FLAC", "WAV", "Original")
AUDIO_QUALITIES = ("Best available", "Worst available", "64 kbps", "96 kbps", "128 kbps", "160 kbps", "192 kbps", "256 kbps", "320 kbps")
VIDEO_CONTAINERS = ("MP4", "MKV", "WebM")
VIDEO_CODECS = ("auto", "h264", "h265", "vp9", "av1", "vp9_av1")
VIDEO_QUALITIES = ("Best available", "144p", "160p", "240p", "360p", "480p", "720p", "1080p", "1440p", "2160p")
PROFILE_KEYS = ("audio_quality", "video_container", "video_codec")


def compatible_video_codecs(container):
    if str(container).lower() == "webm":
        return ("auto", "vp9", "av1", "vp9_av1")
    if str(container).lower() == "mp4":
        return ("auto", "h264", "h265", "av1")
    return VIDEO_CODECS


def normalize_video_quality(value):
    match = re.search(r"(\d+)p", str(value))
    return f"{match[1]}p" if match else "Best available"


def media_defaults(settings, category, platform=None):
    """Return a non-secret output profile, including optional platform overrides."""
    if category == "Audio":
        quality = settings.get("audio_quality", "Best available")
        overrides = settings.get("audio_quality_settings", {}) or {}
        quality = overrides.get(platform, quality)
        audio_format = settings.get("audio_format", "mp3")
        if audio_format == "original":
            quality = "Best available"
        label = next((value for value in AUDIO_FORMATS if value.lower() == audio_format), "MP3")
        return {"media_type": f"Audio ({label})", "quality": quality, "audio_quality": quality}
    container = settings.get("video_container", "mp4")
    codec = settings.get("video_codec", "auto")
    if codec not in compatible_video_codecs(container):
        codec = "auto"
    overrides = settings.get("video_quality_settings", {}) or {}
    quality = overrides.get(platform, settings.get("video_quality", "Best available"))
    return {
        "media_type": "Video (Best)", "quality": normalize_video_quality(quality),
        "video_container": container, "video_codec": codec,
    }


def video_format_selector(quality, container, codec):
    """Constrain every fallback to the requested resolution and container codecs."""
    height = re.search(r"(\d+)p", str(quality))
    limit = f"[height<={height[1]}]" if height else ""
    codec_filters = {
        "h264": "[vcodec~='^(avc|h264)']",
        "h265": "[vcodec~='^(hev|h265)']",
        "vp9": "[vcodec~='^(vp9|vp09)']",
        "av1": "[vcodec~='^(av01|av1)']",
        "vp9_av1": "[vcodec~='^(vp9|vp09|av01|av1)']",
    }
    video_filter = codec_filters.get(codec, "")
    audio_filter = ""
    if container == "webm":
        video_filter = video_filter or "[vcodec~='^(vp9|vp09|av01|av1)']"
        audio_filter = "[acodec~='^(opus|vorbis)']"
    elif container == "mp4":
        video_filter = video_filter or "[vcodec~='^(avc|h264|hev|h265|av01|av1)']"
        audio_filter = "[acodec~='^(mp4a|aac)']"
    video = f"bestvideo{limit}{video_filter}"
    audio = f"bestaudio{audio_filter}"
    combined = f"best{limit}{video_filter}{audio_filter}"
    return f"{video}+{audio}/{combined}"
