# -*- mode: python ; coding: utf-8 -*-
"""
UltraCompressor v3.0 - PyInstaller 빌드 스펙
GitHub Actions (windows-latest) 에서 자동 빌드
"""

import sys
import os
from pathlib import Path

# .spec 파일 위치 = 프로젝트 루트
APP_DIR = Path(SPECPATH)

block_cipher = None

# ── 데이터 파일 (assets 폴더) ──────────────────────────────
datas = []
assets_dir = APP_DIR / 'assets'
if assets_dir.exists():
    datas.append((str(assets_dir), 'assets'))

# ── Analysis ──────────────────────────────────────────────────
a = Analysis(
    [str(APP_DIR / 'main.py')],
    pathex=[str(APP_DIR)],
    binaries=[],
    datas=datas,
    hiddenimports=[
        # PyQt6 전체
        'PyQt6',
        'PyQt6.QtCore',
        'PyQt6.QtGui',
        'PyQt6.QtWidgets',
        'PyQt6.sip',
        # 압축 엔진
        'zstandard',
        'py7zr',
        'py7zr.compression',
        'py7zr.helpers',
        'rarfile',
        # 암호화
        'Crypto',
        'Crypto.Cipher',
        'Crypto.Cipher.AES',
        'Crypto.Random',
        'Crypto.Util',
        'Crypto.Util.Padding',
        'argon2',
        'argon2.low_level',
        'argon2._utils',
        # UI 그래프
        'pyqtgraph',
        'pyqtgraph.graphicsItems',
        # 시스템
        'psutil',
        'psutil._pswindows',
        # 기타
        'zxcvbn',
        # 내부 모듈
        'core',
        'core.compressor',
        'core.crypto',
        'core.analyzer',
        'core.extractor',
        'core.checksum',
        'core.splitter',
        'core.wiper',
        'gui',
        'gui.main_window',
        'gui.password_widget',
        'gui.drop_zone',
        'gui.speed_graph',
        'gui.preview_dialog',
        'utils',
        'utils.registry',
        'utils.cli',
        'utils.thread_pool',
        'utils.uninstaller',
        'utils.icon_gen',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        # 불필요한 대형 패키지 제외 (EXE 크기 축소)
        'matplotlib',
        'scipy',
        'pandas',
        'notebook',
        'IPython',
        'cv2',
        'tensorflow',
        'torch',
        'sklearn',
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

# ── EXE ────────────────────────────────────────────────────────
ico_path = str(APP_DIR / 'assets' / 'icon.ico')

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='UltraCompressor',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,                   # UPX 압축으로 EXE 크기 줄임
    upx_exclude=[
        'vcruntime140.dll',
        'python3*.dll',
    ],
    runtime_tmpdir=None,
    console=False,              # GUI 앱 → 콘솔 창 없음
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=ico_path,
    # Windows EXE 버전 정보
    version_file=None,
    uac_admin=False,
)
