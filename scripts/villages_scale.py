"""The villages scale (scale 2 of the front page): the recognized villages, and the dirt roads already mapped.

    villages_scale.py <02_dirt_roads.geojson> <site_dir>   ->  <site_dir>/data/villages_scale.json

Nothing is measured anew; this only arranges, for the page, files the team already holds:
  - the dirt roads: a colleague's file of OpenStreetMap ways (12/2026, highway = track and the like), each line
    simplified to about 2 m and written as whole steps of about 1 m from one origin, every point after the first as a step from the one before;
  - the recognized villages: the 11 of the dashboard's group R (data/dash.json), with their names in three languages
    and the name their limit carries in data/official.geojson, so the page can light those 11 limits and no other.
The night light is not here: it is data/night_villages.png with data/night_villages.json, already in the site.
"""
import json, os, sys
from osgeo import ogr

src, site = sys.argv[1], sys.argv[2]
O, K, TOL = [34.6, 30.9], 100000, 0.00002

ds = ogr.Open(src)
assert ds is not None, src
lyr = ds.GetLayer(0)
roads, km, pts0, pts1 = [], 0.0, 0, 0
for f in lyr:
    g = f.GetGeometryRef()
    if g is None:
        continue
    try:
        km += float(f.GetField('length_m') or 0) / 1000
    except Exception:
        pass
    parts = [g.GetGeometryRef(i) for i in range(g.GetGeometryCount())] if g.GetGeometryType() in (ogr.wkbMultiLineString, ogr.wkbMultiLineString25D) else [g]
    for p in parts:
        pts0 += p.GetPointCount()
        s = p.Simplify(TOL)
        q = [(round((s.GetX(i) - O[0]) * K), round((s.GetY(i) - O[1]) * K)) for i in range(s.GetPointCount())]
        q = [c for i, c in enumerate(q) if i == 0 or c != q[i - 1]]
        if len(q) < 2:
            continue
        pts1 += len(q)
        assert all(0 <= x < 200000 and 0 <= y < 200000 for x, y in q), 'outside the frame'
        flat = [q[0][0], q[0][1]]
        for (x0, y0), (x1, y1) in zip(q, q[1:]):
            flat += [x1 - x0, y1 - y0]
        roads.append(flat)

dash = json.load(open(os.path.join(site, 'data', 'dash.json'), encoding='utf8'))
off = json.load(open(os.path.join(site, 'data', 'official.geojson'), encoding='utf8'))['features']
byhe = {f['properties']['he']: f['properties']['en'] for f in off}
byen = {f['properties']['en'].lower(): f['properties']['en'] for f in off}
rv = []
for l in dash['localities']:
    if l['g'] != 'R':
        continue
    en = byhe.get(l['name']['he']) or byen.get(l['name']['en'].lower()) or byen.get(l['id'].split(':', 1)[1].lower())
    assert en, ('no limit for', l['id'])
    rv.append({'f': en, 'n': l['name'], 'c': [round(l['c'][0], 5), round(l['c'][1], 5)], 'b': l['n']})
assert len(rv) == 11, len(rv)

out = {'o': O, 'k': K, 'note': 'dirt roads: OpenStreetMap 12/2026 via a colleague\'s file (02_dirt_roads.geojson), simplified to ~2 m; '
       'each line = first point, then steps from the point before; recognized villages = group R of data/dash.json, f = the limit\'s name in data/official.geojson',
       'km': round(km), 'roads': roads, 'rv': rv}
p = os.path.join(site, 'data', 'villages_scale.json')
json.dump(out, open(p, 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))
print('roads', len(roads), 'lines |', pts0, '->', pts1, 'points |', round(km), 'km by the file')
print('recognized villages', [(r['n']['ar'], r['f']) for r in rv])
print('written', p, os.path.getsize(p), 'bytes')
