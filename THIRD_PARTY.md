# Third-Party Inventory

This is an inventory of declared/bundled inputs, not a claim that all transitive license obligations have been audited. The full binary provenance, archive SHA-256 values and bundled license locations are in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). `LogovoDownloads.spec` bundles that notice and the license files; keep them with distributed builds.

| Component | Source / version record | License record | Distribution |
| --- | --- | --- | --- |
| FFmpeg and FFprobe | FFmpeg 9.0.2 Essentials GPL build by Gyan Doshi; archive and upstream source links in `THIRD_PARTY_NOTICES.md` | GPLv3, bundled `licenses/FFmpeg-GPLv3.txt`; build README when supplied | Pinned, SHA-256-verified binaries in one-folder build |
| Deno | 2.9.5 Windows x86-64; archive and upstream source links in `THIRD_PARTY_NOTICES.md` | MIT, bundled `licenses/Deno-MIT.txt` | Pinned, SHA-256-verified binary in one-folder build |
| PyQt6; yt-dlp with `curl-cffi` extra; requests; Pillow; mutagen | Direct requirements in `requirements.txt` (minimum versions); release build pins yt-dlp 2026.12.6 in `requirements-build.txt`; upstream source: <https://github.com/yt-dlp/yt-dlp>. Remaining versions/transitives are not fully locked | **Unverified:** full license texts/obligations and transitive packages require audit | Python dependencies collected by PyInstaller; bundled yt-dlp 2026.12.06 verified for v1.10 |
| PyInstaller | `requirements-build.txt`, pinned 6.22.0 | **Unverified:** build-tool license and whether its runtime components require separate distribution notices | Build tool; bootloader/runtime included in generated app |
| yt-dlp EJS challenge solver | <https://github.com/yt-dlp/ejs>; runtime component selected by yt-dlp via `remote_components=ejs:github` | **Unverified:** exact fetched revision/license obligations; not audited here | Optional runtime script used with Deno for YouTube challenges, now enabled for both preview and download; not explicitly bundled by the project spec |

Source and hash verification for downloaded executables: `tools/prepare_build_assets.py`, `.build-assets/ffmpeg-9.0.2-deno-2.9.5/licenses/asset-manifest.json` (local generated manifest). The repository's own license is `LICENSE` (MIT). Before redistributing, verify license obligations of the exact installed Python environment; bundled binary notices alone are not a complete Python dependency audit.
