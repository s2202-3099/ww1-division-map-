"""『Histories of Two Hundred and Fifty-One Divisions of the German Army』（米AEF情報部、1920）の本文から、
師団ごとに日付と所在を機械的に拾い、data/src/de251.json に書く。

本文は年ごとの見出し（1914. など）と地域見出し（CHAMPAGNE. など）の下に番号つきの段落が並ぶ。
文ごとに、日付（月・日、「初め・中ごろ・末」）と地名を拾い、地名は地域見出しの代表点の近く（戦域の中）で地名辞典から引く。
地名が引けない段落は、地域見出しの代表点に置く。日付のない文は直前の日付を引き継ぐ。
使い方: python3 scripts/extract_de251.py <55620-0.txt>"""
import os, re, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gaz import build, lookup, dist, key

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TH = {'W': set('FR BE LU DE NL'.split()), 'H': set('DE FR PL LU'.split()), 'E': set('PL LT LV EE BY UA RU DE MD'.split()),
      'R': set('RO MD UA BG'.split()), 'B': set('RS MK GR BG AL ME XK BA'.split()), 'I': set('IT SI AT HR'.split()),
      'M': set('TR SY IL PS IQ GE AM AZ JO SA LB'.split())}
REACH = {'W': 70, 'H': 400, 'E': 260, 'R': 220, 'B': 260, 'I': 140, 'M': 600}

MON = {'january': 1, 'jan': 1, 'february': 2, 'feb': 2, 'march': 3, 'mar': 3, 'april': 4, 'apr': 4, 'may': 5, 'june': 6, 'jun': 6,
       'july': 7, 'jul': 7, 'august': 8, 'aug': 8, 'september': 9, 'sept': 9, 'sep': 9, 'october': 10, 'oct': 10, 'november': 11, 'nov': 11,
       'december': 12, 'dec': 12}
MONRE = r'(January|February|March|April|May|June|July|August|September|October|November|December|Jan\.|Feb\.|Mar\.|Apr\.|Aug\.|Sept?\.|Oct\.|Nov\.|Dec\.)'
ORD = r'(\d{1,2})(?:st|d|nd|rd|th)?'
STOP = set('''the a an in at on of to by from for with and or but it its this that these those he she they we was were is are be been had has have
division divisions regiment regiments brigade brigades battalion battalions company army armies corps group guard guards reserve landwehr landsturm ersatz bavarian
prussian saxon wurttemberg wurttemberger hessian german germans french british english american americans russian russians italian roumanian rumanian serbian
belgian portuguese canadian australian scottish allied allies entente austrian austrians bulgarian turkish turks hungarian austro
january february march april may june july august september october november december jan feb mar apr aug sept sep oct nov dec
north south east west northeast northwest southeast southwest northern southern eastern western upper lower central
during after before about around near between toward towards until since while when where which who whom what then there here
relieved reenforced reinforced engaged entrained detrained arrived went returned remained took held fought attacked withdrawn sent transferred moved
losses lost prisoners men officers casualties offensive defensive attack attacks battle battles sector sectors front line lines region trench trenches
hill hills wood woods forest canal river lake plateau farm ridge heights valley road railway station camp
beginning middle end early late first second third fourth fifth sixth seventh eighth ninth tenth half part whole rest
reserve value estimate history composition recruiting district class classes mobilization note see also
ft gd regt rgt bde btn res inf cav art eng pion sqn co mg tm div
one two three four five six seven eight nine ten
brandenburg hanover hesse baden schleswig holstein nassau mecklenburg brunswick westphalia saxony thuringia pomerania silesia rhineland bavaria wurttemberg oldenburg lippe hamburg bremen lubeck anhalt
grand hausen bulow gen schwarz list long fontaine pierre ville villers forets foret plaine moyen fosse madeleine nazareth
emperor kaiser crown prince general king duke von der den des la le les de du st ste mont bois fort
alpine jaeger jager cyclist naval marine mountain'''.split())
GENERIC_HEAD = {'FRANCE', 'BELGIUM', 'RUSSIA', 'POLAND', 'GERMANY', 'BALKANS'}


def load_regions():
    R = {}
    for line in open(ROOT + '/data/regions.txt', encoding='utf-8'):
        if not line.strip() or line.startswith('#'):
            continue
        k, ja, la, lo, th = line.rstrip('\n').split('|')
        R[norm_head(k)] = (ja, float(la), float(lo), th)
    return R


def norm_head(h):
    h = h.strip().rstrip('.').upper().replace('’', "'")
    h = re.sub(r'^(THE )?(FIRST |SECOND |THIRD |FOURTH )?(BATTLE OF (THE )?)', '', h)
    h = re.sub(r'\s+', ' ', h)
    return h


def head_info(h, R):
    """地域見出し → [(日本語名, 緯度, 経度, 戦域)]（「A-B」「A AND B」は両方）"""
    n = norm_head(h)
    if n in R:
        return [R[n]]
    out = []
    for p in re.split(r'-| AND |, ', n):
        p = p.strip()
        p = re.sub(r'\s*\(.*\)$', '', p)
        if p in R:
            out.append(R[p])
    return out


def parse_blocks(L):
    """師団ごとの (題名, 本文の行) を返す"""
    hist = [i for i, l in enumerate(L) if l.strip() == 'HISTORY.']
    out = []
    for n, h in enumerate(hist):
        j, comp = h - 1, None
        while j > 0 and h - j < 400:
            if L[j].strip() == 'COMPOSITION.':
                comp = j
                break
            j -= 1
        k = (comp if comp else h) - 1
        while not L[k].strip():
            k -= 1
        title = L[k].strip()
        if not re.search(r'Division|Corps', title):  # 「At time of dissolution…」のような注記は、さらに上の題名を探す
            k2 = k - 1
            while k2 > 0 and not re.match(r'^ {10,}\S.*(Division|Corps)\.?(\[\d+\])?$', L[k2]):
                k2 -= 1
            title = L[k2].strip()
        end = len(L)
        for e in range(h + 1, len(L)):
            s = L[e].strip()
            if s.startswith('VALUE') or (n + 1 < len(hist) and e >= hist[n + 1] - 1) or s.startswith('*** END'):
                end = e
                break
        # 次の師団の COMPOSITION より前で切る
        for e in range(h + 1, end):
            if L[e].strip() == 'COMPOSITION.':
                end = e - 3
                break
        out.append((title, L[h + 1:end]))
    return out


def clean_title(t):
    t = re.sub(r'\[\d+\]', '', t).strip().rstrip('.').strip()
    t = re.sub(r'(\d+)(st|d|nd|rd|th)\.', r'\1\2', t)
    return t


def sentences(par):
    par = re.sub(r'\s+', ' ', par)
    par = re.sub(r'\b(St|Ste|Mt|Gen|Lt|Col|Maj|Capt|No|Nos|approx|Jan|Feb|Mar|Apr|Aug|Sept|Sep|Oct|Nov|Dec|Bde|Regt|Rgt|Btn|Res|Inf|Gd|Ft|Div|Co|Sqn|Bn|i\.e|e\.g|cf)\.', r'\1§', par)
    S = re.split(r'(?<=[.;])\s+(?=[A-Z(“"])', par)
    return [s.replace('§', '.') for s in S]


def find_date(s, y, cur):
    """文の中の最初の日付 → (年, 月, 日)。見つからなければ None。cur は直前の (年, 月, 日)"""
    cand = []
    for m in re.finditer(r'\b(beginning|first part|first days|early part|early|middle|second half|latter part|last days|end|close|latter half|last part)\s+(?:of\s+)?' + MONRE + r'(?:,?\s+(19\d\d))?', s, re.I):
        d = {'beginning': 3, 'first part': 5, 'first days': 3, 'early part': 5, 'early': 5, 'middle': 15, 'second half': 22, 'latter part': 24, 'last days': 28, 'end': 27, 'close': 27, 'latter half': 22, 'last part': 25}[m.group(1).lower()]
        cand.append((m.start(), int(m.group(3) or y), MON[m.group(2).lower().rstrip('.')], d))
    for m in re.finditer(MONRE + r'\s+' + ORD + r'\b(?:\s*(?:-|to|and)\s*\d{1,2})?(?:,?\s+(19\d\d))?', s):
        d = int(m.group(2))
        if d <= 31:
            cand.append((m.start(), int(m.group(3) or y), MON[m.group(1).lower().rstrip('.')], d))
    for m in re.finditer(r'\b' + ORD + r'\s+(?:of\s+)?' + MONRE + r'(?:,?\s+(19\d\d))?', s):
        d = int(m.group(1))
        if d <= 31:
            cand.append((m.start(), int(m.group(3) or y), MON[m.group(2).lower().rstrip('.')], d))
    for m in re.finditer(r'\b(?:in|during|about|until|till|by|of|from|since|toward|towards)\s+(?:the\s+month\s+of\s+)?' + MONRE + r'(?:,?\s+(19\d\d))?(?![\s\d]*\d)', s, re.I):
        cand.append((m.start() + 1, int(m.group(2) or y), MON[m.group(1).lower().rstrip('.')], 15))
    for m in re.finditer(r'^' + MONRE + r'(?:,?\s+(19\d\d))?\b(?!\s+\d)', s):
        cand.append((m.start(), int(m.group(2) or y), MON[m.group(1).lower().rstrip('.')], 15))
    if cur:
        for m in re.finditer(r'\b(?:on\s+)?the\s+(\d{1,2})(?:st|d|nd|rd|th)\b(?!\s+(?:Division|Regiment|Corps|Army|Bde|Brigade|Res|Inf|Bav|Gd|Guard|Landwehr|Ersatz|Cav|Btn|Battalion|Reserve|Field|Jaeger|Foot|Grenadier|Uhlan|Hussar|Dragoon|Bavarian|Saxon|of|and|Fusilier|Artillery|Pioneer|Co\b|Company|Sqn|class))', s):
            d = int(m.group(1))
            if 1 <= d <= 31:
                cand.append((m.start(), cur[0], cur[1], d))
    if not cand:
        return None
    cand.sort()
    _, yy, mm, dd = cand[0]
    if yy < 1914 or yy > 1919:
        yy = y
    return (yy, mm, dd)


TOK = re.compile(r"[A-ZÀ-Ý][\w'’À-ÿ]*(?:\.(?=\s?[A-Z]))?(?:[-–][\w'’À-ÿ]+(?:\.)?)*")


def place_cands(s):
    """文の中の地名らしい語（大文字で始まる語の連なり）を位置つきで返す。長い連なりを先に試す"""
    out = []
    toks = [(m.start(), m.end(), m.group(0)) for m in re.finditer(r"[A-Za-zÀ-ÿ'’.\-–]+", s)]
    i = 0
    while i < len(toks):
        st, en, w = toks[i]
        if not re.match(r"[A-ZÀ-Ý]", w):
            i += 1
            continue
        # 連なり（間に de/la/sur/aux などの小文字の語を許す）
        j = i
        words = [w]
        while j + 1 < len(toks):
            nw = toks[j + 1][2]
            if re.match(r"[A-ZÀ-Ý]", nw) or nw.lower() in ('de', 'la', 'le', 'les', 'du', 'des', 'sur', 'sous', 'aux', 'au', 'en', 'lez', 'lès', "d'", "l'", 'am', 'an', 'der', 'bei', 'im'):
                if s[toks[j][1]:toks[j + 1][0]].strip() not in ('', ):
                    break
                words.append(nw)
                j += 1
            else:
                break
        out.append((st, words))
        i = j + 1
    return out


REGS = {}


def resolve_in(words, I, anchor, th, reach):
    """語の連なりから、戦域・代表点の近くで引ける最長の地名を探す。[(名前, (lat,lon,…))]"""
    res = []
    n = len(words)
    used = set()
    for ln in range(min(n, 5), 0, -1):
        for a in range(0, n - ln + 1):
            if any(x in used for x in range(a, a + ln)):
                continue
            ws = [w.rstrip('.,') for w in words[a:a + ln]]
            if ws[0].lower() in ('de', 'la', 'le', 'les', 'du', 'des', 'sur', 'sous', 'aux', 'au', 'en'):
                continue
            if ln == 1 and (ws[0].lower().strip("'’") in STOP or len(ws[0]) < 3):
                continue
            nm = ' '.join(ws)
            parts = [nm] + ([p for p in re.split(r'[-–]', nm) if len(p) > 2] if re.search(r'[-–]', nm) and ln == 1 else [])
            hit = None
            for p in parts:
                if p.lower() in STOP:
                    continue
                rk = norm_head(p)
                if rk in REGS and len(rk) > 3:
                    r = REGS[rk]
                    hit = ('', (r[1], r[2], '', 0, r[0]))
                    break
                g = lookup(I, p, near=anchor, maxkm=reach, ccs=TH.get(th)) if anchor else lookup(I, p, ccs=TH.get(th), maxkm=None)
                if g and (anchor is None and g[2] not in TH.get(th, set())):
                    g = None
                if g:
                    hit = (p, g)
                    break
            if hit:
                res.append((a, hit))
                used.update(range(a, a + ln))
    res.sort()
    return [h for _, h in res]


ITIN = re.compile(r'[Ii]tinerary|[Ee]ntrained at|via\b')


def extract(title, lines, I, R):
    rows = []
    year = 1914
    head = None
    hinfo = []
    paras = []
    buf = []
    for l in lines + ['']:
        s = l.strip()
        if re.match(r'^(19\d\d)\.?$', s):
            if buf:
                paras.append((year, head, ' '.join(buf)))
                buf = []
            year = int(s[:4])
            continue
        if s and re.match(r"^[A-Z][A-Z ,.'’()&-]+\.$", s) and len(s) < 70 and not re.match(r'^\d', s):
            if buf:
                paras.append((year, head, ' '.join(buf)))
                buf = []
            head = s
            continue
        if not s:
            if buf:
                paras.append((year, head, ' '.join(buf)))
                buf = []
            continue
        if re.match(r'^\d+\.\s', s) and buf:
            paras.append((year, head, ' '.join(buf)))
            buf = []
        buf.append(s)
    cur = None
    last_head = None
    for y, h, p in paras:
        p = re.sub(r'^\d+\.\s*', '', p)
        hinfo = head_info(h, R) if h else []
        if h and h != last_head:
            # 見出しが変わったら、その年の中で日付を引き継ぐ
            last_head = h
        if cur and cur[0] < y:
            cur = (y, 1, 1)
        if cur is None:
            cur = (y, 8, 2) if y == 1914 else (y, 1, 1)
        ss = sentences(p)
        got_any = False
        for s in ss:
            if re.search(r'[Rr]ecruit|[Dd]epot|[Cc]lass of|[Ll]eave', s):
                continue  # 徴募地・補充の記述は所在にしない
            d = find_date(s, y, cur)
            own = bool(d)
            if d:
                if (d[0], d[1], d[2]) < cur and d[0] == cur[0] and d[1] < cur[1] - 2:
                    pass  # 前に戻る記述（「〜以来」など）は、日付だけ進めない
                else:
                    cur = d
            th = hinfo[0][3] if hinfo else ('W' if y == 1914 else None)
            itin = bool(ITIN.search(s))
            found = []
            for hi in (hinfo or [None]):
                anchor = (hi[1], hi[2]) if hi and norm_head(h or '') not in GENERIC_HEAD else None
                tth = hi[3] if hi else th
                if tth is None:
                    continue
                reach = REACH[tth] * (1 if anchor else 3)
                C = place_cands(s)
                for st, words in C:
                    for nm, g in resolve_in(words, I, anchor or ((hi[1], hi[2]) if hi else None), tth, reach if anchor else 900):
                        found.append((st, nm, g, hi))
                if not found and anchor:  # 見出しの地域から外れた所へ移ったとき（同じ戦域の中で広く探す）
                    for st, words in C:
                        for nm, g in resolve_in(words, I, anchor, tth, REACH[tth] * 4):
                            found.append((st, nm, g, hi))
                if found:
                    break
            if not found:
                continue
            found.sort(key=lambda x: x[0])
            if itin and re.search(r'[Ee]ntrained (?:at|near|in)', s) and not re.search(r'[Dd]etrained', s):
                continue  # 出発地（〜で乗車）は所在にしない
            if itin:
                m = re.search(r'detrained (?:at|near|in|on)\s+([A-Z][\w\'-]+(?: [A-Z][\w\'-]+)?)', s)
                pick = None
                if m:
                    pick = next((f for f in found if f[1] and m.group(1).startswith(f[1].split()[0])), None)
                pick = pick or found[-1]
            else:
                pick = found[-1]
            _, nm, g, hi = pick
            hja = g[4] if not g[2] else (hi[0] if hi else '')  # 地域名に当たったときは、その地域の日本語名
            rows.append([f'{cur[0]}-{cur[1]:02d}-{cur[2]:02d}', nm, g[0], g[1], g[2], (h or '').rstrip('.'), hja, 0 if own else 1])
            got_any = True
        if not got_any and hinfo:
            hi = hinfo[0]
            rows.append([f'{cur[0]}-{cur[1]:02d}-{cur[2]:02d}', '', hi[1], hi[2], '', h.rstrip('.'), hi[0], 1])
    # 日付順に整える（同じ日付は本文の順）
    out = []
    for r in rows:
        if out and r[0] < out[-1][0]:
            r[0] = out[-1][0]
        out.append(r)
    # 日付のない文から拾った所在（直前の日付を引き継いだもの）は、次に日付のある所在までの間に均して並べる
    import datetime as dt
    D = lambda x: dt.date(*map(int, x.split('-')))
    i = 0
    while i < len(out):
        j = i + 1
        while j < len(out) and out[j][7] == 1 and out[j][0] == out[i][0]:
            j += 1
        if j - i > 1:
            nxt = D(out[j][0]) if j < len(out) else min(D(out[i][0]) + dt.timedelta(days=120), dt.date(D(out[i][0]).year, 12, 31))
            a = D(out[i][0])
            span = (nxt - a).days
            if span > 2:
                for k in range(i + 1, j):
                    out[k][0] = (a + dt.timedelta(days=int(span * (k - i) / (j - i + 0.0)))).isoformat()
        i = j
    return [r[:7] for r in out]


def main():
    src = sys.argv[1]
    L = open(src, encoding='utf-8-sig').read().split('\n')
    I = build()
    R = load_regions()
    REGS.update(R)
    blocks = parse_blocks(L)
    units = []
    seen = {}
    for title, lines in blocks:
        t = clean_title(title)
        rows = extract(t, lines, I, R)
        if t in seen:  # 同じ師団の続き（本文が二つに分かれているもの）
            seen[t]['rows'] += rows
            continue
        u = {'name': t, 'rows': rows}
        seen[t] = u
        units.append(u)
    os.makedirs(ROOT + '/data/src', exist_ok=True)
    json.dump(units, open(ROOT + '/data/src/de251.json', 'w'), ensure_ascii=False, indent=0)
    n = sum(len(u['rows']) for u in units)
    print(len(units), 'divisions', n, 'rows')


if __name__ == '__main__':
    main()
