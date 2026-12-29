"""Build the x64 portable distribution from a clean dependency environment."""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata as meta
import os
from pathlib import Path
import shutil
import subprocess
import sys
import sysconfig
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
EMBED_SHA = '97dae5274cc54867065e8d5a3226e48c35017ed332a0fdb0e27d5b5821961297'.lower()
MODEL_SHA = '64184e229b263107bc2b804c6625db1341ff2bb731874b0bcc2fe6544e0bc9ff'
LIBS = {
    'absl', 'cffi', 'contourpy', 'cycler', 'cv2', 'dateutil', 'flatbuffers',
    'fontTools', 'kiwisolver', 'matplotlib', 'mediapipe', 'mpl_toolkits',
    'numpy', 'numpy.libs', 'packaging', 'PIL', 'pycparser', 'pyparsing',
    'PySide6', 'shiboken6', 'tzdata', '_sounddevice_data', '_sounddevice.py',
    'pylab.py', 'sounddevice.py', '_cffi_backend.cp313-win_amd64.pyd',
}
QT_FILES = {
    'Qt6Core.dll', 'Qt6Gui.dll', 'Qt6Widgets.dll', 'Qt6Svg.dll', 'pyside6.abi3.dll',
    'QtCore.pyd', 'QtGui.pyd', 'QtWidgets.pyd', 'QtSvg.pyd', '__init__.py',
    '_config.py', '_git_pyside_version.py', 'plugins/platforms/qwindows.dll',
    'plugins/platforms/qoffscreen.dll', 'plugins/styles/qmodernwindowsstyle.dll',
    'plugins/imageformats/qjpeg.dll', 'plugins/imageformats/qsvg.dll',
    'plugins/imageformats/qico.dll', 'plugins/iconengines/qsvgicon.dll',
}
APP = ['check.py', 'gesture.py', 'host.py', 'host_windows.py', 'panel.py', 'session.py', 'start.py',
       'target.py', 'vision.py', 'widgets_ui.py', 'wininput.py']
ASSETS = ['face_landmarker.task','mark.svg','mark.ico','rest.svg','practice.html']


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def copy(src, dest):
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dest)


def select(rel):
    if '..' in rel.parts or rel.is_absolute() or len(rel.parts) == 0:
        return False
    top = rel.parts[0]
    if top.endswith('.dist-info'):
        return ('licenses' in rel.parts or rel.name.startswith(
            ('LICENSE', 'NOTICE', 'COPYING')) or rel.name in ('METADATA','WHEEL'))
    if top not in LIBS:
        return False
    if top == 'PySide6':
        return rel.relative_to(top).as_posix() in QT_FILES
    if top == 'shiboken6':
        return len(rel.parts)==2 and rel.suffix in ('.py','.pyd','.dll')
    if top == '_sounddevice_data':
        return rel.name in ('__init__.py','libportaudio64bit.dll','README.md')
    if rel.name.startswith('opencv_videoio_ffmpeg'):
        return False
    if any(p in {'tests','test','sample_data','__pycache__','.github','testing_data'}
           for p in rel.parts):
        return False
    return rel.suffix.lower() not in {'.pyc','.pyo','.pyi','.pdb','.lib','.exe','.jpg','.jpeg'}


def dependencies(dest):
    # Only wheel-owned paths belonging to pinned dependencies. Never copy the venv.
    site = Path(sysconfig.get_path('purelib')).resolve()
    for row in (ROOT/'requirements.txt').read_text(encoding='utf-8').splitlines():
        if not row.strip() or row.startswith('#'):
            continue
        package, version = row.split('==')
        dist = meta.distribution(package)
        if dist.version != version or Path(dist.locate_file('')).resolve() != site:
            raise ValueError(f'Install {row} in the build environment first.')
        for item in dist.files or ():
            rel = Path(item)
            if select(rel):
                src = (site/rel).resolve()
                if not src.is_relative_to(site):
                    raise ValueError('File outside the dependency directory.')
                copy(src, dest/rel)
    # Make the C++ runtime available in the camera worker, before Qt is imported.
    for pattern in ('msvcp140*.dll','concrt140.dll'):
        for dll in (dest/'shiboken6').glob(pattern):
            copy(dll, dest.parents[1]/dll.name)


def build(out, archive):
    if sys.platform != 'win32' or sys.version_info[:2] != (3,13) or sys.maxsize < 2**32:
        raise RuntimeError('Build on Windows with CPython 3.13 x64.')
    if sha(archive) != EMBED_SHA or sha(ROOT/'assets'/'face_landmarker.task') != MODEL_SHA:
        raise RuntimeError('Unexpected Python archive or model digest.')
    out.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=out) as tmp:
        dst = Path(tmp)/'WarmScroll'
        runtime = dst/'runtime'
        with ZipFile(archive) as z:
            z.extractall(runtime)
        (runtime/'python313._pth').write_text(
            'python313.zip\n.\nLib/site-packages\n../app\n', encoding='ascii')
        dependencies(runtime/'Lib'/'site-packages')
        for folder, entries in [('app', APP),('assets', ASSETS)]:
            for name in entries:
                copy(ROOT/folder/name, dst/folder/name)
        for name in ('THIRD_PARTY.md','USAGE.md','使用说明.txt'):
            copy(ROOT/name, dst/name)
        for f in (ROOT/'licenses').glob('*.txt'):
            copy(f,dst/'licenses'/f.name)
        csc = Path(os.environ['WINDIR'])/'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
        subprocess.run([str(csc),'/nologo','/codepage:65001','/target:winexe',
                        '/platform:x64','/optimize+',f'/win32icon:{ROOT / "assets/mark.ico"}',
                        '/reference:System.Windows.Forms.dll',f'/out:{dst / "WarmScroll.exe"}',
                        str(ROOT/'scripts/Launcher.cs')],check=True)
        path = out/'WarmScroll-Windows-x64.zip'
        with ZipFile(path,'x',compression=ZIP_DEFLATED,compresslevel=6) as z:
            for f in sorted(dst.rglob('*')):
                if f.is_file():
                    z.write(f, f.relative_to(dst.parent).as_posix())
        digest = sha(path)
        (out/'SHA256SUMS.txt').write_text(f'{digest}  {path.name}\n',encoding='ascii')
        print(f'{path} ({path.stat().st_size:,} bytes)\nSHA256 {digest}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('embed', type=Path, help='python-3.13.16-embed-amd64.zip')
    parser.add_argument('--out', type=Path, default=ROOT/'dist')
    args = parser.parse_args()
    build(args.out.resolve(),args.embed.resolve())
