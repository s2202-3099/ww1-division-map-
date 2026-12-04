"""米国の公刊『Order of Battle of the United States Land Forces in the World War』第2巻（AEF の師団、1931年、CMH 再刊）の
OCR 本文（archive.org の ob-uslandforces-ww1-v2）から、師団ごとの「Record of Events」の文を拾い、日付と所在を data/src/us.json に書く。

ページの頭の「1st Division」のような柱で師団を分け、表（Assignment / Division Headquarters）の崩れた行は捨てる。
文の頭の日付（「Apr 27-June 8, Div occupies Cantigny Sector (Picardy).」）と、文の中の「X Sector」「near X」「at X」などの地名を拾う。
同じ文に出る仏軍・米軍の軍・軍団（「Fr IX Corps」「Fr Eighth Army」「I Corps」「First Army」）は上級部隊として拾う。
使い方: python3 scripts/extract_usoob.py <v2.txt>"""
import os, re, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gaz import build, lookup

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MON = {'jan': 1, 'feb': 2, 'mar': 3, 'apr': 4, 'may': 5, 'june': 6, 'jun': 6, 'july': 7, 'jul': 7, 'aug': 8, 'sept': 9, 'sep': 9, 'oct': 10, 'nov': 11, 'dec': 12}
MRE = r'(Jan|Feb|Mar|Apr|May|June|Jun|July|Jul|Aug|Sept|Sep|Oct|Nov|Dec)\.?'
ORDW = {'First': 1, 'Second': 2, 'Third': 3, 'Fourth': 4, 'Fifth': 5, 'Sixth': 6, 'Seventh': 7, 'Eighth': 8, 'Ninth': 9, 'Tenth': 10}
ROM = {'I': 1, 'II': 2, 'III': 3, 'IV': 4, 'V': 5, 'VI': 6, 'VII': 7, 'VIII': 8, 'IX': 9, 'X': 10, 'XI': 11, 'XII': 12, 'XIII': 13, 'XIV': 14, 'XV': 15, 'XVI': 16,
       'XVII': 17, 'XVIII': 18, 'XIX': 19, 'XX': 20, 'XXI': 21, 'XXX': 30, 'XXXI': 31, 'XXXII': 32, 'XXXIII': 33, 'XXXIV': 34, 'XXXV': 35, 'XXXVI': 36, 'XXXVII': 37,
       'XXXVIII': 38, 'XXXIX': 39, 'XL': 40}
HEAD = re.compile(r'^([0-9IlO]+)(st|d|nd|rd|th) Division\s*$')
SKIPWORD = set('Div Divs Inf Brig Brigs FA Engrs Regt Regts Bn Bns Corps Army Hq DHQ Fr Br It Am American French British Italian German Germans Sector Sectors Area '
               'Night Bois Fme Ferme Cote Hill Hills Mt Mont Ravin Tranchee Tr Canal River Riv Meuse Moselle Marne Vesle Aisne Ourcq Oise Somme Scheldt '
               'This That These Pas Pont Rupt Blanc Long Mont Mar Nov Camps Vaux Beaumont Montreuil Villers Fontaine Saint St Ste Le La Les De Du Des Foret Forét Forêt Training Camp Port Ports Embarkation Rest Line Lines Zone Front Army Armies The From To In On At Near And Of'.split())


def num(s):
    s = s.replace('I', '1').replace('l', '1').replace('O', '0')
    return int(s)


def swap38(n):
    """3 と 8 を一字ずつ入れ替えた数の集合"""
    s = str(n)
    out = set()
    for i, c in enumerate(s):
        if c in '38':
            out.add(int(s[:i] + ('8' if c == '3' else '3') + s[i + 1:]))
    if len(out) > 1:
        out.add(int(s.replace('3', 'x').replace('8', '3').replace('x', '8')))
    return out


def split_divs(txt):
    pages = re.split(r'\f|\n(?=\s*\d{1,3}\s*\n)', txt)
    lines = txt.split('\n')
    cur = None
    buf = {}
    for ln in lines:
        m = HEAD.match(ln.strip())
        if m:
            try:
                n = num(m.group(1))
            except ValueError:
                continue
            # OCR は柱の 3 と 8 をよく取り違える（37th が 87th に化けるなど）。今の師団の綴り違いなら切り替えない
            if not (cur and n != cur and cur in swap38(n)):
                cur = n
            continue
        if cur:
            buf.setdefault(cur, []).append(ln)
    return buf


def is_table(ln):
    s = ln.strip()
    if '|' in s or '___' in s or '---' in s or '===' in s:
        return True
    if re.match(r'^(Fr|Br|It|Am)\s+[A-Z][a-z]+\s', s) and len(s) < 60:
        return True
    if re.match(r'^(rear area|in line|Tear area|elements in|Assignment|Corps Date|Army Corps|19\d\d\s+19\d\d)', s):
        return True
    return False


def sentences(par):
    par = re.sub(r'\s+', ' ', par)
    par = re.sub(r'\b(Fme|Fr|Br|It|Am|Gen|Brig|Maj|Col|Lt|Capt|incl|excl|km|Div|Divs|Regt|Regts|Bn|Bns|Co|Cos|Hq|St|Ste|Mt|No)\.', r'\1§', par)
    S = re.split(r'(?<=[.;])\s+(?=[A-Z(\[])', par)
    return [s.replace('§', '.') for s in S]


def find_date(s, y):
    m = re.match(r'^\[?(?:Night\s+)?' + MRE + r'\s+(\d{1,2})(?:/\d{1,2})?(?:\s*[-—–]\s*(?:' + MRE + r'\s+)?\d{1,2})?(?:,\s*(19\d\d))?', s)
    if m:
        yy = int(m.group(4)) if m.group(4) else y
        return (yy, MON[m.group(1).lower()], int(m.group(2)))
    return None


def sup_in(s):
    """文の中の上級部隊（仏軍・米軍などの軍団・軍）"""
    out = []
    for m in re.finditer(r'\b(Fr|Br|It|Am)?\s*\b(I|II|III|IV|V|VI|VII|VIII|IX|X|XI|XII|XIII|XIV|XV|XVI|XVII|XVIII|XIX|XX|XXI|XXX|XXXI|XXXII|XXXIII|XXXIV|XXXV|XXXVI|XXXVII|XXXVIII|XXXIX|XL)(\s+Colonial)?\s+Corps\b', s):
        p = {'Fr': '仏', 'Br': '英', 'It': '伊'}.get(m.group(1) or '', '米')
        out.append(('corps', f"{p}第{ROM[m.group(2)]}{'植民地' if m.group(3) else ''}軍団"))
    for m in re.finditer(r'\b(Fr|Br|It|Am)?\s*\b(First|Second|Third|Fourth|Fifth|Sixth|Seventh|Eighth|Ninth|Tenth)\s+Army\b', s):
        p = {'Fr': '仏', 'Br': '英', 'It': '伊'}.get(m.group(1) or '', '米')
        out.append(('army', f'{p}第{ORDW[m.group(2)]}軍'))
    return out


PLACE_PATS = [r'occup\w*\s+(?:of\s+)?(?:the\s+)?([A-Z][\w\'-]+(?:[ -][A-Z][\w\'-]+)?)\s+Sector', r'([A-Z][\w\'-]+(?:[ -][A-Z][\w\'-]+)?)\s+(?:Sector|sector)\b',
              r'(?:takes station|stationed|station|assembles?|concentrates?|arrives?|detrains?|billeted|moves?)\s+(?:\w+\s+){0,6}?(?:near|at|in|to)\s+(?:the\s+)?([A-Z][\w\'-]+(?:[ -](?:la|le|les|de|du|en|sur|sous|St|Ste|[A-Z][\w\'-]+))*)',
              r'\bnear\s+([A-Z][\w\'-]+(?:[ -](?:la|le|les|de|du|en|sur|sous|St|Ste|[A-Z][\w\'-]+))*)', r'\b(?:at|in)\s+([A-Z][\w\'-]+(?:[ -](?:la|le|les|de|du|en|sur|sous|St|Ste|[A-Z][\w\'-]+))*)']
FR_TH = {'FR', 'BE', 'LU', 'DE', 'IT'}


PORTS = {'brest', 'stnazaire', 'saintnazaire', 'lehavre', 'bordeaux', 'liverpool', 'hoboken', 'newportnews', 'newyork', 'cherbourg', 'marseille', 'southampton', 'labrede', 'pauillac'}


def find_place(s, I, near):
    for p in PLACE_PATS:
        for m in re.finditer(p, s):
            w = m.group(1).strip().rstrip('.,')
            if w.split()[0] in SKIPWORD or len(w) < 3:
                continue
            for cand in (w, w.split()[0], w.split('-')[0]):
                if cand in SKIPWORD:
                    continue
                from gaz import key as _k
                if _k(cand) in PORTS:
                    g = lookup(I, cand, ccs={'FR', 'GB'})
                else:
                    g = lookup(I, cand, near=near or (48.8, 4.8), maxkm=220 if near else 450, ccs=FR_TH)
                if g:
                    return cand, g
    return None


def main():
    txt = open(sys.argv[1], encoding='utf-8').read()
    I = build()
    D = split_divs(txt)
    units = []
    for n in sorted(D):
        lines = [l for l in D[n] if not is_table(l)]
        body = '\n'.join(lines)
        a = body.find('RECORD OF EVENTS')
        if a < 0:
            continue
        body = body[a:]
        rows, sups = [], []
        y = 1917
        last = None
        near = None
        for par in re.split(r'\n\s*\n', body):
            p = par.strip()
            if not p:
                continue
            m = re.search(r'\b(1917|1918|1919)\b', p[:400])
            if re.match(r'^[A-Z ,.\-0-9]+$', p.split('\n')[0]) and re.search(r'[A-Z]{4,}', p.split('\n')[0]) and m:  # 「TRAINING AND OPERATIONS OCT 19, 1917-NOV 11, 1918」
                y = int(re.search(r'(1917|1918|1919)', p).group(1))
                last = None
                continue
            cur = None
            for s in sentences(p):
                d = find_date(s, y)
                if d:
                    # 段落をまたいでも月が大きく戻れば年を繰り上げる（見出しの年は「SEPT 25, 1917-NOV 11, 1918」の始まりの年）
                    if last and d[0] == last[0] and d[1] < last[1] - 6:
                        d = (d[0] + 1, d[1], d[2]) if d[0] < 1919 else d
                    cur = last = d
                    y = d[0]
                if not cur:
                    continue
                if not re.search(r'\bDiv\b|\bDHQ\b', s):
                    continue
                # 角括弧の文は砲兵旅団など一部の部隊や管理上の所属の話なので、所在は採らず上級部隊だけ採る
                f = None if s.lstrip().startswith('[') else find_place(s, I, near)
                ds = f'{cur[0]}-{cur[1]:02d}-{cur[2]:02d}'
                if f:
                    nm, g = f
                    from gaz import key as _k
                    if _k(nm) in PORTS and rows and any(_k(r[1]) not in PORTS for r in rows) and cur < (1918, 11, 11):
                        continue  # 前線に出た後の「港に着いた」は、後続の部隊の到着の記述なので採らない
                    from gaz import key as _k
                    if _k(nm) not in PORTS:
                        near = (g[0], g[1])
                    rows.append([ds, nm, g[0], g[1], g[2], '', ''])
                # 上級部隊は「area of the Fr XXXII Corps (Fr First Army)」「passes to」「assigned to」「attached to」「under」の後だけを採る（隣の師団の軍団を拾わない）
                for m2 in re.finditer(r'(?:area of|passes to|assigned to|attached to|under|reverts to|joins|placed in|transferred to)\s+(?:the\s+)?([^.;]{0,60})', s):
                    for k, sname in sup_in(m2.group(1)):
                        sups.append([ds, k, sname])
        if rows:
            rows.sort(key=lambda r: r[0])
            # 日付順に並べ直した後でも、前線に出た後・休戦前の港は後続部隊の到着の話なので外す
            from gaz import key as _k
            seen, keep = False, []
            for r in rows:
                port = _k(r[1]) in PORTS
                if port and seen and r[0] < '1918-11-11':
                    continue
                seen = seen or not port
                keep.append(r)
            rows = keep
            units.append({'num': n, 'rows': rows, 'sups': sups})
    json.dump(units, open(ROOT + '/data/src/us.json', 'w'), ensure_ascii=False, indent=0)
    print(len(units), 'divisions', sum(len(u['rows']) for u in units), 'rows', sum(len(u['sups']) for u in units), 'sups')


if __name__ == '__main__':
    main()
