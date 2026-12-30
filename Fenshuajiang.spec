# -*- mode: python ; coding: utf-8 -*-
from pathlib import Path
from PyInstaller.utils.hooks import collect_all

datas = [('gui_dist', 'gui_dist'), ('resource', 'resource'), ('TREEHOUSE-LICENSE', '.'),
         ('packaging/assets/app.ico', 'packaging/assets')]
binaries = []
hiddenimports = ['chardet']
for package in ('webview', 'pythonnet', 'cv2', 'playwright'):
    data, binary, hidden = collect_all(package)
    datas += data
    binaries += binary
    hiddenimports += hidden
# Playwright driver is included, but browser executables are not bundled.

a = Analysis(
    ['gui_main.py'],
    pathex=['src'],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['unittest', 'pydoc', 'doctest'],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name='分刷酱',
          debug=False, bootloader_ignore_signals=False, strip=False, upx=False,
          console=False, disable_windowed_traceback=False, argv_emulation=False,
          target_arch=None, codesign_identity=None, entitlements_file=None,
          icon=['packaging/assets/app.ico'], version='packaging/version_info.txt')
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False,
               upx_exclude=[], name='分刷酱', exclude_binaries=[],
               filter=lambda src, dest: not Path(dest).as_posix().lower().endswith(
                   ('/gui_config.json', '/cookies.txt', '/chaoxing.log', '/debug.log')))
