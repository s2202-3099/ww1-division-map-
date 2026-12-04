"""地名辞典。GeoNames の都市（人口500以上、geonamescache）と郵便番号データ（仏・白・独・盧・波・伊・墺の市町村）を合わせ、
正規化した綴り → 候補 [(緯度, 経度, 国, 人口, 名前)] の索引を作る。同名の地は、近い基準点（地域見出しなど）で選ぶ。"""
import os, re, json, math, pickle, unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PKL = ROOT + '/gaz/gaz.pkl'
# 第一次大戦の戦域にかかる国（現在の国コード）
CC = set('DE AT PL CZ SK HU RO BG RS HR SI BA ME MK AL XK GR IT FR BE NL LU DK CH EE LV LT BY UA RU MD TR SY LB IL PS JO IQ EG SA AM GE AZ IR'.split())


def key(s):
    s = unicodedata.normalize('NFKD', s.lower()).replace('ß', 'ss').replace('œ', 'oe').replace('æ', 'ae')
    s = ''.join(c for c in s if not unicodedata.combining(c))
    s = re.sub(r'^(st|ste|saint|sainte)[ .-]', lambda m: 'saint' + ('e' if m.group(1) in ('ste', 'sainte') else ''), s)
    s = re.sub(r'([ -])(st|ste)([ .-])', lambda m: m.group(1) + ('sainte' if m.group(2) == 'ste' else 'saint') + m.group(3), s)
    s = s.replace('й', 'и').replace('ё', 'е')
    return re.sub(r'[^a-z0-9а-я]', '', s)


def build():
    if os.path.exists(PKL):
        return pickle.load(open(PKL, 'rb'))
    import geonamescache
    I = {}

    def add(n, lat, lon, cc, pop, name, adm=''):
        k = key(n)
        if len(k) < 3:
            return
        L = I.setdefault(k, [])
        for j, x in enumerate(L):
            if abs(x[0] - lat) < 0.03 and abs(x[1] - lon) < 0.03:
                if adm and not x[5]:
                    L[j] = x[:5] + (key(adm),)
                return
        L.append((round(lat, 4), round(lon, 4), cc, pop, name, key(adm) if adm else ''))
    for c in geonamescache.GeonamesCache(min_city_population=500).get_cities().values():
        if c['countrycode'] not in CC:
            continue
        if c['countrycode'] == 'RU' and c['longitude'] > 60:
            continue
        for n in set([c['name']] + c['alternatenames']):
            add(n, c['latitude'], c['longitude'], c['countrycode'], c['population'], c['name'])
    pd = ROOT + '/gaz/postal'
    if os.path.isdir(pd):
        for f in sorted(os.listdir(pd)):
            for line in open(os.path.join(pd, f), encoding='utf-8'):
                p = line.rstrip('\n').split('\t')
                if len(p) < 11 or not p[9]:
                    continue
                nm = re.sub(r'\s+(CEDEX.*|\d+)$', '', p[2]).strip()
                add(nm, float(p[9]), float(p[10]), p[0], 0, nm, p[5])
    os.makedirs(os.path.dirname(PKL), exist_ok=True)
    pickle.dump(I, open(PKL, 'wb'))
    return I


def dist(a, b):
    """おおよその距離（km）"""
    dy = (a[0] - b[0]) * 111
    dx = (a[1] - b[1]) * 111 * math.cos(math.radians((a[0] + b[0]) / 2))
    return math.hypot(dx, dy)


# 同名の別の町に引かれやすい地名を固定する（戦史に出る方の町）
PIN = {
    'belfort': (47.638, 6.863, 'FR', 50000, 'Belfort', ''),
    'champlon': (49.055, 5.655, 'FR', 0, 'Champlon', ''),
    'rosendael': (51.035, 2.405, 'FR', 0, 'Rosendaël', ''),
    'thielt': (50.999, 3.327, 'BE', 20000, 'Tielt', ''),
    'saintes': (45.746, -0.633, 'FR', 25000, 'Saintes', ''),
    'givryenargonne': (48.948, 4.884, 'FR', 0, 'Givry-en-Argonne', ''),
}


def lookup(I, name, near=None, maxkm=None, ccs=None, adm=None):
    """綴りから座標を引く。near=(lat,lon) があれば最も近い候補、なければ人口の多い候補。adm（県名など）で絞れるときは絞る"""
    if key(name) in PIN:
        return PIN[key(name)]
    L = I.get(key(name))
    if not L:
        return None
    if adm:
        L2 = [x for x in L if len(x) > 5 and x[5] == key(adm)]
        if L2:
            return L2[0]
    if ccs:
        L = [x for x in L if x[2] in ccs] or ([] if maxkm else L)
        if not L:
            return None
    if near:
        # 近さを基本に、人口の多い町を少し優先する（同じ見出しの下の同名の小村より、名の通った町）
        b = min(L, key=lambda x: dist(x, near) - 15 * math.log10(x[3] + 1))
        if maxkm and dist(b, near) > maxkm:
            b = min(L, key=lambda x: dist(x, near))
            if dist(b, near) > maxkm:
                return None
        return b
    return max(L, key=lambda x: x[3])


if __name__ == '__main__':
    I = build()
    print(len(I))
    for n in ['Hebuterne', 'Lassigny', 'Gheluvelt', 'Brest-Litowsk', 'Kovel', 'Lemberg', 'Dvinsk', 'Baranovitchi', 'Smorgoni', 'Rheims', 'Treves', 'Coblentz', 'Sissonne', 'Monastir', 'Vilna', 'Kolomea', 'Czernowitz']:
        print(n, lookup(I, n), lookup(I, n, near=(49.5, 3.0)))
