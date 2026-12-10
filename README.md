# Logovo Downloads

Logovo Downloads is a Windows desktop app for downloading audio and video and keeping local folders in sync with online playlists. It uses yt-dlp for downloads and PyQt6 for the interface. The current application version is **1.10**.

## What it does

- Downloads individual links and playlists as audio or video. Audio output includes MP3, M4A/AAC, Opus, Ogg/Vorbis, FLAC and WAV; video containers include MP4, MKV and WebM. Source support depends on yt-dlp and may change with a site's player or access rules.
- On **Downloads**, select **Audio** or **Video** to reveal the corresponding output controls. Defaults come from **Settings → Quality**, with separate audio/video blocks and optional platform quality overrides. Audio offers format and sound quality; video offers container, codec and maximum resolution. Session changes do not change saved defaults and apply only to pending queue items of that type. Individual cards can still override their media format.
- Choose **Original** in Audio format (or **Audio (Original)** on a queue card) to preserve the best available source without audio re-encoding. Bitrate selection is disabled/ignored. AAC is retained/remuxed into M4A; Opus in WebM is remuxed to `.opus`. The collection can contain different formats. This preserves already-compressed source audio, not a lossless master; metadata/artwork may still change.
- Keeps a queue of downloads. You can pause it, close the app, restore unfinished items on the next launch, or remove one item without deleting its downloaded files. Resuming a partial download depends on the source.
- Tracks playlist folders and compares them with the online playlist before applying changes. Removed local tracks are shown in a preview; deleting selected files requires a separate confirmation.
- When tracking an audio playlist, choose its **Audio Format**. For an existing tracked audio playlist, right-click its card and use **Audio Format**. The choice applies to new downloads; already downloaded tracks keep their format. Older playlists default to MP3.
- Writes audio and video metadata, artwork and subtitles where the source and chosen format allow it. Includes a history view and tools for comparing tracked playlists.
- Provides seven color themes and settings grouped under General, Audio, Video, Quality, Access and Maintenance.
- Quality settings use two columns in wide windows and a full-width single column in compact windows.
- Offers a manual cleanup view for `.part` files and old yt-dlp backups. Nothing is preselected or removed automatically. The active yt-dlp core and the most recent working backup are excluded.
- Exports and imports settings, playlist records, history and logs as a ZIP backup. The backup does **not** include downloaded media.

Settings, history and logs live under `%APPDATA%\Logovo-Dushnil\Logovo-Downloads`. Downloads go to the folder selected in General. Cookies can be supplied from a browser or a file when a site requires them; do not commit cookie files or exported backups.

## Run from source

Use Python 3.10 or newer on Windows. FFmpeg and FFprobe must be available in `PATH` or in the local `bin/` directory for media conversion and probing. Some sites may also require Deno for yt-dlp's JavaScript challenges.

```powershell
git clone https://github.com/Helvior-dev/Logovo-Downloads.git
cd Logovo-Downloads
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

To run the tests:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests
```

## Build for Windows

Install the build requirements in the same virtual environment, prepare the external binaries, then build the one-folder distribution:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-build.txt
.\.venv\Scripts\python.exe tools/prepare_build_assets.py
.\.venv\Scripts\python.exe -m PyInstaller LogovoDownloads.spec
```

The preparation script downloads pinned FFmpeg, FFprobe and Deno archives, verifies their SHA-256 hashes and puts the files under `.build-assets/`. Build output is written to `dist/Logovo-Downloads/`. These generated directories and local environments are ignored by Git. If distributing a build, include the bundled licenses and review the [dependency inventory](THIRD_PARTY.md) and [bundled third-party notices](THIRD_PARTY_NOTICES.md); the included FFmpeg build is GPLv3.

The v1.10 build pins yt-dlp to 2026.12.6 and sets the Windows EXE product/file version to 1.10. The portable ZIP must be extracted as a complete folder; the EXE needs its `_internal/` directory.

## Notes

- Pause and stop are cooperative. A worker can take time to finish a network request or post-processing step.
- Playlist synchronization has a read-only planning stage, but confirming cleanup can permanently delete selected local files. Check the preview before proceeding.
- yt-dlp updates are staged for the next app launch. The previous working core is retained for rollback.
- Network diagnostics run only when requested. Automatic update checks can be disabled in settings.
- M4A is offered in the queue and for tracked audio playlists. A single live M4A download was verified with FFprobe; the full original playlist and packaged playlist-sync behavior remain unverified.
- Audio bitrate is a lossy-encoding target; yt-dlp may preserve a source already in the requested codec without re-encoding. FLAC/WAV do not improve a lossy source. Video resolution is a ceiling, not an upscale request; an unavailable codec/container combination reports an error instead of silently selecting incompatible or higher-resolution streams. WebM does not embed cover art.
- Best audio selection prioritizes source bitrate, sample rate and channels across the formats returned by yt-dlp. A download is not marked successful by borrowing a recent file from another queued track; missing request-owned output reports an error. Previously misnamed files need a fresh download into a separate folder, not just a bitrate change.
- For M4A, best-source mode copies compatible AAC or targets 256 kbps when transcoding. Fragmented M4A containers are flattened without audio re-encoding before tagging for Windows players. Container/postprocessor errors are reported instead of accepting the unfinished source as complete; existing temp files are not bulk-deleted automatically.
- When cookies are explicitly enabled, audio requests include the YouTube Music client alongside yt-dlp defaults. Premium may expose additional source formats, but availability is not guaranteed per track. Original is not an Opus-only filter and does not promise format 774. Do not share cookies or commit them to source control.
- YouTube Music album links (`/browse/MPRE…`) retain their music hostname so yt-dlp can resolve the actual album playlist. Preview accepts audio-only metadata and uses the same EJS challenge-solver configuration as downloading; it does not silently retry without configured cookies. A current yt-dlp core and working Deno/EJS are required for authenticated formats. App-managed core updates activate on restart and are separate from the version installed in `.venv`.
- Album track numbering still follows reverse playlist indexing; natural album order is not yet handled separately.
- The v1.10 ZIP passed integrity/version/asset checks, but packaged startup was blocked on the build machine by Windows Application Control (WinError 4551). Packaged GUI and end-to-end download workflows are not claimed as verified for this build.

Target behavior and remaining checks are tracked in [SPEC.md](SPEC.md) and [PLAN.md](PLAN.md). Local development state is kept in `PROGRESS.md`, which is not committed.

## Acknowledgements

Developed independently with the assistance of AI, inspired by Magerko's [Universal Media Downloader](https://github.com/Magerko/universal-media-downloader).

Licensed under [MIT](LICENSE).
