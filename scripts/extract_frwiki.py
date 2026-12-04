"""フランス語版 Wikipedia のフランス軍の師団の記事（第一次世界大戦の「Historique」と「Rattachements」）から、
日付つきの所在と、軍への配属の期間を拾って data/src/fr.json に書く。

記事の「Historique」は公刊戦史『Les Armées françaises dans la Grande Guerre』第10巻（大部隊の戦闘序列）の
師団の経過をほぼそのまま載せたもので、「5 – 13 août : transport par V.F. dans la région d'Aubenton」のように
期間と行動・地名が並ぶ。「Rattachements」は軍ごとの配属期間の表。
使い方: python3 scripts/extract_frwiki.py <記事の生テキストのフォルダ（index.json と <キー>.txt）>"""
import os, re, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gaz import build, lookup, dist, key

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOIS = {'janvier': 1, 'février': 2, 'fevrier': 2, 'mars': 3, 'avril': 4, 'mai': 5, 'juin': 6, 'juillet': 7, 'août': 8, 'aout': 8,
        'septembre': 9, 'octobre': 10, 'novembre': 11, 'décembre': 12, 'decembre': 12}
MRE = r'(janvier|février|fevrier|mars|avril|mai|juin|juillet|août|aout|septembre|octobre|novembre|décembre|decembre)'
# 国の手がかり（記事名の括弧書き）
HINT = {'belgique': {'BE'}, 'italie': {'IT'}, 'grèce': {'GR'}, 'grece': {'GR'}, 'macédoine': {'MK', 'GR'}, 'albanie': {'AL'}, 'serbie': {'RS'},
        'allemagne': {'DE'}, 'turquie': {'TR'}, 'bulgarie': {'BG'}, 'luxembourg': {'LU'}}
NOTPLACE = re.compile(r'(?i)bataille|offensive|régiment|regiment|division|corps|armée|armee|brigade|bataillon|canon|mortier|groupe|escadron|compagnie|'
                      r'général|general|maréchal|guerre|front|opération|operation|ligne|plan |mutinerie|chemin de fer|^V\.F|artillerie|génie|cavalerie|'
                      r'tranchée|moulin|fort de|redoute|ouvrage|fortin|ferme|cote |côte |bois |forêt|massif|crête|col |mont |butte|tunnel|canal|ravin|plateau|'
                      r'grande guerre|première|seconde|empire|république|ministère|camp de |camp d')
STOP = set('''la le les de des du d l et en au aux à a sur sous vers par pour puis avec dans entre jusqu jusque où ou un une ce cette ces son sa ses leur
          retrait front mouvement transport repos occupation secteur région region engagée engagee combats combat attaque attaques contre extension réduction
          reduction relève releve stationnement instruction travaux organisation position positions poursuite repli défense defense nord sud est ouest
          nord-est nord-ouest sud-est sud-ouest partir partie éléments elements total totale v.f vf camions étapes etapes
          janvier février mars avril mai juin juillet août septembre octobre novembre décembre français française françaises allemand allemande allemands allemandes
          anglais britannique britanniques américain américaine américains italien italienne belge belges russe russes armée armees armées corps division
          divisions d'infanterie infanterie cavalerie bataille offensive première deuxième troisième tête pont rive droite gauche
          à travers entre-temps ensuite enfin également egalement'''.split())


def clean(t):
    t = re.sub(r'<ref[^>]*/>', '', t)
    t = re.sub(r'<ref[^>]*>.*?</ref>', '', t, flags=re.S)
    t = re.sub(r'<!--.*?-->', '', t, flags=re.S)
    t = re.sub(r'\{\{[Dd]ate\|([^}|]*)(\|[^}]*)?\}\}', r'\1', t)
    t = re.sub(r'\{\{(\d+)(er|re|e|ème|eme)\|([^}|]*)\}\}', r'\1\2 \3', t)
    t = re.sub(r'\{\{(\d+)(er|re|e|ème|eme)\}\}', r'\1\2', t)
    t = re.sub(r'\{\{(er|re|e)\}\}', r'\1', t)
    t = re.sub(r'\{\{[Nn]°\|([^}]*)\}\}', r'n°\1', t)
    t = re.sub(r'\{\{([^{}|]*)\|([^{}]*)\}\}', r'\2', t)
    t = re.sub(r'\{\{[^{}]*\}\}', '', t)
    t = t.replace("'''", '').replace("''", '').replace('&nbsp;', ' ').replace(' ', ' ')
    return t


def links(s):
    """[[A|B]] → B、リンク先を位置つきで返す"""
    out = []
    res = ''
    i = 0
    for m in re.finditer(r'\[\[([^\]|]+)(?:\|([^\]]*))?\]\]', s):
        res += s[i:m.start()]
        lab = m.group(2) if m.group(2) is not None else m.group(1)
        out.append((len(res), m.group(1).strip(), lab.strip()))
        res += lab
        i = m.end()
    res += s[i:]
    return res, out


def heading_block(t, name_pat, after=0):
    """見出し（どの階層でも）の下の本文を、同じか上の階層の次の見出しまで返す"""
    for m in re.finditer(r'^(=+)\s*(.*?)\s*=+\s*$', t[after:], re.M):
        if re.search(name_pat, m.group(2)):
            L = len(m.group(1))
            st = after + m.end()
            for m2 in re.finditer(r'^(=+)\s*.*?\s*=+\s*$', t[st:], re.M):
                if len(m2.group(1)) <= L:
                    return t[st:st + m2.start()], after + m.start()
            return t[st:], after + m.start()
    return None, -1


def section(t, start_pat, stop_pat):
    m = re.search(start_pat, t, re.M)
    if not m:
        return None
    rest = t[m.end():]
    e = re.search(stop_pat, rest, re.M)
    return rest[:e.start()] if e else rest


def parse_range(s, year):
    """行の頭の期間 → (開始 (y,m,d), 終了 (y,m,d), 残りの文)。見つからなければ None"""
    s = s.strip()
    d1 = r'(1er|\d{1,2})'
    pats = [
        (rf'^{d1}\s+{MRE}\s+(\d{{4}})\s*[–-]\s*{d1}\s+{MRE}\s+(\d{{4}})', lambda g: ((int(g[2]), MOIS[g[1]], g[0]), (int(g[5]), MOIS[g[4]], g[3]))),
        (rf'^{d1}\s+{MRE}\s*[–-]\s*{d1}\s+{MRE}\s+(\d{{4}})', lambda g: ((int(g[4]) - (1 if MOIS[g[1]] > MOIS[g[3]] else 0), MOIS[g[1]], g[0]), (int(g[4]), MOIS[g[3]], g[2]))),
        (rf'^{d1}\s+{MRE}\s*[–-]\s*{d1}\s+{MRE}', lambda g: ((year - (1 if MOIS[g[1]] > MOIS[g[3]] and year > 1914 else 0), MOIS[g[1]], g[0]), (year, MOIS[g[3]], g[2]))),
        (rf'^{d1}\s*[–-]\s*{d1}\s+{MRE}\s+(\d{{4}})', lambda g: ((int(g[3]), MOIS[g[2]], g[0]), (int(g[3]), MOIS[g[2]], g[1]))),
        (rf'^{d1}\s*[–-]\s*{d1}\s+{MRE}', lambda g: ((year, MOIS[g[2]], g[0]), (year, MOIS[g[2]], g[1]))),
        (rf'^{d1}\s+{MRE}\s+(\d{{4}})', lambda g: ((int(g[2]), MOIS[g[1]], g[0]), None)),
        (rf'^{d1}\s+{MRE}', lambda g: ((year, MOIS[g[1]], g[0]), None)),
        (rf'^(?:mi-|fin |début |courant )?{MRE}\s+(\d{{4}})', lambda g: ((int(g[1]), MOIS[g[0]], '15'), None)),
    ]
    for p, f in pats:
        m = re.match(p, s, re.I)
        if m:
            g = [x.lower() if x and not x.isdigit() else x for x in m.groups()]
            a, b = f(g)
            fix = lambda x: (x[0], x[1], 1 if str(x[2]).startswith('1er') else int(x[2])) if x else None
            rest = s[m.end():].lstrip(' :–-')
            return fix(a), fix(b), rest
    return None


def resolve_link(I, target, near, R, far=True):
    tg = target.split('#')[0].strip()
    if NOTPLACE.search(tg):
        # 川・地域の記事（Meuse (fleuve) など）は地域の表で引く
        pass
    m = re.match(r'^(.*?)\s*\(([^)]*)\)$', tg)
    base, par = (m.group(1), m.group(2).lower()) if m else (tg, '')
    rk = base.upper()
    if rk in R:
        r = R[rk]
        return (r[1], r[2], '', 0, r[0], 'reg')
    if NOTPLACE.search(tg) or 'fleuve' in par or 'rivière' in par:
        return None
    ccs = HINT.get(par)
    if not ccs and par:
        ccs = {'FR'} if par and not any(w in par for w in ('homonymie',)) else None
    g = lookup(I, base, near=near, maxkm=(900 if ccs else 600) if far else 130, ccs=ccs, adm=m.group(2) if m else None)
    return g


def resolve_word(I, w, near, R, reach=60):
    rk = w.upper()
    if rk in R:
        r = R[rk]
        return (r[1], r[2], '', 0, r[0], 'reg')
    if w.lower() in STOP or len(w) < 3:
        return None
    return lookup(I, w, near=near, maxkm=reach)


def places_in(text, lk, I, near, R):
    far = bool(re.search(r'transport|camions|V\.F|voie ferrée|embarqu|débarqu|enlevée|transférée|par étapes', text, re.I))
    """文の中の地名を位置順に [(位置, 名前, 座標)]"""
    out = []
    taken = []
    for pos, tg, lab in lk:
        g = resolve_link(I, tg, near, R, far)
        if g:
            out.append((pos, lab if not g[2] == '' else lab, g))
            taken.append((pos, pos + len(lab)))
    # リンクのない地名（大文字で始まる語の連なり）
    for m in re.finditer(r"\b([A-ZÀ-Ý][\wÀ-ÿ'’]*(?:[- ](?:sur|sous|lès|lez|en|aux|au|le|la|les|de|du|des|d'|l'|Saint|Sainte|St|[A-ZÀ-Ý][\wÀ-ÿ'’]*)){0,4})", text):
        a, b = m.span()
        if any(x <= a < y for x, y in taken):
            continue
        w = m.group(1).strip()
        if w.split()[0].lower() in STOP:
            continue
        g = resolve_word(I, w, near, R)
        if not g and ' ' in w:
            g = resolve_word(I, w.split()[0], near, R)
            if g:
                w = w.split()[0]
        if g:
            out.append((a, w, g))
    out.sort(key=lambda x: x[0])
    return out


def pick(text, P):
    """主な所在：「secteur」の後の最初の地名、なければ最後の地名"""
    if not P:
        return None
    m = re.search(r'secteur|occupation|stationnement|cantonnement|repos', text, re.I)
    if m and not re.search(r'transport|mouvement', text[:m.start()], re.I):
        after = [p for p in P if p[0] >= m.start()]
        if after:
            return after[0]
    return P[-1]


def parse_hist(t, I, R):
    ww1, _ = heading_block(t, r'^(La\s+)?Premi[eè]re [Gg]uerre mondiale')
    if not ww1:
        ww1 = t
    h, _ = heading_block(ww1, r'^Historique')
    if not h:
        h = ww1 if re.search(r'^=+\s*1914', ww1, re.M) else None
    if not h:
        return [], None
    rows = []
    year = 1914
    near = (49.0, 4.0)
    end = None
    for line in h.split('\n'):
        ls = line.strip()
        m = re.match(r'^=+\s*(19\d\d)', ls)
        if m:
            year = int(m.group(1))
            continue
        if not ls.startswith(('*', ':')):
            continue
        sub = ls.startswith(':')
        body = ls.lstrip('*: ').strip()
        body = clean(body)
        text, lk = links(body)
        r = parse_range(text, year)
        if not r:
            continue
        a, b, rest = r
        off = len(text) - len(rest)
        lk2 = [(p - off, tg, lab) for p, tg, lab in lk if p >= off]
        P = places_in(rest, lk2, I, near, R)
        p = pick(rest, P)
        if re.search(r'dissoute|dissolution', rest, re.I):
            end = a
        if not p:
            continue
        _, nm, g = p
        if sub and g[2] == '':
            continue  # 小見出しの地域名だけの行は採らない
        near = (g[0], g[1])
        rows.append([f'{a[0]}-{a[1]:02d}-{a[2]:02d}', nm if g[2] else '', g[0], g[1], g[2], '', g[4] if not g[2] else ''])
    rows.sort(key=lambda r: r[0])
    return rows, end


def army_name(tg, lab):
    s = tg + ' ' + lab
    m = re.search(r'(\d+)(?:re|e|er)\s+armée\s+(britannique|américaine|americaine|italienne|belge)', s, re.I)
    if m:
        p = {'britannique': '英', 'américaine': '米', 'americaine': '米', 'italienne': '伊', 'belge': '白'}[m.group(2).lower()]
        return f'{p}第{m.group(1)}軍'
    m = re.search(r'(\d+)(?:re|e|er)\s+armée', s, re.I)
    if m:
        return f'仏第{m.group(1)}軍'
    if re.search(r"armée belge", s, re.I):
        return '白ベルギー軍'
    if re.search(r"armée d'orient|armées alliées en orient|AAO|armée française d'orient|AFO", s, re.I):
        return '仏東方軍'
    if re.search(r"Verdun", s) and re.search(r'[Rr]égion', s):
        return '仏ヴェルダン要塞地域'
    m = re.search(r"[Dd]étachement d'[Aa]rmées?\s+(?:de\s+|du\s+|des\s+)?(\S+(?:\s\S+)?)", s)
    if m:
        k = m.group(1).strip()
        J = {'Gérard': 'ジェラール', 'Lorraine': 'ロレーヌ', 'Vosges': 'ヴォージュ', 'Belgique': 'ベルギー', 'Nord': '北部', 'Alsace': 'アルザス', 'Ritter': 'リッテル', 'Foch': 'フォッシュ'}
        k1 = k.split()[0].rstrip(',')
        return f'仏{J.get(k1, k1)}軍支隊'
    if re.search(r'groupement|groupe', s, re.I):
        return None
    return None


def parse_ratt(t):
    _, pos = heading_block(t, r'^(La\s+)?Premi[eè]re [Gg]uerre mondiale')
    h, _ = heading_block(t, r'^Rattachements', max(pos, 0))
    if not h:
        return [], None
    out = []
    org = None
    cur = None
    for line in h.split('\n'):
        ls = line.strip()
        if ls.startswith('*'):
            c = clean(ls.lstrip('* '))
            mo = re.search(r'[Aa]ffectation organique\s*:?\s*(.*)', c)
            if mo:
                _, lk = links(mo.group(1))
                txt = links(mo.group(1))[0]
                m2 = re.search(r'(\d+)(?:er|e)\s*(?:CA|corps)', txt)
                org = f'仏第{m2.group(1)}軍団' if m2 else (('仏' + txt.split(' d')[0].strip()) if txt else None)
                cur = None
                continue
            txt, lk = links(c)
            cur = army_name(lk[0][1] if lk else txt, txt)
            # 「* 5e armée : 2 août – 15 décembre 1914」のように同じ行に期間があるとき
            rest = txt.split(':', 1)[1] if ':' in txt else ''
            if cur and rest.strip():
                r = parse_range(clean(rest).strip(), 1914)
                if r:
                    out.append((r[0], r[1] or r[0], cur))
            continue
        if ls.startswith(':') and cur:
            c = links(clean(ls.lstrip(': ')))[0]
            m = re.search(r'(19\d\d)', c)
            y = int(m.group(1)) if m else 1914
            r = parse_range(c, y)
            if r:
                out.append((r[0], r[1] or r[0], cur))
    out.sort()
    return out, org


def kind_of(k, text):
    n = int(re.sub(r'\D', '', k) or 0)
    if k.startswith('DIC'):
        return 'pz', f'第{n}植民地歩兵師団', f'{n}e division d\'infanterie coloniale'
    if k.startswith('DC'):
        return 'cav', f'第{n}騎兵師団', f'{n}e division de cavalerie'
    if k == 'DM':
        return 'pz', 'モロッコ師団', 'Division marocaine'
    if k.startswith('DMI'):
        return 'pz', f'第{n}モロッコ師団', f'{n}e division marocaine'
    if n in (46, 47, 66) or re.search(r'chasseurs alpins|division alpine', text[:3000], re.I):
        return 'mtn', f'第{n}歩兵師団（猟兵）', f"{n}e division d'infanterie"
    if 51 <= n <= 77:
        return 'pzg', f'第{n}予備師団', f"{n}e division d'infanterie (réserve)"
    if 81 <= n <= 105:
        return 'sec', f'第{n}国土防衛師団', f"{n}e division d'infanterie territoriale"
    return 'inf', f'第{n}歩兵師団', f"{n}e division d'infanterie"


def main():
    src = sys.argv[1]
    idx = json.load(open(os.path.join(src, 'index.json')))
    I = build()
    sys.path.insert(0, ROOT + '/scripts')
    from extract_de251 import load_regions
    R = load_regions()
    units = []
    seen = set()
    for k, title in idx.items():
        if not title:
            continue
        f = os.path.join(src, k + '.txt')
        if not os.path.exists(f):
            continue
        t = open(f, encoding='utf-8').read()
        if title in seen:
            continue
        seen.add(title)
        rows, end = parse_hist(t, I, R)
        if not rows:
            continue
        ratt, org = parse_ratt(t)
        ty, ja, orig = kind_of(k, t)
        units.append({'key': k, 'title': title, 'ja': ja, 't': ty, 'orig': orig, 'rows': rows, 'end': end and f'{end[0]}-{end[1]:02d}-{end[2]:02d}',
                      'armies': [[f'{a[0]}-{a[1]:02d}-{a[2]:02d}', f'{b[0]}-{b[1]:02d}-{b[2]:02d}', n] for a, b, n in ratt], 'org': org})
    os.makedirs(ROOT + '/data/src', exist_ok=True)
    json.dump(units, open(ROOT + '/data/src/fr.json', 'w'), ensure_ascii=False, indent=0)
    print(len(units), 'divisions', sum(len(u['rows']) for u in units), 'rows', sum(len(u['armies']) for u in units), 'army spans')


if __name__ == '__main__':
    main()
