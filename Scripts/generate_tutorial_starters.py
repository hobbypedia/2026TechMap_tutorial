#!/usr/bin/env python3
"""Generate only the Step 1/2/4 starters and their DocC highlight bases.

Final code stays untouched. Each exercise removes exact source ranges; completing
those ranges reconstructs the existing checkpoint byte for byte.
"""
from pathlib import Path
import difflib
import re
import zipfile

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / 'AirAR/Documentation.docc'
CODE = DOC / 'Resources/Code'
DOWNLOADS = DOC / 'Resources/Downloads'

# (first line prefix, last line prefix), inclusive. Prefixes include indentation.
EXERCISES = {
 '02-AirQualityAPIResponse.swift': [('            case pm25 =', '            case uvIndex ='), ('            case temperature =', '            case windDirection ='), ('        case utcOffsetSeconds =', '        case utcOffsetSeconds =')],
 '02-AirQualityLevel.swift': [('        switch max(0, value) {', '        }')],
 '02-AirQualitySnapshot.swift': [('        self.locationName =', '        self.sunset =')],
 '02-UserLocation.swift': [('    let latitude:', '    let displayName:')],
 '02-AirQualityServiceProtocol.swift': [('    func fetchCurrentAirQuality(', '    ) async throws -> AirQualitySnapshot')],
 '02-LocationServiceProtocol.swift': [('    func requestCurrentLocation()', '    func cancel()')],
 '02-CoreLocationService.swift': [('        try await requestAuthorizationIfNeeded()', '        try Task.checkCancellation()'), ('        let location = try await requestOneLocation()', '        try Task.checkCancellation()'), ('        return UserLocation(', '        )'), ('                authorizationContinuation = continuation', '                manager.requestWhenInUseAuthorization()'), ('            locationContinuation = continuation', '            manager.requestLocation()')],
 '02-OpenMeteoAirQualityService.swift': [('            let coordinateItems =', '            ]'), ('            async let airResponse:', '            let (sunrise, sunset) ='), ('            return AirQualitySnapshot(', '            )'), ('        components.queryItems =', '        components.queryItems ='), ('            return try decoder.decode(', '            return try decoder.decode(')],
 '04-ARSessionState.swift': [('        self == .trackingNormal', '        self == .trackingNormal'), ('        case .normal:', '            return .unavailable')],
 '04-AirQualityVisualizationMapper.swift': [('        let clampedValue =', '        return min(max(Float(clampedValue)'), ('        let radians =', '        return SIMD2<Float>'), ('        return min(max(Float(value)', '        return min(max(Float(value)'), ('        let direction = windTravelDirection(', '        return SIMD3<Float>')],
 '04-AirQualityEntityFactory.swift': [('        component.emitterShape =', '        component.speed = speed'), ('        component.mainEmitter.birthRate =', '        )'), ('        emitterEntity.components.set(component)', '        emitterEntity.components.set(component)')],
 '04-AirQualityARView.swift': [('        configuration.worldAlignment =', '        arView.session.run('), ('            var worldTransform =', '            arView.scene.addAnchor(anchor)'), ('            let state = ARSessionState.map(', '            DispatchQueue.main.async { [weak self] in self?.stateDidChange(state) }')],
}


def ranges(source, specs):
    lines = source.splitlines(keepends=True)
    selected = set()
    for start, end in specs:
        # All matching starts intentionally handles both grade switches.
        for i, line in enumerate(lines):
            if line.startswith(start):
                j = next(j for j in range(i, len(lines)) if lines[j].startswith(end))
                selected.update(range(i, j + 1))
    assert selected, specs
    return lines, selected


def exercise(name):
    source = (CODE / name).read_text()
    lines, selected = ranges(source, EXERCISES[name])
    base, starter = [], []
    for i, line in enumerate(lines):
        if i not in selected:
            base.append(line)
            starter.append(line)
        elif i == 0 or i - 1 not in selected:
            indent = re.match(r'\s*', line).group()
            names = [n for n in EXERCISES if n.startswith(name[:2])]
            index = names.index(name)
            section, step = ((1, index + 1) if index < (4 if name.startswith('02-') else 3) else (2, index - (4 if name.startswith('02-') else 3) + 1))
            starter.append(f'{indent}// TODO: {int(name[:2])}단계 Section {section} Step {step} — 강조된 코드를 추가합니다.\n')
    base_text, starter_text = ''.join(base), ''.join(starter)
    (CODE / name.replace('.swift', '-HighlightBase.swift')).write_text(base_text)
    # Verify that inserting only the highlighted ranges yields the original.
    sm = difflib.SequenceMatcher(None, base_text.splitlines(True), source.splitlines(True), autojunk=False)
    assert all(tag in ('equal', 'insert') for tag, *_ in sm.get_opcodes()), name
    return starter_text


def project_path(name):
    stage, filename = name.split('-', 1)
    if filename in ('AirARApp.swift', 'ContentView.swift'):
        return 'AirAR/' + filename
    group = ('Models' if filename in ('AirQualityAPIResponse.swift', 'AirQualityLevel.swift', 'AirQualitySnapshot.swift', 'UserLocation.swift') else
             'Services' if filename in ('AirQualityServiceProtocol.swift', 'LocationServiceProtocol.swift', 'CoreLocationService.swift', 'OpenMeteoAirQualityService.swift') else
             'ViewModels' if 'ViewModel' in filename else 'Views' if filename in ('MetricView.swift', 'AirQualityStatusPanel.swift') else 'AR')
    return f'AirAR/{group}/{filename}'


def write_zip(stage, files):
    prefix = f'AirAR-Step-{stage:02d}-Starter'
    files['README.md'] = f'''# AirAR {stage}단계 Starter

1. 압축을 풀고 AirAR.xcodeproj를 Xcode 16 이상에서 엽니다.
2. AirAR Target > Signing & Capabilities에서 자신의 Team과 고유한 Bundle Identifier를 설정합니다.
3. {'튜토리얼 섹션 1은 직접 프로젝트를 만드는 경로입니다. 스타터 사용자는 섹션 2부터 권한 설명을 추가합니다.' if stage == 1 else '튜토리얼의 각 Step에 해당하는 파일을 열고 TODO 위치에 파란색으로 강조된 코드만 추가합니다. 비강조 코드는 이미 제공됩니다. 실습 완료 전에는 빌드 오류가 발생할 수 있습니다.'}
4. 실제 ARKit 지원 iPhone 또는 iPad(iOS 18 이상)를 실행 대상으로 선택합니다.

{'기본 화면이 실행되면 완료입니다. 아직 위치·카메라를 요청하지 않으므로 권한 창이 나타나지 않는 것이 정상입니다.' if stage == 1 else '이전 단계 완료 코드는 포함되어 있습니다. 같은 이름의 파일을 새로 만들지 마세요.'}

{'직접 만든 프로젝트로 계속하는 경우 Models·Services의 실습용 파일을 복사하고 AirAR Target Membership을 확인합니다.' if stage == 2 else '이전 프로젝트로 계속하는 경우 AR의 실습용 파일을 복사하고 ContentView.swift는 기존 파일에 변경 사항을 반영합니다.' if stage == 4 else ''}
'''
    with zipfile.ZipFile(DOWNLOADS / f'{prefix}.zip', 'w', zipfile.ZIP_DEFLATED) as archive:
        for group in ('AR', 'Models', 'Services', 'ViewModels', 'Views'):
            info = zipfile.ZipInfo(f'{prefix}/AirAR/{group}/', (2026, 12, 2, 0, 0, 0))
            info.external_attr = (0o40755 << 16) | 0x10
            archive.writestr(info, b'')
        for path, data in sorted(files.items()):
            info = zipfile.ZipInfo(f'{prefix}/{path}', (2026, 12, 2, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            archive.writestr(info, data.encode() if isinstance(data, str) else data)


def main():
    # Reuse the existing project shell without modifying the Step 3 archive.
    with zipfile.ZipFile(DOWNLOADS / 'AirAR-Step-03-Starter.zip') as archive:
        shell = {n.split('/', 1)[1]: archive.read(n) for n in archive.namelist()
                 if n.endswith('project.pbxproj') or n.endswith('contents.xcworkspacedata') or '/Assets.xcassets/' in n}
    pbx = shell['AirAR.xcodeproj/project.pbxproj'].decode()
    pbx = re.sub(r'DEVELOPMENT_TEAM = [^;]*;', 'DEVELOPMENT_TEAM = "";', pbx)
    pbx = pbx.replace('com.Ellie.AirAR', 'com.example.AirAR')
    pbx = pbx.replace('objectVersion = 110;', 'objectVersion = 77;')
    pbx = pbx.replace('2700', '1600').replace('CreatedOnToolsVersion = 27.0;', 'CreatedOnToolsVersion = 16.0;')
    pbx = re.sub(r'^.*(?:SWIFT_APPROACHABLE_CONCURRENCY|SWIFT_DEFAULT_ACTOR_ISOLATION|SWIFT_UPCOMING_FEATURE_MEMBER_IMPORT_VISIBILITY|minimizedProjectReferenceProxies|validationLevel).+\n', '', pbx, flags=re.M)
    shell['AirAR.xcodeproj/project.pbxproj'] = pbx
    basic = {'AirAR/AirARApp.swift': (CODE / '01-AirARApp.swift').read_text(),
             'AirAR/ContentView.swift': (CODE / '02-ContentView.swift').read_text()}
    stage1 = {**shell, **basic}
    stage1['AirAR.xcodeproj/project.pbxproj'] = re.sub(r'^.*INFOPLIST_KEY_NS(?:CameraUsageDescription|LocationWhenInUseUsageDescription).+\n', '', pbx, flags=re.M)
    write_zip(1, stage1)
    starters = {name: exercise(name) for name in EXERCISES}
    stage2 = {**shell, **basic}
    for name, text in starters.items():
        if name.startswith('02-'):
            stage2[project_path(name)] = text
    write_zip(2, stage2)
    stage4 = {**shell, **basic}
    for name in sorted(CODE.glob('02-*.swift')) + sorted(CODE.glob('03-*.swift')):
        if 'HighlightBase' not in name.name and name.name != '02-ContentView.swift':
            stage4[project_path(name.name)] = name.read_text()
    for name, text in starters.items():
        if name.startswith('04-'):
            stage4[project_path(name)] = text
    # ContentView starts at the real Step 3 checkpoint, just as the DocC diff does.
    stage4['AirAR/ContentView.swift'] = (CODE / '03-ContentView.swift').read_text()
    write_zip(4, stage4)
    print('Generated Step 1/2/4 starters and 12 highlight bases; Step 3/5 untouched.')

if __name__ == '__main__':
    main()
