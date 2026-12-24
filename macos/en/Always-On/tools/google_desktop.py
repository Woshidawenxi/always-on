"""Issuer only. Import a desktop registration, never a user token. Does not launch consent."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'app'))
import personal_channels as pc
if __name__=='__main__':
    if len(sys.argv)!=2:raise SystemExit('Select one Google desktop OAuth client JSON file.')
    try:
        if any(pc.client().values()) and not pc.issuer_file().exists():
            raise ValueError('environment override')
        print(pc.provision(Path(sys.argv[1])))
        if not pc.oauth_ready() or pc.client()!=pc.read_client(pc.issuer_file()):
            raise ValueError('invalid or overridden')
    except (ValueError,TypeError,OSError):
        raise SystemExit('Check the Desktop app file, account permissions or an existing registration. No credential values are shown.')
