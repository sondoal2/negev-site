"""Sa'wa up close, for stop 04 of the names map (index.html?sawa).
  python -I -X utf8 scripts/sawa_reach.py <site_dir>   ->  data/sawa_reach.json

Every building inside the Sa'wa limit (Microsoft footprints 5/2024, data/sawa_bld_cat.geojson) and its nearest bus stop, school and
park, by the same files and rule as dashboard_prep.py and sawa_case.py: straight line; stops with at least one trip a day (MoT GTFS
17.11.2026); Ministry of Education schools; OSM parks of 500 m2 or more, measured to the park's edge. The plan's plots for public
buildings and for public open space come from data/sawa_plots.geojson (Xplan, 19.11.2026).
Coordinates are integers: lon = 34.9 + x/1e5, lat = 31.2 + y/1e5 (about 1 m)."""
import sys, os, json, math
import numpy as np
from scipy.spatial import cKDTree

site = sys.argv[1]; D = os.path.join(site, 'data')
J = lambda f: json.load(open(os.path.join(D, f), encoding='utf8'))
LAT0, LON0 = 31.25, 34.8
KX, KY = 111320 * math.cos(math.radians(LAT0)), 110540
xy = lambda lon, lat: ((lon - LON0) * KX, (lat - LAT0) * KY)
O = (34.9, 31.2)
Q = lambda lon, lat: [round((lon - O[0]) * 1e5), round((lat - O[1]) * 1e5)]
ring = lambda g: g['coordinates'][0] if g['type'] == 'Polygon' else g['coordinates'][0][0]

def cen(g):
    r = ring(g)
    return sum(p[0] for p in r[:-1]) / (len(r) - 1), sum(p[1] for p in r[:-1]) / (len(r) - 1)

def flat(r):
    r = r[:-1] if r[0][:2] == r[-1][:2] else r
    return [v for p in r for v in Q(*p[:2])]

B = J('sawa_bld_cat.geojson')['features']
C = [cen(f['geometry']) for f in B]
P = np.array([xy(*c) for c in C])

# services: the same selection as sawa_case.py
stops = [(f['geometry']['coordinates'][:2], f['properties'].get('t') or 0) for f in J('transit_stops.geojson')['features']
         if (f['properties'].get('t') or 0) >= 1]
schools = [f['geometry']['coordinates'][:2] for f in J('services_points.geojson')['features'] if f['properties'].get('k') == 'e']
parks = [f for f in J('parks_actual.geojson')['features'] if (f['properties'].get('a') or 0) >= 500]
ppts, pof = [], []
for i, f in enumerate(parks):
    g = f['geometry']
    for poly in (g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]):
        for p in poly[0]: ppts.append(p[:2]); pof.append(i)

db, ib = cKDTree([xy(*c) for c, t in stops]).query(P)
ds, isc = cKDTree([xy(*c) for c in schools]).query(P)
dp, ip = cKDTree([xy(*p) for p in ppts]).query(P)
THR = {'bus': 400, 'school': 1000, 'park': 500}
stats = {'n': len(B)}
for k, d in (('bus', db), ('school', ds), ('park', dp)):
    stats[k] = {'thr': THR[k], 'within': round(float((d < THR[k]).mean() * 100), 1),
                'beyond': round(float((d >= THR[k]).mean() * 100), 1), 'median': round(float(np.median(d)))}

# keep the services the buildings point to, and the others within 2.5 km of the village (their reach shows on the map)
x0, y0 = P.min(0) - 2500; x1, y1 = P.max(0) + 2500
near = lambda c: x0 <= xy(*c)[0] <= x1 and y0 <= xy(*c)[1] <= y1
def keep(items, used, coord):
    idx = sorted(set(int(i) for i in used) | {i for i, it in enumerate(items) if near(coord(it))})
    return idx, {o: n for n, o in enumerate(idx)}
si, smap = keep(stops, ib, lambda s: s[0])
ki, kmap = keep(schools, isc, lambda s: s)
pi = sorted(set(int(i) for i in ip)); pmap = {o: n for n, o in enumerate(pi)}
used_parks = sorted({pof[i] for i in pi})

plots = []
for f in J('sawa_plots.geojson')['features']:
    p = f['properties']
    if p['c'] not in ('open', 'public'): continue
    for poly in f['geometry']['coordinates']:
        r = poly[0]
        a = abs(sum(xy(*r[i][:2])[0] * xy(*r[i + 1][:2])[1] - xy(*r[i + 1][:2])[0] * xy(*r[i][:2])[1] for i in range(len(r) - 1))) / 2
        lx = sum(q[0] for q in r[:-1]) / (len(r) - 1); ly = sum(q[1] for q in r[:-1]) / (len(r) - 1)
        plots.append({'c': p['c'], 'b': p['b'], 'a': round(a), 'r': flat(r), 'l': Q(lx, ly)})
pstats = {c: [sum(1 for f in J('sawa_plots.geojson')['features'] if f['properties']['c'] == c),
              sum(1 for f in J('sawa_plots.geojson')['features'] if f['properties']['c'] == c and f['properties']['b'] == 0)]
          for c in ('open', 'public')}

mx, my = np.median([c[0] for c in C]), np.median([c[1] for c in C])
out = {'o': list(O), 'k': 100000,
       'bld': [flat(ring(f['geometry'])) for f in B],
       'c': [Q(*c) for c in C],
       'd': [[round(float(a)), round(float(b)), round(float(c))] for a, b, c in zip(db, ds, dp)],
       'n': [[smap[int(a)], kmap[int(b)], pmap[int(c)]] for a, b, c in zip(ib, isc, ip)],
       'stops': [Q(*stops[i][0]) + [stops[i][1]] for i in si],
       'schools': [Q(*schools[i]) for i in ki],
       'pk': [Q(*ppts[i]) for i in pi],
       'parks': [flat(ring(parks[i]['geometry'])) for i in used_parks],
       'plots': plots, 'lbl': Q(mx, my), 'stats': stats, 'plotstats': pstats,
       'src': {'buildings': 'Microsoft GlobalML Building Footprints 2024-05-28 (imagery 2014-2023)', 'stops': 'MoT GTFS 17.11.2026, stops with >=1 trip a day',
               'schools': 'Ministry of Education', 'parks': 'OSM parks >=500 m2 (Geofabrik 11.2026)', 'plans': 'iplan Xplan, 19.11.2026'}}
fn = os.path.join(D, 'sawa_reach.json')
json.dump(out, open(fn, 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))
ref = J('sawa_case.json')['total']
print(json.dumps(stats), '| sawa_case:', {k: (ref[k + '_at'], ref[k + '_median']) for k in THR})
print('stops', len(si), 'schools', len(ki), 'park points', len(pi), 'parks', len(used_parks), 'plots', len(plots), pstats,
      'far park at', [ppts[i] for i in pi][:3], '|', os.path.getsize(fn) // 1024, 'KB')
