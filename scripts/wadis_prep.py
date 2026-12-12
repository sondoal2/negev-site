"""Wadis (OSM waterway=stream|river|wadi) of the Be'er Sheva basin, for the dashboard and the Sa'wa case.
  python -I -X utf8 scripts/wadis_prep.py <overpass json> <site_dir>
  -> data/wadis.geojson       whole basin, simplified (Douglas-Peucker ~25 m, lines under 400 m dropped)
     data/wadis_sawa.geojson  full detail inside the Sa'wa frame
Source: OpenStreetMap contributors (Overpass, 12.12.2026)."""
import sys, os, json, math
raw, site = sys.argv[1], sys.argv[2]
d = json.load(open(raw, encoding='utf8'))
KX, KY = 111320 * math.cos(math.radians(31.25)), 110540
def rdp(pts, eps):
    if len(pts) < 3: return pts
    (x1, y1), (x2, y2) = pts[0], pts[-1]; dx, dy = (x2 - x1) * KX, (y2 - y1) * KY; L = math.hypot(dx, dy) or 1e-9
    best, bi = 0, 0
    for i in range(1, len(pts) - 1):
        px, py = (pts[i][0] - x1) * KX, (pts[i][1] - y1) * KY
        dist = abs(dx * py - dy * px) / L
        if dist > best: best, bi = dist, i
    if best <= eps: return [pts[0], pts[-1]]
    return rdp(pts[:bi + 1], eps)[:-1] + rdp(pts[bi:], eps)
def length(c): return sum(math.hypot((b[0] - a[0]) * KX, (b[1] - a[1]) * KY) for a, b in zip(c[:-1], c[1:]))
SAWA = (34.925, 31.235, 35.005, 31.305)
reg, saw = [], []
for e in d['elements']:
    if e.get('type') != 'way' or 'geometry' not in e: continue
    t = e.get('tags', {})
    c = [[p['lon'], p['lat']] for p in e['geometry']]
    nm = t.get('name:he') or t.get('name') or ''
    pr = {'nm': nm, 'ar': t.get('name:ar', '')}
    if any(SAWA[0] <= x <= SAWA[2] and SAWA[1] <= y <= SAWA[3] for x, y in c):
        saw.append({'type': 'Feature', 'geometry': {'type': 'LineString', 'coordinates': [[round(x, 5), round(y, 5)] for x, y in c]}, 'properties': pr})
    if length(c) < 400: continue
    s = rdp(c, 25)
    reg.append({'type': 'Feature', 'geometry': {'type': 'LineString', 'coordinates': [[round(x, 4), round(y, 4)] for x, y in s]}, 'properties': pr})
for fn, fs in (('wadis.geojson', reg), ('wadis_sawa.geojson', saw)):
    p = os.path.join(site, 'data', fn); json.dump({'type': 'FeatureCollection', 'features': fs}, open(p, 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))
    print(fn, len(fs), os.path.getsize(p) // 1024, 'KB')
