"""British Survey of Palestine 1:100,000 (1940s, via Palestine Open Maps; public domain): download the z13 tiles that cover
the villages' area and build reading sheets (4x3 tiles, with a light pixel grid) for transcribing the printed names.
  python -I -X utf8 scripts/b1945_tiles.py <cache_dir>
Frame: tiles x 4886..4897, y 3343..3351 at z13  (lon 34.73-35.24, lat 31.05-31.40)."""
import sys, os, io, urllib.request
from PIL import Image, ImageDraw
cache = sys.argv[1]; os.makedirs(cache, exist_ok=True)
Z, X0, X1, Y0, Y1 = 13, 4886, 4897, 3343, 3351
URL = 'https://palopenmaps.org/tiles/pal100k-1950s/{z}/{x}/{y}.jpg'
def tile(x, y):
    p = os.path.join(cache, f'{Z}_{x}_{y}.jpg')
    if not os.path.exists(p):
        req = urllib.request.Request(URL.format(z=Z, x=x, y=y), headers={'User-Agent': 'Mozilla/5.0 (student atlas)'})
        open(p, 'wb').write(urllib.request.urlopen(req, timeout=40).read())
    try: return Image.open(p).convert('RGB').resize((256, 256))
    except Exception: return Image.new('RGB', (256, 256), (30, 30, 30))
n = 0
for gy, y0 in enumerate(range(Y0, Y1 + 1, 3)):
    for gx, x0 in enumerate(range(X0, X1 + 1, 4)):
        M = 26
        im = Image.new('RGB', (1024 + M, 768 + M), (255, 255, 255))
        for i in range(4):
            for j in range(3): im.paste(tile(x0 + i, y0 + j), (M + i * 256, M + j * 256))
        d = ImageDraw.Draw(im, 'RGBA')
        for k in range(0, 1025, 64):
            d.line([(M + k, M), (M + k, M + 768)], fill=(255, 0, 200, 70 if k % 128 else 120), width=1)
            if k % 128 == 0: d.text((M + k - 8, 6), str(k), fill=(0, 0, 0, 255))
        for k in range(0, 769, 64):
            d.line([(M, M + k), (M + 1024, M + k)], fill=(255, 0, 200, 70 if k % 128 else 120), width=1)
            if k % 128 == 0: d.text((1, M + k - 5), str(k), fill=(0, 0, 0, 255))
        name = f'sheet_{gy}{gx}.png'; im.save(os.path.join(cache, name)); n += 1
        print(name, 'tiles x', x0, 'y', y0)
print('sheets', n)
