#!/usr/bin/env python3
"""OG 공유 이미지(1200x630) 생성. build.py와 별개로 한 번만 실행하면 된다."""
from PIL import Image, ImageDraw, ImageFont

W, H = 1200, 630
REG = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf"

img = Image.new("RGB", (W, H), "#0a1020")
d = ImageDraw.Draw(img, "RGBA")

# 배경 그라데이션
for y in range(H):
    t = y / H
    r = int(10 + 6 * t)
    g = int(16 + 30 * t)
    b = int(32 + 60 * t)
    d.line([(0, y), (W, y)], fill=(r, g, b))

# 장식 원
d.ellipse([880, -180, 1360, 300], fill=(11, 95, 208, 60))
d.ellipse([-160, 380, 380, 920], fill=(15, 157, 118, 45))
d.ellipse([980, 420, 1220, 660], outline=(255, 255, 255, 25), width=2)

# 좌측 액센트 바
d.rounded_rectangle([92, 176, 104, 268], radius=6, fill=(15, 157, 118, 255))

f_brand = ImageFont.truetype(REG, 108)
f_sub = ImageFont.truetype(REG, 44)
f_small = ImageFont.truetype(REG, 30)

d.text((132, 158), "EV 브리핑", font=f_brand, fill=(255, 255, 255))
d.text((132, 300), "매일 하나씩, 세계 전기차 소식", font=f_sub, fill=(198, 214, 240))
d.text((132, 380), "글로벌 판매 · 정책·규제 · 배터리 · 신차 · 로보택시", font=f_small, fill=(137, 160, 196))

# 하단 도메인
d.text((132, 512), "jeongpickle-cell.github.io", font=f_small, fill=(120, 200, 255))

img.save("assets/og-cover.png", optimize=True)
print("saved assets/og-cover.png", img.size)
