"""The twelve dashboards of the front page (course exercise 2, due 27.12.2026).

Her decision, 20.12.2026: «اوك لكل طبقة وسكايل من ال3 لها داشبورد» - every scale and every layer in it has a dashboard
(the Naqab 5, the villages 4, Sa'wa 3), and then «سوي كل شي بعدين نشوف المشاكل ونعدل».
One frame for all twelve: the question, the map, a pyramid of the units (people or buildings on one side, the measure on the other),
2-4 measures, the cut by the scale's own gap, a line of proportion per group, and the source and limits of every measure.

Nothing is fetched. Everything comes from files already in data/:
  naqab_marks.json (direct trips, GTFS 17.11.2026), town_profile.json (CBS 2024 population, Ministry of Interior 2024 reports),
  industry_stats.json and parks_stats.json (the team's tables), dash.json and dash_cells.geojson (Microsoft buildings 5/2024 and their
  straight-line distances), safety_points.geojson (the team's police stations), sawa_reach.json and sawa_plan.json (Sa'wa).
The one new calculation is the police: the distance from the centre of every 250 m cell of dash_cells to the nearest of the team's
15 stations, counted by the cell's buildings (her yes to «كل شي», which held it).
The second (26.12.2026, her ask «ضيف الخدمات في القرى الي تبع الاعتراف بها لكن مثل سعوة مش عنجد مع كل الخدمات» and her pick
«شو في جوّا كل قرية»): what stands inside the official limit of each of the 11 recognized villages, counted where it stands, from
official.geojson, transit_stops.geojson, services_points.geojson, safety_points.geojson and parks_actual.geojson.

Writes data/dash12.json.  Run:  python -I scripts/dash12.py
"""
import json, math, os

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, '..', 'data')
J = lambda f: json.load(open(os.path.join(DATA, f), encoding='utf-8'))

dash, nq, tp, ind, pk = J('dash.json'), J('naqab_marks.json'), J('town_profile.json'), J('industry_stats.json'), J('parks_stats.json')
cells, saf, sr, sp, vs = J('dash_cells.geojson'), J('safety_points.geojson'), J('sawa_reach.json'), J('sawa_plan.json'), J('villages_scale.json')
EDGES = dash['edges']
KX, KY = 111320 * math.cos(31.2 * math.pi / 180), 110540
LOC = {l['id']: l for l in dash['localities']}
r1 = lambda x: None if x is None else round(x, 1)


def tri(ar, he, en):
    return {'ar': ar, 'he': he, 'en': en}


def hmed(h):
    """The median of a histogram of distances (bins of 100 m up to 3 km, then 1 km; the last bin is 15 km or more)."""
    n = sum(h)
    if not n:
        return None
    half, c = n / 2, 0
    for i, x in enumerate(h):
        if x and c + x >= half:
            if i >= len(EDGES) - 1:
                return EDGES[-1]
            return EDGES[i] + (EDGES[i + 1] - EDGES[i]) * (half - c) / x
        c += x
    return None


def wmed(pairs):
    """Weighted median of (value, weight)."""
    pairs = sorted(pairs)
    tot = sum(w for _, w in pairs)
    if not tot:
        return None
    c = 0
    for v, w in pairs:
        c += w
        if c >= tot / 2:
            return v
    return pairs[-1][0]


def shr(units, key, val, wkey='s'):
    """The share of a group, weighted (buildings within reach over all buildings)."""
    w = sum(u[wkey] for u in units if val.get(u[key]) is not None)
    return round(sum(u[wkey] * val[u[key]] for u in units if val.get(u[key]) is not None) / w, 1) if w else None


def prop(units, raw, ppl='s'):
    """Her «نسبة وتناسب»: each group's share of the people against its share of the thing."""
    P = sum(u[ppl] for u in units)
    X = sum(raw.get(u['k'], 0) or 0 for u in units)
    out = {}
    for g in 'ab':
        us = [u for u in units if u['g'] == g]
        out[g] = {'p': round(100 * sum(u[ppl] for u in us) / P, 1) if P else None,
                  'x': round(100 * sum(raw.get(u['k'], 0) or 0 for u in us) / X, 1) if X else None}
    return out


# ---------------------------------------------------------------- the police: one new straight line per cell
ST = [f['geometry']['coordinates'] for f in saf['features'] if f['properties']['k'] == 'st']
assert len(ST) == 15, len(ST)


def dist_st(x, y):
    return min(math.hypot((x - a) * KX, (y - b) * KY) for a, b in ST)


POL = {}   # locality id -> [(distance, buildings)]
for f in cells['features']:
    q = f['properties']
    r = f['geometry']['coordinates'][0][:-1]
    x, y = sum(p[0] for p in r) / len(r), sum(p[1] for p in r) / len(r)
    POL.setdefault(q['l'], []).append((dist_st(x, y), q['n']))


def pol_unit(lid):
    a = POL.get(lid, [])
    n = sum(w for _, w in a)
    return (round(100 * sum(w for d, w in a if d <= 2000) / n, 1) if n else None, wmed(a))


def pol_group(lids):
    a = [p for l in lids for p in POL.get(l, [])]
    n = sum(w for _, w in a)
    return (round(100 * sum(w for d, w in a if d <= 2000) / n, 1) if n else None, wmed(a))


# ---------------------------------------------------------------- sources and limits, written once
SRC = {
    'gtfs': tri('وزارة المواصلات، GTFS، ‏17.11.2026', 'משרד התחבורה, GTFS, ‏17.11.2026', 'Ministry of Transport GTFS, 17.11.2026'),
    'bld': tri('المباني: Microsoft (‏5/2024)', 'המבנים: Microsoft (‏5/2024)', 'buildings: Microsoft (5/2024)'),
    'cbs': tri('السكان: دائرة الإحصاء المركزية 2024', 'אוכלוסייה: הלמ״ס 2024', 'population: CBS 2024'),
    'sch': tri('المدارس الابتدائية: وزارة التربية (data.gov.il، ‏11/2026)', 'בתי הספר היסודיים: משרד החינוך (data.gov.il, ‏11/2026)', 'elementary schools: Ministry of Education (data.gov.il, 11/2026)'),
    'pol': tri('محطات الشرطة: حزمة الفريق (‏20.11.2026، 15 محطة)', 'תחנות המשטרה: חבילת הצוות (‏20.11.2026, 15 תחנות)', 'police stations: the team’s package (20.11.2026, 15 stations)'),
    'osm': tri('الحدائق القائمة: OpenStreetMap (‏11/2026)', 'הגנים הקיימים: OpenStreetMap (‏11/2026)', 'existing parks: OpenStreetMap (11/2026)'),
    'pk': tri('جدول الحدائق للفريق (على الورق وعلى الأرض)، ‏11/2026', 'טבלת הגנים של הצוות (על הנייר ובשטח), ‏11/2026', 'the team’s parks table (on paper and on the ground), 11/2026'),
    'ind': tri('طبقات الفريق (ArcGIS): المناطق الصناعية داخل حدود البلدات، ‏11/2026', 'שכבות הצוות (ArcGIS): אזורי התעשייה בתוך גבולות היישובים, ‏11/2026', 'the team’s ArcGIS layers: industrial zones inside the towns’ limits, 11/2026'),
    'out': tri('تعداد 2022 (دائرة الإحصاء المركزية)، طبقة الفريق', 'מפקד 2022 (הלמ״ס), שכבת הצוות', 'CBS census 2022, the team’s layer'),
    'moi': tri('التقارير المالية المدقّقة للسلطات المحلية 2024، وزارة الداخلية (data.gov.il)', 'הדוחות הכספיים המבוקרים של הרשויות 2024, משרד הפנים (data.gov.il)', 'audited financial reports of the local authorities 2024, Ministry of Interior (data.gov.il)'),
    'xplan': tri('مخططات الأحياء المصدّقة (Xplan، ‏19.11.2026)', 'תכניות השכונות המאושרות (Xplan, ‏19.11.2026)', 'the approved neighbourhood plans (Xplan, 19.11.2026)'),
    'col': tri('تصنيف المباني والأحياء: طبقات زميلة في الفريق (‏18.12.2026)', 'סיווג המבנים והשכונות: שכבות של חברת צוות (‏18.12.2026)', 'buildings and neighbourhoods: a team member’s layers (18.12.2026)'),
    'lim': tri('حدود القرى المعترف فيها: اللجان المحلية، iplan (gvulot_retzef، ‏12/2026)', 'גבולות הכפרים המוכרים: הוועדים המקומיים, iplan (gvulot_retzef, ‏12/2026)', 'the recognized villages’ limits: the local committees, iplan (gvulot_retzef, 12/2026)'),
    'sch2': tri('المدارس الابتدائية والثانوية: وزارة التربية (data.gov.il، ‏11/2026)', 'בתי הספר היסודיים והתיכוניים: משרד החינוך (data.gov.il, ‏11/2026)', 'elementary and high schools: Ministry of Education (data.gov.il, 11/2026)'),
    'cli': tri('العيادات: OpenStreetMap (‏14.11.2026)', 'המרפאות: OpenStreetMap (‏14.11.2026)', 'clinics: OpenStreetMap (14.11.2026)'),
    'pol2': tri('محطات الشرطة ونقاطها: حزمة الفريق (‏20.11.2026، 15 محطة و10 نقاط)', 'תחנות המשטרה ונקודותיה: חבילת הצוות (‏20.11.2026, 15 תחנות ו-10 נקודות)', 'police stations and posts: the team’s package (20.11.2026, 15 stations and 10 posts)'),
}
LIM = {
    'line': tri('بخط مستقيم، فالطريق الفعلي أطول.', 'בקו אווירי, כך שהדרך בפועל ארוכה יותר.', 'In a straight line, so the real way is longer.'),
    'bld': tri('المبنى بصمة من صور جوية، مش بالضرورة بيت.', 'מבנה הוא טביעה מתצלום אוויר, לא בהכרח בית.', 'A building is a footprint from aerial imagery, not always a home.'),
    'med': tri('الوسيط من فئات 100 م (وبعد 3 كم فئات 1 كم)، فهو تقريبي.', 'החציון מחושב מקטגוריות של 100 מ׳ (ומעבר ל-3 ק״מ של 1 ק״מ), ולכן הוא בקירוב.', 'The median comes from bins of 100 m (1 km beyond 3 km), so it is approximate.'),
    'trip': tri('العدّ: رحلات تقف بمحطة داخل حدّ البلدة وتصل المدينة بلا تبديل، والقطار محسوب؛ محطة «لهافيم–رهط» داخل حدّ لهافيم. الملف فيه العدد لا التوقيت.',
                'הספירה: נסיעות שעוצרות בתחנה בתוך גבול היישוב ומגיעות לעיר בלי החלפה, כולל רכבת; תחנת «להבים–רהט» בתוך גבול להבים. בקובץ יש מספר, לא שעות.',
                'Counted: trips that call at a stop inside the town’s limit and reach the city without a change, trains included; the Lehavim–Rahat station stands inside Lehavim’s limit. The file holds how many, not when.'),
    'stop': tri('محطة فيها رحلة باليوم على الأقل.', 'תחנה שיש בה לפחות נסיעה אחת ביום.', 'A stop with at least one trip a day.'),
    'pol': tri('حساب من الموقع (‏20.12.2026): من مركز كل مربع 250 م فيه مبانٍ إلى أقرب محطة من 15، بعدد مبانيه؛ أرقام الفريق للمجموعات قد تختلف قليلاً. نقاط الشرطة الصغيرة ما انحسبت.',
               'חישוב של האתר (‏20.12.2026): ממרכז כל ריבוע של 250 מ׳ שיש בו מבנים לתחנה הקרובה מתוך 15, לפי מספר המבנים בו; המספרים של הצוות לקבוצות עשויים להיות שונים מעט. נקודות המשטרה הקטנות לא נספרו.',
               'The site’s own count (20.12.2026): from the centre of every 250 m square with buildings to the nearest of the 15 stations, by its buildings; the team’s group numbers may differ a little. The small police posts are not counted.'),
    'osm': tri('الحدائق من OpenStreetMap، وقد تكون ناقصة في البلدات العربية.', 'הגנים מ-OpenStreetMap, וייתכן שהם חסרים ביישובים הערביים.', 'Parks come from OpenStreetMap and may be missing in Arab towns.'),
    'pk': tri('«على الورق» ما خصّصته المخططات؛ «على الأرض» ما هو قائم.', '«על הנייר» הוא מה שהתכניות ייעדו; «בשטח» הוא מה שקיים.', '“On paper” is what the plans set aside; “on the ground” is what exists.'),
    'indp': tri('لكل 1,000 ساكن حسب جدول الفريق. المرسوم ما يقع داخل حدّ البلدة فقط.', 'לכל 1,000 תושבים לפי טבלת הצוות. נספר רק מה שבתוך גבול היישוב.', 'Per 1,000 residents by the team’s table. Only what lies inside the town’s limit is counted.'),
    'out': tri('حصة العاملين من سكان البلدة الذين يعملون خارجها. سطر المجموعة متوسط موزون بالسكان.', 'שיעור המועסקים מתושבי היישוב שעובדים מחוצה לו. שורת הקבוצה היא ממוצע משוקלל באוכלוסייה.', 'The share of the town’s employed residents who work outside it. The group line is an average weighted by residents.'),
    'arn': tri('أرنونا غير سكنية (أعمال وصناعة ومكاتب) لكل ساكن، بالشيكل.', 'ארנונה שאינה למגורים (עסקים, תעשייה ומשרדים) לתושב, בשקלים.', 'Non-residential property tax (business, industry, offices) per resident, in shekels.'),
    'sawa': tri('الأحياء من مخطط الزميلة (خمسة مصدّقة والسادس قيد الفحص)؛ «خارج المخطط» حسب تصنيفها لكل مبنى.', 'השכונות לפי התכנית שבשכבות של חברת הצוות (חמש מאושרות והשישית בבדיקה); «מחוץ לתכנית» לפי הסיווג שלה לכל מבנה.', 'The neighbourhoods are the team member’s plan (five approved, the sixth in review); “outside the plan” follows her mark on every building.'),
    'plot': tri('القطع من المخططات المصدّقة، كل قطعة في الحي الذي يقع فيه مركزها.', 'המגרשים מהתכניות המאושרות, כל מגרש בשכונה שבה נמצא מרכזו.', 'Plots of the approved plans, each in the neighbourhood that holds its centre.'),
    'vil': tri('القرى: 11 معترف فيها (داخل حدّها) و20 غير معترف فيها باسمها؛ مبنى يأخذ أقرب اسم قرية على بعد 3 كم. خارج القائمة: البيوت حول حدود البلدات والبيوت بلا اسم قرية موثّق.',
               'הכפרים: 11 מוכרים (בתוך גבולם) ו-20 לא מוכרים בשמם; מבנה מקבל את שם הכפר הקרוב עד 3 ק״מ. מחוץ לרשימה: הבתים סביב גבולות העיירות והבתים בלי שם כפר מתועד.',
               'The villages: 11 recognized (inside their limit) and 20 unrecognized by name; a building takes the nearest village name within 3 km. Not listed: the homes around the towns’ limits and the homes with no recorded village name.'),
    'inv': tri('عدّ من الموقع (‏26.12.2026): ما يقف داخل الحدّ الرسمي للقرية فقط، في مكانه لا حسب اسم البلدة في قائمة الوزارة: مدرسة باسم القرية تقف خارج حدّها ما تنعدّ. الحديقة تنعدّ بمركزها.',
               'ספירה של האתר (‏26.12.2026): רק מה שעומד בתוך הגבול הרשמי של הכפר, לפי מקומו ולא לפי שם היישוב ברשימת המשרד: בית ספר על שם הכפר שעומד מחוץ לגבולו לא נספר. גן נספר לפי מרכזו.',
               'The site’s own count (26.12.2026): only what stands inside the village’s official limit, where it stands and not by the locality named in the Ministry’s list: a school under the village’s name that stands outside its limit is not counted. A park counts by its centre.'),
    'osm2': tri('العيادات والحدائق من OpenStreetMap، وفي القرى قد تكون ناقصة، فصفرها أضعف من صفر المحطات والمدارس.',
                'המרפאות והגנים מ-OpenStreetMap, ובכפרים ייתכן שהם חסרים, ולכן האפס שלהם חלש מהאפס של התחנות ובתי הספר.',
                'Clinics and parks come from OpenStreetMap and may be missing in the villages, so their zero is weaker than that of the stops and schools.'),
}


def ind_(id_, name, t, f, vals, grp, src, lim, unit=None, x=None):
    """One measure. t: 'sum' (the group line is her proportion: the group's share of the people against its share of x) or 'avg' (the group's own value)."""
    return {'id': id_, 'n': name, 't': t, 'f': f, 'v': vals, 'g': grp, 'src': [SRC[s] for s in src], 'lim': [LIM[l] for l in lim], **({'u': unit} if unit else {}), **({'x': x} if x else {})}


def avg_g(units, vals):
    return {g: shr([u for u in units if u['g'] == g], 'k', vals) for g in 'ab'}


def hist_g(units, k, lid):
    out = {}
    for g in 'ab':
        h = [0] * len(EDGES)
        for u in units:
            if u['g'] == g:
                for i, x in enumerate(LOC[lid[u['k']]]['hist'][k]):
                    h[i] += x
        m = hmed(h)
        out[g] = round(m) if m is not None else None
    return out


# ================================================================= 1 the Naqab: the 16 towns the page names
TP = {r['key']: r for r in tp['rows']}
IND = {r['key']: r for r in ind['rows']}
PKT = {t['he']: t for t in pk['towns']}
DH = {l['name']['he']: l['id'] for l in dash['localities'] if l['g'] in 'BJ'}
nqu, nlid = [], {}
for t in nq['towns']:
    k = t['k']
    nlid[k] = DH[t['he']]
    nqu.append({'k': k, 'ar': t['ar'], 'he': t['he'], 'en': t['en'], 'g': 'a' if t['g'] == 'arab' else 'b', 'c': t['c'],
                's': TP[k]['pop_cbs_2024'], 'b': LOC[nlid[k]]['n'], 'm': {'he': t['he'], 'en': t['en']}})
assert len(nqu) == 16 and all(t['he'] in PKT for t in nq['towns'])
V = lambda f: {u['k']: f(u) for u in nqu}
at = lambda key: V(lambda u: LOC[nlid[u['k']]]['at'][key])
med = lambda key: V(lambda u: round(hmed(LOC[nlid[u['k']]]['hist'][key])))
NB = [dict(u, s=u['b']) for u in nqu]   # the same towns weighted by their buildings, for shares of buildings
pol = V(lambda u: pol_unit(nlid[u['k']]))
pk_g = V(lambda u: PKT[u['he']]['ground_m2pc'])
pk_p = V(lambda u: PKT[u['he']]['paper_m2pc'])
trips = {c: V(lambda u, c=c: next(t[c] for t in nq['towns'] if t['k'] == u['k'])) for c in ('ta', 'jm', 'bs')}
bs_bar = dict(trips['bs'], **{'beer sheva': None})   # Be'er Sheva is the city itself: no bar, and it is left out of the proportion
NAQ = {
    0: [ind_('ta', tri('رحلات مباشرة لتل أبيب', 'נסיעות ישירות לתל אביב', 'direct trips to Tel Aviv'), 'sum', 'int', trips['ta'], prop(nqu, trips['ta']), ['gtfs', 'cbs'], ['trip'], tri('باليوم', 'ביום', 'a day'), tri('الرحلات', 'הנסיעות', 'trips')),
        ind_('jm', tri('رحلات مباشرة للقدس', 'נסיעות ישירות לירושלים', 'direct trips to Jerusalem'), 'sum', 'int', trips['jm'], prop(nqu, trips['jm']), ['gtfs', 'cbs'], ['trip'], tri('باليوم', 'ביום', 'a day'), tri('الرحلات', 'הנסיעות', 'trips')),
        ind_('bs', tri('رحلات مباشرة لبئر السبع', 'נסיעות ישירות לבאר שבע', 'direct trips to Be’er Sheva'), 'sum', 'int', bs_bar, prop([u for u in nqu if u['k'] != 'beer sheva'], trips['bs']), ['gtfs', 'cbs'], ['trip'], tri('باليوم', 'ביום', 'a day'), tri('الرحلات', 'הנסיעות', 'trips')),
        ind_('bus', tri('مبانٍ على 400 م من محطة', 'מבנים עד 400 מ׳ מתחנה', 'buildings within 400 m of a stop'), 'avg', 'pct', at('bus'), avg_g(NB, at('bus')), ['gtfs', 'bld'], ['line', 'stop', 'bld'])],
    1: [ind_('sch', tri('مبانٍ على 1 كم من مدرسة', 'מבנים עד 1 ק״מ מבית ספר', 'buildings within 1 km of a school'), 'avg', 'pct', at('school'), avg_g(NB, at('school')), ['sch', 'bld'], ['line', 'bld']),
        ind_('schm', tri('المسافة الوسيطة لمدرسة', 'המרחק החציוני לבית ספר', 'median distance to a school'), 'avg', 'm', med('school'), hist_g(nqu, 'school', nlid), ['sch', 'bld'], ['line', 'med'])],
    2: [ind_('pol', tri('مبانٍ على 2 كم من محطة شرطة', 'מבנים עד 2 ק״מ מתחנת משטרה', 'buildings within 2 km of a police station'), 'avg', 'pct', {k: v[0] for k, v in pol.items()},
             {g: pol_group([nlid[u['k']] for u in nqu if u['g'] == g])[0] for g in 'ab'}, ['pol', 'bld'], ['pol', 'line']),
        ind_('polm', tri('المسافة الوسيطة لمحطة شرطة', 'המרחק החציוני לתחנת משטרה', 'median distance to a police station'), 'avg', 'm', {k: round(v[1]) for k, v in pol.items()},
             {g: round(pol_group([nlid[u['k']] for u in nqu if u['g'] == g])[1]) for g in 'ab'}, ['pol', 'bld'], ['pol', 'line'])],
    3: [ind_('pg', tri('م² حديقة لكل ساكن على الأرض', 'מ״ר גן לתושב בשטח', 'm² of park per resident, on the ground'), 'sum', 'dec', pk_g, prop(nqu, V(lambda u: pk_g[u['k']] * u['s'])), ['pk', 'cbs'], ['pk'], x=tri('مساحة الحدائق', 'שטח הגנים', 'park area')),
        ind_('pp', tri('م² حديقة لكل ساكن على الورق', 'מ״ר גן לתושב על הנייר', 'm² of park per resident, on paper'), 'sum', 'dec', pk_p, prop(nqu, V(lambda u: pk_p[u['k']] * u['s'])), ['pk', 'cbs'], ['pk'], x=tri('مساحة الحدائق', 'שטח הגנים', 'park area')),
        ind_('park', tri('مبانٍ على 500 م من حديقة', 'מבנים עד 500 מ׳ מגן', 'buildings within 500 m of a park'), 'avg', 'pct', at('park'), avg_g(NB, at('park')), ['osm', 'bld'], ['line', 'osm'])],
    4: [ind_('ind', tri('دونم صناعة لكل 1,000 ساكن', 'דונם תעשייה ל-1,000 תושבים', 'dunams of industry per 1,000 residents'), 'sum', 'dec', V(lambda u: IND[u['k']]['ind_per1000']),
             prop(nqu, V(lambda u: IND[u['k']]['ind_dunam'])), ['ind'], ['indp'], x=tri('أرض الصناعة', 'שטח התעשייה', 'industrial land')),
        ind_('out', tri('يعملون خارج البلدة', 'עובדים מחוץ ליישוב', 'work outside the town'), 'avg', 'pct', V(lambda u: IND[u['k']]['out_pct']),
             {g: r1(sum(IND[u['k']]['out_pct'] * IND[u['k']]['pop'] for u in nqu if u['g'] == g) / sum(IND[u['k']]['pop'] for u in nqu if u['g'] == g)) for g in 'ab'}, ['out'], ['out']),
        ind_('arn', tri('أرنونا غير سكنية لكل ساكن', 'ארנונה שאינה למגורים לתושב', 'non-residential property tax per resident'), 'sum', 'nis', V(lambda u: round(TP[u['k']]['biz_arnona_pc'])),
             prop(nqu, V(lambda u: TP[u['k']]['arnona_other'])), ['moi', 'cbs'], ['arn'], x=tri('الأرنونا', 'הארנונה', 'the tax'))],
}

# ================================================================= 2 the villages: 11 recognized + 20 unrecognized by name
RV = {r['n']['ar']: r for r in vs['rv']}
vlu, vlid = [], {}
for l in dash['localities']:
    if l['g'] == 'R' or (l['g'] == 'V' and l['id'].startswith('V:') and l['id'] != 'V:unnamed'):
        u = {'k': l['id'], **l['name'], 'g': 'b' if l['g'] == 'R' else 'a', 'c': l['c'], 's': l['n']}
        if l['g'] == 'R':
            u['m'] = {'en': RV[l['name']['ar']]['f']}
        vlu.append(u)
        vlid[l['id']] = l['id']
assert len(vlu) == 31, len(vlu)
VV = lambda f: {u['k']: f(u) for u in vlu}
vat = lambda key: VV(lambda u: LOC[u['k']]['at'][key])
vmed = lambda key: VV(lambda u: round(hmed(LOC[u['k']]['hist'][key])))
vpol = VV(lambda u: pol_unit(u['k']))
VIL = {
    0: [ind_('bus', tri('مبانٍ على 400 م من محطة', 'מבנים עד 400 מ׳ מתחנה', 'buildings within 400 m of a stop'), 'avg', 'pct', vat('bus'), avg_g(vlu, vat('bus')), ['gtfs', 'bld'], ['line', 'stop', 'vil']),
        ind_('busm', tri('المسافة الوسيطة لمحطة', 'המרחק החציוני לתחנה', 'median distance to a stop'), 'avg', 'm', vmed('bus'), hist_g(vlu, 'bus', vlid), ['gtfs', 'bld'], ['line', 'med', 'vil'])],
    1: [ind_('sch', tri('مبانٍ على 1 كم من مدرسة', 'מבנים עד 1 ק״מ מבית ספר', 'buildings within 1 km of a school'), 'avg', 'pct', vat('school'), avg_g(vlu, vat('school')), ['sch', 'bld'], ['line', 'vil']),
        ind_('schm', tri('المسافة الوسيطة لمدرسة', 'המרחק החציוני לבית ספר', 'median distance to a school'), 'avg', 'm', vmed('school'), hist_g(vlu, 'school', vlid), ['sch', 'bld'], ['line', 'med', 'vil'])],
    2: [ind_('pol', tri('مبانٍ على 2 كم من محطة شرطة', 'מבנים עד 2 ק״מ מתחנת משטרה', 'buildings within 2 km of a police station'), 'avg', 'pct', {k: v[0] for k, v in vpol.items()},
             {g: pol_group([u['k'] for u in vlu if u['g'] == g])[0] for g in 'ab'}, ['pol', 'bld'], ['pol', 'line', 'vil']),
        ind_('polm', tri('المسافة الوسيطة لمحطة شرطة', 'המרחק החציוני לתחנת משטרה', 'median distance to a police station'), 'avg', 'm', {k: round(v[1]) for k, v in vpol.items()},
             {g: round(pol_group([u['k'] for u in vlu if u['g'] == g])[1]) for g in 'ab'}, ['pol', 'bld'], ['pol', 'line', 'vil'])],
    3: [ind_('park', tri('مبانٍ على 500 م من حديقة', 'מבנים עד 500 מ׳ מגן', 'buildings within 500 m of a park'), 'avg', 'pct', vat('park'), avg_g(vlu, vat('park')), ['osm', 'bld'], ['line', 'osm', 'vil']),
        ind_('parkm', tri('المسافة الوسيطة لحديقة', 'המרחק החציוני לגן', 'median distance to a park'), 'avg', 'm', vmed('park'), hist_g(vlu, 'park', vlid), ['osm', 'bld'], ['line', 'med', 'vil'])],
}

# ================================================================= 3 Sa'wa: the colleague's neighbourhoods, and the buildings outside the plan
XR = lambda x, y: (sr['o'][0] + x / sr['k'], sr['o'][1] + y / sr['k'])
XP = lambda x, y: (sp['o'][0] + x / sp['k'], sp['o'][1] + y / sp['k'])


def inside(pt, ring):
    x, y, c = pt[0], pt[1], False
    for i in range(len(ring)):
        x1, y1 = ring[i]
        x2, y2 = ring[i - 1]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


HOODS = []
for i, h in enumerate(sp['hoods']):
    polys = [[[XP(r[j], r[j + 1]) for j in range(0, len(r), 2)] for r in poly] for poly in h['r']]
    HOODS.append({'i': i, 'ok': h['ok'], 'n': h['n'], 'polys': polys, 'l': XP(*h['l'])})


def hood_of(pt):
    for h in HOODS:
        for poly in h['polys']:
            if inside(pt, poly[0]) and not any(inside(pt, hole) for hole in poly[1:]):
                return h['i']
    return None


REVIEW = tri('المخطط قيد الفحص', 'התכנית שבבדיקה', 'the plan in review')
OUTW = tri('خارج المخطط', 'מחוץ לתכנית', 'outside the plan')
bu = []   # the unit of every building: 'out', or the neighbourhood's index; 'in' when inside a plan but in none of the six
for i, c in enumerate(sr['c']):
    if sp['st'][i] == '0':
        bu.append('out')
    else:
        h = hood_of(XR(*c))
        bu.append(str(h) if h is not None else 'in')
swu = []
for h in HOODS:
    n = sum(1 for b in bu if b == str(h['i']))
    if n:
        swu.append({'k': str(h['i']), **(h['n'] or REVIEW), 'g': 'b', 'c': [round(h['l'][0], 5), round(h['l'][1], 5)], 's': n, 'm': {'hood': h['i']}})
n_in = bu.count('in')
if n_in:
    swu.append({'k': 'in', **tri('داخل مخططات أخرى', 'בתוך תכניות אחרות', 'inside other plans'), 'g': 'b', 'c': None, 's': n_in})
outs = [XR(*sr['c'][i]) for i, b in enumerate(bu) if b == 'out']
swu.append({'k': 'out', **OUTW, 'g': 'a', 'c': None, 's': len(outs), 'm': {'out': 1}})   # spread over the village: it is lit by its buildings, not by a point
UK = [u['k'] for u in swu]


def sw_share(m, thr):
    out = {}
    for k in UK:
        ix = [i for i, b in enumerate(bu) if b == k]
        out[k] = round(100 * sum(1 for i in ix if sr['d'][i][m] < thr) / len(ix), 1)
    return out


def sw_med(m):
    return {k: round(wmed([(sr['d'][i][m], 1) for i, b in enumerate(bu) if b == k])) for k in UK}


def sw_g(fn):
    return {g: fn([i for i, b in enumerate(bu) if (b == 'out') == (g == 'a')]) for g in 'ab'}


TRIPS = [s[2] for s in sr['stops']]
sw_tr = {k: round(wmed([(TRIPS[sr['n'][i][0]], 1) for i, b in enumerate(bu) if b == k])) for k in UK}
# the plots of the approved plans (data/sawa_plots.geojson, counted by plot as the page's sentence counts them: a plot in two parts is one plot),
# each in the neighbourhood that holds the centre of its largest part
pl = {k: {'public': 0, 'public0': 0, 'open': 0} for k in UK}
for f in J('sawa_plots.geojson')['features']:
    p = f['properties']
    if p['c'] not in ('open', 'public'):
        continue
    g = f['geometry']
    parts = g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]
    r = max((q[0] for q in parts), key=len)[:-1]
    h = hood_of((sum(q[0] for q in r) / len(r), sum(q[1] for q in r) / len(r)))
    k = str(h) if h is not None else 'in'
    if k not in pl:
        pl[k] = {'public': 0, 'public0': 0, 'open': 0}
    pl[k][p['c']] += 1
    if p['c'] == 'public' and p['b'] == 0:
        pl[k]['public0'] += 1
for k in pl:
    if k == 'out':
        pl[k] = {'public': None, 'public0': None, 'open': None}
PLV = lambda c: {k: pl[k][c] for k in UK}
SWB = {u['k']: u['s'] for u in swu}
SAWA = {
    0: [ind_('bus', tri('مبانٍ على 400 م من محطة', 'מבנים עד 400 מ׳ מתחנה', 'buildings within 400 m of a stop'), 'avg', 'pct', sw_share(0, 400),
             sw_g(lambda ix: round(100 * sum(1 for i in ix if sr['d'][i][0] < 400) / len(ix), 1)), ['gtfs', 'bld', 'col'], ['line', 'stop', 'sawa']),
        ind_('busm', tri('المسافة الوسيطة لمحطة', 'המרחק החציוני לתחנה', 'median distance to a stop'), 'avg', 'm', sw_med(0),
             sw_g(lambda ix: round(wmed([(sr['d'][i][0], 1) for i in ix]))), ['gtfs', 'bld', 'col'], ['line', 'sawa']),
        ind_('trip', tri('رحلات باليوم بأقرب محطة', 'נסיעות ביום בתחנה הקרובה', 'trips a day at the nearest stop'), 'avg', 'int', sw_tr,
             sw_g(lambda ix: round(wmed([(TRIPS[sr['n'][i][0]], 1) for i in ix]))), ['gtfs', 'col'], ['sawa'])],
    1: [ind_('sch', tri('مبانٍ على 1 كم من مدرسة', 'מבנים עד 1 ק״מ מבית ספר', 'buildings within 1 km of a school'), 'avg', 'pct', sw_share(1, 1000),
             sw_g(lambda ix: round(100 * sum(1 for i in ix if sr['d'][i][1] < 1000) / len(ix), 1)), ['sch', 'bld', 'col'], ['line', 'sawa']),
        ind_('schm', tri('المسافة الوسيطة لمدرسة', 'המרחק החציוני לבית ספר', 'median distance to a school'), 'avg', 'm', sw_med(1),
             sw_g(lambda ix: round(wmed([(sr['d'][i][1], 1) for i in ix]))), ['sch', 'bld', 'col'], ['line', 'sawa']),
        ind_('pub', tri('قطع مبانٍ عامة على الورق', 'מגרשים למבני ציבור על הנייר', 'plots for public buildings, on paper'), 'sum', 'int', PLV('public'),
             prop(swu, {k: (pl[k]['public'] or 0) for k in UK}), ['xplan', 'col'], ['plot', 'sawa'], x=tri('القطع', 'המגרשים', 'plots')),
        ind_('pub0', tri('منها بلا مبنى', 'מהם בלי מבנה', 'of them with no building'), 'sum', 'int', PLV('public0'),
             prop(swu, {k: (pl[k]['public0'] or 0) for k in UK}), ['xplan', 'bld', 'col'], ['plot', 'sawa'], x=tri('القطع', 'המגרשים', 'plots'))],
    3: [ind_('park', tri('مبانٍ على 500 م من حديقة', 'מבנים עד 500 מ׳ מגן', 'buildings within 500 m of a park'), 'avg', 'pct', sw_share(2, 500),
             sw_g(lambda ix: round(100 * sum(1 for i in ix if sr['d'][i][2] < 500) / len(ix), 1)), ['osm', 'bld', 'col'], ['line', 'osm', 'sawa']),
        ind_('parkm', tri('المسافة الوسيطة لحديقة', 'המרחק החציוני לגן', 'median distance to a park'), 'avg', 'm', sw_med(2),
             sw_g(lambda ix: round(wmed([(sr['d'][i][2], 1) for i in ix]))), ['osm', 'bld', 'col'], ['line', 'sawa']),
        ind_('open', tri('قطع مساحة مفتوحة على الورق', 'מגרשי שצ״פ על הנייר', 'open-space plots, on paper'), 'sum', 'int', PLV('open'),
             prop(swu, {k: (pl[k]['open'] or 0) for k in UK}), ['xplan', 'col'], ['plot', 'sawa'], x=tri('القطع', 'המגרשים', 'plots'))],
}
# ================================================================= the villages: what stands inside each recognized village's limit (26.12.2026)
# Her ask: «ضيف الخدمات في القرى الي تبع الاعتراف بها لكن مثل سعوة مش عنجد مع كل الخدمات», and her pick «شو في جوّا كل قرية»: the stops,
# schools, clinics, police and parks that stand inside the official limit of each of the 11, counted where they stand. One more measure in every
# layer of the villages; the page draws it as one row a village, every one of them in its own mark, and a 0 where there is none.
LIMV = {f['properties']['en']: f['geometry'] for f in J('official.geojson')['features'] if f['properties']['k'] == 'v'}


def in_lim(pt, g, bb):
    if not (bb[0] <= pt[0] <= bb[2] and bb[1] <= pt[1] <= bb[3]):
        return False
    return any(inside(pt, p[0]) and not any(inside(pt, h) for h in p[1:]) for p in (g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]))


def ring_mid(r):   # the centre of a park: the area centroid of its outer ring
    a = cx = cy = 0.0
    for i in range(len(r) - 1):
        k = r[i][0] * r[i + 1][1] - r[i + 1][0] * r[i][1]
        a, cx, cy = a + k, cx + (r[i][0] + r[i + 1][0]) * k, cy + (r[i][1] + r[i + 1][1]) * k
    return (cx / (3 * a), cy / (3 * a)) if abs(a) > 1e-14 else (sum(q[0] for q in r) / len(r), sum(q[1] for q in r) / len(r))


PT = lambda f: [(x['geometry']['coordinates'], x['properties']) for x in J(f)['features']]
i_stop, i_svc, i_saf = PT('transit_stops.geojson'), PT('services_points.geojson'), PT('safety_points.geojson')
i_park = [ring_mid(x['geometry']['coordinates'][0] if x['geometry']['type'] == 'Polygon' else x['geometry']['coordinates'][0][0]) for x in J('parks_actual.geojson')['features']]
inv_c, inv_h = {}, {}
for u in vlu:
    if u['g'] == 'b':
        g = LIMV[u['m']['en']]
        xy = [q for p in (g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]) for q in p[0]]
        bb = (min(q[0] for q in xy), min(q[1] for q in xy), max(q[0] for q in xy), max(q[1] for q in xy))
        sv = [p for c, p in i_svc if in_lim(c, g, bb)]
        inv_c[u['k']] = [sum(1 for c, p in i_stop if in_lim(c, g, bb)), sum(1 for p in sv if p['k'] in ('e', 'h')), sum(1 for p in sv if p['k'] == 'c'),
                         sum(1 for c, p in i_saf if p['k'] in ('st', 'pt') and in_lim(c, g, bb)), sum(1 for c in i_park if in_lim(c, g, bb))]
        inv_h[u['k']] = sum(1 for p in sv if p['k'] == 'h')
assert len(inv_c) == 11, len(inv_c)
INV = {'id': 'inv', 't': 'inv', 'f': 'int',
       'n': tri('الخدمات داخل حدّ القرية', 'השירותים בתוך גבול הכפר', 'the services inside the village’s limit'),
       'q': tri('هل في القرى المعترف فيها كل الخدمات؟', 'האם יש בכפרים המוכרים את כל השירותים?', 'Do the recognized villages have all the services?'),
       'k': ['bus', 'sch', 'cli', 'pol', 'park'],
       'kn': [tri('محطات', 'תחנות', 'stops'), tri('مدارس', 'בתי ספר', 'schools'), tri('عيادات', 'מרפאות', 'clinics'), tri('شرطة', 'משטרה', 'police'), tri('حدائق', 'גנים', 'parks')],
       'w': tri('من 11 قرية معترف فيها تتوفّر فيها الخدمات الخمس', 'כפרים מוכרים מתוך 11 עם כל חמשת השירותים', 'of the 11 recognized villages have all five services'),   # the warning light
       'has': tri('قرى فيها:', 'כפרים שיש בהם:', 'villages with:'), 'hs': tri('منها ثانوية', 'מהם תיכון', 'high schools among them'),
       'v': {k: sum(1 for n in c if n) for k, c in inv_c.items()}, 'c': inv_c, 'h': inv_h,
       'g': {'b': {'all': sum(1 for c in inv_c.values() if all(c)), 'n': len(inv_c), 'has': [sum(1 for c in inv_c.values() if c[i]) for i in range(5)]}},
       'src': [SRC[x] for x in ('lim', 'gtfs', 'sch2', 'cli', 'pol2', 'osm')], 'lim': [LIM[x] for x in ('inv', 'stop', 'osm2')]}
for L_ in VIL.values():
    L_.append(INV)

# the neighbourhoods drawn for the map (to light the one chosen), and every building's unit, in the order of sawa_reach.json
hood_geo = [{'i': h['i'], 'p': [[[[round(x, 5), round(y, 5)] for x, y in ring] for ring in poly] for poly in h['polys']]} for h in HOODS]
CODE = {k: chr(97 + i) for i, k in enumerate(UK)}   # a, b, c ... one letter per unit
bu_s = ''.join(CODE[b] if b in CODE else '-' for b in bu)

# ---------------------------------------------------------------- the frame on top of every dashboard (26.12.2026)
# Her research question, her words: «سؤال بحثنا هو اين لا يوجد خدمات والفجوة». Each scale opens on one tile a layer (the layer's first
# measure: the group read first, against the other group, or against its own share of the people for a 'sum'), and one warning line.
# What each tile's big number counts, in a few words (the slide on peer review asks that units be understood at once):
TU = {
    'ta': tri('من الرحلات المباشرة لتل أبيب', 'מהנסיעות הישירות לתל אביב', 'of the direct trips to Tel Aviv'),
    'bus': tri('مبانٍ على 400 م', 'מבנים עד 400 מ׳', 'buildings within 400 m'),
    'sch': tri('مبانٍ على 1 كم', 'מבנים עד 1 ק״מ', 'buildings within 1 km'),
    'pol': tri('مبانٍ على 2 كم', 'מבנים עד 2 ק״מ', 'buildings within 2 km'),
    'park': tri('مبانٍ على 500 م', 'מבנים עד 500 מ׳', 'buildings within 500 m'),
    'pg': tri('من مساحة الحدائق على الأرض', 'משטח הגנים בשטח', 'of the park area on the ground'),
    'ind': tri('من أرض الصناعة', 'משטח התעשייה', 'of the industrial land'),
}
for L_ in (NAQ, VIL, SAWA):
    for ms in L_.values():
        if ms and ms[0]['id'] in TU:
            ms[0]['tu'] = TU[ms[0]['id']]
assert all(ms[0].get('tu') for L_ in (NAQ, VIL, SAWA) for ms in L_.values()), 'a tile without its unit'


def vsum(ms, ids, units, g=None):
    """The sum of a measure's own values over a group (both groups when g is None)."""
    return sum((m['v'].get(u['k']) or 0) for m in ms if m['id'] in ids for u in units if g is None or u['g'] == g)


# the warning light of each scale (the deck's car: a measure against a threshold, and a light when something is out of bounds)
W0 = {'k': 0, 'id': 'ta', 'v': vsum(NAQ[0], ('ta', 'jm'), nqu, 'a'),   # her clearest gap (19.12): no direct bus from the seven towns
      'w': tri('رحلات مباشرة باليوم من البلدات البدوية السبع إلى تل أبيب أو القدس', 'נסיעות ישירות ביום משבעת היישובים הבדואים לתל אביב או לירושלים',
               'direct trips a day from the seven Bedouin towns to Tel Aviv or Jerusalem')}
W1 = {'k': None, 'id': 'inv', 'v': INV['g']['b']['all'], 'w': INV['w']}   # in every layer of the villages
n_pub, n_pub0 = vsum(SAWA[1], ('pub',), swu), vsum(SAWA[1], ('pub0',), swu)   # her frame for Sa'wa (19.12): the plan against what stands
W2 = {'k': 1, 'id': 'pub0', 'v': n_pub0,
      'w': tri(f'من {n_pub} قطعة مبانٍ عامة في المخطط بلا مبنى', f'מתוך {n_pub} מגרשי מבני ציבור בתכנית ללא מבנה', f'of the plan’s {n_pub} public-building plots have no building'),
      't': tri('قطع مبانٍ عامة في المخطط بلا مبنى', 'מגרשי מבני ציבור בתכנית ללא מבנה', 'public-building plots in the plan with no building')}
assert W0['v'] == 0 and n_pub > n_pub0 > 0, (W0['v'], n_pub, n_pub0)
print('warnings: direct trips from the seven', W0['v'], '| villages with all five', W1['v'], '| Sa\'wa empty public plots', n_pub0, 'of', n_pub)

out = {
    'date': '2026-12-26',
    'note': 'The twelve dashboards (exercise 2). scripts/dash12.py arranges them from files already in data/; the new counts are the police distance (20.12) and what stands inside the 11 recognized limits (26.12; see the script). Each scale also carries a unit for each tile (tu) and one warning line (w), 26.12.',
    's': [
        {'ppl': tri('السكان', 'תושבים', 'residents'), 'units': nqu, 'L': NAQ, 'w': W0},
        {'ppl': tri('المباني', 'מבנים', 'buildings'), 'units': vlu, 'L': VIL, 'w': W1},
        {'ppl': tri('المباني', 'מבנים', 'buildings'), 'units': swu, 'L': SAWA, 'w': W2, 'hoods': hood_geo, 'bu': bu_s, 'code': CODE},
    ],
}
json.dump(out, open(os.path.join(DATA, 'dash12.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))

# ---------------------------------------------------------------- checks printed, not written
print('naqab towns', len(nqu), 'map', {u['k']: nlid[u['k']] for u in nqu})
print('the seven: share of residents', prop(nqu, trips['ta'])['a']['p'], '| direct trips TA a/b', prop(nqu, trips['ta']), 'JM', prop(nqu, trips['jm']))
print('police B group (team: 34.7% within 2 km, median 2872 m):', pol_group([nlid[u['k']] for u in nqu if u['g'] == 'a']))
print('police V_u (team unrecognized):', J('safety_stats.json')['groups']['unrecognized'].get('station_pct_le2km'), J('safety_stats.json')['groups']['unrecognized'].get('station_median_m'),
      '| mine, 20 named:', pol_group([u['k'] for u in vlu if u['g'] == 'a']))
print('villages', len(vlu), 'recognized', sum(u['g'] == 'b' for u in vlu))
print('inside the 11 limits [stops, schools, clinics, police, parks]:', {u['ar']: inv_c[u['k']] for u in vlu if u['g'] == 'b'}, '| high schools', inv_h, '| group', INV['g']['b'])
print('sawa units', [(u['k'], u['ar'], u['s']) for u in swu], '| in other plans', n_in, '| outside', len(outs))
print('sawa plots per unit', pl)
print('sawa bus within 400 (page: 24.6% of all):', round(100 * sum(1 for x in sr['d'] if x[0] < 400) / len(sr['d']), 1))
print('size', os.path.getsize(os.path.join(DATA, 'dash12.json')))
