# -*- mode: python ; coding: utf-8 -*-
from pathlib import Path

block_cipher = None
# SPECPATH is the packaging/ folder, so the project root is one level up
root = Path(SPECPATH).resolve().parent
icon_file = root / 'assets' / 'carp-w-icon.png'
if not icon_file.exists():
    raise SystemExit(f'Icon not found: {icon_file}')

datas = []
# Bundled assets/models required at runtime
for name in ['hand_landmarker.task', 'selfie_segmenter.tflite', 'face_detector.tflite']:
    p = root / name
    if p.exists():
        datas.append((str(p), '.'))
for folder in ['engine/effects', 'icons', 'assets', 'Pics', 'sounds', 'config']:
    p = root / folder
    if p.exists():
        datas.append((str(p), folder))
# preview video used by the UI
video = root / 'ui' / 'Preview1.mp4'
if video.exists():
    datas.append((str(video), 'ui'))

# mediapipe ships native binaries / data that PyInstaller may miss
binaries = []
hiddenimports = [
    'app.config',
    'engine.gestures',
    'engine.loader',
    'ui.api_server',
    'ui.themes',
    'pipeline.platform',
    'engine.effects.base',
    'engine.effects.text_overlay',
    'engine.effects.transform_png',
    'engine.effects.disappear',
    'engine.effects.glitch_effect',
    'engine.effects.face_pixelate',
    'engine.effects.face_overlay',
    'engine.effects.full_overlay',
    'engine.effects.goku_teleport',
    'engine.effects.ascii_effect',
    'winsound',
]
try:
    from PyInstaller.utils.hooks import collect_all
    _m_datas, _m_bins, _m_hidden = collect_all('mediapipe')
    datas += _m_datas
    binaries += _m_bins
    hiddenimports += _m_hidden
except Exception:
    try:
        from PyInstaller.utils.hooks import collect_data_files, collect_dynamic_libs
        datas += collect_data_files('mediapipe')
        binaries += collect_dynamic_libs('mediapipe')
    except Exception:
        pass

a = Analysis(
    [str(root / 'app' / 'main.py')],
    pathex=[str(root)],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='CARP',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    icon=str(icon_file),  # Pillow converts the PNG to .ico
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='CARP',
)
