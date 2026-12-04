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


# ---------------------------------------------------------------- フランス（仏語版 Wikipedia = AFGG 第10巻）
PRE2NAT = {v: k for k, v in NAT_PRE.items()}


def rows_to_tr(rows):
    tr = []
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
    return tr


def build_fr(units, nat='fr'):
    out = []
    for u in units:
        tr = rows_to_tr(u['rows'])
        if not tr:
            continue
        ob = []
        spans = sorted(u['armies'])
        for a, b, n in spans:
            ta, tb = tdate(a), tdate(b) + 1 / 30
            if ob and ob[-1][1] == n:
                continue
            if ob and ta - ob[-1][2] > 0.07:
                ob.append([round(ob[-1][2], 3), '仏・総司令部予備または移動中', ta])
            ob.append([round(ta, 3), n, tb])
        ob = [[x[0], x[1]] for x in ob]
        if not ob:
            ob = [[tr[0][0], '仏・上級部隊の記録なし']]
        e = tdate(u['end']) if u.get('end') else None
        d = {'id': nat + '_' + u['key'], 'nt': NATS.index(nat), 'n': NAT_PRE[nat] + u['ja'], 't': u['t'], 'c': u['orig'], 'oc': u['title'], 'tr': tr, 'ob': ob,
             'f': ymstr(tr[0][0]), 'src': 'frwiki', 'org': u.get('org')}
        if e and e < TMAX:
            d['e_'] = e
        out.append(d)
    return out


def build_us(units, nat='us'):
    out = []
    for u in units:
        n = u['num']
        tr = rows_to_tr(u['rows'])
        if not tr:
            continue
        ob = []
        last = None
        for ds, k, nm in sorted(u['sups'], key=lambda x: (x[0], x[1] != 'corps')):
            if k != 'corps' and any(x[0] == ds and x[1] == 'corps' for x in u['sups']):
                continue
            if nm == last:
                continue
            ob.append([tdate(ds), nm])
            last = nm
        if not ob:
            ob = [[tr[0][0], '米・上級部隊の記録なし']]
        kind = '正規軍' if n <= 20 else ('州兵' if n <= 42 else '国民軍')
        out.append({'id': f'{nat}_{n}', 'nt': NATS.index(nat), 'n': f'米第{n}歩兵師団', 't': 'inf', 'c': f'{n}th Division'.replace('1th', '1st').replace('2th', '2d').replace('3th', '3d').replace('11st', '11th').replace('12d', '12th').replace('13d', '13th'),
                    'oc': f'{n}th Division ({kind})', 'tr': tr, 'ob': ob, 'f': ymstr(tr[0][0]), 'src': 'usoob'})
    return out


def build_gb(units, nat='gb'):
    out = []
    for u in units:
        if u['key'].startswith('cav') and int(u['key'][3:]) > 5:
            continue
        tr = rows_to_tr(u['rows'])
        if not tr:
            continue
        ob = []
        for ds, c, a in u['sups']:
            n = c or a
            if not n or (ob and ob[-1][1] == n):
                continue
            ob.append([tdate(ds), n])
        if not ob:
            ob = [[tr[0][0], '英・上級部隊の記録なし']]
        out.append({'id': f"{nat}_{u['key']}", 'nt': NATS.index(nat), 'n': '英' + u['ja'], 't': u['t'], 'c': u['orig'], 'oc': u['orig'], 'tr': tr, 'ob': ob,
                    'f': ymstr(tr[0][0]), 'src': 'becke'})
    return out


def corps_army_gb(units, arm):
    C = collections.defaultdict(collections.Counter)
    for u in units:
        for ds, c, a in u['sups']:
            if c and a:
                C[c][(ymstr(tdate(ds)), a)] += 1
    for c, cnt in C.items():
        L = []
        for ym, a in sorted(cnt):
            t = tdate(ym)
            if not L or L[-1][1] != a:
                L.append([t, a])
        arm[c] = L


def corps_army_us(units, arm):
    """同じ日に軍団と軍が並んで出てくる記述から、軍団 → 軍を組み立てる（多数決の概略）"""
    C = collections.defaultdict(collections.Counter)
    for u in units:
        S = collections.defaultdict(list)
        for ds, k, nm in u['sups']:
            S[ds].append((k, nm))
        for ds, L in S.items():
            cs = [nm for k, nm in L if k == 'corps']
            ar = [nm for k, nm in L if k == 'army']
            if len(cs) == 1 and len(ar) == 1:
                C[cs[0]][(ymstr(tdate(ds)), ar[0])] += 1
    for c, cnt in C.items():
        seq = sorted(cnt)
        L = []
        for ym, a in seq:
            t = tdate(ym)
            if not L or L[-1][1] != a:
                L.append([t, a])
        arm[c] = L


def build_simple(units, nat, src):
    """開戦時の編制だけの師団（墺洪・露）。ob の日付は文字列、end 以降は所在未収録"""
    out = []
    for u in units:
        tr = rows_to_tr(u['rows'])
        if not tr:
            continue
        ob = [[tdate(a), n] for a, n in u['ob']]
        d = {'id': f"{nat}_{u['key']}", 'nt': NATS.index(nat), 'n': NAT_PRE[nat] + u['ja'], 't': u['t'], 'c': u['orig'], 'oc': u['orig'], 'tr': tr, 'ob': ob,
             'f': '開戦前（常設）' if u['rows'][0][0] < '1914-07' else ymstr(tr[0][0]), 'src': src, 'garr': u.get('garr', '')}
        if u.get('end'):
            d['e_'] = tdate(u['end'])
            d['ek_'] = 'nodata'
        out.append(d)
    return out


def arm_for(divs, arm):
    """上級部隊の名前（「仏第5軍」など）から、その国の総司令部への上下関係を補う"""
    for d in divs:
        for t, n in d['ob']:
            if n in arm:
                continue
            nat = PRE2NAT.get(n[0])
            if nat:
                arm[n] = [[0, TOP[nat]]]


# ---------------------------------------------------------------- 前線をまたいだ所在を自軍の側へ寄せる
CPN = {'de', 'ah', 'ot', 'bg'}


def snap_to_front(divs):
    """所在が前線の敵側にあるとき（前線の線は概略、所在は村や戦場の代表点なので、前線のすぐ近くでは左右が入れ違う）、
    また前線から6km以内にあるときは、前線の最も近い点から自軍の側へ9km離した位置に置き直す（地図で両軍の印が重ならないように）。
    部隊がとどまっている間に前線が動いた場合も、10日ごとに確かめて置き直す。前線から60km以上離れた所在はそのまま。
    置き直した所在は地名に「＊」を付ける。"""
    from shapely.geometry import Point, Polygon, LineString
    from shapely.ops import nearest_points
    F = json.load(open(ROOT + '/front/front.json'))
    fr = sorted(F['fronts'], key=lambda f: f['t'])
    ts = [f['t'] for f in fr]
    import bisect
    cache = {}

    def lines_at(t):
        i = bisect.bisect_right(ts, t + 1e-6) - 1
        if i < 0:
            return []
        if i in cache:
            return cache[i]
        out = []
        f = fr[i]
        for lid, L in zip(f['id'], f['l']):
            pts = list(zip(L[0::2], L[1::2]))
            if len(pts) < 2:
                continue
            if lid == 'W':
                cp = Polygon(pts + [(pts[-1][0], 30), (60, 30), (60, 72), (pts[0][0], 72)]).buffer(0)
            elif lid == 'E':
                cp = Polygon(pts + [(pts[-1][0], 30), (-12, 30), (-12, 72), (pts[0][0], 72)]).buffer(0)
            elif lid == 'I':
                en = Polygon(pts + [(pts[-1][0] + 0.4, 45.3), (14.5, 44.0), (6.0, 44.0), (6.0, 46.6)]).buffer(0)
                cp = Polygon([(5, 44), (20, 44), (20, 48.5), (5, 48.5)]).difference(en)
            elif lid == 'S':
                en = Polygon(pts + [(pts[-1][0] + 1, pts[-1][1]), (26, 35), (18, 35), (pts[0][0] - 1, pts[0][1])]).buffer(0)
                cp = Polygon([(17, 39), (27, 39), (27, 46), (17, 46)]).difference(en)
            else:
                continue
            lat0 = sum(p[1] for p in pts) / len(pts)
            k = math.cos(math.radians(lat0))
            out.append((LineString(pts), cp, k))
        cache[i] = out
        return out

    def snap(lat, lon, t, cpside):
        q = Point(lon, lat)
        for line, cp, k in lines_at(t):
            npt = nearest_points(line, q)[0]
            dx, dy = (lon - npt.x) * k * 111, (lat - npt.y) * 111
            dk = math.hypot(dx, dy)
            if dk > 60:
                continue
            ins = cp.contains(q)
            ok = ins if cpside else not ins
            if ok and dk >= 6:
                return None
            # 自軍の側の向き：線の向きに垂直な二方向のうち、自軍の側に入るほう
            seg_d = 0.02
            a = line.interpolate(max(0, line.project(npt) - seg_d))
            b = line.interpolate(min(line.length, line.project(npt) + seg_d))
            tx, ty = (b.x - a.x) * k, (b.y - a.y)
            nrm = math.hypot(tx, ty) or 1
            nx, ny = -ty / nrm, tx / nrm
            for sgn in (1, -1):
                cx = npt.x + sgn * nx * 9 / 111 / k
                cy = npt.y + sgn * ny * 9 / 111
                inside = cp.contains(Point(cx, cy))
                if inside == cpside:
                    return (round(cy, 3), round(cx, 3))
            return None
        return None

    variants = {}
    n_moved = 0
    for d in divs:
        nat = NATS[d['nt']]
        if d.get('ek_') == 'nodata' and d.get('e_', 99) <= 9.5:
            continue
        cpside = nat in CPN
        tr = d['tr']
        end = d.get('e_', TMAX + 1)
        new = []
        for i, (t0, lab) in enumerate(tr):
            t1 = tr[i + 1][0] if i + 1 < len(tr) else end
            base = PL[lab]
            samples = [t0]
            g = math.floor(t0 * 3 + 1) / 3
            while g < t1 - 1e-6 and g <= TMAX + 0.99:
                samples.append(g)
                g += 1 / 3
            last = None
            for k_, ts_ in enumerate(samples):
                sp = snap(base[0], base[1], ts_, cpside)
                key_ = sp or (base[0], base[1])
                if k_ > 0 and key_ == last:
                    continue
                if k_ > 0 and last is not None and sp and abs(key_[0] - last[0]) < 0.02 and abs(key_[1] - last[1]) < 0.03:
                    continue
                if sp:
                    vk = (lab, sp)
                    if vk not in variants:
                        nm = lab + '＊'
                        j = 2
                        while nm in PL:
                            nm = f'{lab}＊{j}'
                            j += 1
                        PL[nm] = [sp[0], sp[1], PL[lab][2], PL[lab][3]]
                        variants[vk] = nm
                    new.append([round(ts_, 3), variants[vk]])
                    n_moved += 1
                else:
                    new.append([round(ts_, 3), lab])
                last = key_
        # 同じ表示名が続くものはまとめる
        out = []
        for x in new:
            if out and out[-1][1] == x[1]:
                continue
            out.append(x)
        d['tr'] = out
    print('front snap:', n_moved, 'points moved,', len(variants), 'variant places')


# ---------------------------------------------------------------- 組み立て
def finish(divs):
    for d in divs:
        tr = d['tr']
        d['b'] = tr[0][1]
        d['fl'] = tr[-1][1]
        d['e'] = d.pop('e_', None)
        d['ek'] = d.pop('ek_', None) or ('disbanded' if d['e'] is not None else None)
        last = tr[-1][0]
        d['a'] = d['ob'][-1][1] if d['ob'] else ''
        d.setdefault('cm', [])
        d.setdefault('st', [])
        d['to'] = None
        d['par'] = None
        d['w'] = ''
        nat = NATS[d['nt']]
        SRC = {'251': '所在は『Histories of 251 Divisions』（米AEF情報部、1920）の本文から機械的に拾った概略',
               'becke': '所在は、英国公刊戦史 Becke『Order of Battle of Divisions』に並ぶ戦闘への参加を、戦闘呼称委員会の呼称の期間・地点に当てた概略（戦闘と戦闘の間の所在は表さない）。上級部隊は同書の戦闘ごとの [軍団, 軍] による',
               'grwar_ah': '開戦時の編制（師団と軍団）はルミャンツェフ『1914年8月の動員後のオーストリア＝ハンガリー軍の編制と構成の便覧』（grwar.ru）。' + d.get('garr', '') + '。1914年10月以降は、独語版ウィキペディアの墺洪軍の各軍の記事などに載る日付つきの戦闘序列（多くは墺洪公刊戦史による）から、どの軍に属したかをたどり、その軍の戦区の前線沿いに並べた概略（実際の位置ではない）。戦闘序列と戦闘序列の間は前の配属のまま、最後の記録から1年で「未収録」とした',
               'grwar_ru': '開戦時の編制（師団と軍団）と平時の司令部所在地はズヴェギンツォフ『1914年のロシア軍 詳細配置』（grwar.ru）。' + (d.get('garr', '') + '。' if d.get('garr') else '') + '1914年10月以降は、軍団の軍への配属の推移（露語版ウィキペディアの軍団・軍の記事）から師団の属した軍をたどり、その軍の戦区の前線沿いに並べた概略（実際の位置ではない）。記録の間は前の配属のまま、最後の記録から1年で「未収録」とした',
               'enwiki_ot': '所在は、英語版ウィキペディアのオスマン軍の各軍団の記事に載る日付別の戦闘序列（Erickson『Ordered to Die』による）から、師団の属した軍団の戦域をたどり、戦域の代表点の周りに並べた概略（実際の位置ではない）。記録の間は前の配属のまま、最後の記録から1年で「未収録」とした',
               'enwiki_dom': f"{d.get('dom', '')}の師団。所在は英語版ウィキペディアの記事の本文に出る戦闘名を戦闘呼称委員会の呼称などに当てた概略（記事が触れた戦闘をそのまま拾うので、加わっていない戦闘が混じることがある）。軍団への配属は一般的な戦史による概略",
               'usoob': '所在と上級部隊は、米国の公刊『Order of Battle of the United States Land Forces in the World War』第2巻の「Record of Events」の文から機械的に拾った概略',
               'frwiki': '所在と軍への配属は、仏語版ウィキペディアの記事（公刊戦史 AFGG 第10巻の師団の経過による）から機械的に拾った概略' + (f'。平時からの所属軍団は{d["org"]}' if d.get('org') else '')}
        d['s'] = f"{NAT_JA[nat]}軍。" + SRC.get(d.get('src'), '')
        d.pop('org', None)
        d.pop('garr', None)
        d.pop('dom', None)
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
    if os.path.exists(ROOT + '/data/src/fr.json'):
        divs += build_fr(json.load(open(ROOT + '/data/src/fr.json')))
    if os.path.exists(ROOT + '/data/src/us.json'):
        U = json.load(open(ROOT + '/data/src/us.json'))
        divs += build_us(U)
        corps_army_us(U, arm)
    if os.path.exists(ROOT + '/data/src/gb.json'):
        G = json.load(open(ROOT + '/data/src/gb.json'))
        divs += build_gb(G)
        corps_army_gb(G, arm)
    if os.path.exists(ROOT + '/data/src/dom.json'):
        for u in json.load(open(ROOT + '/data/src/dom.json')):
            tr = rows_to_tr(u['rows'])
            if not tr:
                continue
            divs.append({'id': 'gb_' + u['key'], 'nt': NATS.index('gb'), 'n': '英' + u['ja'], 't': u['t'], 'c': u['orig'], 'oc': u['orig'] + f"（{u['dom']}）", 'tr': tr,
                         'ob': [[tdate(a), n] for a, n in u['ob']], 'f': ymstr(tr[0][0]), 'src': 'enwiki_dom', 'dom': u['dom']})
    for nat, f, src in (('ah', 'ah2.json', 'grwar_ah'), ('ru', 'ru2.json', 'grwar_ru'), ('ot', 'ot.json', 'enwiki_ot')):
        if not os.path.exists(ROOT + '/data/src/' + f):
            f = f.replace('2.json', '.json')  # 開戦後の経過（make_wartime.py）がまだないときは開戦時だけ
        if os.path.exists(ROOT + '/data/src/' + f):
            X = json.load(open(ROOT + '/data/src/' + f))
            divs += build_simple(X['units'], nat, src)
            for k, L in X['arm'].items():
                arm.setdefault(k, [[tdate(a), n] for a, n in L])
    for f, top in (('露北西方面軍', 'ru'), ('露南西方面軍', 'ru'), ('露大本営直轄', 'ru')):
        arm.setdefault(f, [[0, TOP[top]]])
    arm_for(divs, arm)
    snap_to_front(divs)
    for n in NATS:
        arm.setdefault(TOP[n], [[0, SIDE[n]]])
    for k in list(arm):  # 親としてだけ出てくる司令部（「英第4軍」など）にも上を補う
        for t, par in arm[k]:
            if par not in arm and PRE2NAT.get(par[:1]):
                arm[par] = [[0, TOP[PRE2NAT[par[:1]]]]]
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
