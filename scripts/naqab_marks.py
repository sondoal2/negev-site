"""Arrange, for the Naqab map of the front page, what the site already holds about the 16 towns the page names.
Nothing is measured here. Every number is copied from a file that is already in data/:

  direct trips a day to Tel Aviv, to Jerusalem      data/transit_direct.json   (GTFS 17.11.2026, scripts/gtfs_direct.py:
  and to Be'er Sheva, and the town's group          trips from stops inside the town's limit, trains included)
  the way those trips take                          data/transit_routes.geojson (scripts/gtfs_routes.py)
  industrial land inside the town's limit, dunams   data/industry_stats.json   (the team's ArcGIS layers)
  where the town's name stands, and its names       data/b1945_meta.json       (towns)
  the limit of Tel Aviv-Yafo                        data/national_localities.geojson

A way is one stored shape of a direct line. A shape is the whole trip from its first stop, so it is cut to start at the
point nearest the town's name; it runs on to the city. For a town and a city the shape with the most trips is used.
Be'er Sheva has no shape under its own name in the file: its way is the direct line with the most trips that passes
within 5 km of its name (its limit is about 12 km across). Eilat and Mitzpe Ramon are not among the towns the page
names, so they are not here.

The two cities: Tel Aviv-Yafo has its limit in national_localities.geojson. The piece that file holds under the name
Jerusalem is 4.9 km2 (the city is about 125), so it is not used: Jerusalem is only the point where its ways end.
The routes file holds no way for a town's trips to Be'er Sheva, only how many there are.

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


R4 = lambda p: [round(p[0], 4), round(p[1], 4)]
meta = {t['en']: t for t in J('b1945_meta.json')['towns']}
ind = {r['key']: r for r in J('industry_stats.json')['rows']}
trips = {r['id']: r for r in J('transit_direct.json')['rows']}
shapes = J('transit_routes.geojson')['features']

towns, ways = [], []
for key, men, tid in TOWNS:
    m, t = meta[men], trips[tid]
    towns.append({'k': key, 'ar': m['ar'], 'he': m['he'], 'en': m['en'], 'c': m['c'], 'g': t['grp'],
                  'ta': t['ta_trips'], 'jm': t['jm_trips'], 'bs': t['bs_trips'], 'ind': round(ind[key]['ind_dunam'])})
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
        path = co[i0:]
        length = sum(km(path[i], path[i + 1]) for i in range(len(path) - 1))
        ways.append({'o': key, 'd': d, 'n': n, 'p': [R4(q) for q in path]})
        print('%-14s %s  trips %3d  shape of %-12s (%2d trips)  start %.1f km from the name  %5.1f km to the city  ends at %.3f,%.3f'
              % (key, d, n, f['properties']['o'], f['properties']['n'], km(m['c'], co[i0]), length, path[-1][0], path[-1][1]))

# the two cities: a limit where the site holds a true one, and the point their names stand at
ta = next(f for f in J('national_localities.geojson')['features'] if f['properties']['en'] == 'Tel Aviv - Yafo')
g = ta['geometry']
ring = [R4(q) for q in (g['coordinates'][0][0] if g['type'] == 'MultiPolygon' else g['coordinates'][0])]
ends = [tuple(w['p'][-1]) for w in ways if w['d'] == 'jm']
jm_end = max(set(ends), key=ends.count)
cities = [{'k': 'ta', 'c': [round(sum(q[0] for q in ring) / len(ring), 4), max(q[1] for q in ring)], 'ring': ring},
          {'k': 'jm', 'c': list(jm_end)}]

xs = [t['c'][0] for t in towns]
ys = [t['c'][1] for t in towns]
ax = xs + [q[0] for w in ways for q in w['p']] + [q[0] for q in ring]
ay = ys + [q[1] for w in ways for q in w['p']] + [q[1] for q in ring]
out = {'note': 'arranged by scripts/naqab_marks.py from transit_direct.json, transit_routes.geojson, industry_stats.json, b1945_meta.json and national_localities.geojson',
       'date': J('transit_direct.json').get('date'),
       'bb': [[round(min(xs), 3), round(min(ys), 3)], [round(max(xs), 3), round(max(ys), 3)]],      # the towns' names
       'bt': [[round(min(ax), 3), round(min(ay), 3)], [round(max(ax), 3), round(max(ay), 3)]],      # with the ways and the cities
       'towns': towns, 'ways': ways, 'cities': cities}
with io.open(os.path.join(D, 'naqab_marks.json'), 'w', encoding='utf-8', newline='\n') as f:
    json.dump(out, f, ensure_ascii=False, separators=(',', ':'))
print('towns %d  ways %d  names %s  with ways and cities %s  file %d bytes' % (len(towns), len(ways), out['bb'], out['bt'], os.path.getsize(os.path.join(D, 'naqab_marks.json'))))
print('Tel Aviv limit: %d points; Jerusalem: its ways end at %s' % (len(ring), list(jm_end)))
print('trips, Tel Aviv + Jerusalem:', {t['k']: t['ta'] + t['jm'] for t in towns})
print('trips to Be\'er Sheva:', {t['k']: t['bs'] for t in towns})
print('group:', {t['k']: t['g'] for t in towns})
