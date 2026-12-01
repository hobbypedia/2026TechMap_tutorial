"""Install local tutorial UI additions into a transformed DocC site."""
from pathlib import Path
import argparse
import re
import shutil

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('site', type=Path)
args = parser.parse_args()
assets = args.site / 'airar-assets'
assets.mkdir(exist_ok=True)
for name in ('copy-code.js', 'copy-code.css'):
    shutil.copyfile(Path(__file__).parent / 'docc' / name, assets / name)
for path in args.site.rglob('*.html'):
    html = path.read_text()
    if 'airar-assets/copy-code.js' in html:
        continue
    match = re.search(r'var baseUrl\s*=\s*"([^"]*)"', html)
    if not match:
        continue  # Keep the standalone root redirect intact.
    base = match.group(1).rstrip('/')
    tags = (f'<link rel="stylesheet" href="{base}/airar-assets/copy-code.css">'
            f'<script defer src="{base}/airar-assets/copy-code.js"></script>')
    path.write_text(html.replace('</head>', tags + '</head>'))
