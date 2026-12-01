# AirAR

기기의 현재 위치에서 기온, PM2.5, UV Index와 지상 풍속, 풍향을 Open-Meteo로 조회하고, 최초 사용자 위치를 중심으로 북쪽 정렬 월드 공간에 RealityKit 시각화를 배치하는 iOS 18 교육용 앱입니다.

> 이 앱의 AR 기능은 카메라와 6DoF 월드 트래킹이 필요한 기능입니다. 시뮬레이터가 아닌 ARKit 지원 iPhone 또는 iPad에서 최종 확인해야 합니다.

## 완성 화면과 사용자 흐름

앱을 열면 상단에 `온도 | 미세먼지 | UV`가 한 줄로 표시됩니다. 데이터와 공간 추적이 준비되면 황토색 먼지는 최초 사용자 위치의 360° 주변에 분포하고 현재 풍향의 반대쪽으로 흐릅니다. 낮에는 머리 위 월드 지점에 셰이더 기반 태양과 햇빛이 나타나며, 정면으로 올려다보면 코로나, 방사광, 렌즈 고스트가 강해집니다. 밤에는 Open-Meteo의 현지 일출, 일몰 시각에 따라 태양 시각화 전체가 숨겨집니다.

## 기술 스택

- Swift 5, SwiftUI, async/await, URLSession
- ARKit `ARWorldTrackingConfiguration`, RealityKit `ARView`, `ParticleEmitterComponent`와 Metal surface shader
- iOS 18.0 이상, Xcode 16 이상
- XCTest, DocC, GitHub Actions와 GitHub Pages

## 아키텍처

```text
Core Location → 현재 좌표/지역 이름
Open-Meteo Weather + Air Quality API
→ OpenMeteoAirQualityService
→ AirQualityViewModel
→ SwiftUI 오버레이
→ AirQualityEntityFactory
→ 중력, 북쪽 정렬 월드 앵커
```

API 응답 DTO와 앱의 `AirQualitySnapshot`을 분리했습니다. `AirQualityViewModel`은 로딩 상태뿐 아니라 화면에 표시할 포맷과 5단계 환경 상태까지 제공하며, View는 표시만 담당합니다. AR 시각화 생성률과 정규화는 `AirQualityVisualizationMapper`에 순수 함수로 분리해 기기나 RealityKit 없이 테스트할 수 있습니다.

상단 상태는 `매우 좋음 → 좋음 → 보통 → 나쁨 → 매우 나쁨` 순서로 표시합니다. PM2.5는 에어코리아 경계값 15/35/75㎍/㎥를 유지하면서 공식 `좋음` 구간을 8㎍/㎥에서 둘로 나누고, UV는 기상청 5단계 경계값 2/5/7/10을 사용합니다.

## 프로젝트 구조

```text
AirAR/
├── App/
├── Models/
├── Services/
├── ViewModels/
├── Views/
├── AR/
├── Resources/
├── Documentation.docc/
└── Info.plist
AirARTests/
├── Models/
├── Services/
├── ViewModels/
└── AR/
Scripts/generate_assets.py
.github/workflows/deploy-docc.yml
```

## 실행 요구사항과 권한

1. `AirAR.xcodeproj`를 Xcode에서 엽니다.
2. AirAR Target의 Signing Team을 선택합니다.
3. iOS 18 이상을 실행하는 ARKit 지원 실제 기기를 연결합니다.
4. 앱을 실행하고 `앱을 사용하는 동안` 위치 권한과 카메라 권한을 허용합니다.
5. 주변을 천천히 비추면 정상 추적 상태에서 시각화가 자동으로 배치됩니다.

위치는 현재 지역의 환경 데이터를 조회하는 데만 사용하고, 카메라는 그 데이터를 주변 공간에 증강현실로 표시하는 데만 사용합니다. 첫 위치 요청에서는 iOS 표준 권한 창이 표시되며, 거부한 경우 앱의 `위치 설정 열기` 버튼으로 설정을 다시 열 수 있습니다. 백그라운드 위치를 사용하지 않으므로 `항상 허용` 권한은 요청하지 않습니다.

## API

요청 주소는 `URLComponents`와 `URLQueryItem`으로 구성하며 API Key가 필요하지 않습니다. URL은 REST API의 엔드포인트이고, 앱은 `URLSession`으로 JSON을 받아 해석합니다. 좌표와 시간대는 현재 위치에 맞춰 매 요청마다 바뀝니다.

```text
https://air-quality-api.open-meteo.com/v1/air-quality
latitude={현재 위도}
longitude={현재 경도}
current=pm2_5,uv_index
timezone=auto

https://api.open-meteo.com/v1/forecast
latitude={현재 위도}
longitude={현재 경도}
current=temperature_2m,wind_speed_10m,wind_direction_10m
daily=sunrise,sunset
forecast_days=1
wind_speed_unit=ms
timezone=auto
```

Open-Meteo의 무료 Open-Access 계층은 비상업적 사용에 제공되며 API Key가 필요하지 않습니다. 배포 형태와 호출량이 달라질 경우 공식 이용 조건과 호출 한도를 다시 확인해야 합니다. Weather data by [Open-Meteo.com](https://open-meteo.com/), licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

## 빌드와 테스트

```bash
xcodebuild -project AirAR.xcodeproj \
  -scheme AirAR \
  -destination 'generic/platform=iOS' \
  CODE_SIGNING_ALLOWED=NO build

xcodebuild -project AirAR.xcodeproj \
  -scheme AirAR \
  -destination 'platform=iOS Simulator,name=iPhone 16' \
  CODE_SIGNING_ALLOWED=NO test
```

시뮬레이터 이름은 `xcrun simctl list devices available` 결과에 맞게 바꿉니다. 단위 테스트는 실제 네트워크를 호출하지 않습니다.

## 튜토리얼 진행 방식

DocC 과정은 총 3시간이며 spatial computing 학습에 집중합니다. Starter는 모델, 위치, API, ViewModel, 기본 UI를 제공하고, 학습자는 화면의 데이터 연결과 AR, Metal 핵심 구현을 작은 변경으로 완성합니다. 코드 패널은 단계별 파일 전체와 이전 버전 대비 변경 부분을 함께 제공합니다.

1. Starter 다운로드, 구조, 서명, 권한 확인 — 15분
2. 위치 → API → Snapshot과 AR 입력 데이터 이해 — 25분
3. 화면 생명주기, 데이터 로딩, 새로고침 연결 — 20분
4. ARView, 6DoF 추적, 월드 좌표, 앵커, 파티클 구현 — 65분
5. UV 정규화, Metal 재질, 태양 배치, 낮밤, 화면 투영 — 55분

`python3 Scripts/prepare_tutorial.py`는 코드 미리보기의 중간 버전과 `.build/tutorial/AirAR-Starter.zip`을 생성합니다. ZIP 안의 `AirAR.xcodeproj`는 개인 서명 팀 없이 생성된 독립 프로젝트입니다. 완성 앱을 수정하는 대신 이 프로젝트로 시작합니다. ZIP은 DocC Resources/Downloads에도 포함되며, 1단계의 `Project files` 버튼으로 내려받습니다. DocC가 첨부 ZIP의 배포 경로를 생성하므로 본문에 GitHub Pages 다운로드 주소를 하드코딩하지 않습니다.

Starter는 기본 패널만 표시하고, 3단계에서 실제 수치를 연결합니다. 4단계에서 미세먼지 AR, 5단계에서 UV 태양을 완성합니다. 기존 스크린샷은 설정, 결과 확인에 재사용하고 코드 작성 과정은 DocC 변경 표시로 안내합니다.

## 에셋 재생성

```bash
python3 Scripts/generate_assets.py
```

표준 라이브러리만 사용하는 스크립트가 텍스트 없는 1024px 앱 아이콘과 DocC용 SVG 개념도를 생성합니다. PM2.5는 RealityKit의 기본 파티클을 사용하고, UV 빔과 태양은 이미지 에셋 없이 Metal 셰이더와 Core Animation 레이어로 생성합니다.

## DocC 빌드

DocC 학습 과정은 프로젝트 준비, 위치와 API, 데이터 UI, AR 파티클, UV 태양의 5개 튜토리얼로 구성됩니다. 각 단계의 빌드 또는 실행 체크포인트를 통과한 뒤 다음 단계로 이동합니다.

```bash
xcodebuild docbuild \
  -project AirAR.xcodeproj \
  -scheme AirAR \
  -destination 'generic/platform=iOS' \
  -derivedDataPath ./DerivedData \
  CODE_SIGNING_ALLOWED=NO
```

Xcode의 Product → Build Documentation으로도 튜토리얼을 열 수 있습니다.

`bash Scripts/verify_tutorial_sources.sh`는 튜토리얼의 최종 코드가 실제 앱 소스와 같은지 확인합니다. `bash Scripts/verify_tutorial_checkpoints.sh`는 3, 4단계 완료 코드를 검사합니다. `python3 Scripts/verify_tutorial_progression.py`는 Starter부터 튜토리얼의 각 코드 변경을 순서대로 적용해 Swift 타입 검사를 실행하고 중간 Metal 셰이더도 컴파일합니다. Xcode와 iOS SDK, Metal Toolchain이 필요합니다.

## GitHub Pages

`dev`에 Push하거나 Actions에서 `Deploy DocC to GitHub Pages`를 수동 실행하면 DocC 아카이브를 정적 호스팅 형식으로 변환해 배포합니다. 배포 루트는 5단계 튜토리얼 목차로 자동 이동합니다.

1. GitHub 저장소의 Settings → Pages로 이동합니다.
2. Source를 **GitHub Actions**로 설정합니다.
3. `dev`에 워크플로를 포함한 변경을 Push합니다.

프로젝트 저장소 이름을 Hosting Base Path로 사용하므로 사용자/조직 사이트가 아닌 프로젝트 사이트에서도 상대 링크가 작동합니다.

## 튜토리얼 화면 보완

1~5단계에서 사용하는 설정, 확인 화면은 원본 PNG 위에 빨간 테두리를 얹은 `-highlighted.svg`로 표시합니다. `python3 Scripts/highlight_tutorial_images.py`로 다시 생성할 수 있으며, 강조 위치는 스크립트의 픽셀 좌표로 관리합니다.

GitHub Pages 배포는 DocC 정적 변환 이후 `python3 Scripts/enhance_docc.py <사이트 폴더>`를 실행합니다. 이 처리는 1~5단계의 코드 패널 위와 아래에 `전체 코드 복사` 버튼을 추가합니다. 위쪽 버튼은 스크롤할 때도 접근할 수 있도록 고정됩니다. 버튼은 화면에 보이는 일부 줄 대신 배포된 DocC JSON의 전체 파일 내용을 복사합니다. 코드가 없는 Step에는 버튼이 표시되지 않으며, Xcode 내부 문서 뷰어에는 이 웹 전용 버튼이 적용되지 않습니다.

## 알려진 제한사항

- 사용자가 위치 권한을 거부하거나 기기의 위치 서비스를 끄면 데이터를 조회할 수 없습니다.
- PM2.5, UV와 바람 데이터는 기기 센서나 현장 관측소의 순간 직접 측정값이 아니라 Open-Meteo가 제공하는 모델 기반 현재값입니다.
- 입자 수와 UV 오브젝트 크기는 학습을 위한 표현이며 공식 건강 기준이 아닙니다.
- 건강 또는 의료 판단에 사용하면 안 됩니다.
- AR 기능은 시뮬레이터가 아닌 실제 ARKit 지원 기기에서 확인해야 합니다.
- 네트워크가 없거나 API 형식이 달라지면 한국어 오류 메시지가 표시되며 하단 새로고침으로 다시 요청할 수 있습니다.
