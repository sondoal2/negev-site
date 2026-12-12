"""How today's online map writes the places named on the 1940s sheet: named OpenStreetMap features near each name.

  python -I -X utf8 scripts/names_today.py <site_dir> <cache_dir>
  -> prints, for every 1940s name, the nearest named OSM features (place / historic / well / spring / peak / cemetery)
     with name, name:ar, name:en. The pairing itself is done by hand in b1945_names.py: a nearest neighbour is not a match."""
import sys, os, json, math, urllib.request, urllib.parse
site, cache = sys.argv[1], sys.argv[2]
D = os.path.join(site, 'data'); BB = '31.03,34.70,31.42,35.27'
raw = os.path.join(cache, 'osm_names.json')
if not os.path.exists(raw):
    sel = ['["place"]', '["historic"]', '["natural"~"^(spring|peak|hill|ridge|saddle|cave_entrance)$"]', '["man_made"~"^(water_well|cistern)$"]', '["landuse"="cemetery"]', '["amenity"="grave_yard"]']
    q = '[out:json][timeout:120];(' + ''.join(f'{t}["name"]{s}({BB});' for s in sel for t in ('node', 'way', 'relation')) + ');out center tags;'
    for ep in ('https://maps.mail.ru/osm/tools/overpass/api/interpreter', 'https://overpass-api.de/api/interpreter', 'https://overpass.kumi.systems/api/interpreter'):
        try:
            b = urllib.request.urlopen(urllib.request.Request(ep, data=urllib.parse.urlencode({'data': q}).encode(), headers={'User-Agent': 'names-check/1.0'}), timeout=110).read()
            json.loads(b); open(raw, 'wb').write(b); break
        except Exception as e: print('fail', ep, repr(e)[:120])
els = json.load(open(raw, encoding='utf8'))['elements']
P = []
for e in els:
    t = e.get('tags', {}); c = e.get('center') or e
    if c.get('lat') is None: continue
    kind = next((t[k] if k in ('place', 'historic') else k + '=' + t[k] for k in ('place', 'historic', 'natural', 'man_made', 'landuse', 'amenity') if k in t), '?')
    P.append((c['lon'], c['lat'], kind, t.get('name', ''), t.get('name:ar', ''), t.get('name:en', '')))
print('osm named features', len(P), '| with name:ar', sum(1 for p in P if p[4]))
def dist(a, b, c, d): return math.hypot((a - c) * 95200, (b - d) * 110900)
def cands(x, y, r, n, pred=lambda q: True):
    c = sorted(((dist(x, y, q[0], q[1]), q) for q in P if pred(q)), key=lambda z: z[0])
    for d, q in [z for z in c if z[0] < r][:n]: print(f"    {int(d)}m {q[2]} | {q[3]} | ar:{q[4]} | en:{q[5]}")
for f in json.load(open(os.path.join(D, 'b1945.geojson'), encoding='utf8'))['features']:
    p = f['properties']
    if p['t'] in 'cv': continue
    print(f"{p['id']} {p['t']} {p['en']} | {p['ar']}"); cands(*f['geometry']['coordinates'], 1300, 3)
print('--- villages today')
for v in json.load(open(os.path.join(D, 'b1945_meta.json'), encoding='utf8'))['villages']:
    print(v['id'], v['name']['ar'], '|', v['name']['he'], '|', v['name']['en'], '| att', v['att']); cands(*v['c'], 3500, 3, lambda q: q[2] in ('village', 'hamlet', 'town', 'locality', 'isolated_dwelling', 'suburb', 'neighbourhood'))
w = json.load(open(os.path.join(D, 'wadis.geojson'), encoding='utf8'))['features']
print('--- wadis props', w[0]['properties'], '| named', sum(1 for f in w if any(f['properties'].values())))
for f in json.load(open(os.path.join(D, 'b1945.geojson'), encoding='utf8'))['features']:
    if f['properties']['t'] != 'v': continue
    x, y = f['geometry']['coordinates']; best = {}
    for g in w:
        ls = g['geometry']['coordinates'] if g['geometry']['type'] == 'LineString' else [q for l in g['geometry']['coordinates'] for q in l]
        d = min(dist(x, y, q[0], q[1]) for q in ls); k = json.dumps(g['properties'], ensure_ascii=False)
        if d < best.get(k, 1e9): best[k] = d
    print(f['properties']['en'], '->', [(int(d), k) for k, d in sorted(best.items(), key=lambda z: z[1])[:3]])
print('--- towns')
for f in json.load(open(os.path.join(D, 'muni.geojson'), encoding='utf8'))['features']:
    p = f['properties']
    if p.get('Sug_Muni') in ('עירייה', 'מועצה מקומית'): print(p.get('Muni_Heb'), '|', p.get('Muni_Eng'))
