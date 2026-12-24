"""Produce separate, minimal host archives without user settings or runtime data."""
import json, sys, zipfile, tarfile
from pathlib import Path
from release_version import ROOT, read
VERSION = read('package.json')['version']

def validate_manifest(name, version, root):
    if not all(isinstance(value, str) for value in (name, version, root)):
        return False

    if not name or any(
        not ("a" <= ch <= "z" or "0" <= ch <= "9" or ch == "-")
        for ch in name
    ):
        return False

    if version != VERSION:
        return False

    if any(
        ch in "\\:" or ord(ch) < 32 or 127 <= ord(ch) <= 159
        for ch in root
    ):
        return False

    return all(segment not in ("", ".", "..") for segment in root.split("/"))

def public_info(item):
    item.uid = item.gid = 0
    item.uname = item.gname = ''
    item.mtime = 0
    return item

def build(dest):
    dest.mkdir(parents=True, exist_ok=True)
    plugin = ROOT / 'plugins/always'
    manifests = {name: f'.{name}-plugin/plugin.json' for name in
                 ['codebuddy', 'codex', 'antigravity', 'claude']}
    manifests['kimi'] = 'kimi.plugin.json'
    for host, manifest in manifests.items():
        meta = json.loads((plugin/manifest).read_bytes())
        name = 'workbuddy' if host == 'codebuddy' else host
        with zipfile.ZipFile(dest/f'always-on-{name}-{VERSION}.zip', 'x', zipfile.ZIP_DEFLATED) as z:
            if host == 'claude':
                z.write(plugin/'assets/icon.png','.claude-plugin/icon.png')
            for path in (manifest,'README.md','assets/icon.png','skills/always/SKILL.md','skills/always/switch.py','LICENSE','NOTICE'):
                src = (ROOT if path in ('LICENSE','NOTICE') else plugin) / path
                if src.is_symlink() or not validate_manifest(meta['name'],meta['version'],path):
                    raise ValueError(path)
                z.write(src,path)
    package = read('package.json')
    with tarfile.open(dest/f'always-on-dsh-{VERSION}.tgz','x:gz') as tar:
        for item in ['package.json',*package['files']]:
            if not validate_manifest(package['name'],package['version'],item) or not (ROOT/item).is_file() or (ROOT/item).is_symlink():
                raise ValueError(item)
            tar.add(ROOT/item,arcname='package/'+item,recursive=False,filter=public_info)

if __name__ == '__main__':
    build(Path(sys.argv[1]))
