"""墺洪軍・ロシア軍（・オスマン軍）の師団の、1914年10月以降の所在の概略を作る。

やり方
- 師団 → 軍の配属の推移を、典拠の表から作る。
  - ロシア：師団 → 軍団は平時の所属（data/src/ru.json）、軍団 → 軍は data/ru_corps_army.txt（露語版ウィキペディアの軍団・軍の記事）。
    シベリア狙撃兵師団は露語版の各シベリア軍団の記事の「Состав」による。
  - 墺洪：data/ah_oob.txt（独語版ウィキペディアの各軍の記事などに載る、日付つきの戦闘序列）。開戦時の軍団 → 軍は make_ahru1914.py の表。
  - オスマン：data/ot_oob.txt（英語版ウィキペディアの軍団の記事の日付別の戦闘序列、Erickson による）。
- 軍の戦区の代表点（data/army_sectors.txt、概略）を求め、その時点の前線の線の上で、同じ軍の師団を軍団・番号の順に約12km間隔で並べ、
  自軍の側へ約15km下げた点を師団の所在とする。前線の線がない戦域（コーカサス・ルーマニア・パレスチナなど）は代表点の周りに並べる。
- 配属の記録と記録の間は、前の配属のまま続くものとする。最後の記録から12か月を過ぎたら「所在は未収録」とする。

したがって所在は「どの軍の戦区にいたか」を表す概略で、師団の実際の位置ではない。
使い方: python3 scripts/make_wartime.py   （make_ahru1914.py の後に。data/src/ah2.json・ru2.json・ot.json を書く）"""
import os, re, sys, json, math, bisect, datetime as dt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shapely.geometry import LineString, Point

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = lambda s: dt.date(*map(int, s.split('-')))
S = lambda d: d.isoformat()


def tnum(s):
    d = D(s)
    return (d.year - 1914) * 12 + (d.month - 1) + (d.day - 1) / 31


# ---------------------------------------------------------------- 表の読み込み
def read_table(path):
    out = []
    for line in open(path, encoding='utf-8'):
        if not line.strip() or line.startswith('#'):
            continue
        out.append(line.rstrip('\n').split('|'))
    return out


SECT = {}
for a, d, la, lo, ln, nm in read_table(ROOT + '/data/army_sectors.txt'):
    SECT.setdefault(a, []).append((D(d), float(la), float(lo), ln, nm))
for a in SECT:
    SECT[a].sort()


def sector(army, d):
    """軍の戦区の代表点（日付の間は補間）。軍がまだない・もうないときは None"""
    L = SECT.get(army)
    if not L or d < L[0][0] or d > L[-1][0]:
        return None
    for i in range(len(L) - 1):
        a, b = L[i], L[i + 1]
        if a[0] <= d <= b[0]:
            f = (d - a[0]).days / max(1, (b[0] - a[0]).days)
            # 戦域が大きく移る（鉄道輸送）ときは補間しない（約300km以上）
            if math.hypot(b[1] - a[1], (b[2] - a[2]) * 0.65) > 3:
                f = 0 if f < 0.5 else 1
            src = a if f < 0.5 else b
            return (a[1] + (b[1] - a[1]) * f, a[2] + (b[2] - a[2]) * f, src[3], src[4])
    a = L[-1]
    return (a[1], a[2], a[3], a[4])


F = json.load(open(ROOT + '/front/front.json'))
FR = sorted(F['fronts'], key=lambda f: f['t'])
FT = [f['t'] for f in FR]
_lc = {}


def lines_at(t):
    i = bisect.bisect_right(FT, t + 1e-6) - 1
    if i < 0:
        return {}
    if i not in _lc:
        out = {}
        f = FR[i]
        for lid, L in zip(f['id'], f['l']):
            pts = list(zip(L[0::2], L[1::2]))
            if len(pts) >= 2:
                out[lid] = LineString([(x * math.cos(math.radians(y)), y) for x, y in pts])
        _lc[i] = out
    return _lc[i]


REF = {'ru': (55.75, 37.6), 'ah': (48.2, 16.4), 'ah_I': (47.3, 13.5), 'ot': (41.0, 29.0)}
SPACING, BACK = 0.11, 0.14  # 師団の間隔（約12km）、前線からの下げ幅（約15km）


def place(army, nat, d, idx, n):
    sc = sector(army, d)
    if not sc:
        return None
    la, lo, ln, nm = sc
    k = math.cos(math.radians(la))
    t = tnum(S(d))
    line = lines_at(t).get(ln) if ln in 'EIS' else None
    if line is not None:
        q = Point(lo * k, la)
        if line.distance(q) < 1.6:
            s0 = line.project(q) + (idx - (n - 1) / 2) * SPACING
            s0 = max(0.0, min(line.length, s0))
            p = line.interpolate(s0)
            a = line.interpolate(max(0, s0 - 0.03))
            b = line.interpolate(min(line.length, s0 + 0.03))
            tx, ty = b.x - a.x, b.y - a.y
            nr = math.hypot(tx, ty) or 1
            nx, ny = -ty / nr, tx / nr
            ref = REF[nat + ('_I' if ln == 'I' and nat == 'ah' else '')]
            rx, ry = ref[1] * math.cos(math.radians(ref[0])), ref[0]
            if (rx - p.x) * nx + (ry - p.y) * ny < 0:
                nx, ny = -nx, -ny
            back = BACK * (1 + 0.6 * (idx % 2))  # 一つおきに少し下げて、二線に並べる
            y = p.y + ny * back
            x = (p.x + nx * back) / math.cos(math.radians(y))
            return (round(y, 3), round(x, 3), nm)
    # 前線の線がない戦域：代表点の周りに格子状に並べる
    cols = max(1, math.ceil(math.sqrt(n)))
    r, c = divmod(idx, cols)
    y = la + (r - (math.ceil(n / cols) - 1) / 2) * SPACING
    x = lo + (c - (cols - 1) / 2) * SPACING / k
    return (round(y, 3), round(x, 3), nm)


def track(assign, nat, members, start, stop, maxhold=365):
    """assign: [(date, army, corps)]（日付順）。members(army, d) → その軍の師団キーの並び。所在の行と上級部隊の推移を返す"""
    rows, ob = [], []
    if not assign:
        return rows, ob, None
    d = max(start, assign[0][0])
    last_rec = assign[-1][0]
    end = None
    prev = None
    while d <= stop:
        cur = None
        for a in assign:
            if a[0] <= d:
                cur = a
        if cur is None:
            d += dt.timedelta(days=15)
            continue
        if (d - cur[0]).days > maxhold and cur is assign[-1]:
            end = d
            break
        army, corps, key = cur[1], cur[2], cur[3]
        mem = members(army, d)
        if key not in mem:
            mem = sorted(mem + [key])
        p = place(army, nat, d, mem.index(key), len(mem))
        if p is None:  # 軍の戦区の表にまだない（または編成前）の時期は、前の所在のまま
            d += dt.timedelta(days=15)
            continue
        if not ob or ob[-1][1] != corps:
            ob.append([S(d), corps])
        if prev is None or math.hypot(p[0] - prev[0], (p[1] - prev[1]) * 0.65) > 0.1:
            rows.append([S(d), '', p[0], p[1], '', '', f'{army}の戦区（{p[2]}付近）'])
            prev = p
        d += dt.timedelta(days=15)
    if end is None and d > stop:
        end = stop
    return rows, ob, end


# ---------------------------------------------------------------- ロシア
ROMS = {'I': 1, 'II': 2, 'III': 3, 'IV': 4, 'V': 5, 'VI': 6, 'VII': 7}
SIB = {1: 1, 2: 1, 4: 2, 5: 2, 3: 3, 7: 3, 8: 3, 9: 4, 10: 4, 6: 5}  # シベリア狙撃兵師団 → シベリア軍団（露語版の各軍団の記事の「Состав」）
SECOND = {50: '露第5シベリア軍団', 79: '露第5シベリア軍団'}  # 第二線師団で軍団のわかるもの


def build_ru():
    R = json.load(open(ROOT + '/data/src/ru.json'))
    ca = {}
    for c, d, a, src in read_table(ROOT + '/data/ru_corps_army.txt'):
        ca.setdefault(c, []).append((D(d), a))
    for c, L in R['arm'].items():
        if c.endswith('軍団'):
            for d, a in L:
                ca.setdefault(c, []).append((D(d), a))
    for c in ca:
        ca[c] = sorted(set(ca[c]))
    units = R['units']
    # シベリア狙撃兵師団（9月から西部へ）
    for n, cn in SIB.items():
        units.append({'key': f'сиб{n}', 'ja': f'第{n}シベリア狙撃兵師団', 't': 'inf', 'orig': f'{n}-я Сибирская стрелковая дивизия', 'rows': [],
                      'ob': [['1914-09-01', f'露第{cn}シベリア軍団']], 'garr': '平時はシベリア・極東に駐屯（地図の範囲外）'})
    div_corps = {}
    for u in units:
        c = u['ob'][-1][1]
        m = re.search(r'(\d+)', u['key'])
        if c.endswith('記録なし') and m and int(m.group(1)) in SECOND and 'пех' in u['key']:
            c = SECOND[int(m.group(1))]
        if c in ca:
            div_corps[u['key']] = c
    assign = {}
    for k, c in div_corps.items():
        assign[k] = [(d, a, c, k) for d, a in ca[c]]

    def members(army, d):
        out = []
        for k, A in assign.items():
            cur = None
            for a in A:
                if a[0] <= d:
                    cur = a
            if cur and cur[1] == army:
                out.append((cur[2], k))
        return [k for c, k in sorted(out, key=lambda x: (x[0], int(re.search(r'\d+', x[1]).group(0)) if re.search(r'\d+', x[1]) else 0))]

    arm = dict(R['arm'])
    for c, L in ca.items():
        arm[c] = [[S(d), a] for d, a in L]
    FRONT = {'露第10軍': '露北西方面軍', '露第12軍': '露北西方面軍', '露第13軍': '露北西方面軍', '露第11軍': '露南西方面軍', '露特別軍': '露南西方面軍', '露第7軍': '露大本営直轄'}
    for a, f in FRONT.items():
        arm.setdefault(a, [['1914-08-01', f]])
    n_ok = 0
    for u in units:
        k = u['key']
        if k not in assign:
            continue
        start = D('1914-10-01') if u['rows'] else D('1914-09-15')
        rows, ob, end = track(assign[k], 'ru', members, start, D('1918-02-15'))
        if not rows:
            continue
        u['rows'] = [r for r in u['rows'] if r[0] < S(start)] + rows
        u['ob'] = [x for x in u['ob'] if x[0] < S(start)] + ob if u['ob'][0][0] < S(start) else ob
        u['end'] = S(end) if end else '1918-03-01'
        n_ok += 1
    units = [u for u in units if u['rows']]
    json.dump({'units': units, 'arm': arm}, open(ROOT + '/data/src/ru2.json', 'w'), ensure_ascii=False, indent=0)
    print('ru', len(units), 'units,', n_ok, 'with wartime tracks')


# ---------------------------------------------------------------- 墺洪
AH_ARMY_KEY = {'1': '墺第1軍', '2': '墺第2軍', '3': '墺第3軍', '4': '墺第4軍', '5': '墺第5軍', '6': '墺第6軍', '7': '墺第7軍', '10': '墺第10軍', '11': '墺第11軍',
               'I1': '墺第1イゾンツォ軍', 'I2': '墺第2イゾンツォ軍', 'DE14': '独第14軍', 'SUED': '独南軍'}
HONVED = {20, 23, 37, 38, 39, 40, 41, 42, 51, 61, 64, 70, 71, 72, 74, 155}
SCHUTZEN = {13, 21, 22, 26, 43, 44, 45, 46, 54}
LANDSTURM = {92, 93, 94, 106}


def ah_key(n, units):
    for p in ('ID', 'LID', 'HID'):
        if f'{p}{n}' in units:
            return f'{p}{n}'
    return ('HID' if n in HONVED else 'LID' if n in SCHUTZEN else 'ID') + str(n)


def build_ah():
    A = json.load(open(ROOT + '/data/src/ah.json'))
    U = {u['key']: u for u in A['units']}
    assign = {}
    # 開戦時の軍団の軍を 1914年10月の起点にする
    for k, u in U.items():
        c = u['ob'][-1][1]
        a = A['arm'].get(c, [[None, None]])[-1][1]
        if a:
            assign.setdefault(k, []).append((D('1914-10-01'), a, c, k))
    for d, a, c, divs, src in read_table(ROOT + '/data/ah_oob.txt'):
        for n in divs.split(','):
            n = int(n.strip())
            k = ah_key(n, U)
            if k not in U:
                ty = 'pzg' if k.startswith(('HID', 'LID')) else ('sec' if n in LANDSTURM else 'inf')
                ja = f'第{n}' + ('ホンヴェード歩兵師団' if k.startswith('HID') else 'ラントヴェーア（狙撃兵）師団' if k.startswith('LID') else '国民軍（ラントシュトゥルム）歩兵師団' if n in LANDSTURM else '歩兵師団')
                orig = f'{n}. ' + ('Honvéd-Infanteriedivision' if k.startswith('HID') else 'Schützendivision' if k.startswith('LID') else 'Landsturm-Infanteriedivision' if n in LANDSTURM else 'Infanteriedivision')
                U[k] = {'key': k, 'ja': ja, 't': ty, 'orig': orig, 'rows': [], 'ob': [], 'garr': '開戦後に編成された師団（またはラントシュトゥルムなどからの改編）'}
            assign.setdefault(k, []).append((D(d), AH_ARMY_KEY[a], c, k))
    # 公刊戦史の本文から機械的に拾った組（data/ah_oulk.txt）で、戦闘序列の間を埋める。戦闘序列の日付から45日以内のものは使わない
    if os.path.exists(ROOT + '/data/ah_oulk.txt'):
        for d, a, c, n, src in read_table(ROOT + '/data/ah_oulk.txt'):
            k = ah_key(int(n), U)
            if k not in U:
                continue
            dd = D(d)
            if any(abs((dd - x[0]).days) <= 45 for x in assign.get(k, [])[1:]):
                continue
            assign.setdefault(k, []).append((dd, AH_ARMY_KEY[a], c, k))
    for k in assign:
        assign[k].sort()

    def members(army, d):
        out = []
        for k, L in assign.items():
            cur = None
            for x in L:
                if x[0] <= d:
                    cur = x
            if cur and cur[1] == army and (d - cur[0]).days <= 365:
                out.append((cur[2], int(re.search(r'\d+', k).group(0)), k))
        return [k for c, n, k in sorted(out)]

    arm = dict(A['arm'])
    for k, L in assign.items():
        for d, a, c, _ in L:
            if c.startswith(('墺', '独')) and c.endswith('軍'):
                continue
            arm.setdefault(c, [])
            if not arm[c] or arm[c][-1][1] != a:
                arm[c].append([S(d), a])
    for c in arm:
        arm[c].sort()
    n_ok = 0
    for k, u in U.items():
        if k not in assign:
            continue
        start = D('1914-10-01') if u['rows'] else assign[k][0][0]
        rows, ob, end = track(assign[k], 'ah', members, start, D('1918-11-03'))
        if not rows:
            continue
        u['rows'] = [r for r in u['rows'] if r[0] < S(start)] + rows
        u['ob'] = [x for x in u['ob'] if x[0] < S(start)] + ob
        u['end'] = S(end) if end else '1918-11-04'
        n_ok += 1
    units = [u for u in U.values() if u['rows']]
    json.dump({'units': units, 'arm': arm}, open(ROOT + '/data/src/ah2.json', 'w'), ensure_ascii=False, indent=0)
    print('ah', len(units), 'units,', n_ok, 'with wartime tracks')


# ---------------------------------------------------------------- オスマン帝国
OT_TH = {'Thrace': 'トラキア', 'Gallipoli': 'ガリポリ', 'Caucasus': 'コーカサス', 'Moving to Third Army': 'コーカサス', 'Syria': 'シリア',
         'Syria-Palestine': 'シリア・パレスチナ', 'Palestine': 'パレスチナ', 'Mesopotamia': 'メソポタミア', 'Romania': 'ルーマニア', 'Galicia': 'ガリツィア',
         'Macedonian Front': 'マケドニア', 'Anatolia': 'アナトリア'}
ROMN = {'I': 1, 'II': 2, 'III': 3, 'IV': 4, 'V': 5, 'VI': 6, 'VII': 7, 'VIII': 8, 'IX': 9, 'X': 10, 'XI': 11, 'XII': 12, 'XIII': 13, 'XIV': 14, 'XV': 15,
        'XVI': 16, 'XVII': 17, 'XVIII': 18, 'XIX': 19, 'XX': 20, 'XXI': 21, 'XXII': 22}


def build_ot():
    assign = {}
    for d, c, th, divs in read_table(ROOT + '/data/ot_oob.txt'):
        if th not in OT_TH:
            continue
        a = f'土・{OT_TH[th]}方面'
        corps = f'土第{ROMN[c]}軍団'
        for n in divs.split(','):
            k = f'OT{int(n)}'
            assign.setdefault(k, [])
            if (D(d), a, corps, k) not in assign[k]:
                assign[k].append((D(d), a, corps, k))
    for k in assign:
        assign[k].sort()

    def members(army, d):
        out = []
        for k, L in assign.items():
            cur = None
            for x in L:
                if x[0] <= d:
                    cur = x
            if cur and cur[1] == army and (d - cur[0]).days <= 365:
                out.append((cur[2], int(k[2:]), k))
        return [k for c, n, k in sorted(out)]

    arm = {}
    for k, L in assign.items():
        for d, a, c, _ in L:
            arm.setdefault(c, [])
            if not arm[c] or arm[c][-1][1] != a:
                arm[c].append([S(d), a])
    for c in arm:
        arm[c] = sorted({tuple(x) for x in arm[c]})
        arm[c] = [list(x) for x in arm[c]]
    units = []
    for k, L in sorted(assign.items(), key=lambda x: int(x[0][2:])):
        n = int(k[2:])
        rows, ob, end = track(L, 'ot', members, L[0][0], D('1918-10-30'))
        if not rows:
            continue
        units.append({'key': k, 'ja': f'第{n}歩兵師団', 't': 'inf', 'orig': f'{n}. Piyade Tümeni', 'rows': rows, 'ob': ob,
                      'end': S(end) if end else '1918-10-31', 'garr': ''})
    json.dump({'units': units, 'arm': arm}, open(ROOT + '/data/src/ot.json', 'w'), ensure_ascii=False, indent=0)
    print('ot', len(units), 'units')


if __name__ == '__main__':
    build_ru()
    build_ah()
    build_ot()
