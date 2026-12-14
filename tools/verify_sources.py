"""Check a clean extraction against the reviewed runtime manifest."""
import hashlib, json
from pathlib import Path
root=Path(__file__).resolve().parents[1]
manifest=json.loads((root/'tools/runtime.sha256.json').read_bytes())
for name,expected in manifest.items():
    p=root/name
    if p.is_symlink() or not p.resolve().is_relative_to(root) or hashlib.sha256(p.read_bytes()).hexdigest()!=expected:
        raise SystemExit('Source changed: '+name)
print('Verified shared runtime files:',len(manifest))
