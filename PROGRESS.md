# Progress

## Architecture and invariants
- Windows PyQt6: `ui/` views/workers, `core/` logic. Downloader still owns orchestration/media/reindexing; matching/index/autoheal have extracted modules and legacy imports. `media_options.py` shares profiles and constrained selectors.
- Sync plans read-only before confirmed apply/deletion. Queue saves unfinished work atomically without cookies. Stop is cooperative; partials are preserved. Original never re-encodes; workers process only request-owned output and must not hide postprocessor errors. yt-dlp updates verify hashes/versions, stage until restart and retain rollback cores.
- PyInstaller one-folder bundle includes pinned/hash-checked FFmpeg/FFprobe/Deno and notices. Runtime requirements remain ranged; the build pins yt-dlp. Local configuration and media are private.

## Compressed history and evidence
- Since 1.8.11: backup rollback/reload, retries, playlist matching/index/autoheal, queue restore/HTTP 416, video isolation, diagnostics, seven terminal palettes, cleanup, UI extraction and spinner. Baseline detail: `CHANGELOG.md`.
- Historical evidence, not rerun: 172 tests; isolated build/startup, seven-theme Qt checks, real 144p MP4 with both streams. 2026-11-14 icon-refresh ZIP: CRC/icon checked, 191 files, EXE startup, three asset tests; SHA-256 `c224f2a9a249faad691e4769e8b32b02517bc651b5db9db798fc62d36b74ce8e`.

## Current release
- v1.10: responsive Quality page (two columns when wide, full-width single column when compact), Original plus six audio formats, separate video/audio profiles and tracked-playlist formats, strict video height/codec limits, Music album/auth/EJS fixes. Only yt-dlp in `.venv` was upgraded with approval to 2026.12.06.
- 213 tests pass; offscreen Quality checks also pass at 150%. Windows build embeds app/file/product version 1.10 and yt-dlp 2026.12.06. ZIP: `dist/Logovo-Downloads-v1.10-win64.zip`, 193 files, 180850680 bytes, SHA-256 `df7a65b0d26a558cd49d63ad3eec021a5a03c1c50d1aee798287db2d3ece8206`; CRC, asset/license hashes and absence of user data checked.
- BLOCKED: Application Control denied EXE startup (WinError 4551). Release source `bcfccb4` was pushed; packaged startup remains unverified.

## Verified audio evidence / remaining limits
- Prior offline and real fixture checks confirmed lossless AAC/Opus remuxes. AAC best transcode targets 256 kbps when AAC cannot be retained; the downloader does not borrow a neighboring output to claim success.
- Read-only authenticated metadata checks previously found additional formats. No authenticated media download was done in those checks. Album numbering is reversed; changing it awaits approval.
- Resume depends on source; repeated HTTP 416 fails. Import is not power-loss atomic; cleanup/update lack cross-process coordination. Packaged backup/download workflows, higher scaling/smaller screens and full license audit remain unverified. See PLAN/SPEC, not this file, for detailed tasks/requirements.
- Documented the maintenance workflow and documented launch/test commands. Next: M4A restore/retry and packaged validation in `PLAN.md`.
