#!/usr/bin/env python3
"""Add editable SVG callouts over unchanged screenshots for Steps 1, 2 and 4."""
from pathlib import Path
import base64
import re
import subprocess
import tempfile
from html import escape

ROOT = Path(__file__).resolve().parents[1] / 'AirAR/Documentation.docc'
IMAGES = ROOT / 'Resources/Images'
# Coordinates use the inspected screenshot display size, independent of PNG resolution.
ANNOTATIONS = {
 'chapter1-1-1-1': (1971,1280, [(646,382,56,35,'iOS 선택'),(570,469,97,127,'App 템플릿 선택'),(1304,933,137,44,'Next 클릭')]),
 'chapter1-1-1-2': (1971,1280, [(892,477,367,35,'Product Name: AirAR'),(892,521,367,75,'자신의 Team · Organization Identifier'),(892,631,367,170,'SwiftUI · Swift · Storage None'),(1304,933,137,44,'Next 클릭')]),
 'chapter1-1-1-3': (1971,1280, [(20,165,352,36,'프로젝트 선택'),(393,348,193,37,'AirAR Target 선택'),(612,159,81,36,'General 탭'),(1185,541,360,37,'Minimum Deployments: iOS 18.0')]),
 'chapter1-1-1-4': (1971,1280, [(45,197,150,31,'AirAR 폴더 아래에 생성'),(62,229,306,143,'AR · Models · Services · ViewModels · Views')]),
 'chapter1-1-2-1': (2048,746, [(594,12,78,44,'Info 탭'),(352,199,1405,45,'위치 사용 설명의 Key · Value 입력'),(352,522,1405,45,'카메라 사용 설명의 Key · Value 입력')]),
 'chapter1-1-2-2': (1971,1280, [(887,57,210,37,'실행 대상 메뉴'),(766,288,444,40,'연결한 실제 iPhone 선택'),(344,56,35,38,'실행: Command-R')]),
 'chapter1-2-3-1': (1971,1280, [(65,252,305,291,'Models · Services 실습 파일'),(1280,54,275,44,'상단 Build Succeeded 확인'),(852,837,267,265,'빌드 성공 알림 확인')]),
 'chapter2-4-3-1': (942,2048, [(480,1236,334,120,'카메라 접근 허용')]),
 'chapter2-4-3-2': (942,2048, [(194,933,555,328,'기기를 천천히 움직여 추적 준비'),(40,184,864,202,'환경 데이터 로드 확인')]),
 'chapter2-4-3-3': (942,2048, [(347,267,252,94,'PM2.5 데이터 표시'),(605,1388,87,105,'공간에 표시된 먼지 입자'),(217,1582,98,115,'이동하며 입자 영역 고정 확인')]),
 'chapter2-4': (628,676, [(330,326,89,80,'실제 공간에 나타나는 황토색 입자'),(550,143,72,65,'농도와 바람에 따라 분포 · 이동')]),
}

def main():
    for name, (w,h,boxes) in ANNOTATIONS.items():
        # A separate caption strip keeps instructions off the original UI text.
        font = 26 if w > 1000 else 22
        line = font + 18
        footer = 30 + line * len(boxes)
        source = IMAGES / f'{name}.png'
        payload = source.read_bytes()
        mime = 'image/png'
        # Keep large camera photos small enough for native SVG previewers.
        # Original screenshots remain byte-for-byte unchanged.
        if len(payload) > 2_000_000:
            with tempfile.TemporaryDirectory() as tmp:
                jpeg = Path(tmp) / 'photo.jpg'
                subprocess.run(['sips', '-s', 'format', 'jpeg', '-s', 'formatOptions', '90', str(source), '--out', str(jpeg)], check=True, capture_output=True)
                payload = jpeg.read_bytes()
                mime = 'image/jpeg'
        data = base64.b64encode(payload).decode()
        parts = [f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{w}" height="{h+footer}" viewBox="0 0 {w} {h+footer}">',
                 f'<title>{escape(name)} — 빨간 박스의 번호 순서대로 선택하거나 확인합니다.</title>',
                 f'<image width="{w}" height="{h}" xlink:href="data:{mime};base64,{data}"/>',
                 f'<rect y="{h}" width="{w}" height="{footer}" fill="#fff"/>']
        for n,(x,y,bw,bh,label) in enumerate(boxes,1):
            badge_y = max(20, y-4)
            parts += [f'<rect x="{x}" y="{y}" width="{bw}" height="{bh}" rx="5" fill="none" stroke="white" stroke-width="8"/>',
                      f'<rect x="{x}" y="{y}" width="{bw}" height="{bh}" rx="5" fill="none" stroke="#d71920" stroke-width="5"/>',
                      f'<circle cx="{x+16}" cy="{badge_y}" r="19" fill="#d71920" stroke="white" stroke-width="2"/>',
                      f'<text x="{x+16}" y="{badge_y+7}" text-anchor="middle" fill="white" font-family="sans-serif" font-size="23" font-weight="700">{n}</text>',
                      f'<text x="24" y="{h+30+line*(n-1)}" fill="#a50f15" font-family="-apple-system, sans-serif" font-size="{font}" font-weight="600">{n}. {escape(label)}</text>']
        parts.append('</svg>')
        (IMAGES / f'{name}-annotated.svg').write_text('\n'.join(parts))
    for filename in ('Step-01-Project-Setup.tutorial','Step-02-Location-and-API.tutorial','Step-04-AR-Particles.tutorial'):
        path = ROOT / filename
        intro, separator, text = path.read_text().partition("    @Section(")
        for name in ANNOTATIONS:
            text = text.replace(f'source: "{name}.png"',f'source: "{name}-annotated.svg"')
        for name, (_, _, boxes) in ANNOTATIONS.items():
            alt = '빨간 박스: ' + ' / '.join(f'{n}. {box[4]}' for n, box in enumerate(boxes, 1))
            text = re.sub(r'(source: "' + re.escape(name) + r'-annotated.svg", alt: ")[^"]*(")', lambda m: m[1] + alt + m[2], text)
        path.write_text(intro + separator + text)
    print(f'Generated {len(ANNOTATIONS)} SVG annotations; original PNGs untouched.')

if __name__ == '__main__':
    main()
