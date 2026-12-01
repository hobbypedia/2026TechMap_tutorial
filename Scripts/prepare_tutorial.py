# coding: utf-8
"""Generate progressive tutorial listings and a reproducible, unsigned starter project."""
from pathlib import Path
import re
import shutil
import zipfile
import argparse

ROOT = Path(__file__).resolve().parents[1]
CODE = ROOT / 'AirAR/Documentation.docc/Resources/Code'

def read(name):
    return (CODE / name).read_text()

def write(name, text):
    (CODE / name).write_text(text)

def body(text, signature, replacement):
    start = text.index('{', text.index(signature))
    depth = 1
    end = start + 1
    while depth:
        depth += (text[end] == '{') - (text[end] == '}')
        end += 1
    line = text.rfind('\n', 0, text.index(signature)) + 1
    indent = re.match(r' *', text[line:]).group()
    return text[:start+1] + '\n' + replacement + '\n' + indent + text[end-1:]

def listings():
    final = read('03-ContentView.swift')
    refreshless = final.replace('Button(action: viewModel.refresh)', 'Button(action: {})')
    initial = refreshless.replace('        .onAppear(perform: viewModel.load)\n', '').replace('        .onDisappear(perform: viewModel.cancel)\n', '')
    write('00-ContentView.swift', initial)
    write('03-01-ContentView.swift', refreshless)
    factory = read('04-AirQualityEntityFactory.swift')
    empty = body(factory, 'private func makeDustField', '        return Entity()')
    write('04-00-AirQualityEntityFactory.swift', empty)
    geometry = factory.replace('component.emissionDirection = AirQualityVisualizationMapper.emitterDirection(\n            forMeteorologicalDegrees: snapshot.windDirection\n        )', 'component.emissionDirection = [0, 0, 1]').replace('component.speed = speed', 'component.speed = 0').replace('component.speedVariation = max(speed * 0.35, 0.02)', 'component.speedVariation = 0').replace('component.mainEmitter.birthRate = AirQualityVisualizationMapper.particleBirthRate(\n            forPM25: snapshot.pm25\n        )', 'component.mainEmitter.birthRate = 30')
    write('04-01-AirQualityEntityFactory.swift', geometry)
    density = geometry.replace('component.mainEmitter.birthRate = 30','component.mainEmitter.birthRate = AirQualityVisualizationMapper.particleBirthRate(\n            forPM25: snapshot.pm25\n        )')
    write('04-02-AirQualityEntityFactory.swift', density)
    ar = read('04-AirQualityARView.swift')
    noanchor = body(ar, 'private func place(', '            // The world anchor will be added in the placement step.')
    write('04-01-AirQualityARView.swift', noanchor)
    scaffold = body(noanchor, 'func makeUIView(', '        let arView = ARView(frame: .zero, cameraMode: .ar, automaticallyConfigureSession: false)\n        context.coordinator.connect(to: arView)\n        return arView')
    write('04-00-AirQualityARView.swift', scaffold)
    uvfactory = read('05-AirQualityEntityFactory.swift')
    simple = body(uvfactory, 'private func makeUVObject(', '''        let group = Entity()
        group.name = "SunlightGroup"
        let source = Entity()
        source.name = "SunSource"
        source.position = [0, 2.4, 0]
        group.addChild(source)
        return group''')
    write('05-01-AirQualityEntityFactory.swift', simple)
    write('05-02-AirQualityEntityFactory.swift', uvfactory.replace('        group.isEnabled = snapshot.isSunVisible()\n', ''))
    shader = read('05-UVBeamShader.metal')
    plain = body(shader, 'void uvBeamSurface(', '''    params.surface().set_base_color(half3(1.0, 0.88, 0.58));
    params.surface().set_opacity(params.uniforms().custom_parameter()[1]);''')
    plain = body(plain, 'void sunCoronaSurface(', '''    float2 centeredUV = (params.geometry().uv0() - 0.5) * 2.0;
    float disk = 1.0 - smoothstep(0.18, 0.24, length(centeredUV));
    params.surface().set_base_color(half3(1.0, 0.88, 0.58));
    params.surface().set_opacity(disk * params.uniforms().custom_parameter()[1]);''')
    write('05-01-UVBeamShader.metal', plain)
    beam = body(shader, 'void sunCoronaSurface(', '''    float2 centeredUV = (params.geometry().uv0() - 0.5) * 2.0;
    float disk = 1.0 - smoothstep(0.18, 0.24, length(centeredUV));
    params.surface().set_base_color(half3(1.0, 0.88, 0.58));
    params.surface().set_opacity(disk * params.uniforms().custom_parameter()[1]);''')
    write('05-02-UVBeamShader.metal', beam)
    finalar = read('05-AirQualityARView.swift')
    noflare = body(finalar, 'private func updateLensFlare(', '            lensFlareView?.hide()')
    write('05-02-AirQualityARView.swift', noflare)


def starter(destination):
    destination.mkdir(parents=True, exist_ok=True)
    files = {}
    for prefix, folder in [('02-', None), ('03-', None)]:
        for p in CODE.glob(prefix+'*'):
            if p.name.startswith('03-01-') or p.name == '03-ContentView.swift':
                continue
            name = p.name[3:]
            folder = 'Models' if name in ['AirQualityAPIResponse.swift','AirQualityLevel.swift','AirQualitySnapshot.swift','UserLocation.swift'] else 'Services' if prefix=='02-' else 'Views' if name in ['MetricView.swift','AirQualityStatusPanel.swift'] else 'ViewModels'
            files[folder+'/'+name] = p.read_text()
    files['App/AirARApp.swift'] = read('01-AirARApp.swift')
    files['Views/ContentView.swift'] = read('00-ContentView.swift')
    for name, text in files.items():
        path = destination/'AirAR'/name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    shutil.copyfile(ROOT/'AirAR/Info.plist', destination/'AirAR/Info.plist')
    shutil.copytree(ROOT/'AirAR/Resources/Assets.xcassets', destination/'AirAR/Assets.xcassets', dirs_exist_ok=True)
    # Use an isolated minimal project: no original signing team, tests, AR sources or DocC catalog.
    objects=[]
    def oid(n): return f'{n:024X}'
    def obj(n, value): objects.append(f'{oid(n)} = {{ {value} }};'); return oid(n)
    refs=[]; builds=[]; folders={}
    for n, name in enumerate(sorted(files),100):
        refs.append(obj(n, f'isa = PBXFileReference; lastKnownFileType = sourcecode.swift; path = "AirAR/{name}"; sourceTree = SOURCE_ROOT;'))
        builds.append(obj(n+1000,f'isa = PBXBuildFile; fileRef = {oid(n)};'))
        folders.setdefault(name.split('/')[0], []).append(oid(n))
    asset=obj(10,'isa = PBXFileReference; lastKnownFileType = folder.assetcatalog; path = AirAR/Assets.xcassets; sourceTree = SOURCE_ROOT;')
    assetbuild=obj(11,f'isa = PBXBuildFile; fileRef = {asset};')
    product=obj(12,'isa = PBXFileReference; explicitFileType = wrapper.application; path = AirAR.app; sourceTree = BUILT_PRODUCTS_DIR;')
    groups=[]
    for n,(folder,children) in enumerate(sorted(folders.items()),30):
        groups.append(obj(n, f'isa = PBXGroup; children = ({",".join(children)}); path = {folder}; sourceTree = "<group>";'))
    appgroup=obj(40, f'isa = PBXGroup; children = ({",".join(groups+[asset])}); path = AirAR; sourceTree = "<group>";')
    obj(2, f'isa = PBXGroup; children = ({appgroup},{oid(3)}); sourceTree = "<group>";')
    obj(3, f'isa = PBXGroup; children = ({product}); name = Products; sourceTree = "<group>";')
    obj(4,f'isa = PBXSourcesBuildPhase; buildActionMask = 2147483647; files = ({",".join(builds)}); runOnlyForDeploymentPostprocessing = 0;')
    obj(5,f'isa = PBXResourcesBuildPhase; buildActionMask = 2147483647; files = ({assetbuild}); runOnlyForDeploymentPostprocessing = 0;')
    obj(6,'isa = PBXFrameworksBuildPhase; buildActionMask = 2147483647; files = (); runOnlyForDeploymentPostprocessing = 0;')
    obj(7,f'isa = PBXNativeTarget; buildConfigurationList = {oid(8)}; buildPhases = ({oid(4)},{oid(6)},{oid(5)}); buildRules = (); dependencies = (); name = AirAR; productName = AirAR; productReference = {product}; productType = "com.apple.product-type.application";')
    obj(8,f'isa = XCConfigurationList; buildConfigurations = ({oid(20)},{oid(21)}); defaultConfigurationIsVisible = 0; defaultConfigurationName = Release;')
    obj(9,f'isa = XCConfigurationList; buildConfigurations = ({oid(22)},{oid(23)}); defaultConfigurationIsVisible = 0; defaultConfigurationName = Release;')
    for n, name in [(20,'Debug'),(21,'Release')]:
        obj(n, 'isa = XCBuildConfiguration; name = '+name+'; buildSettings = { PRODUCT_NAME = "$(TARGET_NAME)"; PRODUCT_BUNDLE_IDENTIFIER = com.example.AirAR; INFOPLIST_FILE = AirAR/Info.plist; GENERATE_INFOPLIST_FILE = NO; SWIFT_VERSION = 5.0; IPHONEOS_DEPLOYMENT_TARGET = 18.0; SDKROOT = iphoneos; TARGETED_DEVICE_FAMILY = "1,2"; CODE_SIGN_STYLE = Automatic; CURRENT_PROJECT_VERSION = 1; MARKETING_VERSION = 1.0; ASSETCATALOG_COMPILER_APPICON_NAME = AppIcon; };')
    for n, name in [(22,'Debug'),(23,'Release')]:
        obj(n,'isa = XCBuildConfiguration; name = '+name+'; buildSettings = { CLANG_ENABLE_MODULES = YES; SWIFT_OPTIMIZATION_LEVEL = "-Onone"; };')
    obj(1,f'isa = PBXProject; buildConfigurationList = {oid(9)}; compatibilityVersion = "Xcode 15.0"; developmentRegion = en; knownRegions = (en,Base); mainGroup = {oid(2)}; productRefGroup = {oid(3)}; projectDirPath = ""; projectRoot = ""; targets = ({oid(7)});')
    project=destination/'AirAR.xcodeproj';project.mkdir(exist_ok=True)
    (project/'project.pbxproj').write_text('// !$*UTF8*$!\n{ archiveVersion = 1; classes = {}; objectVersion = 60; objects = {\n'+'\n'.join(objects)+'\n}; rootObject = '+oid(1)+'; }\n')
    (destination/'README.txt').write_text('AirAR Starter\nOpen AirAR.xcodeproj. Select your signing team and a unique bundle identifier. Minimum iOS: 18.0.\nModels, Services, ViewModels and display views are provided. ContentView is intentionally not connected to loading or refresh yet. Follow tutorial steps 1-5.\n')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=ROOT/'.build/tutorial')
    args=parser.parse_args()
    listings()
    starter_root=args.output/'AirAR-Starter'
    if starter_root.exists(): shutil.rmtree(starter_root)
    starter(starter_root)
    args.output.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(args.output/'AirAR-Starter.zip','w',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(starter_root.rglob('*')):
            if p.is_file(): z.write(p,p.relative_to(args.output))
    downloads = ROOT / 'AirAR/Documentation.docc/Resources/Downloads'
    downloads.mkdir(exist_ok=True)
    shutil.copyfile(args.output/'AirAR-Starter.zip', downloads/'AirAR-Starter.zip')
    print(args.output/'AirAR-Starter.zip')
