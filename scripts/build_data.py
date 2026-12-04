"""各国の師団の所在（data/src/*.json）と補助の表から、ページに埋め込む data/data.json を組み立てる。

部隊の行は [日付 'YYYY-MM-DD', 地名（原綴り）, 緯度, 経度, 国コード, 地域見出し, 地域の日本語名]。
時刻は 1914年1月を 0 とする月単位の数（日は月の端数）。"""
import os, re, sys, json, math, calendar, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kana import ja_place

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T0Y, T0M, TMAX = 1914, 1, 58  # 1914年1月〜1918年11月
ROOTHQ = '第一次世界大戦'

# 国（地図の色分け）。順番は template の NATS と合わせる
NATS = ['de', 'ah', 'ot', 'bg', 'fr', 'gb', 'ru', 'it', 'us', 'be', 'rs', 'ro']
NAT_JA = {'de': 'ドイツ', 'ah': 'オーストリア＝ハンガリー', 'ot': 'オスマン帝国', 'bg': 'ブルガリア', 'fr': 'フランス', 'gb': 'イギリス帝国', 'ru': 'ロシア',
          'it': 'イタリア', 'us': 'アメリカ', 'be': 'ベルギー', 'rs': 'セルビア', 'ro': 'ルーマニア'}
NAT_PRE = {'de': '独', 'ah': '墺', 'ot': '土', 'bg': '勃', 'fr': '仏', 'gb': '英', 'ru': '露', 'it': '伊', 'us': '米', 'be': '白', 'rs': '塞', 'ro': '羅'}
TOP = {'de': 'ドイツ軍最高統帥部（OHL）', 'ah': '墺洪軍総司令部（AOK）', 'ot': 'オスマン軍総司令部', 'bg': 'ブルガリア軍総司令部',
       'fr': 'フランス軍総司令部（GQG）', 'gb': '英国海外派遣軍総司令部（GHQ）', 'ru': 'ロシア軍大本営（スタフカ）', 'it': 'イタリア軍最高司令部（コマンド・スプレーモ）',
       'us': '米国海外派遣軍総司令部（GHQ AEF）', 'be': 'ベルギー軍総司令部', 'rs': 'セルビア軍最高司令部', 'ro': 'ルーマニア軍総司令部'}
SIDE = {n: ('中央同盟国' if n in ('de', 'ah', 'ot', 'bg') else '連合国') for n in NATS}

# 地域（一覧の並べ替え・地名の区分）。座標から決める
THEATERS = ['ドイツ本国', '西部戦線（フランス・ベルギー）', '東部戦線（ロシア・ポーランド・バルト）', 'ガリツィア・カルパティア', 'ルーマニア', 'バルカン（セルビア・マケドニア）',
            'イタリア戦線', 'オーストリア＝ハンガリー本国', '中東・コーカサス', 'その他']


def theater_of(lat, lon, cc=''):
    if lon < 8.3 and lat > 47.3 and lat < 52.2 and lon > -1.5:
        if cc in ('DE', 'LU') and lon > 6.1 and not (lat < 49.3 and lon < 7.7):
            return 'ドイツ本国'
        return '西部戦線（フランス・ベルギー）'
    if lat > 41.5 and lon > 6 and lon < 14 and lat < 47.2 and cc in ('IT', ''):
        return 'イタリア戦線'
    if lat < 41.8 and lon > 25.8 or (lon > 34 and lat < 45):
        return '中東・コーカサス'
    if lon > 6 and lon < 15.2 and lat > 47.2:
        return 'ドイツ本国'
    if 44.0 < lat < 48.4 and 22.0 < lon < 30.5 and cc in ('RO', 'MD', ''):
        return 'ルーマニア'
    if lat < 44.9 and lon < 25.8:
        return 'バルカン（セルビア・マケドニア）'
    if 47.5 < lat < 50.5 and 19.5 < lon < 26.5:
        return 'ガリツィア・カルパティア'
    if lon >= 15.2 and lat > 50.3 and lon < 19.0 or (lat > 53.3 and lon < 22.8 and lat < 55.3 and lon > 18.0 and cc in ('PL', 'RU', 'DE')):
        return 'ドイツ本国'
    if lat >= 47.5 and lon >= 17 or lat > 50:
        return '東部戦線（ロシア・ポーランド・バルト）'
    if 45 < lat < 49.2 and 13 < lon < 22.9:
        return 'オーストリア＝ハンガリー本国'
    return 'その他'


def tidx(y, m, d=None):
    t = (y - T0Y) * 12 + (m - T0M)
    if d:
        t += (d - 1) / calendar.monthrange(y, m)[1]
    return round(t, 3)


def tdate(s):
    p = list(map(int, s.split('-')))
    return tidx(p[0], p[1], p[2] if len(p) > 2 else None)


def ymstr(t):
    m = T0M - 1 + int(math.floor(t + 1e-6))
    return f'{T0Y + m // 12}-{m % 12 + 1:02d}'


# ---------------------------------------------------------------- 名前と種別（ドイツ）
def ordn(s):
    m = re.match(r'(\d+)', s)
    return int(m.group(1)) if m else None


def de_name(n):
    """251 Divisions の見出し → (日本語名, 種別, 原名(独))"""
    base = re.sub(r'\s*\(formerly (.*)\)', '', n)
    fm = re.search(r'\(formerly (.*)\)', n)
    dis = '（下馬）' if 'Dismounted' in n else ''
    base = base.replace(' (Dismounted)', '')
    num = ordn(base)
    bav = 'Bavarian' in base
    pre = '第%dバイエルン' % num if (bav and num) else ('第%d' % num if num else ('バイエルン' if bav else ''))
    if base == 'Alpine Corps':
        return 'アルペン軍団（山岳師団）', 'mtn', 'Alpenkorps'
    if base == 'Jaeger Division':
        return '猟兵師団', 'mtn', 'Jäger-Division'
    if 'Guard' in base:
        if 'Reserve' in base:
            return f'第{num}近衛予備師団', 'pzg', f'{num}. Garde-Reserve-Division'
        if 'Ersatz' in base:
            return '近衛補充師団', 'sec', 'Garde-Ersatz-Division'
        if 'Cavalry' in base:
            return '近衛騎兵師団', 'cav', 'Garde-Kavallerie-Division'
        return f'第{num}近衛師団', 'ss', f'{num}. Garde-Infanterie-Division'
    if 'Naval' in base:
        return f'第{num}海軍師団', 'lw', f'{num}. Marine-Division'
    if 'Cavalry' in base:
        return f'{pre}騎兵師団{dis}', 'cav', (f'{num}. ' if num else '') + ('Bayerische ' if bav else '') + 'Kavallerie-Division' + (' (abgesessen)' if dis else '')
    if 'Landwehr' in base:
        return f'{pre}後備師団', 'sec', (f'{num}. ' if num else '') + ('Bayerische ' if bav else '') + 'Landwehr-Division'
    if 'Ersatz' in base:
        return f'{pre}補充師団', 'sec', (f'{num}. ' if num else '') + ('Bayerische ' if bav else '') + 'Ersatz-Division'
    if 'Reserve' in base:
        return f'{pre}予備師団', 'pzg', (f'{num}. ' if num else '') + ('Bayerische ' if bav else '') + 'Reserve-Division'
    nm = f'{pre}歩兵師団'
    if fm:
        nm += '（旧第%d補充師団）' % ordn(fm.group(1))
    return nm, 'inf', (f'{num}. ' if num else '') + ('Bayerische ' if bav else '') + 'Infanterie-Division'


# ---------------------------------------------------------------- 地名
PL = {}  # 表示名 → [lat, lon, 地域, 原綴り]


REGPTS = []


def near_region(lat, lon):
    """近くの地域・町の代表点（日本語名）"""
    if not REGPTS:
        for line in open(ROOT + '/data/regions.txt', encoding='utf-8'):
            if line.strip() and not line.startswith('#'):
                k, ja, la, lo, th = line.rstrip('\n').split('|')
                REGPTS.append((ja, float(la), float(lo), th))
    best = None
    for ja, la, lo, th in REGPTS:
        if '（' in ja or ja in ('フランス', 'ベルギー', 'ロシア戦線', 'ポーランド', 'ドイツ本国', 'イタリア戦線', 'バルカン', 'ルーマニア', 'ウクライナ'):
            continue
        dk = math.hypot(la - lat, (lo - lon) * math.cos(math.radians(lat))) * 111
        lim = 25 if th in ('W', 'H') else 70
        if dk < lim and (best is None or dk < best[0]):
            best = (dk, ja)
    return best[1] if best else None


def place_label(nm, lat, lon, cc, head_ja):
    """地名の表示名。カナ表記が引ければそれ、なければ「原綴り（近くの地域付近）」"""
    if not nm:
        lab = head_ja
    else:
        k = ja_place(nm)
        if k:
            lab = k
        else:
            r = near_region(lat, lon)
            lab = f'{nm}（{r}付近）' if r else nm
    if lab in PL and (abs(PL[lab][0] - lat) > 0.05 or abs(PL[lab][1] - lon) > 0.05):
        # 同じ表示名で別の地点（地域見出しの代表点の上に村があるなど）
        lab2 = lab
        i = 2
        while lab2 in PL and (abs(PL[lab2][0] - lat) > 0.05 or abs(PL[lab2][1] - lon) > 0.05):
            lab2 = f'{lab}・{i}'
            i += 1
        lab = lab2
    if lab not in PL:
        PL[lab] = [round(lat, 3), round(lon, 3), theater_of(lat, lon, cc), nm or head_ja]
    return lab


# ---------------------------------------------------------------- ドイツ
def load_de1914():
    D = {}
    for line in open(ROOT + '/data/de_1914.txt', encoding='utf-8'):
        if not line.strip() or line.startswith('#'):
            continue
        n, g, c, a = line.rstrip('\n').split('|')
        D[n] = (g, c, a)
    return D


GARR = {}


def garrison_point(g):
    from gaz import build, lookup
    if not GARR:
        GARR['I'] = build()
    I = GARR['I']
    alias = {'Straßburg': 'Strasbourg', 'Deutsch Eylau': 'Iława', 'Thorn': 'Toruń', 'Danzig': 'Gdańsk', 'Posen': 'Poznań', 'Bromberg': 'Bydgoszcz', 'Glogau': 'Głogów',
             'Breslau': 'Wrocław', 'Neisse': 'Nysa', 'Königsberg': 'Kaliningrad', 'Insterburg': 'Chernyakhovsk', 'Allenstein': 'Olsztyn', 'Stettin': 'Szczecin',
             'Colmar': 'Colmar', 'Saarburg': 'Sarrebourg', 'Metz': 'Metz', 'Frankfurt (Oder)': 'Frankfurt (Oder)', 'Brandenburg an der Havel': 'Brandenburg an der Havel'}
    g2 = alias.get(g, g)
    r = lookup(I, g2) or lookup(I, g)
    return r


def build_de(units, nat='de'):
    D = load_de1914()
    out = []
    used = collections.Counter()
    for u in units:
        ja, ty, orig = de_name(u['name'])
        g, corps, army = D.get(u['name'], ('', '', ''))
        tr = []
        if g:
            p = garrison_point(g)
            if p:
                lab = place_label(g, p[0], p[1], 'DE' if p[2] not in ('FR', 'PL', 'RU') else 'DE', '')
                tr.append([0, lab])
        rows = u['rows']
        for r in rows:
            t = tdate(r[0])
            if t > TMAX + 0.99:
                continue
            lab = place_label(r[1], r[2], r[3], r[4], r[6])
            if tr and abs(tr[-1][0] - t) < 1e-6:
                tr[-1] = [t, lab]
            elif tr and tr[-1][1] == lab:
                continue
            else:
                if tr and t < tr[-1][0]:
                    t = tr[-1][0]
                tr.append([t, lab])
        if not tr:
            continue
        if g and len(tr) > 1 and tr[1][0] > tidx(1914, 8, 2):
            pass
        start = tr[0][0]
        if not g and start > tidx(1914, 8, 2) and start < tidx(1914, 9, 1) and army:
            start = tidx(1914, 8, 2)
            tr[0][0] = start
        ob = []
        if corps or army:
            sup = (NAT_PRE[nat] + corps) if corps else (NAT_PRE[nat] + army)
            ob.append([tidx(1914, 8, 2) if not g else 0, sup])
            ob.append([tidx(1914, 11), NAT_PRE[nat] + '・上級部隊の記録なし'])
        else:
            ob.append([start, NAT_PRE[nat] + '・上級部隊の記録なし'])
        idn = nat + '_' + re.sub(r'[^A-Za-z0-9]', '', u['name'])
        used[idn] += 1
        if used[idn] > 1:
            idn += str(used[idn])
        first_t = tr[0][0]
        f = ymstr(first_t) if first_t > 0 else '開戦前（常設）'
        out.append({'id': idn, 'nt': NATS.index(nat), 'n': NAT_PRE[nat] + ja, 't': ty, 'c': orig, 'oc': u['name'], 'tr': tr, 'ob': ob, 'f': f, 'src': '251'})
    return out, D


def corps_army_de(D):
    """1914年8月の軍団→軍"""
    arm = {}
    for n, (g, c, a) in D.items():
        if c and a:
            arm.setdefault('独' + c, [[0, '独' + a]])
    for k in range(1, 9):
        arm['独第%d軍' % k] = [[0, TOP['de']]]
    arm['独・上級部隊の記録なし'] = [[0, TOP['de']]]
    return arm


# ---------------------------------------------------------------- 組み立て
def finish(divs):
    for d in divs:
        tr = d['tr']
        d['b'] = tr[0][1]
        d['fl'] = tr[-1][1]
        d['e'] = None
        d['ek'] = None
        last = tr[-1][0]
        d['a'] = d['ob'][-1][1] if d['ob'] else ''
        d.setdefault('cm', [])
        d.setdefault('st', [])
        d['to'] = None
        d['par'] = None
        d['w'] = ''
        nat = NATS[d['nt']]
        d['s'] = f"{NAT_JA[nat]}軍。" + ('所在は『Histories of 251 Divisions』（米AEF情報部、1920）の本文から機械的に拾った概略' if d.get('src') == '251' else '')
    return divs


def load_events():
    E = []
    f = ROOT + '/data/events.txt'
    if not os.path.exists(f):
        return E
    for line in open(f, encoding='utf-8'):
        if not line.strip() or line.startswith('#'):
            continue
        p = line.rstrip('\n').split('|')
        p += [''] * (11 - len(p))
        n, s, e, pl, keys, x, k, star, opp, cmd, res = p[:11]
        E.append(dict(n=n, ds=s, de=e, pl=pl, keys=keys, x=x, k=k, star=star, o=opp, c=cmd, r=res))
    return E


def build_events(E, divs):
    from gaz import build, lookup
    I = build()
    out = []
    for ev in E:
        m = re.match(r'(.*)@([-\d.]+),([-\d.]+)$', ev['pl'])
        if m:
            nm, lat, lon = m.group(1), float(m.group(2)), float(m.group(3))
        else:
            g = lookup(I, ev['pl'])
            if not g:
                print('event place?', ev['pl'])
                continue
            nm, lat, lon = ev['pl'], g[0], g[1]
        lab = place_label(nm, lat, lon, '', '')
        fs = tdate(ev['ds'])
        fe = tdate(ev['de']) + (1 / 30 if len(ev['de']) > 7 else 1)
        s, e = int(math.floor(fs + 1e-6)), int(math.floor(fe - 1e-6))
        # 参加部隊：期間中に地点の近く（120km）にいた部隊
        part = []
        for d in divs:
            for t in (fs, (fs + fe) / 2):
                st = None
                for x in d['tr']:
                    if x[0] <= t:
                        st = x
                if st:
                    p = PL[st[1]]
                    if math.hypot(p[0] - lat, (p[1] - lon) * math.cos(math.radians(lat))) * 111 < 120:
                        part.append(d['id'])
                        break
        out.append({'n': ev['n'], 's': s, 'e': e, 'fs': round(fs, 3), 'fe': round(fe, 3), 'p': lab, 'd': part, 'x': ev['x'], 'k': ev['k'], 'ds': ev['ds'], 'de': ev['de'],
                    'o': ev['o'], 'c': ev['c'], 'r': ev['r'], **({'star': 1} if ev['star'] else {})})
    return out


def load_routes():
    from gaz import build, lookup
    I = build()
    f = ROOT + '/data/routes.txt'
    out = []
    if not os.path.exists(f):
        return out
    for line in open(f, encoding='utf-8'):
        if not line.strip() or line.startswith('#'):
            continue
        k, n, s, e, via = line.rstrip('\n').split('|')
        pts = []
        for v in via.split(';'):
            m = re.match(r'(.*)=([-\d.]+),([-\d.]+)$', v)
            if m:
                pts.append([float(m.group(2)), float(m.group(3))])
                continue
            g = lookup(I, v)
            if not g:
                print('route place?', v)
                continue
            pts.append([g[0], g[1]])
        out.append({'k': k, 'n': n, 's': tdate(s) if s else 0, 'e': tdate(e) if e else 999, 'p': pts})
    return out


def main():
    de = json.load(open(ROOT + '/data/src/de251.json'))
    divs, D = build_de(de)
    arm = corps_army_de(D)
    for n in NATS:
        arm.setdefault(TOP[n], [[0, SIDE[n]]])
    arm['中央同盟国'] = [[0, ROOTHQ]]
    arm['連合国'] = [[0, ROOTHQ]]
    divs = finish(divs)
    events = build_events(load_events(), divs)
    data = {'divs': divs, 'places': PL, 'regions': THEATERS, 'arm': arm, 'events': events, 'rail': load_routes(), 'regs': [], 'ihq': [],
            'nats': [[n, NAT_JA[n], NAT_PRE[n]] for n in NATS]}
    json.dump(data, open(ROOT + '/data/data.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    print(len(divs), 'units', len(PL), 'places', len(events), 'events', os.path.getsize(ROOT + '/data/data.json'))


if __name__ == '__main__':
    main()
