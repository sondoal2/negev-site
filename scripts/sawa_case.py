"""Sa'wa case study: plan vs ground vs services vs wadis, for sawa.html.
  python -I -X utf8 scripts/sawa_case.py <site_dir>
  -> data/sawa_case.json

Buildings: data/sawa_bld_cat.geojson (Microsoft footprints 5/2024 inside the Sa'wa limit; k = i inside a neighbourhood plan on a
residential plot, c inside a plan on a road / open space / stream / public plot, a inside a plan on an agricultural plot,
o outside all neighbourhood plans). Plans: Xplan (19.11.2026). Wadis: OSM waterways (12.12.2026) plus the plan's own
'stream channel' plots (mavat 740). Services: same files and rule as dashboard_prep.py."""
import sys, os, json, math
import numpy as np
from scipy.spatial import cKDTree
site = sys.argv[1]; D = os.path.join(site, 'data')
J = lambda f: json.load(open(os.path.join(D, f), encoding='utf8'))
LAT0, LON0 = 31.25, 34.8
KX, KY = 111320 * math.cos(math.radians(LAT0)), 110540
xy = lambda lon, lat: ((lon - LON0) * KX, (lat - LAT0) * KY)

def cen(g):
    r = g['coordinates'][0] if g['type'] == 'Polygon' else g['coordinates'][0][0]
    return sum(p[0] for p in r[:-1]) / (len(r) - 1), sum(p[1] for p in r[:-1]) / (len(r) - 1)
B = J('sawa_bld_cat.geojson')['features']
P = np.array([xy(*cen(f['geometry'])) for f in B]); K = np.array([f['properties']['k'] for f in B])

# services
stops = [f['geometry']['coordinates'] for f in J('transit_stops.geojson')['features'] if (f['properties'].get('t') or 0) >= 1]
svc = J('services_points.geojson')['features']
schools = [f for f in svc if f['properties'].get('k') == 'e']
police = [f['geometry']['coordinates'] for f in J('safety_points.geojson')['features'] if f['properties'].get('k') == 'st']
clinics = [f['geometry']['coordinates'] for f in svc if f['properties'].get('k') == 'c']
park_pts = []
for f in J('parks_actual.geojson')['features']:
    if (f['properties'].get('a') or 0) < 500: continue
    g = f['geometry']; polys = g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]
    for poly in polys: park_pts += [xy(*p[:2]) for p in poly[0]]
T = {'bus': cKDTree([xy(*p) for p in stops]), 'school': cKDTree([xy(*f['geometry']['coordinates']) for f in schools]),
     'park': cKDTree(park_pts), 'police': cKDTree([xy(*p) for p in police]), 'clinic': cKDTree([xy(*p) for p in clinics])}
dist = {k: T[k].query(P)[0] for k in T}
THR = {'bus': 400, 'school': 1000, 'park': 500, 'police': 2000, 'clinic': 2000}

# wadis: OSM lines densified every 20 m + the plan's stream-channel plots (mavat 740)
wp = []
for f in J('wadis_sawa.geojson')['features']:
    c = f['geometry']['coordinates']
    for a, b in zip(c[:-1], c[1:]):
        x1, y1 = xy(*a); x2, y2 = xy(*b); L = math.hypot(x2 - x1, y2 - y1); n = max(1, int(L // 20))
        wp += [(x1 + (x2 - x1) * t / n, y1 + (y2 - y1) * t / n) for t in range(n + 1)]
lu = J('xplan_sawa_landuse.geojson')['features']
stream_plots = [f for f in lu if f['properties'].get('mavat_code') == 740]
for f in stream_plots:
    g = f['geometry']; polys = g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]
    for poly in polys: wp += [xy(*p[:2]) for p in poly[0]]
dw = cKDTree(wp).query(P)[0] if wp else np.full(len(P), np.nan)

cats = {'i': 'in plan, residential plot', 'c': 'in plan, on a road / open space / stream / public plot', 'a': 'in plan, agricultural plot', 'o': 'outside every neighbourhood plan'}
by = {}
for k in cats:
    m = K == k
    by[k] = {'n': int(m.sum()), 'wadi_lt150': round(float((dw[m] < 150).mean() * 100), 1), 'wadi_median': round(float(np.median(dw[m])))}
    for s in T: by[k][s + '_median'] = round(float(np.median(dist[s][m])))
allm = np.ones(len(P), bool)
tot = {'n': len(P), 'wadi_lt150': round(float((dw < 150).mean() * 100), 1)}
for s in T:
    tot[s + '_median'] = round(float(np.median(dist[s]))); tot[s + '_at'] = round(float((dist[s] < THR[s]).mean() * 100), 1)
# services inside the Sa'wa frame
lim = [f for f in J('vaadim.geojson')['features'] if (f['properties'].get('Vaad_Eng') or '').strip().upper() in ('SAWA', "SA'WA", 'SAWE')]
bb = (P[:, 0].min() - 500, P[:, 1].min() - 500, P[:, 0].max() + 500, P[:, 1].max() + 500)
inside = lambda X, Y: bb[0] <= X <= bb[2] and bb[1] <= Y <= bb[3]
near = {'schools': [{'nm': f['properties'].get('nm'), 'c': f['geometry']['coordinates']} for f in schools if inside(*xy(*f['geometry']['coordinates']))],
        'stops': [{'nm': f['properties'].get('nm'), 't': f['properties'].get('t'), 'c': f['geometry']['coordinates']} for f in J('transit_stops.geojson')['features'] if inside(*xy(*f['geometry']['coordinates']))],
        'clinics': [{'nm': f['properties'].get('nm'), 'c': f['geometry']['coordinates']} for f in svc if f['properties'].get('k') == 'c' and inside(*xy(*f['geometry']['coordinates']))]}
pg = J('sawa_planground.json')
out = {'buildings': by, 'total': tot, 'near': near, 'plan': pg, 'stream_plots': len(stream_plots), 'thresholds': THR,
       'sources': {'buildings': 'Microsoft GlobalML Building Footprints 2024-05-28 (imagery 2014-2023)', 'plans': 'iplan Xplan, 19.11.2026',
                   'wadis': 'OpenStreetMap waterways (Overpass 12.12.2026) + plan stream-channel plots (mavat 740)',
                   'services': 'MoT GTFS 17.11.2026 · Ministry of Education · OSM parks (Geofabrik 11.2026) · Israel Police 2026 · OSM clinics'}}
json.dump(out, open(os.path.join(D, 'sawa_case.json'), 'w', encoding='utf8'), ensure_ascii=False, indent=1)
print(json.dumps({'by': by, 'tot': tot, 'near': {k: len(v) for k, v in near.items()}, 'stream_plots': len(stream_plots)}, ensure_ascii=False, indent=1))

# ---------- plots: paper (Xplan) vs ground (footprints), slim file for the page ----------
CAT = {}
for c in (10, 20, 60, 1000): CAT[c] = 'res'
for c in (400,): CAT[c] = 'public'
for c in (670, 690, 760): CAT[c] = 'open'
for c in (820, 830, 840, 850, 860, 870): CAT[c] = 'road'
for c in (740,): CAT[c] = 'stream'
for c in (660, 300): CAT[c] = 'agri'
def ring_area(r):
    a = 0
    for (x1, y1), (x2, y2) in zip(r[:-1], r[1:]): a += x1 * y2 - x2 * y1
    return abs(a) / 2
def pip(x, y, r):
    c = False; j = len(r) - 1
    for i in range(len(r)):
        xi, yi = r[i]; xj, yj = r[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi + 1e-12) + xi: c = not c
        j = i
    return c
bpts = [xy(*cen(f['geometry'])) for f in B]
slim, summ = [], {}
for f in lu:
    p = f['properties']
    if p.get('station') != 3010 or p.get('mavat_code') in (950, 994, 995, 999): continue   # approved plans only; drop 'not applicable / other plan / future planning' areas
    cat = CAT.get(p.get('mavat_code'), 'other')
    g = f['geometry']; polys = g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]
    rings = [[xy(*q[:2]) for q in poly[0]] for poly in polys]
    area = sum(ring_area(r) for r in rings)
    xs = [q[0] for r in rings for q in r]; ys = [q[1] for r in rings for q in r]
    n_in = sum(1 for (bx, by) in bpts if min(xs) <= bx <= max(xs) and min(ys) <= by <= max(ys) and any(pip(bx, by, r) for r in rings))
    s = summ.setdefault(cat, {'plots': 0, 'dunam': 0.0, 'plots_with_building': 0, 'buildings': 0})
    s['plots'] += 1; s['dunam'] += area / 1000; s['buildings'] += n_in; s['plots_with_building'] += 1 if n_in else 0
    slim.append({'type': 'Feature', 'properties': {'c': cat, 'u': p.get('mavat_name', '').strip(), 'b': n_in},
                 'geometry': {'type': 'MultiPolygon', 'coordinates': [[[[round(q[0], 5), round(q[1], 5)] for q in poly[0]]] for poly in polys]}})
for s in summ.values(): s['dunam'] = round(s['dunam'], 1)
json.dump({'type': 'FeatureCollection', 'features': slim}, open(os.path.join(D, 'sawa_plots.geojson'), 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))
out['plots'] = summ
json.dump(out, open(os.path.join(D, 'sawa_case.json'), 'w', encoding='utf8'), ensure_ascii=False, indent=1)
print('plots', json.dumps(summ, ensure_ascii=False), os.path.getsize(os.path.join(D, 'sawa_plots.geojson')) // 1024, 'KB')
