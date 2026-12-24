"""Package the Windows release build without the upstream installer or bundled mpv."""
import hashlib
from pathlib import Path, PurePosixPath
import re
import sys
import zipfile

native = Path(__file__).resolve().parents[2]
repo = native.parent
build = repo / 'build-artifacts/native-rebuild/release'
output = repo / 'build-artifacts/severdesk'
products = (
    'LumeIconHost.exe', 'LumeGlass.dll', 'LumeGlass.NOTICE',
    'WebView2Loader.dll', 'WebView2-LICENSE.txt', 'WebView2-NOTICE.txt',
    'LumeMinimizeHost32.exe', 'LumeMinimizeHost64.exe',
    'LumeMinimizeHook32.dll', 'LumeMinimizeHook64.dll',
    'LumeMinimize.NOTICE.md', 'LumeMinimize.SOURCES.md',
)


def package(archive, notes):
    archive.write(build / 'LumeShell.exe', 'SeverDesk.exe')
    for name in products:
        archive.write(build / name, name)
    archive.write(build / 'lume-mpv-stream.dll', 'wallpaper-runtime/lume-mpv-stream.dll')
    taskbar = build / 'taskbar-runtime'
    if not (taskbar / 'x64/LumeTaskbarCore.exe').is_file():
        raise FileNotFoundError('Missing taskbar payload')
    for path in sorted(taskbar.rglob('*')):
        if path.is_file():
            archive.write(path, path.relative_to(build))

    manifest = (build / 'ui/payload-manifest.txt').read_text(encoding='utf-8').splitlines()
    for name in ('index.html', 'app.js', 'russian.js', 'application-settings.js'):
        if name not in manifest:
            raise ValueError(f'Missing UI file: {name}')
    for name in manifest:
        if not name or ':' in name or '\\' in name or name.startswith('/') or '..' in PurePosixPath(name).parts:
            raise ValueError(f'Invalid manifest path: {name!r}')
        source = build / 'ui' / name
        if source.read_bytes() != (native / 'ui' / name).read_bytes():
            raise ValueError(f'Stale UI file: {name}')
        for folder in ('ui', 'ui-recovery'):
            archive.write(source, f'{folder}/{name}')
    archive.writestr('ui-integrity.stamp', 'Lume UI integrity boundary\r\n')

    archive.writestr('README.ru.md', notes)
    for name in ('LICENSE', 'THIRD-PARTY.md', 'SOURCE-REVISION.txt'):
        archive.write(repo / name, name)
    for path in sorted((native / 'licenses').glob('*')):
        archive.write(path, path.relative_to(native))
    archive.write(native / 'ui/SOURCES.md', 'licenses/UI-SOURCES.md')
    archive.write(native / 'platform/windows/widget_ui/LICENSE', 'WidgetUI-LICENSE.txt')
    archive.write(native / 'platform/windows/widget_ui/SOURCES.md', 'WidgetUI-SOURCES.md')
    for name in ('ONLINE_PROVENANCE.md', 'FOLIA-PLAYBACK-SOURCES.md', 'NETEASE-API-LICENSE.txt'):
        archive.write(native / 'platform/windows/music_providers' / name, 'licenses/music-online/' + name)
    archive.write(native / 'vendor/miniz/LICENSE', 'licenses/music-online/miniz-LICENSE.txt')
    archive.write(native / 'vendor/miniz/SOURCES.md', 'licenses/music-online/miniz-SOURCES.md')


if __name__ == '__main__':
    version, revision = sys.argv[1:]
    if not re.fullmatch(r'\d+\.\d+\.\d+-ru\.\d+', version) or not re.fullmatch('[a-f0-9]{40}', revision):
        raise SystemExit('Expected X.Y.Z-ru.N and a full Git commit SHA')
    output.mkdir(parents=True, exist_ok=True)
    notes = (native / 'packaging/SeverDesk.md').read_text(encoding='utf-8')
    notes += f'\n[Исходный код SeverDesk {version}](https://github.com/Dudod1n/Lumedesktop/tree/{revision})\n'
    (output / 'notes.md').write_text(notes, encoding='utf-8')
    path = output / f'SeverDesk-{version}-windows-x64.zip'
    with zipfile.ZipFile(path, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
        package(archive, notes)
    with zipfile.ZipFile(path) as archive:
        bad_file = archive.testzip()
        if bad_file:
            raise ValueError(f'Corrupt archive member: {bad_file}')
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    path.with_suffix('.zip.sha256').write_bytes(f'{digest}  {path.name}\n'.encode('ascii'))
    print(path, digest)
