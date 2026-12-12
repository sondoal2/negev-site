"""OFF—MAP dashboard: one unit (the building), four groups, three indicators.

  python -I -X utf8 scripts/dashboard_prep.py <site_dir>
  -> data/dash.json        group and locality distributions, per-indicator metadata
     data/dash_cells.geojson 250 m cells (median distance per indicator), for the map

The unit is a building footprint, not a household: a shed or a pen counts as one, so does a block of flats.

Groups (all in the Be'er Sheva subdistrict). Village is compared with village, town with town:
  V  off the map: every building outside all recognized limits (offmap_buildings.json:
     'u' unrecognized village + 'e' built beyond a recognized Bedouin locality's blue line)       Microsoft footprints
  R  recognized Bedouin villages: the 11 villages of al-Kasum / Neve Midbar                       Microsoft footprints
  B  recognized Bedouin towns: the 7 towns (TOWNS)                                                Microsoft footprints
     (R and B: bedouin_noplan_pts.json, one point per building, with the approved-plan flag)
  J  Jewish towns: the team's 250 m police grid, cells of class 'j' (built-up cores of the 11 towns and local councils),
     each cell weighted by its building count and measured from its centre                         Microsoft footprints (cell level)
     Jewish rural localities (moshavim, kibbutzim) are not in the data yet.

Indicators: straight-line distance from the building to the nearest
  bus   served bus stop (>= 1 departure on the reference weekday, MoT GTFS 17.11.2026)
  school elementary school (Ministry of Education institutions file)
  park  public park that exists on the ground (OSM park / recreation ground >= 500 m2, Geofabrik 11.2026)
Approved plan (Xplan 19.11.2026) is kept per group and cell as 'noplan' (R, B; V is outside every plan by definition).

Village names: only real (place) names of villages, never family or tribe names (advice of Dr. Mansour Nasasra):
  each 'u' building takes the nearest name of NAMES within 3 km, else 'unnamed'; each 'e' building takes the
  recognized locality it adjoins.
"""
import sys, os, json, math, bisect
import numpy as np
from scipy.spatial import cKDTree

site = sys.argv[1]; D = os.path.join(site, 'data')
J = lambda f: json.load(open(os.path.join(D, f), encoding='utf8'))
LAT0, LON0 = 31.25, 34.8
KX, KY = 111320 * math.cos(math.radians(LAT0)), 110540
xy = lambda lon, lat: ((lon - LON0) * KX, (lat - LAT0) * KY)
ll = lambda x, y: (x / KX + LON0, y / KY + LAT0)

# ---------- real village names (unrecognized villages) ----------
# Anchors are OSM place nodes of the village (several for a village that OSM splits into family names).
NAMES = [
 ('naam',   'وادي النعم', 'ואדי אל-נעם', "Wadi al-Na'am", [(34.8184, 31.1627), (34.8074, 31.1606), (34.8164, 31.1315), (34.8153, 31.1778)]),
 ('zarnug', 'الزرنوق', 'אל-זרנוק', 'al-Zarnug', [(34.9252, 31.2040)]),
 ('khashm', 'خشم زنة', "ח'שם זנה", 'Khashm Zanna', [(34.8831, 31.2026)]),
 ('watan',  'خربة الوطن', "ח'רבת אל-וטן", 'Khirbet al-Watan', [(34.9238, 31.2554)]),
 ('mshash', 'بئر المشاش', 'ביר אל-משאש', 'Bir al-Mshash', [(34.9544, 31.1947)]),
 ('gharra', 'الغرّة', "אל-ע'רה", 'al-Gharra', [(34.9650, 31.2370)]),
 ('sira',   'السرّة', 'אל-סירה', 'al-Sira', [(35.0227, 31.2370)]),
 ('hamam',  'بئر الحمام', 'ביר אל-חמאם', 'Bir al-Hamam', [(34.9004, 31.2315)]),
 ('sawawin','السواوين', 'א-סואווין', 'al-Sawawin', [(34.8805, 31.1845)]),
 ('bat',    'الباط', 'אל-באט', 'al-Bat', [(35.0332, 31.2705), (35.0251, 31.2593)]),
 ('mitnan', 'أم متنان', 'אום מתנאן', 'Umm Mitnan', [(34.9693, 31.1262)]),
 ('ratam',  'أم رتام', 'אום רתאם', 'Umm Ratam', [(35.0214, 31.1164)]),
 ('malah',  'تل الملح', 'תל אל-מלח', 'Tel al-Malah', [(35.0038, 31.2319)]),
 ('wmshash','وادي المشاش', 'ואדי אל-משאש', 'Wadi al-Mashash', [(34.8478, 31.0810)]),
 ('araqib', 'العراقيب', 'אל-עראקיב', 'al-Araqib', [(34.7797, 31.3462)]),
 ('atir',   'عتير', 'עתיר', 'Atir', [(35.0273, 31.3245)]),
 ('telarad','تل عراد', 'תל ערד', 'Tel Arad', [(35.1453, 31.2919), (35.1207, 31.2986)]),
 ('zaarura','الزعرورة', 'אל-זערורה', "al-Za'arura", [(35.1178, 31.2378)]),
 ('qatamat','القطامات', 'אל-קטאמאת', 'al-Qatamat', [(35.0950, 31.1731)]),
 ('rakhama','الرخمة', "רח'מה", 'Rakhama', [(34.9557, 31.0086)]),
 ('sir',    'السرّ', 'א-סר', 'al-Sir', [(34.8067, 31.1969)]),
]
NAME_R = 3000

# ---------- services ----------
stops = [f['geometry']['coordinates'] for f in J('transit_stops.geojson')['features'] if (f['properties'].get('t') or 0) >= 1]
svc = J('services_points.geojson')['features']
schools = [f['geometry']['coordinates'] for f in svc if f['properties'].get('k') == 'e']
parks_v = []
for f in J('parks_actual.geojson')['features']:
    if (f['properties'].get('a') or 0) < 500: continue
    g = f['geometry']; polys = g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]
    for poly in polys:
        ring = poly[0]
        # boundary every ~25 m so the distance is to the park edge, not to its corners
        for (a, b), (c, d) in zip(ring[:-1], ring[1:]):
            x1, y1 = xy(a, b); x2, y2 = xy(c, d); L = math.hypot(x2 - x1, y2 - y1); k = max(1, int(L // 25))
            for t in range(k): parks_v.append((x1 + (x2 - x1) * t / k, y1 + (y2 - y1) * t / k))
TREES = {'bus': cKDTree([xy(*p) for p in stops]), 'school': cKDTree([xy(*p) for p in schools]), 'park': cKDTree(parks_v)}
IND = ['bus', 'school', 'park']
print('services: stops', len(stops), 'schools', len(schools), 'park edge pts', len(parks_v))
TOWNS = {'Rahat', 'Tel Sheva', 'Hura', 'Segev Shalom', 'Kuseife', "Ar'ara BaNegev", 'Lakiya'}   # the 7 recognized Bedouin towns
HE_FIX = {'סעוה': 'סעווה'}   # Hebrew spelling as on the official map (govmap: סעווה (מולדה)) and on the Sa'wa page

# ---------- homes ----------
H = []   # (x, y, group, sub, locality key, weight, noplan)
off = J('offmap_buildings.json')
B = J('bedouin_noplan_pts.json')
NP = J('bedouin_noplan.json')
LOCB = {}   # recognized Bedouin locality -> centroid, names
for r in NP['rows']:
    LOCB[r['key'] if 'key' in r else r['en']] = r
key_of = {}
for k, pts in B.items():
    # match bedouin_noplan_pts keys to bedouin_noplan rows by building count
    row = next((r for r in NP['rows'] if r.get('buildings') == len(pts)), None)
    key_of[k] = row
    g = 'B' if row and row['en'] in TOWNS else 'R'
    for x, y, n in pts:
        X, Y = xy(x / 1e5, y / 1e5); H.append((X, Y, g, 'b', 'B:' + k, 1, n))
cen = {}
for k, pts in B.items():
    a = np.array([xy(x / 1e5, y / 1e5) for x, y, n in pts]); cen[k] = a.mean(axis=0)
ckeys = list(cen); ctree = cKDTree([cen[k] for k in ckeys])
anchors, akey = [], []
for key, ar, he, en, pts in NAMES:
    for p in pts: anchors.append(xy(*p)); akey.append(key)
atree = cKDTree(anchors)
for a in off:
    xs, ys = [a[2]], [a[3]]; x, y = a[2], a[3]
    for i in range(4, len(a), 2): x += a[i]; y += a[i + 1]; xs.append(x); ys.append(y)
    X, Y = xy(sum(xs) / len(xs) / 1e5, sum(ys) / len(ys) / 1e5)
    if a[0] == 'u':
        d, i = atree.query((X, Y)); loc = 'V:' + akey[i] if d <= NAME_R else 'V:unnamed'
    else:
        d, i = ctree.query((X, Y)); loc = 'E:' + ckeys[i]
    H.append((X, Y, 'V', a[0], loc, 1, 1))
# Jewish towns: police-grid cells of class 'j'
muni = J('muni.geojson')['features']
JEW = {r['en']: r for r in J('industry_stats.json')['rows'] if r['grp'] == 'jewish'}
MUNI2 = {"Be'er Sheva": "Be'er Sheva", 'Arad': 'Arad', 'Dimona': 'Dimona', 'Eilat': 'Eilat', 'Lehavim': 'Lehavim', 'Meitar': 'Meitar',
         'Mitspe Ramon': 'Mitzpe Ramon', 'Netivot': 'Netivot', 'Ofakim': 'Ofakim', 'Omer': 'Omer', 'Yeroham': 'Yeruham'}
def inring(x, y, r):
    c = False; j = len(r) - 1
    for i in range(len(r)):
        xi, yi = r[i][0], r[i][1]; xj, yj = r[j][0], r[j][1]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi + 1e-12) + xi: c = not c
        j = i
    return c
def town_of(lon, lat):
    for f in muni:
        nm = f['properties'].get('Muni_Eng');
        if nm not in MUNI2: continue
        g = f['geometry']; polys = g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]
        if any(inring(lon, lat, p[0]) for p in polys): return MUNI2[nm]
    return None
pg = J('police_grid.geojson')['features']; nj = 0; jt = {}
for f in pg:
    p = f['properties']
    if p.get('g') != 'j': continue
    r = f['geometry']['coordinates'][0]; lon = sum(q[0] for q in r[:-1]) / (len(r) - 1); lat = sum(q[1] for q in r[:-1]) / (len(r) - 1)
    t = town_of(lon, lat) or 'other'; jt[t] = jt.get(t, 0) + p['n']
    X, Y = xy(lon, lat); H.append((X, Y, 'J', 'j', 'J:' + t, p['n'], None)); nj += p['n']
print('buildings: V', sum(1 for h in H if h[2] == 'V'), 'R', sum(1 for h in H if h[2] == 'R'), 'B', sum(1 for h in H if h[2] == 'B'),
      'J cells', sum(1 for h in H if h[2] == 'J'), 'J buildings', nj, jt)

P = np.array([(h[0], h[1]) for h in H]); W = np.array([h[5] for h in H], dtype=float)
DIST = {k: TREES[k].query(P)[0] for k in IND}

# ---------- distributions ----------
EDGES = list(range(0, 3000, 100)) + list(range(3000, 15001, 1000))   # bins: [e_i, e_i+1); last bin = >= 15 km
def hist(mask, k):
    d = DIST[k][mask]; w = W[mask]; h = [0.0] * (len(EDGES))
    idx = np.searchsorted(EDGES, d, side='right') - 1
    for i, ww in zip(idx, w): h[i] += ww
    return [round(v, 1) for v in h]
def wmedian(d, w):
    o = np.argsort(d); c = np.cumsum(w[o]); return float(d[o][np.searchsorted(c, c[-1] / 2)])
grp = np.array([h[2] for h in H]); sub = np.array([h[3] for h in H]); loc = np.array([h[4] for h in H])
noplan = np.array([h[6] if h[6] is not None else -1 for h in H])
out = {'edges': EDGES, 'groups': {}, 'localities': [], 'meta': {}}
THR = {'bus': 400, 'school': 1000, 'park': 500}
def share(mask, k, t): return round(float(W[mask][DIST[k][mask] < t].sum() / W[mask].sum() * 100), 1)
for g in 'VRBJ':
    m = grp == g
    out['groups'][g] = {'n': int(W[m].sum()), 'hist': {k: hist(m, k) for k in IND}, 'median': {k: round(wmedian(DIST[k][m], W[m])) for k in IND},
                        'at': {k: share(m, k, THR[k]) for k in IND},
                        'noplan': round(float((noplan[m] == 1).sum() / m.sum() * 100), 1) if g != 'J' else None}
for s in 'ue':
    m = sub == s
    out['groups']['V_' + s] = {'n': int(m.sum()), 'at': {k: share(m, k, THR[k]) for k in IND}, 'median': {k: round(wmedian(DIST[k][m], W[m])) for k in IND}}
print(json.dumps({g: (v['n'], v['at'], v.get('noplan')) for g, v in out['groups'].items()}, ensure_ascii=False))

# ---------- localities ----------
NB = {r['en']: r for r in NP['rows']}
names = {}
for key, ar, he, en, pts in NAMES: names['V:' + key] = {'ar': ar, 'he': he, 'en': en}
names['V:unnamed'] = {'ar': 'تجمعات بلا اسم موثّق', 'he': 'ריכוזים ללא שם מתועד', 'en': 'clusters with no documented name'}
for k, row in key_of.items():
    nm = {'ar': row['ar'], 'he': row.get('he') or row['en'], 'en': row['en']} if row else {'ar': k, 'he': k, 'en': k}
    nm['he'] = HE_FIX.get(nm['he'], nm['he'])
    names['B:' + k] = nm
    names['E:' + k] = {'ar': 'حول ' + nm['ar'] + ' (خارج الخط الأزرق)', 'he': 'סביב ' + nm['he'] + ' (מחוץ לקו הכחול)', 'en': 'around ' + nm['en'] + ' (beyond the blue line)'}
for t, r in JEW.items():
    names['J:' + t] = {'ar': r.get('ar') or t, 'he': r.get('he') or t, 'en': t}
for L in sorted(set(loc)):
    m = loc == L
    if W[m].sum() < 30 or L.endswith(':other'): continue
    g = str(grp[m][0])   # V for V: and E:, R or B for B:, J for J:
    nm = names.get(L, {'ar': L, 'he': L, 'en': L})
    X, Y = P[m].mean(axis=0); lon, lat = ll(X, Y)
    out['localities'].append({'id': L, 'g': g, 'name': nm, 'n': int(W[m].sum()), 'c': [round(lon, 4), round(lat, 4)],
                              'hist': {k: hist(m, k) for k in IND}, 'at': {k: share(m, k, THR[k]) for k in IND},
                              'noplan': round(float((noplan[m] == 1).sum() / m.sum() * 100), 1) if g != 'J' else None})
out['localities'].sort(key=lambda r: (r['g'], -r['n']))
print('localities', len(out['localities']), 'unnamed share of u:', round(float(((loc == 'V:unnamed')).sum() / (sub == 'u').sum() * 100), 1), '%')

# ---------- 250 m cells (map) ----------
S = 250; cells = {}
for i, h in enumerate(H):
    key = (h[2], int(math.floor(h[0] / S)), int(math.floor(h[1] / S)))
    cells.setdefault(key, []).append(i)
feats = []
for (g, ci, cj), ids in cells.items():
    ids = np.array(ids); w = W[ids]
    x0, y0 = ci * S, cj * S
    ring = [ll(x0, y0), ll(x0 + S, y0), ll(x0 + S, y0 + S), ll(x0, y0 + S), ll(x0, y0)]
    L = max(set(loc[ids]), key=lambda v: w[loc[ids] == v].sum())
    pr = {'g': g, 'n': int(w.sum()), 'l': L}
    for k in IND: pr[k] = int(round(wmedian(DIST[k][ids], w)))
    if g != 'J': pr['np'] = round(float((noplan[ids] == 1).mean() * 100))
    feats.append({'type': 'Feature', 'geometry': {'type': 'Polygon', 'coordinates': [[[round(a, 4), round(b, 4)] for a, b in ring]]}, 'properties': pr})
json.dump({'type': 'FeatureCollection', 'features': feats}, open(os.path.join(D, 'dash_cells.geojson'), 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))
out['meta'] = {
  'thresholds': THR, 'cells': len(feats),
  'counts': {'stops': len(stops), 'schools': len(schools)},
  'names_rule': 'real village names only (no family or tribe names); a building takes the nearest name within 3 km',
}
json.dump(out, open(os.path.join(D, 'dash.json'), 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))
print('cells', len(feats), 'dash.json', os.path.getsize(os.path.join(D, 'dash.json')) // 1024, 'KB', 'cells', os.path.getsize(os.path.join(D, 'dash_cells.geojson')) // 1024, 'KB')
