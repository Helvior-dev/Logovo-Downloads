# Changelog

Changes are recorded from the existing 1.8.11 project baseline onward. Earlier release history was not available in the project files.

## Unreleased

## 1.10 — 2026-12-10

### Added
- Original audio mode preserves source AAC/Opus without audio re-encoding; format choices and separate audio/video quality profiles are available in Settings, Downloads and tracked playlists.
- MP3, M4A, Opus, Ogg, FLAC and WAV output choices; MP4, MKV and WebM video containers with compatible codec and maximum-resolution controls.

### Fixed
- Prevent workers from processing neighboring tracks or reporting unfinished/postprocessing-failed files as successful.
- Normalize fragmented M4A with lossless stream copy for Windows compatibility; avoid excessive AAC best-mode VBR output.
- Preserve YouTube Music album routing and authenticated audio-only preview; enable EJS challenge solving and music-client requests.
- Accept equivalent zero-padded yt-dlp date versions without disabling SHA-256 verification.
- Expand Quality settings to the available width, with two columns on wide windows and a single column on compact windows.

### Build
- Pin the release build to yt-dlp 2026.12.6; retain bundled FFmpeg/FFprobe, Deno and third-party notices.

## Earlier baseline work (previously Unreleased)

### Fixed
- Apply restored settings to the active settings manager and refresh the Settings tab after importing a backup.
- Stop active yt-dlp downloads cooperatively without losing their worker tracking or marking them as failures.
- Prevent the all-playlists audit from grouping tracks with the same title but different artists.
- Process large leftover video containers in audio playlists: remove video duplicates or pass unpaired containers to audio conversion.
- Avoid rewriting MP4 tags when the stored year is already normalized and no other video metadata changed.
- Align cookie setting defaults with the UI keys and migrate legacy singular keys when loading settings.
- Add standard-library regression tests for download orchestration (Spotify lookup, cookie validation, H.265/VP9-AV1 formats, archive skips, logger handling, reupload matching, retries, and playlist tracking), cover image processing/fetching (local, explicit, YouTube, and iTunes sources), safe Windows folder cover/icon writing, downloader helpers and failure logs, codec-specific audio tags/covers, audio/video conversion and post-processing, cleanup, playlist order/date restoration and reindexing, backup/settings reload, autoheal, settings migration, cancellation, playlist grouping/indexing, track matching, and build assets.
- Use a stable, version-independent Windows AppUserModelID.

### Changed
- Move background workers to `ui/workers.py` and playlist dialogs to `ui/dialogs.py` without changing their public use from the main window.
- Extract pure track normalization and matching helpers to `core/track_matching.py` while preserving imports through `core/downloader.py`.
- Extract local playlist mapping, archive, index, and orphan-detection helpers to `core/playlist_index.py`; retain their imports through `core/downloader.py`.
- Extract strict orphan-to-missing-entry matching and autoheal orchestration to `core/playlist_autoheal.py`, preserving imports through `core/downloader.py`.
- Track the PyInstaller spec and add a hash-verified build-asset bootstrap for pinned FFmpeg/FFprobe and Deno binaries, including bundled third-party notices.
