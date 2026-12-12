"""The names on the British map: read off the Survey of Palestine 1:100,000 sheets (1940s; public domain, tiles via
Palestine Open Maps), checked twice against crops of the sheet, written in Arabic / Hebrew, and compared with today's map.

  python -I -X utf8 scripts/b1945_names.py <site_dir> <tile_cache_dir> <osm_names.json written by names_today.py>
  -> data/b1945.geojson        one point per printed name (t: p place, w well / cistern / spring, s sheikh's tomb, v wadi,
                               c "Cultivation" note). en = as printed; ar / he = our spelling; ok = how far our Arabic spelling
                               is checked (2 agrees with the spelling in use today, 1 read off the sheet, 0 a letter is in doubt);
                               now / now_ar / now_en = the name OpenStreetMap gives the same feature today;
                               nc = a the same name (also in its Hebrew form), b another form (the specific part changed,
                               distorted or replaced); note / note_he / note_en = a remark, in the language of the page
     data/b1945/<id>.jpg       crop of the original sheet around each name (z14 where the server has it), shown on click
     data/official.geojson     recognized locality limits today (towns + locality committees), slim
     data/offmap_pts.json      one point per off-map building (flat ints: (lon-34)*1e5, (lat-30)*1e5)
     data/b1945_meta.json      counts for the three captions, today's village names (is the name on the 1940s sheet?), town anchors
     names.html                the names table: crop, as printed, our spelling, today's map, check
     ../b1945_names_review.md  the same table as an editable sheet (rewritten only while nobody has edited it by hand)

Positions: sheet pixel -> web-mercator z13 -> lon/lat; read by eye, good to about 500 m. Left out on purpose: names of persons
or families (wells and storehouses named after an owner; Dr. Nasasra's caution), tribal-area names, peak names (Ras, Rujm,
Tuweiyil), and names north of the 1949 line."""
import sys, os, json, math, urllib.request
from concurrent.futures import ThreadPoolExecutor
from html import escape
from PIL import Image
site, cache, osm_path = sys.argv[1], sys.argv[2], sys.argv[3]
D = os.path.join(site, 'data'); Z = 13
REVIEW, _g = os.path.join(site, '..', 'b1945_names_review.md'), os.path.join(D, 'b1945.geojson')
REVIEW_OK = not os.path.exists(REVIEW) or (os.path.exists(_g) and os.path.getmtime(REVIEW) - os.path.getmtime(_g) < 120)
ORG = {'00': (4886, 3343), '01': (4890, 3343), '02': (4894, 3343), '10': (4886, 3346), '11': (4890, 3346), '12': (4894, 3346), '20': (4886, 3349), '21': (4890, 3349)}
def gpx(sh, gx, gy): x0, y0 = ORG[sh]; return x0 * 256 + gx, y0 * 256 + gy
def ll(X, Y): n = 256 * 2 ** Z; return round(X / n * 360 - 180, 5), round(math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * Y / n)))), 5)

# (sheet, x, y, type, as printed, our Arabic, our Hebrew, key of today's unrecognized village that carries the name)
L = [
 ('00', 812, 18, 'p', "Kh. Khuweilifa", "خربة خويلفة", "ח'רבת ח'ווילפה", ''),
 ('00', 879, 29, 'w', "Bir al Bustan", "بئر البستان", "ביר אל-בוסתאן", ''),
 ('00', 842, 62, 'p', "Tall Khuweilifa", "تل خويلفة", "תל ח'ווילפה", ''),
 ('00', 867, 127, 'p', "Kh. Umm ar Ramali", "خربة أم الرمامين", "ח'רבת אום א-רמאמין", ''),
 ('00', 714, 144, 'w', "'Ein Kuhla", "عين كحلة", "עין כוחלה", ''),
 ('00', 179, 189, 'p', "Kh. Umm al Baqar", "خربة أم البقر", "ח'רבת אום אל-בקר", ''),
 ('00', 409, 236, 'p', "Kh. al 'Umari", "خربة العمري", "ח'רבת אל-עומרי", ''),
 ('00', 582, 314, 'w', "Bir al Fukhkhari", "بئر الفخاري", "ביר אל-פוח'ארי", ''),
 ('00', 784, 311, 'p', "Umm Mu'laq", "أم معلق", "אום מועלק", ''),
 ('00', 501, 384, 'p', "Al 'Araqib", "العراقيب", "אל-עראקיב", 'araqib'),
 ('00', 507, 486, 'p', "Kh. Karkur", "خربة كركور", "ח'רבת כרכור", ''),
 ('00', 824, 459, 'p', "Kh. al Leiqiya", "خربة اللقية", "ח'רבת אל-לקיה", ''),
 ('00', 936, 436, 'p', "Kh. ar Ras", "خربة الراس", "ח'רבת א-ראס", ''),
 ('00', 834, 553, 's', "Sh. Salih", "الشيخ صالح", "שייח' סאלח", ''),
 ('00', 902, 619, 'p', "Awejan", "عوجان", "עוג'אן", ''),
 ('00', 379, 635, 'p', "El Muweilih", "المويلح", "אל-מווילח", ''),
 ('00', 519, 631, 'p', "Umm Berghuth", "أم برغوث", "אום ברע'ות'", ''),
 ('00', 257, 686, 'w', "Bir el Muweilih", "بئر المويلح", "ביר אל-מווילח", ''),
 ('01', 455, 322, 'p', "Kh. Umm Sira", "خربة أم سيرة", "ח'רבת אום סירה", ''),
 ('01', 719, 257, 'p', "Kh. 'Attir", "خربة عتير", "ח'רבת עתיר", 'atir'),
 ('01', 769, 274, 'w', "Beiyaret 'Attir", "بيارة عتير", "ביארת עתיר", ''),
 ('01', 501, 342, 'p', "Kh. Umm al Heiran", "خربة أم الحيران", "ח'רבת אום אל-חיראן", ''),
 ('01', 92, 553, 'p', "Tell es Saqati", "تل السقاطي", "תל א-סקאטי", ''),
 ('01', 535, 600, 'p', "Kh. el Butm", "خربة البطم", "ח'רבת אל-בוטם", ''),
 ('01', 240, 712, 'p', "Kh. Hura", "خربة حورة", "ח'רבת חורה", ''),
 ('01', 939, 666, 'p', "Kh. Kuhle", "خربة كحلة", "ח'רבת כוחלה", ''),
 ('01', 240, 450, 'v', "Wadi al Khalil", "وادي الخليل", "ואדי אל-ח'ליל", ''),
 ('02', 300, 314, 'p', "Kh. al Qaryatein", "خربة القريتين", "ח'רבת אל-קריתיין", ''),
 ('02', 384, 396, 'p', "Kh. Beiyud", "خربة بيّوض", "ח'רבת ביוד", ''),
 ('02', 471, 442, 'p', "Kh. at Taiyib", "خربة الطيّب", "ח'רבת א-טייב", ''),
 ('02', 74, 604, 'p', "Kh. ed Derejat", "خربة الدريجات", "ח'רבת א-דריג'את", ''),
 ('02', 62, 594, 's', "Sh. Mes'ud", "الشيخ مسعود", "שייח' מסעוד", ''),
 ('02', 470, 667, 'w', "Harabet ez Za'rur", "هرابة الزعرور", "הראבת א-זערור", 'zaarura'),
 ('02', 354, 747, 'p', "Tell 'Urad", "تل عراد", "תל עראד", 'telarad'),
 ('10', 434, 269, 'p', "Beersheba", "بئر السبع", "ביר א-סבע", ''),
 ('10', 459, 82, 'p', "Kh. Khashm Jubeil", "خربة خشم جبيل", "ח'רבת ח'שם ג'וביל", ''),
 ('10', 700, 47, 'p', "Kh. 'Amra", "خربة عمرة", "ח'רבת עמרה", ''),
 ('10', 939, 22, 'p', "Tell Umm Betin", "تل أم بطين", "תל אום בטין", ''),
 ('10', 722, 236, 'p', "Tell es Saba'", "تل السبع", "תל א-סבע", ''),
 ('10', 870, 307, 'p', "Kh. el Waten", "خربة الوطن", "ח'רבת אל-וטן", ''),
 ('10', 909, 429, 'p', "Khashm Zanne", "خشم زنة", "ח'שם זנה", 'khashm'),
 ('10', 630, 346, 'p', "Es Sirr", "السرّ", "א-סר", 'sir'),
 ('10', 640, 285, 'v', "Wadi es Saba'", "وادي السبع", "ואדי א-סבע", ''),
 ('10', 740, 470, 'v', "Wadi Shuqeib", "وادي شقيب", "ואדי שוקיב", ''),
 ('11', 174, 14, 'p', "El Qurein", "القرين", "אל-קורין", ''),
 ('11', 552, 46, 'p', "Kh. Sa'wa", "خربة سعوة", "ח'רבת סעווה", ''),
 ('11', 572, 14, 'p', "Tell Sa'wa", "تل سعوة", "תל סעווה", ''),
 ('11', 179, 146, 'p', "Khureibet el Waten", "خربة الوطن", "ח'רבת אל-וטן", 'watan'),
 ('11', 736, 152, 'w', "Harabet el Bat", "هرابة الباط", "הראבת אל-באט", ''),
 ('11', 672, 219, 'p', "El Bat", "الباط", "אל-באט", 'bat'),
 ('11', 482, 266, 'p', "El Gharra", "الغرّة", "אל-ע'רה", 'gharra'),
 ('11', 559, 296, 'p', "Kh. el Gharra", "خربة الغرّة", "ח'רבת אל-ע'רה", ''),
 ('11', 517, 372, 'p', "El Buheira", "البحيرة", "אל-בוחירה", ''),
 ('11', 102, 406, 'w', "Bir el Hamam", "بئر الحمام", "ביר אל-חמאם", 'hamam'),
 ('11', 262, 479, 'p', "Zernuq", "الزرنوق", "א-זרנוק", 'zarnug'),
 ('11', 429, 440, 'p', "Kh. el Mishash", "خربة المشاش", "ח'רבת אל-משאש", ''),
 ('11', 419, 461, 'w', "Byar el Mishash", "بيار المشاش", "ביאר אל-משאש", 'mshash'),
 ('11', 782, 407, 'p', "Tell el Milh", "تل الملح", "תל אל-מלח", 'malah'),
 ('11', 529, 654, 'p', "Es Sudeir", "السدير", "א-סודיר", ''),
 ('11', 289, 659, 'p', "Kh. el Medhbeh", "خربة المذبح", "ח'רבת אל-מד'בח", ''),
 ('11', 600, 440, 'v', "Wadi el Mishash", "وادي المشاش", "ואדי אל-משאש", ''),
 ('12', 7, 152, 'p', "Kh. Kuseife", "خربة كسيفة", "ח'רבת כסייפה", ''),
 ('12', 399, 26, 'p', "Ard Tell 'Urad", "أرض تل عراد", "ארד' תל עראד", ''),
 ('12', 426, 309, 'p', "Kh. Sumra", "خربة سمرة", "ח'רבת סומרה", ''),
 ('12', 562, 471, 'p', "Kh. Ghazza", "خربة غزّة", "ח'רבת ע'זה", ''),
 ('12', 640, 607, 'p', "Kh. Umm Redim", "خربة أم رديم", "ח'רבת אום רדים", ''),
 ('20', 954, 22, 'p', "Es Sawawin", "السواوين", "א-סוואווין", 'sawawin'),
 ('20', 344, 277, 'w', "Bir Turkiya", "بئر تركية", "ביר תורכיה", ''),
 ('20', 924, 301, 'p', "Esh Shuqeib", "الشقيب", "א-שוקיב", ''),
 ('20', 744, 614, 'w', "Bir el Mishash", "بئر المشاش", "ביר אל-משאש", 'wmshash'),
 ('21', 504, 102, 'p', "Kh. 'Ar'ere", "خربة عرعرة", "ח'רבת ערערה", ''),
 ('21', 527, 124, 'w', "Byar 'Ar'ere", "بيار عرعرة", "ביאר ערערה", ''),
 ('21', 124, 176, 'p', "Kh. Abu Tulul", "خربة أبو تلول", "ח'רבת אבו תלול", ''),
 ('21', 572, 562, 'p', "Qasr es Sirr", "قصر السر", "קסר א-סר", ''),
]
# places where the sheet prints "Cultivation" / "Cultivated in patches"
CULT = [('00', 639, 264), ('00', 902, 579), ('00', 534, 707), ('01', 794, 509), ('01', 104, 374), ('02', 304, 514), ('02', 624, 489),
        ('10', 59, 56), ('10', 639, 414), ('10', 364, 639), ('10', 829, 696), ('10', 779, 84),
        ('11', 399, 19), ('11', 169, 94), ('11', 139, 261), ('11', 562, 414), ('11', 272, 532), ('11', 849, 507), ('11', 724, 744),
        ('12', 124, 292), ('12', 439, 242), ('12', 749, 312), ('12', 402, 482), ('20', 49, 7), ('20', 814, 642), ('20', 964, 411),
        ('21', 914, 174), ('21', 699, 424), ('21', 139, 664), ('21', 714, 696)]

# How far our Arabic spelling is checked. The sheet prints Latin letters without diacritics: s is س or ص, t is ت or ط,
# d is د or ض, h is ه or ح, so a reverse transliteration is not yet a spelling.
# 2: the Arabic spelling in use today agrees. V_OSM = written so in Arabic on OpenStreetMap (the village, site or wadi that
#    carries the name today); V_OFF = the Arabic name of a recognized town or village. 0: a letter is in doubt (Q). 1: the rest.
V_OSM = {"Al 'Araqib", "Kh. Karkur", "Kh. al Leiqiya", "Kh. 'Attir", "Beiyaret 'Attir", "Kh. Umm al Heiran", "Kh. Kuhle", "Wadi al Khalil", "Kh. ed Derejat",
         "Harabet ez Za'rur", "Tell 'Urad", "Ard Tell 'Urad", "Tell Umm Betin", "Tell es Saba'", "Wadi es Saba'", "Kh. el Waten", "Khureibet el Waten", "Khashm Zanne",
         "Es Sirr", "Qasr es Sirr", "Harabet el Bat", "El Bat", "Bir el Hamam", "Zernuq", "Kh. el Mishash", "Byar el Mishash", "Bir el Mishash", "Wadi el Mishash",
         "Tell el Milh", "Kh. el Medhbeh", "Kh. Ghazza", "Kh. 'Ar'ere", "Byar 'Ar'ere", "Kh. Abu Tulul"}
V_OFF = {"Beersheba", "Kh. Hura", "Kh. Kuseife", "Kh. Sa'wa", "Tell Sa'wa", "Esh Shuqeib", "Wadi Shuqeib"}
Q = {"Kh. Umm ar Ramali": "الطباعة تقرأ Ramali، والموقع معروف بخربة أم الرمامين (חורבת רימון)",
     "Kh. Umm Sira": "س أم ص؟ خريطة اليوم تكتبها بالسين (חורבת סירה)",
     "Tell es Saqati": "س أم ص، ت أم ط؟",
     "Kh. Beiyud": "د أم ض؟ بيّود أم بيّوض",
     "El Gharra": "الغرّة أم الغرّاء؟ خريطة اليوم: الغراء",
     "Kh. el Gharra": "الغرّة أم الغرّاء؟",
     "Es Sudeir": "س أم ص، د أم ض؟",
     "Kh. Sumra": "س أم ص؟ سمرة أم صمرة",
     "Kh. Umm Redim": "رديم أم ردم؟",
     "Es Sawawin": "س أم ص؟ خريطة اليوم: صواوين"}
# Notes shown in every language. Sa'wa checked on the official map (govmap.gov.il, 12.12.2026): the recognized village is
# written "סעווה (מולדה)"; the ruin is "חורבת סועה" and the mound "תל ישוע" there too.
NOTE = {"Khureibet el Waten": {'ar': "طُبعت بصيغة التصغير (خريبة)؛ الاسم المتداول اليوم: خربة الوطن",
                               'he': "נדפס בצורת הקטנה (ח'ריבת); השם הנהוג היום: ח'רבת אל-וטן",
                               'en': "printed as a diminutive (Khureibet); the name in use today: Khirbet el Waten"},
        "Kh. Sa'wa": {'ar': "الخريطة الرسمية (govmap، 12/2026) تكتب الخربة «חורבת סועה»، والقرية المعترف بها التي تحمل الاسم «סעווה (מולדה)»: الاسم بقي للقرية وتغيّر للخربة.",
                      'he': "המפה הרשמית (govmap, 12/2026) כותבת את החורבה \"חורבת סועה\", ואת הכפר המוכר שנושא את השם \"סעווה (מולדה)\": השם נשמר בכפר והשתנה בחורבה.",
                      'en': "The official map (govmap, 12/2026) writes the ruin “⁨חורבת סועה⁩” and the recognized village that carries the name “⁨סעווה (מולדה)⁩”: the name stayed with the village and changed for the ruin."},
        "Tell Sa'wa": {'ar': "وهكذا أيضاً على الخريطة الرسمية (govmap، 12/2026).",
                       'he': "כך גם במפה הרשמית (govmap, 12/2026).",
                       'en': "The same on the official map (govmap, 12/2026)."}}
NO_EN = {"Kh. Umm Sira"}   # OpenStreetMap's name:en for חורבת סירה reads "Hurvat Hiran": wrong, so not shown
# How today's map writes the same feature: its OpenStreetMap name, paired by hand (scripts/names_today.py lists the candidates).
NOW = {"Kh. Khuweilifa": "חורבת חליף", "Bir al Bustan": "באר בוסתן", "Tall Khuweilifa": "תל חליף", "Kh. Umm ar Ramali": "חורבת רימון", "Kh. Umm al Baqar": "خربة بقر",
       "Bir al Fukhkhari": "באר פחר", "Kh. Umm Sira": "חורבת סירה", "Kh. 'Attir": "חורבת יתיר", "Beiyaret 'Attir": "בארות יתיר",
       "Tell es Saqati": "תל שוקת", "Kh. al Qaryatein": "Tel Qeriyyot", "Tell 'Urad": "תל ערד", "Tell es Saba'": "תל באר שבע", "Kh. Sa'wa": "חרבת סועה", "Tell Sa'wa": "תל ישוע",
       "Kh. el Gharra": "תל עירא", "Tell el Milh": "תל מלחתה", "Kh. Ghazza": "חורבת עוזה", "Kh. Umm Redim": "חורבת רדום", "Kh. 'Ar'ere": "חורבת ערוער",
       "Byar 'Ar'ere": "بئر عرعرة النقب", "Qasr es Sirr": "قصر السر", "Bir Turkiya": "Bir Turkiya", "Al 'Araqib": "قرية العراقيب", "Kh. Karkur": "كركور", "Kh. al Leiqiya": "اللقية",
       "Kh. Kuhle": "كحلة", "Kh. ed Derejat": "دريجات", "Tell Umm Betin": "أم بطين", "Khureibet el Waten": "خربة الوطن", "Khashm Zanne": "خشم زنة", "El Bat": "الباط",
       "El Gharra": "الغراء", "Bir el Hamam": "بير الحمام", "Zernuq": "الزرنوق", "Byar el Mishash": "بئر المشاش", "Bir el Mishash": "وادي المشاش", "Kh. el Medhbeh": "المذبح",
       "Es Sawawin": "صواوين", "Kh. Hura": "חורה|حورة", "Kh. Kuseife": "כסיפה|כסייפה|كسيفة", "Beersheba": "באר שבע"}
VNOW = {"Wadi al Khalil": ("נחל חברון", "واد الخليل", "Nahal Hevron"), "Wadi es Saba'": ("נחל באר שבע", "وادي بئر السبع", "Nahal Be'er Sheva"),
        "Wadi el Mishash": ("נחל באר שבע", "وادي بئر السبع", "Nahal Be'er Sheva")}
# Another form: the specific part of the name was changed, distorted or replaced on today's map (Kh. Sa'wa -> חרבת סועה,
# Tell Sa'wa -> תל ישוע). Every other pair keeps the name: in Arabic, in Hebrew letters (Kh. Hura -> חורה), or in its
# Hebrew form (Beersheba -> באר שבע, Tell 'Urad -> תל ערד). Kh. Umm al Heiran is left unpaired: הר חירן is a hill, not the ruin.
CH = {"Kh. Khuweilifa", "Tall Khuweilifa", "Kh. Umm ar Ramali", "Bir al Fukhkhari", "Kh. 'Attir", "Beiyaret 'Attir", "Tell es Saqati",
      "Kh. al Qaryatein", "Kh. Sa'wa", "Tell Sa'wa", "Kh. el Gharra", "Tell el Milh", "Kh. Ghazza", "Kh. Umm Redim", "Kh. 'Ar'ere",
      "Wadi al Khalil", "Wadi el Mishash"}

# ---------- today's map ----------
osm = []
for e in json.load(open(osm_path, encoding='utf8'))['elements']:
    tg = e.get('tags', {}); c = e.get('center') or e
    if c.get('lat') is not None and tg.get('name'):
        osm.append((c['lon'], c['lat'], tg['name'].strip(' ‎‏'), tg.get('name:ar', '').strip(' ‎‏'), tg.get('name:en', '')))
def today(lon, lat, want):
    c = [(math.hypot((lon - o[0]) * 95200, (lat - o[1]) * 110900), o) for o in osm if o[2] in want.split('|')]
    c = sorted((z for z in c if z[0] < 6000), key=lambda z: (0 if z[1][3] else 1, z[0]))   # the element with an Arabic name first, then the nearest
    return c[0][1] if c else None

# ---------- crops of the original ----------
def fetch(z, x, y):
    p = os.path.join(cache, f'{z}_{x}_{y}.jpg')
    if not os.path.exists(p):
        try:
            b = urllib.request.urlopen(urllib.request.Request(f'https://palopenmaps.org/tiles/pal100k-1950s/{z}/{x}/{y}.jpg', headers={'User-Agent': 'offmap-names/1.0'}), timeout=40).read()
            open(p, 'wb').write(b)
        except Exception:
            return None
    return p
def tiles_for(lon, lat, z, w, h):
    n = 256 * 2 ** z; X = (lon + 180) / 360 * n; Y = (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n
    x0, y0 = int(X - w / 2), int(Y - h / 2)
    return x0, y0, [(tx, ty) for tx in range(x0 // 256, (x0 + w - 1) // 256 + 1) for ty in range(y0 // 256, (y0 + h - 1) // 256 + 1)]
def crop(lon, lat, z, w, h):
    x0, y0, ts = tiles_for(lon, lat, z, w, h); im = Image.new('RGB', (w, h), (236, 226, 204)); got = 0
    for tx, ty in ts:
        try: t = Image.open(os.path.join(cache, f'{z}_{tx}_{ty}.jpg')).convert('RGB')
        except Exception: continue
        im.paste(t.resize((256, 256)), (tx * 256 - x0, ty * 256 - y0)); got += 1
    return im, got
CZ, CW, CHT = (14, 360, 200) if fetch(14, 9781, 6693) else (13, 300, 170)
pos = [ll(*gpx(r[0], r[1], r[2])) for r in L]
with ThreadPoolExecutor(8) as ex: list(ex.map(lambda a: fetch(*a), sorted({(CZ, tx, ty) for lon, lat in pos for tx, ty in tiles_for(lon, lat, CZ, CW, CHT)[2]})))

os.makedirs(os.path.join(D, 'b1945'), exist_ok=True)
feats, table, miss = [], [], []
for i, ((sh, gx, gy, t, en, ar, he, v), (lon, lat)) in enumerate(zip(L, pos)):
    fid = 'n%02d' % i
    ok = 2 if (en in V_OSM or en in V_OFF) else 0 if en in Q else 1
    now = now_ar = now_en = nc = ''
    if en in VNOW: now, now_ar, now_en = VNOW[en]
    elif en in NOW:
        o = today(lon, lat, NOW[en])
        if o is None: miss.append(en)
        else: now, now_ar, now_en = o[2], o[3], ('' if en in NO_EN else o[4])
    if now: nc = 'b' if en in CH else 'a'
    nt = NOTE.get(en, {})
    p = {'id': fid, 't': t, 'en': en, 'ar': ar, 'he': he, 'ok': ok, 'v': v, 'pr': 0 if v else (1 if t == 'p' else 2),
         'now': now, 'now_ar': now_ar, 'now_en': now_en, 'nc': nc, 'note': Q.get(en) or nt.get('ar', ''), 'note_he': nt.get('he', ''), 'note_en': nt.get('en', '')}
    feats.append({'type': 'Feature', 'geometry': {'type': 'Point', 'coordinates': [lon, lat]}, 'properties': p}); table.append(p)
    im, got = crop(lon, lat, CZ, CW, CHT)
    if not got:
        for tx, ty in tiles_for(lon, lat, 13, 300, 170)[2]: fetch(13, tx, ty)
        im, got = crop(lon, lat, 13, 300, 170)
    im.save(os.path.join(D, 'b1945', fid + '.jpg'), quality=78)
keep = {p['id'] + '.jpg' for p in table}
for fn in os.listdir(os.path.join(D, 'b1945')):
    if fn not in keep: os.remove(os.path.join(D, 'b1945', fn))
for i, (sh, gx, gy) in enumerate(CULT):
    lon, lat = ll(*gpx(sh, gx, gy))
    feats.append({'type': 'Feature', 'geometry': {'type': 'Point', 'coordinates': [lon, lat]},
                  'properties': {'id': 'c%02d' % i, 't': 'c', 'en': 'Cultivation', 'ar': 'أرض مزروعة', 'he': 'אדמה מעובדת', 'ok': 1, 'v': '', 'pr': 5, 'now': '', 'nc': ''}})
json.dump({'type': 'FeatureCollection', 'features': feats}, open(_g, 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))

# ---------- recognized locality limits today, and the towns as anchors ----------
TOWN = {'Netivot': ('نتيفوت', 'Netivot'), 'Yeroham': ('يروحام', 'Yeruham'), 'Dimona': ('ديمونا', 'Dimona'), 'Tel Sheva': ('تل السبع', 'Tel Sheva'), 'Segev Shalom': ('شقيب السلام', 'Segev Shalom'),
        "Ar'ara Banegev": ('عرعرة النقب', "Ar'ara"), 'Arad': ('عراد', 'Arad'), 'Omer': ('عومر', 'Omer'), 'Meitar': ('ميتار', 'Meitar'), 'Lakiye': ('اللقية', 'Lakiya'), 'Lehavim': ('لهافيم', 'Lehavim'),
        'Kseyfe': ('كسيفة', 'Kuseife'), 'Hura': ('حورة', 'Hura'), "Be'er Sheva": ('بئر السبع', 'Beersheba'), 'Ofakim': ('أوفاكيم', 'Ofakim'), 'Rahat': ('رهط', 'Rahat')}
def slim(g):
    polys = g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]
    out = []
    for poly in polys:
        r = [[round(q[0], 4), round(q[1], 4)] for q in poly[0]]; r = [q for k, q in enumerate(r) if k == 0 or q != r[k - 1]]
        if len(r) >= 4: out.append([r])
    return {'type': 'MultiPolygon', 'coordinates': out}
def big(g):     # area and centroid of the largest ring
    best = (0, None)
    for poly in g['coordinates']:
        r = poly[0]; a = cx = cy = 0
        for (x0, y0), (x1, y1) in zip(r, r[1:]):
            f = x0 * y1 - x1 * y0; a += f; cx += (x0 + x1) * f; cy += (y0 + y1) * f
        if a and abs(a) > best[0]: best = (abs(a), [round(cx / (3 * a), 4), round(cy / (3 * a), 4)])
    return best
off, towns = [], {}
def add(g, he, en, k):
    g = slim(g); off.append({'type': 'Feature', 'geometry': g, 'properties': {'he': he, 'en': en, 'k': k}})
    if en in TOWN:
        a, c = big(g)
        if c and a > towns.get(en, (0,))[0]: towns[en] = (a, {'ar': TOWN[en][0], 'he': he, 'en': TOWN[en][1], 'c': c})
for f in json.load(open(os.path.join(D, 'muni.geojson'), encoding='utf8'))['features']:
    p = f['properties']
    if p.get('Sug_Muni') in ('עירייה', 'מועצה מקומית'): add(f['geometry'], p.get('Muni_Heb'), p.get('Muni_Eng'), 'm')
for f in json.load(open(os.path.join(D, 'vaadim.geojson'), encoding='utf8'))['features']:
    p = f['properties']; e = (p.get('Vaad_Eng') or '').strip()
    if e and not e.startswith('GENERAL'): add(f['geometry'], p.get('Vaad_Heb'), e.title(), 'v')
for f in json.load(open(os.path.join(D, 'rahat.geojson'), encoding='utf8'))['features']: add(f['geometry'], 'רהט', 'Rahat', 'm')
json.dump({'type': 'FeatureCollection', 'features': off}, open(os.path.join(D, 'official.geojson'), 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))

# ---------- off-map buildings as points ----------
pts = []
for a in json.load(open(os.path.join(D, 'offmap_buildings.json'), encoding='utf8')):
    xs, ys = [a[2]], [a[3]]; x, y = a[2], a[3]
    for k in range(4, len(a), 2): x += a[k]; y += a[k + 1]; xs.append(x); ys.append(y)
    pts += [round(sum(xs) / len(xs)) - 3400000, round(sum(ys) / len(ys)) - 3000000]
json.dump(pts, open(os.path.join(D, 'offmap_pts.json'), 'w'), separators=(',', ':'))

# ---------- captions, today's village names, the names table ----------
att = {r[7] for r in L if r[7]}
dash = json.load(open(os.path.join(D, 'dash.json'), encoding='utf8'))
vil = [{'id': l['id'], 'name': l['name'], 'c': l['c'], 'n': l['n'], 'att': 1 if l['id'][2:] in att else 0}
       for l in dash['localities'] if l['id'].startswith('V:') and not l['id'].endswith('unnamed')]
cnt = lambda k, val: sum(1 for p in table if p[k] == val)
meta = {'names': len(table), 'ver': cnt('ok', 2), 'q': cnt('ok', 0), 'now': {'a': cnt('nc', 'a'), 'b': cnt('nc', 'b'), 'none': cnt('nc', '')}, 'homes': len(pts) // 2,
        'villages': vil, 'attested': sum(x['att'] for x in vil), 'towns': [t[1] for t in towns.values()]}
json.dump(meta, open(os.path.join(D, 'b1945_meta.json'), 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))

ST = ['؟ الكتابة غير مؤكدة بعد', 'مقروء عن الأصل، بانتظار تأكيد أهل المكان', 'يطابق الكتابة العربية المتداولة اليوم']
num = lambda p: int(p['id'][1:]) + 1
def row(p):
    sub = ' · '.join(x for x in (('بصيغة أخرى' if p['nc'] == 'b' else ''), (p['now_ar'] if p['now_ar'] not in (p['now'], p['ar']) else ''), p['now_en']) if x)
    now = f"{escape(p['now'])}<small>{escape(sub)}</small>" if p['now'] else '<small>لم نجد مقابلاً</small>'
    note = f"<small>{escape(p['note'])}</small>" if p['note'] else ''
    return (f"<tr><td>{num(p)}</td><td><img loading=\"lazy\" src=\"data/b1945/{p['id']}.jpg\" alt=\"\"></td><td class=\"en\">{escape(p['en'])}</td>"
            f"<td class=\"ar\">{p['ar']}<small>{p['he']}</small></td><td class=\"{'nb' if p['nc'] == 'b' else ''}\">{now}</td><td class=\"s{p['ok']}\">{ST[p['ok']]}{note}</td></tr>")
PAGE = '''<!doctype html>
<html lang="ar" dir="rtl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>OFF—MAP · جدول الأسماء</title>
<link href="https://fonts.googleapis.com/css2?family=Jost:wght@500;800&family=Alexandria:wght@400;600;800&family=Rubik:wght@400;600&display=swap" rel="stylesheet">
<style>
/* generated by scripts/b1945_names.py: do not edit by hand */
:root{--ink:#0d0d0d;--bone:#e9e6df;--red:#e8452c;--line:#3a3a38;--concrete:#8a8a86}
*{box-sizing:border-box} body{margin:0;background:var(--ink);color:var(--bone);font-family:"Alexandria","Rubik","Jost",sans-serif}
header{background:#000;padding:14px 18px;display:flex;gap:6px 18px;align-items:baseline;flex-wrap:wrap;border-bottom:1px solid var(--line)}
header a{font-family:"Jost";font-weight:800;font-size:26px;color:var(--bone);text-decoration:none;direction:ltr} header a b{color:var(--red)}
header h1{margin:0;font-size:18px;font-weight:800} header p{margin:0;font-size:13px;color:#c9c7c1;flex-basis:100%;line-height:1.7;max-width:1000px}
header p.n{color:var(--bone);font-weight:600}
table{width:100%;border-collapse:collapse;background:var(--bone);color:#000}
th{background:#1b1b1b;color:var(--bone);font-size:12px;font-weight:600;text-align:start;padding:8px 10px;position:sticky;top:0}
td{padding:6px 10px;border-top:1px solid #cfccc4;font-size:14px;vertical-align:middle} td img{display:block;width:250px;max-width:34vw;height:auto}
td.ar{font-size:19px;font-weight:800} td.en{direction:ltr;text-align:right;font-family:"Jost";font-weight:500;font-size:15px}
td small{display:block;font-size:11.5px;font-weight:400;color:#55534d} td.nb{color:#8a5a00;font-weight:600}
.s0{color:#b8301c;font-weight:800} .s2{color:#1e6b3a}
@media(max-width:700px){td{padding:5px 6px;font-size:12px} td.ar{font-size:15.5px} th:first-child,td:first-child{display:none}}
</style></head><body>
<header><a href="index.html">OFF<b>—</b>MAP</a><h1>جدول الأسماء</h1>
<p>كل اسم مقروء عن خريطة «مسح فلسطين» البريطانية (Survey of Palestine، 1:100,000، الأربعينات) ومُراجَع مرتين مقابل الأصل. الخريطة تكتب بالحرف اللاتيني بلا تشكيل، فلا تفرّق بين س/ص، ت/ط، د/ض، هـ/ح: لذلك «كتابتنا» اقتراح إلى أن يؤكده أهل المكان. «على خرائط اليوم» = الاسم الذي يعطيه OpenStreetMap للمَعلَم نفسه (12/2026)؛ بالبرتقالي: بصيغة أخرى (تغيّر الجزء الخاص من الاسم). الاسم نفسه بحروف عبرية أو بصيغته العبرية (بئر السبع ← באר שבע، تل عراد ← תל ערד) يُحسب «كما هو». أمثلة سعوة فحصناها على الخريطة الرسمية أيضاً (govmap، 12/2026). تصحيح؟ اكتبوا رقم السطر والكتابة الصحيحة.</p>
<p class="n">COUNTS</p></header>
<table><thead><tr><th>#</th><th>الأصل (الأربعينات)</th><th>كما طُبع</th><th>كتابتنا</th><th>على خرائط اليوم</th><th>التدقيق</th></tr></thead><tbody>
ROWS
</tbody></table></body></html>
'''
counts = (f"{meta['names']} اسماً · {meta['q']} كتابتها غير مؤكدة · {meta['names'] - meta['ver'] - meta['q']} مقروءة عن الأصل · {meta['ver']} تطابق الكتابة المتداولة · "
          f"على خرائط اليوم: {meta['now']['b']} بصيغة أخرى، {meta['now']['a']} كما هي، {meta['now']['none']} بلا مقابل")
order = sorted(table, key=lambda p: (p['ok'], p['id']))
open(os.path.join(site, 'names.html'), 'w', encoding='utf8', newline='\n').write(PAGE.replace('COUNTS', counts).replace('ROWS', '\n'.join(row(p) for p in order)))
if REVIEW_OK:
    with open(REVIEW, 'w', encoding='utf8') as f:
        f.write('# أسماء الخريطة البريطانية — ورقة مراجعة\n\nنفس جدول names.html على الموقع. صحّحي عمود «كتابتنا» أو اكتبي ملاحظة، وابعتيلي رقم السطر.\n\n'
                '| # | كما طُبع | كتابتنا | بالعبري | على خرائط اليوم | التدقيق |\n|---|---|---|---|---|---|\n')
        for p in order: f.write(f"| {num(p)} | {p['en']} | {p['ar']} | {p['he']} | {p['now'] or '—'} | {ST[p['ok']]}{(' — ' + p['note']) if p['note'] else ''} |\n")
else: print('review sheet was edited by hand: left as is')
print(json.dumps({k: meta[k] for k in ('names', 'ver', 'q', 'now', 'homes', 'attested')}, ensure_ascii=False), '| crops z', CZ, '| towns', len(towns), '| official', len(off), '| unpaired', miss)
for p in table:
    if p['now']: print(' ', p['nc'], p['id'], p['en'], '->', p['now'], '|', p['now_ar'], '|', p['now_en'])
