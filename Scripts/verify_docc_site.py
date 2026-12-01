"""Check that generated tutorial media and native project downloads are present."""
from pathlib import Path
import argparse
import hashlib
import json
import zipfile

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('site',type=Path)
args=parser.parse_args()
steps=0
for path in sorted((args.site/'data/tutorials/airar').glob('step-*.json')):
    page=json.loads(path.read_text())
    for section in page['sections']:
        for task in section.get('tasks',[]):
            for step in task['stepsSection']:
                if step.get('media'):
                    ref=page['references'][step['media']]
                    for variant in ref['variants']:
                        assert (args.site/variant['url'].lstrip('/')).is_file(),variant['url']
                steps+=1
    if path.name=='step-01-project-setup.json':
        project=page['references'][page['sections'][0]['projectFiles']]
        archive=args.site/project['url'].lstrip('/')
        assert archive.is_file(),archive
        assert hashlib.sha512(archive.read_bytes()).hexdigest()==project['checksum']
        with zipfile.ZipFile(archive) as z:
            assert z.testzip() is None
            assert 'AirAR-Starter/AirAR.xcodeproj/project.pbxproj' in z.namelist()
        print('PASS: native Starter download and checksum')
assert steps==50, steps
print(f'PASS: {steps} tutorial steps checked; referenced media files exist')
