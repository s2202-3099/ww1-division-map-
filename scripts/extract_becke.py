"""英国公刊戦史 Becke『Order of Battle of Divisions』（第1・2A・2B・3A・3B部、archive.org の OCR）の
各師団の「Formation, Battles, and Engagements」に並ぶ戦闘名と、括弧の中の軍団・軍（[XIII Corps, Fourth Army]）を拾う。

OCR では日付の列と戦闘名の列が別々に崩れることが多いので、戦闘名は英国の戦闘呼称委員会の呼称（data/bn_battles.txt）に当てて、
その期間と地点を使う。同じ行の頭に日付が読めるときはそちらを採る。
使い方: python3 scripts/extract_becke.py <Becke の OCR テキスト>…"""
import os, re, sys, json

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROM = {'I': 1, 'II': 2, 'III': 3, 'IV': 4, 'V': 5, 'VI': 6, 'VII': 7, 'VIII': 8, 'IX': 9, 'X': 10, 'XI': 11, 'XII': 12, 'XIII': 13, 'XIV': 14, 'XV': 15, 'XVI': 16,
       'XVII': 17, 'XVIII': 18, 'XIX': 19, 'XX': 20, 'XXI': 21, 'XXII': 22}
ORDW = {'First': 1, 'Second': 2, 'Third': 3, 'Fourth': 4, 'Fifth': 5}
MON = {'jan': 1, 'feb': 2, 'mar': 3, 'apr': 4, 'may': 5, 'jun': 6, 'jul': 7, 'aug': 8, 'sep': 9, 'oct': 10, 'nov': 11, 'dec': 12}
HEAD = re.compile(r"^\s*(GUARDS DIVISION|GUARDS CAVALRY|(\d{1,2})\s*(ST|ND|RD|TH|D)\.?\s*(\([A-Z0-9 .&'’,/\-]+\))?\s*(MOUNTED |CAVALRY |INDIAN CAVALRY )?DIVISION)\s*\.?\s*$")


SUBNUM = {'NORTHUMBRIAN': [50], 'WEST LANCASHIRE': [55], 'LOWLAND': [52], 'HIGHLAND': [51], 'EAST LANCASHIRE': [42], 'WEST RIDING': [49], 'NORTH MIDLAND': [46],
          'SOUTH MIDLAND': [48], 'HOME COUNTIES': [44], 'WESSEX': [43], 'EAST ANGLIAN': [54], 'WELSH': [38, 53], '2ND LONDON': [47], '1ST LONDON': [56], 'LONDON': [56],
          '2ND/NORTHUMBRIAN': [63], '2ND/HIGHLAND': [64], '2ND/LOWLAND': [65], '2ND/EAST LANCASHIRE': [66], '2ND/HOME COUNTIES': [67], '2ND/WELSH': [68],
          '2ND/EAST ANGLIAN': [69], '2ND/WEST LANCASHIRE': [57], '2ND/NORTH MIDLAND': [59], '2ND/2ND LONDON': [60], '2ND/SOUTH MIDLAND': [61], '2ND/WEST RIDING': [62],
          '2ND/WESSEX': [45], '2ND/1ST LONDON': [58], 'SCOTTISH': [9, 15], 'IRISH': [10, 16], 'LIGHT': [14, 20], 'WESTERN': [13, 19], 'EASTERN': [12, 18], 'NORTHERN': [11, 17],
          'ULSTER': [36], 'ROYAL NAVAL': [63], 'YEOMANRY': [74]}


# 各部の師団の並び（見出しの OCR を、今の師団か次の師団かのどちらかに読み当てるため）
ORDER = {
    'p-1': [1, 2, 3, 4, 5, 6, 7, 8, 27, 28, 29],
    'p-2-a': [42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 52],
    'p-2-b': [57, 58, 59, 60, 61, 62, 63, 64, 65, 66, 67, 68, 69, 70, 71, 72, 73, 74, 75],
    'p-3-a': [9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26],
    'pt3b': [30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 63, 30, 33, 34, 35],
}
DIGMAP = str.maketrans({'I': '1', 'l': '1', 'i': '1', '!': '1', '|': '1', 'O': '0', 'o': '0', 'Q': '0', 'T': '7', 'A': '4', 's': '5', 'd': '5', 'S': '5'})


def suffix(n):
    return 'ST' if n % 10 == 1 and n != 11 else 'ND' if n % 10 == 2 and n != 12 else 'RD' if n % 10 == 3 and n != 13 else 'TH'


def lead_digits(tok):
    t = tok.strip(" '(\"").translate(DIGMAP)
    m = re.match(r'\d+', t)
    return m.group(0) if m else ''


def normalize_heads(L, fname):
    """柱（ページ見出し）の OCR 崩れ（Ist, 2np, 38RD, 281TH, 92ND (LOWLAND) など）を、今の師団か次の師団かに読み当てて正しい綴りに直す"""
    part = next((k for k in ORDER if k in fname), None)
    seq = ORDER.get(part, [])
    idx = -1
    out = []
    for ln in L:
        st = ln.strip()
        if len(st) > 60 or not re.search(r'DIVISION\s*\.?$', st):
            out.append(ln)
            continue
        if re.search(r'CAVALRY DIVISION', st):
            if st.startswith('THE'):
                n = 1
            else:
                d = lead_digits(st.split()[0])
                n = int(d[0]) if d and d[0] in '12345' else None
            out.append(f'{n}{suffix(n)} CAVALRY DIVISION' if n else ln)
            continue
        if 'MOUNTED DIVISION' in st:
            if 'YEOMANRY' in st or '/' in st or 'enu' in st:
                out.append('XX MOUNTED')  # 第2/第2乗馬師団などは本国の守備で、見出しとしては区切りだけにする
                continue
            d = lead_digits(st.split()[0])
            n = int(d[0]) if d and d[0] in '124' else None
            out.append(f'{n}{suffix(n)} MOUNTED DIVISION' if n else ln)
            continue
        if st.startswith('GUARDS') or not seq:
            out.append(ln)
            continue
        tok = st.split()[0] if st.split()[0] != 'DIVISION' else ''
        sm = re.search(r'\(([^)]*)\)', st)
        sub = re.sub(r'[^A-Z0-9/ ]', '', (sm.group(1) if sm else '').upper().replace('2NN', '2ND').replace('2XN', '2ND').replace('2NV', '2ND').replace('2NP', '2ND').replace('2X0', '2ND').replace('IST', '1ST').replace('LST', '1ST')).strip()
        sub = re.sub(r'\s*/\s*', '/', sub)
        cur = seq[idx] if idx >= 0 else None
        nxt = seq[idx + 1] if idx + 1 < len(seq) else None
        pick = None
        cand_sub = SUBNUM.get(sub)
        if cand_sub:
            if nxt in cand_sub and cur not in cand_sub:
                pick = 'n'
            elif cur in cand_sub:
                pick = 'c'
        if pick is None and tok:
            d = lead_digits(tok)

            def sc(v):
                if v is None or not d:
                    return 0
                return 2 if d.startswith(str(v)) else (1 if d[0] == str(v)[0] else 0)
            a, b = sc(cur), sc(nxt)
            pv = seq[idx - 1] if idx >= 1 else None
            if sc(pv) == 2 and a < 2 and b < 2:
                idx -= 1  # 前の師団の頁に戻った（見出しを一度読み違えて先へ進んだとき）
                pick = 'c'
            elif b == 2 and a < 2:
                pick = 'n'
            elif a >= 1 and a >= b:
                pick = 'c'
            elif b == 1 and a == 0:
                pick = 'n'
        if pick == 'n':
            idx += 1
        if pick:
            n = seq[idx]
            paren = f' ({sm.group(1)})' if sm and cand_sub else ''
            out.append(f'{n}{suffix(n)}{paren.upper()} DIVISION')
        else:
            out.append(ln)
    return out


def load_bn():
    B = []
    for line in open(ROOT + '/data/bn_battles.txt', encoding='utf-8'):
        if not line.strip() or line.startswith('#'):
            continue
        P = line.rstrip('\n').split('|')
        y, s, e, ll, ja = P[0], P[-4], P[-3], P[-2], P[-1]
        pat = '|'.join(P[1:-4])  # 照合の正規表現は「|」を含んでよい
        la, lo = map(float, ll.split(','))
        B.append((int(y), re.compile(pat, re.I), s, e, la, lo, ja))
    return B


def fix_roman(s):
    s = s.replace('X XII', 'XXII').replace('X XI', 'XXI').replace('X X', 'XX').replace('Il', 'II').replace('lI', 'II').replace('Vil', 'VII').replace('XVil', 'XVII')
    return s


def corps_army(b):
    b = fix_roman(b)
    c = a = None
    m = re.search(r'\b(XXII|XXI|XX|XIX|XVIII|XVII|XVI|XV|XIV|XIII|XII|XI|X|IX|VIII|VII|VI|V|IV|III|II|I)\s+Corps', b)
    if m:
        c = f'英第{ROM[m.group(1)]}軍団'
    m2 = re.search(r'\b(I{1,2})\s+A(?:nzac|NZAC)', b)
    if m2:
        c = f'英第{len(m2.group(1))}アンザック軍団'
    elif re.search(r'Anzac|A\.N\.Z\.A\.C', b):
        c = '英オーストラリア・ニュージーランド軍団'
    if re.search(r'Indian Corps', b):
        c = '英インド軍団'
    if re.search(r'Canadian Corps', b):
        c = '英カナダ軍団'
    if re.search(r'Cavalry Corps', b) and not c:
        c = '英騎兵軍団'
    if re.search(r'Desert Mounted', b):
        c = '英砂漠騎兵軍団'
    m = re.search(r'\b(First|Second|Third|Fourth|Fifth)\s+Army', b)
    if m:
        a = f'英第{ORDW[m.group(1)]}軍'
    if re.search(r'Reserve Army', b):
        a = '英予備軍（のち第5軍）'
    if re.search(r'B\.E\.F|Expeditionary Force', b) and not a and not c:
        a = None
    return c, a


def lead_date(line, y):
    m = re.match(r'^\s*(\d{1,2})(?:\s*(?:-|–|—|and)\s*\d{1,2})?\s+(Jan|Feb|Mar|Apr|May|June?|July?|Aug|Sept?|Oct|Nov|Dec)[a-z.]*', line)
    if m:
        d = int(m.group(1))
        mo = MON[m.group(2)[:3].lower()]
        if 1 <= d <= 31:
            return f'{y}-{mo:02d}-{d:02d}'
    return None


def div_name(h):
    h = re.sub(r'\s+', ' ', h.strip().rstrip('.'))
    if h.startswith('GUARDS DIVISION'):
        return 'guards', '近衛師団', 'ss', 'Guards Division'
    m = re.match(r"(\d{1,2})\s*(ST|ND|RD|TH|D)\.?\s*(\([A-Z0-9 .&'’,/\-]+\))?\s*(MOUNTED |CAVALRY |INDIAN CAVALRY )?DIVISION", h)
    n = int(m.group(1))
    sub = (m.group(3) or '').strip('() ').title()
    kind = (m.group(4) or '').strip()
    orig = f"{n}{'st' if n % 10 == 1 and n != 11 else 'nd' if n % 10 == 2 and n != 12 else 'rd' if n % 10 == 3 and n != 13 else 'th'}" + (f' ({sub})' if sub else '') + (f' {kind.title()}' if kind else '') + ' Division'
    SUBJ = {'Scottish': 'スコットランド', 'Irish': 'アイルランド', 'Welsh': 'ウェールズ', 'Light': '軽', 'Highland': 'ハイランド', 'Lowland': 'ローランド',
            'West Riding': 'ウェスト・ライディング', 'Northumbrian': 'ノーサンブリア', 'East Lancashire': 'イースト・ランカシャー', 'West Lancashire': 'ウェスト・ランカシャー',
            'London': 'ロンドン', 'Home Counties': 'ホーム・カウンティーズ', 'Wessex': 'ウェセックス', 'North Midland': 'ノース・ミッドランド', 'South Midland': 'サウス・ミッドランド',
            'East Anglian': 'イースト・アングリア', 'Royal Naval': '王立海軍', 'Ulster': 'アルスター', 'Western': 'ウェスタン', 'Eastern': 'イースタン', 'Northern': 'ノーザン',
            'Yeomanry': 'ヨーマンリー', 'Welsh Border': 'ウェールズ国境', 'Bantam': 'バンタム', 'Tyneside': 'タインサイド'}
    sj = ''
    for k, v in SUBJ.items():
        if k.lower() in sub.lower():
            sj = v
    if kind == 'MOUNTED':
        return f'mtd{n}', f'第{n}乗馬師団（ヨーマンリー）', 'cav', orig
    if kind:
        return f'cav{n}', f'第{n}騎兵師団', 'cav', orig
    if 'Naval' in sub:
        return 'd63rn', '第63（王立海軍）師団', 'lw', orig
    if n == 63 and '2Nd' in sub:
        return 'd63', '第63歩兵師団（第2ノーサンブリア）', 'pzg', orig
    if 'Naval' in sub:
        return f'd{n}', f'第{n}（王立海軍）師団', 'lw', orig
    ty = 'inf'
    if 57 <= n <= 69 or n == 71 or n == 72 or n == 73:
        ty = 'pzg'  # 国防義勇軍（テリトリアル）の第二線
    return f'd{n}', f'第{n}歩兵師団' + (f'（{sj}）' if sj else ''), ty, orig


def main():
    B = load_bn()
    units = {}
    order = []
    for f in sys.argv[1:]:
        L = normalize_heads(open(f, encoding='utf-8').read().split('\n'), os.path.basename(f))
        cur = None
        year = None
        i = 0
        while i < len(L):
            ln = L[i]
            m = HEAD.match(ln.upper()) if len(ln.strip()) < 60 else None
            if not m and len(ln.strip()) < 60 and re.search(r'\)\s*DIVISION\s*$', ln.strip()):
                # 番号が読めない見出し（「511H (HIGHLAND) DIVISION」）は、副題が一つの師団に決まるときだけ採る
                lm = re.match(r"^\s*\S{1,6}\s*(\([A-Z0-9 .&'’,/\-]+\))\s*DIVISION\s*$", ln.strip())
                if lm:
                    sub = re.sub(r'[^A-Z0-9/ ]', '', lm.group(1)).strip()
                    cand = SUBNUM.get(sub)
                    if cand and len(cand) == 1:
                        m = HEAD.match(f'{cand[0]}TH {lm.group(1)} DIVISION')
            if m and m.group(2) and HEAD.match(ln.upper()) and ln.strip().isupper():
                n0, suf = int(m.group(2)), m.group(3)
                ok = {'ST': n0 % 10 == 1 and n0 != 11, 'ND': n0 % 10 == 2 and n0 != 12, 'RD': n0 % 10 == 3 and n0 != 13, 'D': n0 % 10 in (2, 3), 'TH': n0 % 10 not in (1, 2, 3) or n0 in (11, 12, 13)}[suf]
                if not ok or n0 > 75:
                    m = None  # OCR の読み違い（38RD など）は見出しにしない
            if m and m.group(4) and ln.strip().isupper():
                # 副題から番号を確かめる（OCR が 50TH を 90TH・20TH と読むことがある）
                sub = re.sub(r'[^A-Z0-9/ ]', '', m.group(4)).strip()
                cand = SUBNUM.get(sub)
                if cand:
                    n0 = int(m.group(2))
                    if n0 not in cand:
                        if len(cand) == 1:
                            h2 = re.sub(r'^\s*\d{1,2}\s*(ST|ND|RD|TH|D)', f'{cand[0]}TH', m.group(1))
                            m = HEAD.match(h2)
                        else:
                            m = None
            if m:
                k, ja, ty, orig = div_name(m.group(1))
                if k not in units:
                    units[k] = {'key': k, 'ja': ja, 't': ty, 'orig': orig, 'rows': [], 'sups': [], 'seen': set()}
                    order.append(k)
                if cur != k:
                    year = None
                cur = k
                i += 1
                continue
            ym = re.match(r'^\s*["“”‘’\x27\W]{0,3}(1914|1915|1916|1917|1918)\b[\s\W\w]{0,4}$', ln)
            if ym and cur:
                year = int(ym.group(1))
                i += 1
                continue
            if cur and year and ('[' in ln or re.search(r'Battle|Capture|Attack|Action|Affair|Defence|Landing|Retreat|Pursuit|Evacuation|Advance|Passage', ln)):
                text = ln
                if '[' in ln and ']' not in ln and i + 1 < len(L):
                    text = ln + ' ' + L[i + 1]
                hit = None
                for yy in (year, year + 1):  # 年の行が読めずに抜けたときは翌年の呼称も試す
                    for by, pat, s, e, la, lo, ja in B:
                        if by != yy:
                            continue
                        if pat.search(text):
                            hit = (s, e, la, lo, ja)
                            break
                    if hit:
                        if yy != year:
                            year = yy
                        break
                if hit:
                    s, e, la, lo, ja = hit
                    ds = lead_date(text, year) or s
                    if ds < s[:4] + '-01-01':
                        ds = s
                    u = units[cur]
                    keyrow = (ds, ja)
                    if keyrow not in u['seen']:
                        u['seen'].add(keyrow)
                        u['rows'].append([ds, '', la, lo, '', '', ja])
                    bm = re.search(r'\[([^\]]*)\]?', text)
                    if bm:
                        c, a = corps_army(bm.group(1))
                        if c or a:
                            u['sups'].append([ds, c, a])
            i += 1
    out = []
    import datetime as dt
    D = lambda x: dt.date(*map(int, x.split('-')))
    far = lambda a, b: ((a[2] - b[2]) ** 2 + (a[3] - b[3]) ** 2) ** 0.5 > 9
    for k in order:
        u = units[k]
        u.pop('seen')
        u['rows'].sort(key=lambda r: r[0])
        # 前後と遠く離れた戦域の行が短い間に挟まるのは、別の師団の記述が混じったもの（OCR で見出しを読み落とした）とみて外す
        R = u['rows']
        keep = []
        for i, r in enumerate(R):
            pr = R[i - 1] if i > 0 else None
            nx = R[i + 1] if i + 1 < len(R) else None
            bad = False
            if pr and nx and far(r, pr) and far(r, nx) and (D(nx[0]) - D(pr[0])).days < 150:
                bad = True
            keep.append(not bad)
        drop = {R[i][0] for i, ok in enumerate(keep) if not ok}
        u['rows'] = [r for r, ok in zip(R, keep) if ok]
        u['sups'] = [x for x in u['sups'] if x[0] not in drop]
        u['sups'].sort(key=lambda r: r[0])
        if u['rows']:
            out.append(u)
    json.dump(out, open(ROOT + '/data/src/gb.json', 'w'), ensure_ascii=False, indent=0)
    print(len(out), 'divisions', sum(len(u['rows']) for u in out), 'rows', sum(len(u['sups']) for u in out), 'sups')


if __name__ == '__main__':
    main()
