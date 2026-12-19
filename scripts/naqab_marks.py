"""Arrange, for the Naqab map of the front page, what the site already holds about the 16 towns the page names.
Nothing is measured here. Every number is copied from a file that is already in data/:

  direct trips a day to Tel Aviv and to Jerusalem   data/transit_direct.json   (GTFS 17.11.2026, scripts/gtfs_direct.py:
                                                    trips from stops inside the town's limit, trains included)
  the way those trips take                          data/transit_routes.geojson (scripts/gtfs_routes.py)
  industrial land inside the town's limit, dunams   data/industry_stats.json   (the team's ArcGIS layers)
  where the town's name stands, and its names       data/b1945_meta.json       (towns)
  the outline of the Naqab                          data/negev_nafa.geojson

A way is one stored shape of a direct line. A shape is the whole trip from its first stop, so it is cut to start at the
point nearest the town's name and to end where it leaves the Naqab. For a town and a city the shape with the most trips
is used. Be'er Sheva has no shape under its own name in the file: its way is the direct line with the most trips that
passes within 5 km of its name (its limit is about 12 km across). Eilat and Mitzpe Ramon are not among the towns the
page names, so they are not here. Where ways leave the Naqab within 8 km of one another, that is one exit; each exit
carries the cities its ways go to.

usage: python naqab_marks.py <data dir>      writes <data dir>/naqab_marks.json
"""
import io, json, math, os, sys

D = sys.argv[1]
J = lambda f: json.load(io.open(os.path.join(D, f), encoding='utf-8'))

# key in industry_stats / town_profile, name in b1945_meta.towns, id in transit_direct and transit_routes
TOWNS = [('beer sheva', 'Beersheba', "Be'er Sheva"), ('rahat', 'Rahat', 'Rahat'), ('netivot', 'Netivot', 'Netivot'),
         ('ofakim', 'Ofakim', 'Ofakim'), ('dimona', 'Dimona', 'Dimona'), ('arad', 'Arad', 'Arad'),
         ('tel sheva', 'Tel Sheva', 'Tel Sheva'), ('hura', 'Hura', 'Hura'), ('kseifa', 'Kuseife', 'Kseyfe'),
         ('arara negev', "Ar'ara", "Ar'ara Banegev"), ('lakia', 'Lakiya', 'Lakiye'),
         ('shegev shalom', 'Segev Shalom', 'Segev Shalom'), ('yeruham', 'Yeruham', 'Yeroham'),
         ('meytar', 'Meitar', 'Meitar'), ('omer', 'Omer', 'Omer'), ('lehavim', 'Lehavim', 'Lehavim')]


def km(a, b):
    x = math.radians(b[0] - a[0]) * math.cos(math.radians((a[1] + b[1]) / 2))
    y = math.radians(b[1] - a[1])
    return 6371.0 * math.hypot(x, y)


def inside(p, ring):
    x, y, c = p[0], p[1], False
    for i in range(len(ring) - 1):
        (x1, y1), (x2, y2) = ring[i][:2], ring[i + 1][:2]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


meta = {t['en']: t for t in J('b1945_meta.json')['towns']}
ind = {r['key']: r for r in J('industry_stats.json')['rows']}
trips = {r['id']: r for r in J('transit_direct.json')['rows']}
shapes = J('transit_routes.geojson')['features']
ring = J('negev_nafa.geojson')['features'][0]['geometry']['coordinates'][0]

towns, ways = [], []
for key, men, tid in TOWNS:
    m, t = meta[men], trips[tid]
    towns.append({'k': key, 'ar': m['ar'], 'he': m['he'], 'en': m['en'], 'c': m['c'],
                  'ta': t['ta_trips'], 'jm': t['jm_trips'], 'ind': round(ind[key]['ind_dunam'])})
    for d in ('ta', 'jm'):
        n = t[d + '_trips']
        if not n:
            continue
        own = [f for f in shapes if f['properties']['o'] == tid and f['properties']['d'] == d]
        pool = own or [f for f in shapes if f['properties']['d'] == d
                       and min(km(m['c'], q) for q in f['geometry']['coordinates']) <= 5]
        f = max(pool, key=lambda f: f['properties']['n'])
        co = f['geometry']['coordinates']
        i0 = min(range(len(co)), key=lambda i: km(m['c'], co[i]))
        path = [co[i0]]
        for q in co[i0 + 1:]:
            if inside(q, ring):
                path.append(q)
                continue
            a, b = path[-1], q                      # the point where the way leaves the Naqab
            for _ in range(14):
                mid = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]
                a, b = (mid, b) if inside(mid, ring) else (a, mid)
            path.append(a)
            break
        length = sum(km(path[i], path[i + 1]) for i in range(len(path) - 1))
        ways.append({'o': key, 'd': d, 'n': n, 'p': [[round(x, 4), round(y, 4)] for x, y in path]})
        print('%-14s %s  trips %3d  shape of %-12s (%2d trips)  start %.1f km from the name  %5.1f km inside the Naqab  leaves at %.3f,%.3f'
              % (key, d, n, f['properties']['o'], f['properties']['n'], km(m['c'], co[i0]), length, path[-1][0], path[-1][1]))

exits = []
for w in ways:
    e = next((e for e in exits if km(e['c'], w['p'][-1]) <= 8), None)
    if not e:
        e = {'c': w['p'][-1], 'd': [], 'n': 0}
        exits.append(e)
    if w['d'] not in e['d']:
        e['d'] = sorted(e['d'] + [w['d']], reverse=True)          # Tel Aviv first
    e['n'] += w['n']
print('exits:', [(e['c'], e['d'], e['n']) for e in exits])
xs = [t['c'][0] for t in towns] + [w['p'][-1][0] for w in ways]
ys = [t['c'][1] for t in towns] + [w['p'][-1][1] for w in ways]
out = {'note': 'arranged by scripts/naqab_marks.py from transit_direct.json, transit_routes.geojson, industry_stats.json and b1945_meta.json',
       'date': J('transit_direct.json').get('date'), 'bb': [[round(min(xs), 3), round(min(ys), 3)], [round(max(xs), 3), round(max(ys), 3)]],
       'towns': towns, 'ways': ways, 'exits': exits}
with io.open(os.path.join(D, 'naqab_marks.json'), 'w', encoding='utf-8', newline='\n') as f:
    json.dump(out, f, ensure_ascii=False, separators=(',', ':'))
print('towns %d  ways %d  bounds %s  file %d bytes' % (len(towns), len(ways), out['bb'], os.path.getsize(os.path.join(D, 'naqab_marks.json'))))
print('trips, Tel Aviv + Jerusalem:', {t['k']: t['ta'] + t['jm'] for t in towns})
print('industrial land, dunams:', {t['k']: t['ind'] for t in towns})
