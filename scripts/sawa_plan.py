"""Sa'wa, the plan against the ground: the colleague's layers, arranged for the page.

Nothing is measured here. The classes, the roads and the counts are the ones in her ArcGIS
package Sawa_Part3.lpkx (18.12.2026), which also made her GIF sawa_plan_vs_reality_pc.gif:
  Plans_Clip          the detailed plans (five approved neighbourhoods; one more still in review)
  LandUse             the plots of those plans, by her Category
  Planned_Roads       the road plots of the plans
  Existing_Roads_OSM  roads on the ground: 103 lines from OpenStreetMap (each with its way id) and
                      355 lines with no source, which her GIF credits as drawn by hand
  Buildings_Status    every building with her Status (outside the plans / on a plot of a plan)
  Services_Bldg       the buildings she marked as services
The page already holds the same 3,242 footprints (data/sawa_reach.json), so a building is not
written twice: her Status is written as one digit per building, in the page's order.

Usage:  python sawa_plan.py <folder of the unpacked package> <data dir>
Unpack first:  7z x Sawa_Part3.lpkx -o<folder>      (ArcGIS is not needed; GDAL reads the layers)
"""
import sys, os, glob, json, io, math
from osgeo import ogr, osr

ogr.UseExceptions()
PKG, DATA = sys.argv[1], sys.argv[2]
O, K = [34.9, 31.2], 200000          # origin and steps per degree (about half a metre)

HOODS = {'624-0531657': {'ar': 'حي أ', 'he': "שכונה א'", 'en': 'Neighbourhood A'},
         '624-0531699': {'ar': 'حي ب', 'he': "שכונה ב'", 'en': 'Neighbourhood B'},
         '624-0531707': {'ar': 'حي ج', 'he': "שכונה ג'", 'en': 'Neighbourhood C'},
         '624-0601187': {'ar': 'حي 7', 'he': 'שכונה 7', 'en': 'Neighbourhood 7'},
         '624-0708636': {'ar': 'حي 5–6', 'he': 'שכונה 5-6', 'en': 'Neighbourhood 5–6'}}
REVIEW = '624-1096999'               # roads and public buildings, still in review
CAT = {'residential': 'res', 'public_building': 'pub', 'open_space_sport': 'open',
       'agricultural': 'agri', 'stream': 'stream', 'commercial': 'com'}
WGS = osr.SpatialReference(); WGS.ImportFromEPSG(4326); WGS.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)


def layer(name):
    """A layer of the package by name, as (features, to WGS84), wherever she kept it."""
    for p in glob.glob(os.path.join(PKG, 'commondata', '*', name + '.shp')):
        ds = ogr.Open(p); return ds, ds.GetLayer(0)
    for p in glob.glob(os.path.join(PKG, 'commondata', '*.gdb')):
        ds = ogr.Open(p); lyr = ds.GetLayerByName(name)
        if lyr is not None: return ds, lyr
    raise SystemExit('layer not found: ' + name)


def feats(name):
    ds, lyr = layer(name); sr = lyr.GetSpatialRef(); sr.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    ct = osr.CoordinateTransformation(sr, WGS); dfn = lyr.GetLayerDefn()
    names = [dfn.GetFieldDefn(i).GetName() for i in range(dfn.GetFieldCount())]
    out = []
    for f in lyr:
        g = f.GetGeometryRef()
        if g is None: continue
        plane = g.Clone(); g = g.Clone(); g.Transform(ct)
        out.append(({n: f.GetField(n) for n in names}, g, plane))
    return out


def q(pts):
    """Points as whole steps from the origin, x y x y, with no point twice in a row."""
    a = []
    for p in pts:
        x, y = round((p[0] - O[0]) * K), round((p[1] - O[1]) * K)
        if len(a) < 2 or a[-2] != x or a[-1] != y: a += [x, y]
    return a


def polys(g):
    """Every polygon of a geometry as its rings (the first is the outside); a ring is not closed."""
    out = []
    parts = [g.GetGeometryRef(i) for i in range(g.GetGeometryCount())] if g.GetGeometryName() == 'MULTIPOLYGON' else [g]
    for p in parts:
        rings = []
        for i in range(p.GetGeometryCount()):
            r = q(p.GetGeometryRef(i).GetPoints())
            if len(r) >= 8 and r[:2] == r[-2:]: r = r[:-2]
            if len(r) >= 6: rings.append(r)
        if rings: out.append(rings)
    return out


def lines(g):
    parts = [g.GetGeometryRef(i) for i in range(g.GetGeometryCount())] if g.GetGeometryName() == 'MULTILINESTRING' else [g]
    return [l for l in (q(p.GetPoints()) for p in parts) if len(l) >= 4]


out = {'o': O, 'k': K, 'note': "Sa'wa, plan against ground. The colleague's layers (Sawa_Part3.lpkx, 18.12.2026) arranged by scripts/sawa_plan.py; nothing measured here."}

bound = feats('Sawa_Boundary')[0][1]; w, e, s, n = bound.GetEnvelope()
out['bb'] = [[round(w, 5), round(s, 5)], [round(e, 5), round(n, 5)]]

# the plans: the five approved neighbourhoods carry a name; the one in review carries none
hoods = []
for p, g, _ in feats('Plans_Clip'):
    k = p['pl_number']
    if k in HOODS or k == REVIEW:
        c = g.PointOnSurface() if hasattr(g, 'PointOnSurface') else g.Centroid()
        hoods.append({'ok': 1 if k in HOODS else 0, 'n': HOODS.get(k), 'l': q([(c.GetX(), c.GetY())]), 'r': polys(g), 'st': p.get('station_de')})
out['hoods'] = hoods

# the plots of the plans, by her Category (the roads come from their own layer; "other" is the wide plans, not plots)
plots = {v: [] for v in CAT.values()}; land = feats('LandUse'); nplot = {}
for p, g, _ in land:
    c = CAT.get(p['Category'])
    if c: plots[c] += polys(g); nplot[c] = nplot.get(c, 0) + 1
out['plots'] = plots

rp = feats('Planned_Roads'); out['rp'] = [r for p, g, _ in rp for r in polys(g)]

# the roads on the ground that the plans did not draw: her own lines (no source) and the tracks OpenStreetMap holds
roads = feats('Existing_Roads_OSM'); hand, osm_paved, km = [], [], {'hand': 0.0, 'track': 0.0, 'paved': 0.0}
for p, g, plane in roads:
    L = plane.Length() / 1000
    if p['Road_type'] == 'paved': km['paved'] += L; osm_paved += lines(g)
    elif p['Road_type'] == 'dirt': km['track'] += L; hand += lines(g)
    else: km['hand'] += L; hand += lines(g)
out['road'] = hand

svc = feats('Services_Bldg'); out['svc'] = [r for p, g, _ in svc for r in polys(g)]

# her Status for every building, in the order the page already keeps the same footprints
reach = json.load(io.open(os.path.join(DATA, 'sawa_reach.json'), encoding='utf8'))
def mean(r): return (reach['o'][0] + sum(r[0::2]) / (len(r) // 2) / reach['k'], reach['o'][1] + sum(r[1::2]) / (len(r) // 2) / reach['k'])
site = [mean(r) for r in reach['bld']]          # a footprint is found again by the mean of its corners
mx, my = 111320 * math.cos(math.radians(31.25)), 110540
grid = {}
for i, (x, y) in enumerate(site): grid.setdefault((int(x * mx // 25), int(y * my // 25)), []).append(i)
CODE = {'outside_plan': '0', 'in_residential_plot': '1', 'on_non_residential_plot': '2', 'on_agricultural_plot': '3'}
st = ['9'] * len(site); far = []; cnt = {}; pairs = []
for j, (p, g, _) in enumerate(feats('Buildings_Status')):
    ring = (g.GetGeometryRef(0).GetGeometryRef(0) if g.GetGeometryName() == 'MULTIPOLYGON' else g.GetGeometryRef(0)).GetPoints()[:-1]
    x, y = sum(t[0] for t in ring) / len(ring), sum(t[1] for t in ring) / len(ring); cx, cy = int(x * mx // 25), int(y * my // 25)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for i in grid.get((cx + dx, cy + dy), []):
                d = math.hypot((site[i][0] - x) * mx, (site[i][1] - y) * my)
                if d < 12: pairs.append((d, j, i, CODE[p['Status']]))
    cnt[p['Status']] = cnt.get(p['Status'], 0) + 1
done = set()
for d, j, i, c in sorted(pairs):                  # nearest pairs first, each building once on either side
    if j in done or st[i] != '9': continue
    st[i] = c; done.add(j); far.append(d)
out['st'] = ''.join(st)

# checks on her own statements, printed only: a home plot with no building on it, a public plot with a service building on it
blds = [pl for _, _, pl in feats('Buildings_Status')]; svcp = [pl for _, _, pl in svc]
def touched(plot, things):
    env = plot.GetEnvelope()
    for t in things:
        te = t.GetEnvelope()
        if te[0] > env[1] or te[1] < env[0] or te[2] > env[3] or te[3] < env[2]: continue
        if plot.Intersects(t): return True
    return False
res = [pl for p, _, pl in land if p['Category'] == 'residential']; pub = [(p, pl) for p, _, pl in land if p['Category'] == 'public_building']
try:
    empty = sum(1 for pl in res if not touched(pl, blds))
    cen = [b.Centroid() for b in blds]; empty_c = sum(1 for pl in res if not touched(pl, cen))
    with_svc = sum(1 for p, pl in pub if touched(pl, svcp)); pub_ok = sum(1 for p, pl in pub if p['pl_number'] in HOODS)
    print('home plots %d | with no building touching: %d (%.1f%%) | with no building centre inside: %d (%.1f%%)' % (len(res), empty, 100 * empty / len(res), empty_c, 100 * empty_c / len(res)))
    print('public plots %d (in the five approved plans: %d) | with a service building on them: %d' % (len(pub), pub_ok, with_svc))
except Exception as ex:
    print('checks skipped:', ex)

built = sum(1 for p, _, _ in rp if str(p['Built']) == '1')
out['n'] = {'bld': [cnt.get('outside_plan', 0), sum(v for k, v in cnt.items() if k != 'outside_plan')], 'plots': nplot,
            'rp': [built, len(rp) - built], 'km': [round(km['hand'] + km['track'], 2), round(km['paved'], 2)], 'svc': len(svc)}
far.sort(); print('buildings matched to the page: %d of %d | half within %.2f m, farthest %.2f m | unmatched on the page: %d' % (len(far), sum(cnt.values()), far[len(far) // 2], far[-1], st.count('9')))
if st.count('9'): raise SystemExit('some buildings were not found again; nothing written')
print('status', cnt, '| roads km', {k: round(v, 1) for k, v in km.items()}, '| planned road plots built/not', out['n']['rp'])
print('hoods', [(h['ok'], (h['n'] or {}).get('en'), h['st'], len(h['r'])) for h in hoods], '| plots', nplot, '| bb', out['bb'])
for h in hoods: h.pop('st')
p = os.path.join(DATA, 'sawa_plan.json')
json.dump(out, io.open(p, 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))
print('written', p, os.path.getsize(p), 'bytes')
