"""墺洪公刊戦史『Österreich-Ungarns letzter Krieg 1914–1918』（archive.org のトロント大学所蔵本の OCR。第3巻＝1915年後半、
第4巻＝1916年前半、第6巻＝1917年）の本文から、「12. ID.」のような師団の言及と、そのすぐ前後（前後150字）に一つだけ出てくる
墺洪軍の軍（「Isonzoarmee」「11. Armee」など）を拾い、その時点の日付（直前に出てきた「23. Mai」など。年は巻で決める）と組にして
data/ah_oulk.txt に書く。前に「russische」「italienische」などが付く軍は敵の軍なので数えない。
同じ師団・同じ半月に複数の軍が拾われたときは、多いほうだけを残す。機械的に拾うので誤りを含む。
使い方: python3 scripts/extract_oulk.py v03.txt v04.txt v06.txt"""
import os, re, sys, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
YEAR = {'03': 1915, '04': 1916, '06': 1917}
MON = {'jänner': 1, 'januar': 1, 'februar': 2, 'feber': 2, 'märz': 3, 'april': 4, 'mai': 5, 'juni': 6, 'juli': 7, 'august': 8, 'september': 9, 'oktober': 10,
       'november': 11, 'dezember': 12}
ARMY = [(r'1\.\s*Isonzo-?\s*[Aa]rmee', 'I1'), (r'2\.\s*Isonzo-?\s*[Aa]rmee', 'I2'), (r'Isonzo-?\s*[Aa]rmee', '5'), (r'Görzer\s+Armee', '5'),
        (r'\b(1[01]|[1-7])\.\s*Armee', None), (r'Armeegruppe\s+Rohr', '10'), (r'Südarmee', 'SUED')]
ENEMY = re.compile(r'(russisch|italienisch|deutsch|bulgarisch|rumänisch|serbisch|montenegrinisch|feindlich|englisch|französisch)\w*\s+\S*\s*$', re.I)
DIV = re.compile(r'\b(\d{1,3})\.\s*(ID|ITD|ITrD|SchD|HID|LstID|IDiv)\b')
DATE = re.compile(r'\b(\d{1,2})\.\s*(Jänner|Januar|Februar|Feber|März|April|Mai|Juni|Juli|August|September|Oktober|November|Dezember)\b')


def armies_in(s):
    out = set()
    for pat, key in ARMY:
        for m in re.finditer(pat, s):
            if ENEMY.search(s[max(0, m.start() - 30):m.start()]):
                continue
            k = key or m.group(1)
            if key is None and re.search(r'Isonzo', s[m.start():m.end() + 10]):
                continue
            out.add(k)
    if 'I1' in out or 'I2' in out:
        out.discard('5')
    return out


def main(files):
    votes = collections.Counter()
    for f in files:
        vol = re.search(r'v?(\d\d)\.txt$', f).group(1)
        y = YEAR[vol]
        t = open(f, encoding='utf-8').read()
        t = re.sub(r'-\s*\n\s*', '', t)
        t = re.sub(r'\s+', ' ', t)
        # 前付け（目次）と巻末の索引を除く
        a = t.find('Einleitung') if 'Einleitung' in t[:200000] else 0
        b = t.rfind('Verzeichnis der öst.-ung. Truppenverbände')
        t = t[a:b if b > a else len(t)]
        last = None
        dates = [(m.start(), MON[m.group(2).lower()], int(m.group(1))) for m in DATE.finditer(t)]
        di = 0
        for m in DIV.finditer(t):
            while di < len(dates) and dates[di][0] < m.start():
                last = dates[di]
                di += 1
            if not last:
                continue
            w = t[max(0, m.start() - 150):m.end() + 150]
            A = armies_in(w)
            if len(A) != 1:
                continue
            mon, day = last[1], last[2]
            half = 1 if day < 16 else 16
            votes[(f'{y}-{mon:02d}-{half:02d}', int(m.group(1)), A.pop())] += 1
    VALID = {'11': '1916-03-01', 'I1': '1917-08-23', 'I2': '1917-08-23', '6': '1918-01-01'}  # この日より前の「11. Armee」は独第11軍（セルビア）など
    best = {}
    for (d, n, a), c in votes.items():
        if n > 200 or d < VALID.get(a, '1914'):
            continue
        k = (d, n)
        if k not in best or c > best[k][1]:
            best[k] = (a, c)
    # 一度だけ拾われ、前後2か月に同じ軍の言及がないものは外す（よその軍の話のついでに出た師団が多い）
    def near(d, n, a):
        y, m = int(d[:4]), int(d[5:7])
        for (d2, n2), (a2, c2) in best.items():
            if n2 == n and a2 == a and d2 != d and abs((int(d2[:4]) - y) * 12 + int(d2[5:7]) - m) <= 2:
                return True
        return False
    best = {k: v for k, v in best.items() if v[1] >= 2 or near(k[0], k[1], v[0])}
    with open(ROOT + '/data/ah_oulk.txt', 'w', encoding='utf-8') as w:
        w.write('# 墺洪公刊戦史『Österreich-Ungarns letzter Krieg』第3・4・6巻の本文から機械的に拾った、師団と軍の組（scripts/extract_oulk.py で生成）\n')
        w.write('# 日付|軍|軍団|師団番号|典拠（拾った回数）\n')
        for (d, n), (a, c) in sorted(best.items()):
            w.write(f'{d}|{a}|墺第{a}軍' if a.isdigit() else f'{d}|{a}|' + {'I1': '墺第1イゾンツォ軍', 'I2': '墺第2イゾンツォ軍', 'SUED': '独南軍'}[a])
            w.write(f'|{n}|ÖULK 本文（{c}回）\n')
    print(len(best), 'division-halfmonths,', len({n for d, n in best}), 'divisions')


if __name__ == '__main__':
    main(sys.argv[1:])
