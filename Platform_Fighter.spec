
# -*- mode: python ; coding: utf-8 -*-

from pathlib import Path

ROOT = Path(SPECPATH)
PACKAGE = ROOT / "src" / "indigo"
ASSETS = PACKAGE / "assets"

a = Analysis(
    [str(PACKAGE / "__init__.py")],
    pathex=[str(ROOT / "src")],
    binaries=[],
    datas=[
        (str(ASSETS / "tiles"), "indigo/assets/tiles"),
        (str(ASSETS / "sprites"), "indigo/assets/sprites"),
        (str(ASSETS / "sounds"), "indigo/assets/sounds"),
        (str(ASSETS / "fonts"), "indigo/assets/fonts"),
    ],
    hiddenimports=[
        "miniupnpc",
        "qrcode",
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
    name="indigo",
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
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="indigo - windows",
)
