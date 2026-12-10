# -*- mode: python ; coding: utf-8 -*-

from pathlib import Path
from PyInstaller.utils.win32.versioninfo import (
    FixedFileInfo, StringFileInfo, StringStruct, StringTable,
    VarFileInfo, VarStruct, VSVersionInfo,
)
from core.constants import APP_VERSION

project_root = Path(SPECPATH)
version_numbers = tuple(int(part) for part in APP_VERSION.split("."))
windows_version = version_numbers + (0,) * (4 - len(version_numbers))
version_info = VSVersionInfo(
    ffi=FixedFileInfo(
        filevers=windows_version, prodvers=windows_version,
        mask=0x3f, flags=0, OS=0x40004, fileType=1, subtype=0, date=(0, 0),
    ),
    kids=[
        StringFileInfo([StringTable("040904B0", [
            StringStruct("FileDescription", "Logovo Downloads"),
            StringStruct("FileVersion", APP_VERSION),
            StringStruct("ProductName", "Logovo Downloads"),
            StringStruct("ProductVersion", APP_VERSION),
            StringStruct("OriginalFilename", "Logovo-Downloads.exe"),
        ])]),
        VarFileInfo([VarStruct("Translation", [1033, 1200])]),
    ],
)
asset_root = project_root / ".build-assets" / "ffmpeg-9.0.2-deno-2.9.5"
binary_dir = asset_root / "bin"
license_dir = asset_root / "licenses"
required_assets = [
    binary_dir / "ffmpeg.exe",
    binary_dir / "ffprobe.exe",
    binary_dir / "deno.exe",
    license_dir / "FFmpeg-GPLv3.txt",
    license_dir / "Deno-MIT.txt",
    license_dir / "asset-manifest.json",
    project_root / "THIRD_PARTY_NOTICES.md",
    project_root / "THIRD_PARTY.md",
    project_root / "LICENSE",
]
missing_assets = [str(path) for path in required_assets if not path.is_file()]
if missing_assets:
    raise SystemExit(
        "Build assets are missing. Run `python tools/prepare_build_assets.py` first.\n"
        + "\n".join(missing_assets)
    )

a = Analysis(
    [str(project_root / 'main.py')],
    pathex=[str(project_root)],
    binaries=[],
    datas=[
        (str(project_root / 'media'), 'media'),
        (str(binary_dir), 'bin'),
        (str(project_root / 'THIRD_PARTY_NOTICES.md'), '.'),
        (str(project_root / 'THIRD_PARTY.md'), '.'),
        (str(project_root / 'LICENSE'), '.'),
        (str(license_dir), 'licenses'),
    ],
    hiddenimports=[
        'mutagen',
        'mutagen.id3',
        'mutagen.mp3',
        'mutagen.flac',
        'mutagen.mp4',
        'mutagen.oggopus',
        'mutagen.oggvorbis',
        'curl_cffi',
        'PIL',
        'PIL.Image',
        'requests',
        'yt_dlp',
        'yt_dlp.compat',
        'PyQt6',
        'PyQt6.QtCore',
        'PyQt6.QtGui',
        'PyQt6.QtWidgets',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='Logovo-Downloads',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=[str(project_root / 'media' / 'icon.ico')],
    version=version_info,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='Logovo-Downloads',
)
