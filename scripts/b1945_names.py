"""Translate the British map: names printed on the Survey of Palestine 1:100,000 sheets (1940s; public domain,
tiles via Palestine Open Maps), transcribed by eye from the reading sheets of b1945_tiles.py and rendered in Arabic / Hebrew.

  python -I -X utf8 scripts/b1945_names.py <site_dir> <tile_cache_dir>
  -> data/b1945.geojson        one point per printed name (t: p place, w well / cistern / spring, s sheikh's tomb, b baika,
                               v wadi name, c "Cultivation" note); en = as printed; ar / he = our rendering; sure 0 = to review
     data/b1945/<id>.jpg       crop of the original sheet around each name (the proof shown on click)
     data/official.geojson     recognized locality limits today (towns + locality committees), slim
     data/offmap_pts.json      one point per off-map building (flat ints: (lon-34)*1e5, (lat-30)*1e5)
     data/b1945_meta.json      counts for the three captions + today's village names and whether the name is on the 1940s sheet
     ../b1945_names_review.md  review sheet for the Arabic spellings

Positions: sheet pixel -> web-mercator z13 -> lon/lat; read by eye, good to about 200 m. Names of persons or families
(wells, cairns and cisterns named after an owner) and tribal-area names were left out on purpose; hills (Ras, Rujm, Tuweiyil) too.
Only names south of the 1949 line are listed."""
import sys, os, json, math
from PIL import Image
site, cache = sys.argv[1], sys.argv[2]
D = os.path.join(site, 'data'); Z = 13; N = 256 * 2 ** Z
ORG = {'00': (4886, 3343), '01': (4890, 3343), '02': (4894, 3343), '10': (4886, 3346), '11': (4890, 3346), '12': (4894, 3346), '20': (4886, 3349), '21': (4890, 3349)}
def gpx(sh, gx, gy): x0, y0 = ORG[sh]; return x0 * 256 + gx, y0 * 256 + gy
def ll(X, Y): return round(X / N * 360 - 180, 5), round(math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * Y / N)))), 5)

# (sheet, x, y, type, as printed, Arabic, Hebrew, sure, today's unrecognized village key in dash.json)
L = [
 ('00', 812, 18, 'p', "Kh. Khuweilifa", "خربة خويلفة", "ח'רבת ח'ווילפה", 1, ''),
 ('00', 879, 29, 'w', "Bir al Bustan", "بئر البستان", "ביר אל-בוסתאן", 1, ''),
 ('00', 842, 62, 'p', "Tall Khuweilifa", "تل خويلفة", "תל ח'ווילפה", 1, ''),
 ('00', 867, 127, 'p', "Kh. Umm ar Ramamin", "خربة أم الرمامين", "ח'רבת אום א-רמאמין", 0, ''),
 ('00', 714, 144, 'w', "'Ein Kuhla", "عين كحلة", "עין כוחלה", 1, ''),
 ('00', 179, 189, 'p', "Kh. Umm al Baqar", "خربة أم البقر", "ח'רבת אום אל-בקר", 1, ''),
 ('00', 409, 236, 'p', "Kh. al 'Umari", "خربة العمري", "ח'רבת אל-עומרי", 1, ''),
 ('00', 582, 314, 'w', "Bir al Fukhkhari", "بئر الفخاري", "ביר אל-פוח'ארי", 1, ''),
 ('00', 784, 311, 'p', "Umm Mu'laq", "أم معلق", "אום מועלק", 0, ''),
 ('00', 501, 384, 'p', "Al 'Araqib", "العراقيب", "אל-עראקיב", 1, 'araqib'),
 ('00', 507, 486, 'p', "Kh. Karkur", "خربة كركور", "ח'רבת כרכור", 1, ''),
 ('00', 824, 459, 'p', "Kh. al Leiqiya", "خربة اللقية", "ח'רבת אל-לקיה", 1, ''),
 ('00', 936, 436, 'p', "Kh. ar Ras", "خربة الراس", "ח'רבת א-ראס", 1, ''),
 ('00', 834, 553, 's', "Sh. Salih", "الشيخ صالح", "שייח' סאלח", 1, ''),
 ('00', 902, 619, 'p', "Awejan", "عوجان", "עוג'אן", 1, ''),
 ('00', 379, 635, 'p', "El Muweilih", "المويلح", "אל-מווילח", 1, ''),
 ('00', 519, 631, 'p', "Umm Barghuth", "أم برغوث", "אום ברע'ות'", 1, ''),
 ('00', 257, 686, 'w', "Bir el Muweilih", "بئر المويلح", "ביר אל-מווילח", 1, ''),
 ('01', 455, 322, 'p', "Kh. Umm Sira", "خربة أم سيرة", "ח'רבת אום סירה", 0, ''),
 ('01', 719, 257, 'p', "Kh. 'Attir", "خربة عتير", "ח'רבת עתיר", 1, 'atir'),
 ('01', 769, 274, 'w', "Biyaret 'Attir", "بيارة عتير", "ביארת עתיר", 1, ''),
 ('01', 501, 342, 'p', "Kh. Umm al Heiran", "خربة أم الحيران", "ח'רבת אום אל-חיראן", 1, ''),
 ('01', 92, 553, 'p', "Tell es Saqati", "تل السقاطي", "תל א-סקאטי", 1, ''),
 ('01', 535, 600, 'p', "Kh. el Butm", "خربة البطم", "ח'רבת אל-בוטם", 1, ''),
 ('01', 240, 712, 'p', "Kh. Hura", "خربة حورة", "ח'רבת חורה", 1, ''),
 ('01', 939, 666, 'p', "Kh. Kuhle", "خربة كحلة", "ח'רבת כוחלה", 1, ''),
 ('01', 240, 450, 'v', "Wadi al Khalil", "وادي الخليل", "ואדי אל-ח'ליל", 1, ''),
 ('02', 300, 314, 'p', "Kh. al Qaryatein", "خربة القريتين", "ח'רבת אל-קריתיין", 1, ''),
 ('02', 384, 396, 'p', "Kh. Beiyud", "خربة بيّوض", "ח'רבת ביוד", 0, ''),
 ('02', 471, 442, 'p', "Kh. at Taiyib", "خربة الطيّب", "ח'רבת א-טייב", 0, ''),
 ('02', 74, 604, 'p', "Kh. ed Derejat", "خربة الدريجات", "ח'רבת א-דריג'את", 1, ''),
 ('02', 62, 594, 's', "Sh. Mes'ud", "الشيخ مسعود", "שייח' מסעוד", 1, ''),
 ('02', 470, 667, 'w', "Harabet ez Za'rur", "هرابة الزعرور", "הראבת א-זערור", 1, 'zaarura'),
 ('02', 354, 747, 'p', "Tell 'Urad", "تل عراد", "תל עראד", 1, 'telarad'),
 ('10', 434, 269, 'p', "Beersheba", "بئر السبع", "באר שבע", 1, ''),
 ('10', 179, 24, 'w', "Bir 'Awed", "بئر عوض", "ביר עווד", 0, ''),
 ('10', 239, 42, 'b', "Baiket 'Awed", "بايكة عوض", "באיכת עווד", 0, ''),
 ('10', 459, 82, 'p', "Kh. Khashm Jubeil", "خربة خشم جبيل", "ח'רבת ח'שם ג'וביל", 0, ''),
 ('10', 700, 47, 'p', "Kh. 'Amra", "خربة عمرة", "ח'רבת עמרה", 1, ''),
 ('10', 939, 22, 'p', "Tell Umm Betin", "تل أم بطين", "תל אום בטין", 1, ''),
 ('10', 722, 236, 'p', "Tell es Saba'", "تل السبع", "תל א-סבע", 1, ''),
 ('10', 870, 307, 'p', "Kh. el Waten", "خربة الوطن", "ח'רבת אל-וטן", 1, ''),
 ('10', 909, 429, 'p', "Khashm Zanne", "خشم زنة", "ח'שם זנה", 1, 'khashm'),
 ('10', 614, 322, 'p', "Beit Eshel", "بيت إيشل", "בית אשל", 1, ''),
 ('10', 630, 346, 'p', "Es Sirr", "السرّ", "א-סר", 1, 'sir'),
 ('10', 640, 285, 'v', "Wadi es Saba'", "وادي السبع", "ואדי א-סבע", 1, ''),
 ('10', 740, 470, 'v', "Wadi Shuqeib", "وادي شقيب", "ואדי שוקיב", 1, ''),
 ('11', 174, 14, 'p', "El Qurein", "القرين", "אל-קורין", 1, ''),
 ('11', 552, 46, 'p', "Kh. Sa'wa", "خربة سعوة", "ח'רבת סעוה", 1, ''),
 ('11', 572, 14, 'p', "Tell Sa'wa", "تل سعوة", "תל סעוה", 1, ''),
 ('11', 179, 146, 'p', "Khureibet el Waten", "خريبة الوطن", "ח'ריבת אל-וטן", 1, 'watan'),
 ('11', 452, 186, 'w', "Bir et Turshan", "بئر الطرشان", "ביר א-טרשאן", 1, ''),
 ('11', 736, 152, 'w', "Harabet el Bat", "هرابة الباط", "הראבת אל-באט", 1, ''),
 ('11', 672, 219, 'p', "El Bat", "الباط", "אל-באט", 1, 'bat'),
 ('11', 482, 266, 'p', "El Gharra", "الغرّة", "אל-ע'רה", 1, 'gharra'),
 ('11', 559, 296, 'p', "Kh. el Gharra", "خربة الغرّة", "ח'רבת אל-ע'רה", 1, ''),
 ('11', 517, 372, 'p', "El Buheira", "البحيرة", "אל-בוחירה", 1, ''),
 ('11', 102, 406, 'w', "Bir el Hamam", "بئر الحمام", "ביר אל-חמאם", 1, 'hamam'),
 ('11', 262, 479, 'p', "Zernuq", "الزرنوق", "א-זרנוק", 1, 'zarnug'),
 ('11', 429, 440, 'p', "Kh. el Mishash", "خربة المشاش", "ח'רבת אל-משאש", 1, ''),
 ('11', 419, 461, 'w', "Biyar el Mishash", "بيار المشاش", "ביאר אל-משאש", 1, 'mshash'),
 ('11', 782, 407, 'p', "Tell el Milh", "تل الملح", "תל אל-מלח", 1, 'malah'),
 ('11', 529, 654, 'p', "Es Sudeir", "السدير", "א-סודיר", 1, ''),
 ('11', 289, 659, 'p', "Kh. el Medhbeh", "خربة المذبح", "ח'רבת אל-מד'בח", 1, ''),
 ('11', 600, 440, 'v', "Wadi el Mishash", "وادي المشاش", "ואדי אל-משאש", 1, ''),
 ('12', 7, 152, 'p', "Kh. Kuseife", "خربة كسيفة", "ח'רבת כסייפה", 1, ''),
 ('12', 399, 26, 'p', "Ard Tell 'Urad", "أرض تل عراد", "ארד' תל עראד", 1, ''),
 ('12', 426, 309, 'p', "Kh. Sumra", "خربة سمرة", "ח'רבת סומרה", 1, ''),
 ('12', 562, 471, 'p', "Kh. Ghazza", "خربة غزّة", "ח'רבת ע'זה", 1, ''),
 ('12', 640, 607, 'p', "Kh. Umm Redim", "خربة أم رديم", "ח'רבת אום רדים", 0, ''),
 ('20', 622, 26, 'b', "Baiket Ibn Khudeira", "بايكة ابن خضيرة", "באיכת אבן ח'ודירה", 0, ''),
 ('20', 954, 22, 'p', "Es Sawawin", "السواوين", "א-סוואווין", 1, 'sawawin'),
 ('20', 344, 277, 'w', "Bir Turkiya", "بئر تركية", "ביר תורכיה", 1, ''),
 ('20', 924, 301, 'p', "Esh Shuqeib", "الشقيب", "א-שוקיב", 1, ''),
 ('20', 744, 614, 'w', "Bir el Mishash", "بئر المشاش", "ביר אל-משאש", 1, 'wmshash'),
 ('21', 504, 102, 'p', "Kh. 'Ar'ere", "خربة عرعرة", "ח'רבת ערערה", 1, ''),
 ('21', 527, 124, 'w', "Biyar 'Ar'ere", "بيار عرعرة", "ביאר ערערה", 1, ''),
 ('21', 124, 176, 'p', "Kh. Abu Tulul", "خربة أبو تلول", "ח'רבת אבו תלול", 1, ''),
 ('21', 572, 562, 'p', "Qasr es Sirr", "قصر السر", "קסר א-סר", 1, ''),
 ('21', 939, 554, 'p', "Ras Wad Juraba", "راس وادي جرابة", "ראס ואדי ג'וראבה", 1, ''),
]
# places where the sheet prints "Cultivation" / "Cultivated in patches"
CULT = [('00', 639, 264), ('00', 902, 579), ('00', 534, 707), ('01', 794, 509), ('01', 104, 374), ('02', 304, 514), ('02', 624, 489),
        ('10', 59, 56), ('10', 639, 414), ('10', 364, 639), ('10', 829, 696), ('10', 779, 84),
        ('11', 399, 19), ('11', 169, 94), ('11', 139, 261), ('11', 562, 414), ('11', 272, 532), ('11', 849, 507), ('11', 724, 744),
        ('12', 124, 292), ('12', 439, 242), ('12', 749, 312), ('12', 402, 482), ('20', 49, 7), ('20', 814, 642), ('20', 964, 411),
        ('21', 914, 174), ('21', 699, 424), ('21', 139, 664), ('21', 714, 696)]

# ---------- full mosaic (for the proof crops) ----------
X0, X1, Y0, Y1 = 4886, 4897, 3343, 3351
mos = Image.new('RGB', ((X1 - X0 + 1) * 256, (Y1 - Y0 + 1) * 256), (30, 30, 30))
for x in range(X0, X1 + 1):
    for y in range(Y0, Y1 + 1):
        p = os.path.join(cache, f'{Z}_{x}_{y}.jpg')
        if os.path.exists(p):
            try: mos.paste(Image.open(p).convert('RGB').resize((256, 256)), ((x - X0) * 256, (y - Y0) * 256))
            except Exception: pass
os.makedirs(os.path.join(D, 'b1945'), exist_ok=True)
feats, review = [], []
for i, (sh, gx, gy, t, en, ar, he, sure, v) in enumerate(L):
    X, Y = gpx(sh, gx, gy); lon, lat = ll(X, Y); fid = 'n%02d' % i
    feats.append({'type': 'Feature', 'geometry': {'type': 'Point', 'coordinates': [lon, lat]},
                  'properties': {'id': fid, 't': t, 'en': en, 'ar': ar, 'he': he, 'sure': sure, 'v': v, 'pr': 0 if v else (1 if t == 'p' else 2)}})
    if t != 'v':
        cx, cy = X - X0 * 256, Y - Y0 * 256; w, h = 300, 170
        box = (max(0, cx - w // 2), max(0, cy - h // 2)); box = (min(box[0], mos.size[0] - w), min(box[1], mos.size[1] - h))
        mos.crop((box[0], box[1], box[0] + w, box[1] + h)).save(os.path.join(D, 'b1945', fid + '.jpg'), quality=72)
    review.append((fid, en, ar, he, t, sure, lon, lat))
for i, (sh, gx, gy) in enumerate(CULT):
    lon, lat = ll(*gpx(sh, gx, gy))
    feats.append({'type': 'Feature', 'geometry': {'type': 'Point', 'coordinates': [lon, lat]},
                  'properties': {'id': 'c%02d' % i, 't': 'c', 'en': 'Cultivation', 'ar': 'أرض مزروعة', 'he': 'אדמה מעובדת', 'sure': 1, 'v': '', 'pr': 5}})
json.dump({'type': 'FeatureCollection', 'features': feats}, open(os.path.join(D, 'b1945.geojson'), 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))

# ---------- recognized locality limits today ----------
NPR = {r['key']: r for r in json.load(open(os.path.join(D, 'bedouin_noplan.json'), encoding='utf8'))['rows']}
def slim(g):
    polys = g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]
    out = []
    for poly in polys:
        r = [[round(q[0], 4), round(q[1], 4)] for q in poly[0]]; r = [q for k, q in enumerate(r) if k == 0 or q != r[k - 1]]
        if len(r) >= 4: out.append([r])
    return {'type': 'MultiPolygon', 'coordinates': out}
off = []
def add(g, he, en, key):
    b = NPR.get(key) or NPR.get((key or '').upper())
    off.append({'type': 'Feature', 'geometry': slim(g), 'properties': {'he': (b or {}).get('he') or he, 'en': (b or {}).get('en') or en, 'ar': (b or {}).get('ar'), 'b': 1 if b else 0}})
for f in json.load(open(os.path.join(D, 'muni.geojson'), encoding='utf8'))['features']:
    p = f['properties']
    if p.get('Sug_Muni') in ('עירייה', 'מועצה מקומית'): add(f['geometry'], p.get('Muni_Heb'), p.get('Muni_Eng'), p.get('Muni_Eng'))
for f in json.load(open(os.path.join(D, 'vaadim.geojson'), encoding='utf8'))['features']:
    p = f['properties']; e = (p.get('Vaad_Eng') or '').strip()
    if e and not e.startswith('GENERAL'): add(f['geometry'], p.get('Vaad_Heb'), e.title(), e)
for f in json.load(open(os.path.join(D, 'rahat.geojson'), encoding='utf8'))['features']: add(f['geometry'], 'רהט', 'Rahat', 'Rahat')
json.dump({'type': 'FeatureCollection', 'features': off}, open(os.path.join(D, 'official.geojson'), 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))
def inring(x, y, r):
    c = False; j = len(r) - 1
    for i in range(len(r)):
        if (r[i][1] > y) != (r[j][1] > y) and x < (r[j][0] - r[i][0]) * (y - r[i][1]) / (r[j][1] - r[i][1] + 1e-12) + r[i][0]: c = not c
        j = i
    return c
names = [f for f in feats if f['properties']['t'] in 'pwsb']
inside = sum(1 for f in names if any(inring(*f['geometry']['coordinates'], poly[0]) for o in off for poly in o['geometry']['coordinates']))

# ---------- off-map buildings as points ----------
pts = []
for a in json.load(open(os.path.join(D, 'offmap_buildings.json'), encoding='utf8')):
    xs, ys = [a[2]], [a[3]]; x, y = a[2], a[3]
    for k in range(4, len(a), 2): x += a[k]; y += a[k + 1]; xs.append(x); ys.append(y)
    pts += [round(sum(xs) / len(xs)) - 3400000, round(sum(ys) / len(ys)) - 3000000]
json.dump(pts, open(os.path.join(D, 'offmap_pts.json'), 'w'), separators=(',', ':'))

# ---------- captions + today's village names ----------
att = {v for *_, v in L if v}
dash = json.load(open(os.path.join(D, 'dash.json'), encoding='utf8'))
vil = [{'id': l['id'], 'name': l['name'], 'c': l['c'], 'n': l['n'], 'att': 1 if l['id'][2:] in att else 0}
       for l in dash['localities'] if l['id'].startswith('V:') and not l['id'].endswith('unnamed')]
cnt = {t: sum(1 for f in names if f['properties']['t'] == t) for t in 'pwsb'}
meta = {'names': len(names), 'by': cnt, 'inside': inside, 'homes': len(pts) // 2, 'villages': vil, 'attested': sum(v['att'] for v in vil), 'review': sum(1 for f in names if not f['properties']['sure'])}
json.dump(meta, open(os.path.join(D, 'b1945_meta.json'), 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))

T = {'p': 'مكان', 'w': 'ماء (بئر / هرابة / عين)', 's': 'مقام شيخ', 'b': 'بايكة', 'v': 'وادي'}
with open(os.path.join(site, '..', 'b1945_names_review.md'), 'w', encoding='utf8') as f:
    f.write('# أسماء الخريطة البريطانية — ورقة مراجعة\n\nالمصدر: Survey of Palestine 1:100,000 (الأربعينات). العمود الثاني هو الاسم كما طُبع، والثالث اقتراحي بالعربي.\n'
            '**؟** = غير متأكد من القراءة أو الإملاء. صحّحي في العمود الثالث وابعتيلي، أو احذفي السطر.\n\n| # | كما طُبع | بالعربي | بالعبري | النوع | ؟ |\n|---|---|---|---|---|---|\n')
    for fid, en, ar, he, t, sure, lon, lat in review: f.write(f'| {fid} | {en} | {ar} | {he} | {T[t]} | {"" if sure else "؟"} |\n')
print(json.dumps({k: meta[k] for k in ('names', 'by', 'inside', 'homes', 'attested', 'review')}, ensure_ascii=False), 'official', len(off),
      'sizes KB', {n: os.path.getsize(os.path.join(D, n)) // 1024 for n in ('b1945.geojson', 'official.geojson', 'offmap_pts.json')})
