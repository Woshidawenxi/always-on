"""Test the actual shipped controllers against isolated data."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import unittest
import zipfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tools'))
import package_hosts

class Packages(unittest.TestCase):
    def test_fresh_packages(self):
        with tempfile.TemporaryDirectory(prefix='local smoke ') as tmp:
            folder=Path(tmp).resolve()
            dest=folder/'packages'
            package_hosts.build(dest)
            archives=list(dest.iterdir())
            self.assertEqual(len(archives),7)
            env={k:v for k,v in os.environ.items() if not k.startswith(('ALWAYS_ON_', 'CODEX_QUEUE_'))}
            env.update(HOME=tmp,USERPROFILE=tmp)
            def run(path,*args):
                return subprocess.run([sys.executable,'-IB','-X','utf8',str(path),*args],cwd=folder,
                                      env=env,capture_output=True,timeout=20,check=True).stdout
            mac=sys.platform=='darwin'
            root=folder/'checkout'
            if mac:
                board=folder/'Library/Application Support/Always On/Mac Board/data'
                run(ROOT/'always_on.py','--home',str(board),'pause')
                run(ROOT/'plugins/always/skills/always/switch.py','bind-mac-board')
            else:
                import shutil
                for name in ('app','plugins'):
                    shutil.copytree(ROOT/name,root/name,ignore=shutil.ignore_patterns('__pycache__','*.local.json'))
                shutil.copyfile(ROOT/'always_on.py',root/'always_on.py')
                run(root/'always_on.py','--home',str(root/'data'),'pause')
                run(root/'plugins/always/skills/always/switch.py','bind')
            for archive in archives:
                with self.subTest(archive=archive.name):
                    if archive.suffix=='.zip':
                        with zipfile.ZipFile(archive) as pkg:
                            names=pkg.namelist()
                            manifests=[s for s in names if s.endswith('plugin.json')]
                            self.assertEqual(len(manifests),1)
                            version=json.loads(pkg.read(manifests[0]))['version']
                            self.assertIn('assets/icon.png',names)
                            script=pkg.read('skills/always/switch.py')
                    else:
                        with tarfile.open(archive) as pkg:
                            names=pkg.getnames()
                            version=json.load(pkg.extractfile('package/package.json'))['version']
                            script=pkg.extractfile('package/plugins/always/skills/always/switch.py').read()
                    self.assertEqual(version,package_hosts.VERSION)
                    self.assertFalse(any(s.endswith(('.sqlite3','.local.json','.flag','.env','.log')) for s in names))
                    path=folder/(archive.name+'.py')
                    path.write_bytes(script)
                    self.assertTrue(json.loads(run(path,'status'))['paused'])
                    if mac:
                        self.assertTrue(json.loads(run(path,'on'))['enabled'])
                    self.assertTrue(json.loads(run(path,'off'))['paused'])
            with self.assertRaises(FileExistsError):
                package_hosts.build(dest)
