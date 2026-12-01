# coding: utf-8
"""Typecheck each tutorial edit in order and compile progressive Metal shaders."""
from pathlib import Path
import os
import re
import subprocess
import tempfile
from prepare_tutorial import ROOT, CODE, listings, starter

env = os.environ.copy()
if not env.get('DEVELOPER_DIR') and Path('/Applications/Xcode.app/Contents/Developer').exists():
    env['DEVELOPER_DIR'] = '/Applications/Xcode.app/Contents/Developer'
listings()
with tempfile.TemporaryDirectory(prefix='airar-progression-') as temp:
    work=Path(temp)
    starter(work/'Starter')
    sdk=subprocess.check_output(['xcrun','--sdk','iphoneos','--show-sdk-path'],env=env,text=True).strip()
    sources={p.name:p.read_text() for p in (work/'Starter/AirAR').rglob('*.swift')}
    cache=work/'cache'; cache.mkdir()
    def check(label):
        stage=work/'sources'; stage.mkdir(exist_ok=True)
        for p in stage.glob('*.swift'): p.unlink()
        for name,text in sources.items(): (stage/name).write_text(text)
        subprocess.run(['xcrun','--sdk','iphoneos','swiftc','-typecheck','-parse-as-library','-swift-version','5','-module-name','AirAR','-module-cache-path',str(cache),'-target','arm64-apple-ios18.0','-sdk',sdk,*map(str,stage.glob('*.swift'))],check=True,env=env)
        print('PASS:',label,flush=True)
    check('Starter')
    for tutorial in sorted((ROOT/'AirAR/Documentation.docc').glob('Step-*.tutorial')):
        for name,file in re.findall(r'@Code\(name: "([^"]+)", file: "([^"]+)"',tutorial.read_text()):
            if file.endswith('.swift'):
                text=(CODE/file).read_text()
                if sources.get(name)==text: continue  # Read-only tour of supplied files.
                sources[name]=text
                check(file)
            elif file.endswith('.metal'):
                subprocess.run(['xcrun','--sdk','iphoneos','metal','-c',str(CODE/file),'-o',str(work/'shader.air')],check=True,env=env)
                print('PASS:',file,flush=True)
    # Tutorial must converge to the shipped app, except optional unused UI helpers.
    for name,text in sources.items():
        candidates=list((ROOT/'AirAR').glob('*/'+name))
        if candidates and candidates[0].read_text()!=text:
            raise SystemExit('Final source differs: '+name)
    print('PASS: final tutorial sources match app',flush=True)
