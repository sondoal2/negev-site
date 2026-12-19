"""The Naqab drawn as a network (front page, scale 1): one stitch for every Bedouin town and village that has a name,
and a thread from it to Be'er Sheva. Writes data/net.json from files that are already in data/ (nothing is downloaded).

  python net_threads.py <data_dir>

Every place takes one of three states, by one rule:

  k = 't'  a thread.  The place has direct trips to Be'er Sheva on the sampled weekday (transit_direct.json:
           Ministry of Transport GTFS, trips that pass a stop inside the place's limit and reach Be'er Sheva with no transfer).
             trips = those trips that day. A lower bound: a stop just outside the limit is not counted.
             min   = the fastest of them, in minutes.
             share = % of the place's buildings within 400 m of a served bus stop, straight line (dash.json, at.bus).
             reach = trips x share / 100: an estimate of the direct buses a day that a home of the place can walk to.
           On the map the width of the thread is `reach` and every pulse on it is one of `trips`.

  k = 'u'  no thread.  Fewer than 1% of the place's buildings stand within 400 m of any served stop (dash.json).
           No bus can be walked to, wherever it goes.

  k = 'q'  not computed yet.  Buildings stand near a stop, but there is no figure for direct trips:
           - an unrecognized village has no limit for transit_direct.json to count stops in;
           - for Abu Tlul and Kohle the file's zero is an effect of the limit's line, not a finding: served stops named after
             the village stand 120-250 m from its homes, outside the polygon (near.py, 19.12.2026).
           These need the GTFS feed itself: direct trips from the stops within 400 m of the homes, the same rule for every place.

Left out of the drawing: the 17 groups 'around a town, beyond the blue line' (they walk to their town's stops) and the clusters
with no documented name (10,161 buildings), which are not one place.
"""
import json, io, os, sys

D = sys.argv[1]
J = lambda f: json.load(io.open(os.path.join(D, f), encoding='utf-8'))
dash, direct, meta = J('dash.json'), J('transit_direct.json'), J('b1945_meta.json')
rows = {r['id'].upper(): r for r in direct['rows'] if r['grp'] == 'arab'}

# the end of every thread: the arrivals platform of Be'er Sheva's central bus station, as the GTFS stops file places it
hub = max((f for f in J('transit_stops.geojson')['features'] if (f['properties'].get('nm') or '').startswith('ת.מרכזית באר שבע')),
          key=lambda f: f['properties']['t'])
town = next(t for t in meta['towns'] if t['en'] == 'Beersheba')

places = []
for l in dash['localities']:
    g, key = l['id'].split(':', 1)
    if l['g'] not in ('B', 'R', 'V') or g == 'E' or l['id'] == 'V:unnamed':
        continue
    row, share = rows.get(key.upper()), l['at']['bus']
    if l['g'] != 'V' and row is None:
        raise SystemExit('no row in transit_direct.json for ' + l['id'])
    p = {'id': l['id'], 'g': l['g'], 'name': l['name'], 'c': l['c'], 'n': l['n'], 'share': share}
    if row and row['bs_trips'] > 0:
        p.update(k='t', trips=row['bs_trips'], min=row['bs_min'], reach=round(row['bs_trips'] * share / 100, 1))
    elif share < 1:
        p['k'] = 'u'
    else:
        p['k'] = 'q'
    places.append(p)

places.sort(key=lambda p: -p['c'][1])          # the order a hand sews them: from the north down
for i, p in enumerate(places):
    p['o'] = i
cnt = lambda k: sum(1 for p in places if p['k'] == k)
out = {
    'date': direct['date'],
    'source': 'Direct trips: ' + direct['source'] + ' (transit_direct.json). Share of buildings within 400 m of a served stop: dash.json (at.bus).',
    'hub': {'c': [round(x, 5) for x in hub['geometry']['coordinates']], 'name': {k: town[k] for k in ('ar', 'he', 'en')}},
    'sum': {'t': cnt('t'), 'u': cnt('u'), 'q': cnt('q'), 'u_n': sum(p['n'] for p in places if p['k'] == 'u')},
    'places': places,
}
json.dump(out, io.open(os.path.join(D, 'net.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, separators=(',', ':'))
print(out['sum'], 'hub', out['hub'])
for p in places:
    print(p['o'], p['k'], p['g'], p['name']['en'], p['n'], p['share'], p.get('trips'), p.get('min'), p.get('reach'))
