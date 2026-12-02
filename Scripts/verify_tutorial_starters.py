#!/usr/bin/env python3
"""Check DocC links, protected resources, and actual starter exercise boundaries.

Optionally export completed starters for independent Xcode build validation:
  python3 Scripts/verify_tutorial_starters.py --completed-dir /tmp/airar-completed
"""
from pathlib import Path
import argparse
import difflib
import re
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / 'AirAR/Documentation.docc'
CODE = DOC / 'Resources/Code'

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--completed-dir', type=Path)
    args = parser.parse_args()
    for stage in (1, 2, 4):
        tutorial = next(DOC.glob(f'Step-{stage:02d}-*.tutorial')).read_text()
        for filename in re.findall(r'(?:file|previousFile|source|projectFiles): "([^"]+)"', tutorial):
            matches = list((DOC / 'Resources').rglob(filename))
            assert len(matches) == 1, filename
        zipname = f'AirAR-Step-{stage:02d}-Starter'
        with zipfile.ZipFile(DOC / f'Resources/Downloads/{zipname}.zip') as archive:
            files = {n.split('/',1)[1]: archive.read(n) for n in archive.namelist() if not n.endswith('/')}
        assert b'DEVELOPMENT_TEAM = "";' in files['AirAR.xcodeproj/project.pbxproj']
        assert (b'INFOPLIST_KEY_NSCameraUsageDescription' in files['AirAR.xcodeproj/project.pbxproj']) == (stage != 1)
        for filename in re.findall(r'@Code\(name: "[^"]+", file: "([^"]+)"', tutorial):
            final = (CODE / filename).read_text()
            name = filename.split('-',1)[1]
            paths = [p for p in files if p.endswith('/' + name)]
            assert len(paths) == 1, (stage, name)
            path = paths[0]
            starter = files[path].decode()
            if stage == 4 and name == 'ContentView.swift':
                assert starter == (CODE / '03-ContentView.swift').read_text()
            else:
                base = (CODE / filename.replace('.swift','-HighlightBase.swift')).read_text()
                assert re.sub(r'^.*// TODO:.*\n', '', starter, flags=re.M) == base, filename
                # Fill the real ZIP's TODOs with the DocC-highlighted inserts.
                changes = difflib.SequenceMatcher(None, base.splitlines(True), final.splitlines(True), autojunk=False)
                insertions = [''.join(final.splitlines(True)[j:k]) for tag,_,_,j,k in changes.get_opcodes() if tag != 'equal']
                for insertion in insertions:
                    starter, count = re.subn(r'^.*// TODO:.*\n', lambda _: insertion, starter, count=1, flags=re.M)
                    assert count == 1, filename
                assert starter == final, filename
            files[path] = final.encode()
        if args.completed_dir:
            target = args.completed_dir / zipname
            for path, data in files.items():
                dest = target / path
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(data)
        print(f'{stage}단계: 다운로드·코드 참조·스타터 완성 결과 검증 통과')
    # Protect all existing resources, not only the Step 3/5 tutorial files.
    tracked = subprocess.check_output(['git','ls-files','AirAR/Documentation.docc'],cwd=ROOT,text=True).splitlines()
    allowed = {str(next(DOC.glob(f'Step-{s:02d}-*.tutorial')).relative_to(ROOT)) for s in (1,2,4)}
    for path in tracked:
        if path not in allowed:
            original = subprocess.check_output(['git','show',f'HEAD:{path}'],cwd=ROOT)
            assert (ROOT / path).read_bytes() == original, f'기존 리소스 변경: {path}'
    print('3·5단계를 포함한 모든 기존 코드·ZIP·이미지 원본 보존 확인')

if __name__ == '__main__':
    main()
