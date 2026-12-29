# Build on macOS arm64 with: pyinstaller scripts/WarmScroll-mac.spec
from pathlib import Path
import sysconfig

from PyInstaller.utils.hooks import collect_data_files, collect_dynamic_libs, copy_metadata

ROOT = Path(SPECPATH).parent
VERSION = '0.1.0'
packages = [row.split('==')[0] for row in (ROOT/'requirements.txt').read_text().splitlines()
            if row.strip() and not row.startswith('#')]

datas = [(str(ROOT/'assets'/name), 'assets') for name in
         ('face_landmarker.task', 'mark.svg', 'mark.ico', 'rest.svg', 'practice.html')]
datas += [(str(ROOT/name), '.') for name in ('THIRD_PARTY.md', 'USAGE.md')]
datas += [(str(f), 'licenses') for f in (ROOT/'licenses').glob('*.txt')]
datas += collect_data_files('mediapipe')
for package in packages:
    datas += copy_metadata(package)  # Includes the license files of each wheel.
python_license = Path(sysconfig.get_path('stdlib'))/'LICENSE.txt'
if python_license.exists():
    datas.append((str(python_license), 'licenses/python'))

a = Analysis([str(ROOT/'app'/'start.py')], pathex=[str(ROOT/'app')],
             binaries=collect_dynamic_libs('mediapipe'), datas=datas,
             excludes=['tkinter', 'host_windows', 'target', 'wininput'])
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name='WarmScroll', console=False,
          upx=False, target_arch='arm64')
files = COLLECT(exe, a.binaries, a.datas, upx=False, name='WarmScroll')
app = BUNDLE(files, name='WarmScroll.app', icon=str(ROOT/'assets'/'mark.ico'),
             bundle_identifier='io.github.bigbiglin7-code.warmscroll', version=VERSION,
             info_plist={
                 'CFBundleDisplayName': '暖页 WarmScroll',
                 'CFBundleDevelopmentRegion': 'zh_CN',
                 'LSMinimumSystemVersion': '13.0',
                 'NSHighResolutionCapable': True,
                 'NSCameraUsageDescription':
                     '暖页用摄像头识别抬头、低头和歪头。画面在本机处理，暖页不保存或上传。',
             })
