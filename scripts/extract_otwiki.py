"""英語版ウィキペディアのオスマン軍の軍団の記事（「I Corps (Ottoman Empire)」〜「XXII Corps」）から、
第一次大戦の節の日付つき戦闘序列（Erickson『Ordered to Die』による）を読み、data/ot_oob.txt に書く。
見出し「Order of Battle, August 1914, November 1914, Late April 1915」のように並んだ日付それぞれに、
「*III Corps (Gallipoli)」の戦域と、その下の「**」の行の師団番号を当てる。
使い方: python3 scripts/extract_otwiki.py <記事の生テキストのフォルダ（c_I.txt …）>"""
import os, re, sys, glob

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MON = {m: i + 1 for i, m in enumerate(['january', 'february', 'march', 'april', 'may', 'june', 'july', 'august', 'september', 'october', 'november', 'december'])}


def dates(head):
    """「August 1914, November 1914, Late April 1915, Late Summer 1915」→ 日付の並び"""
    out = []
    h = head.lower().replace('ate april', 'late april')
    for m in re.finditer(r'(early |late |mid-?)?(summer|january|february|march|april|may|june|july|august|september|october|november|december)(?:,?\s*(?:[a-z]+\s*)?)?(\d{4})?', h):
        out.append([m.group(1), m.group(2), m.group(3)])
    # 年が後ろにしかない「June, September 1918」
    for i in range(len(out) - 1, -1, -1):
        if not out[i][2] and i + 1 < len(out):
            out[i][2] = out[i + 1][2]
    res = []
    for pre, mo, y in out:
        if not y or not ('1914' <= y <= '1918'):
            continue
        if mo == 'summer':
            res.append(f'{y}-08-15')
            continue
        d = 1 if not pre else (5 if pre.startswith('early') else 15 if pre.startswith('mid') else 25)
        res.append(f'{y}-{MON[mo]:02d}-{d:02d}')
    return res


def main(folder):
    rows = []
    for f in sorted(glob.glob(os.path.join(folder, 'c_*.txt')), key=lambda x: x):
        t = open(f, encoding='utf-8').read()
        i = t.find('== World War I')
        if i < 0:
            continue
        s = t[i:]
        j = re.search(r'\n==[^=]', s[5:])
        if j:
            s = s[:j.start() + 5]
        D = []
        cur = None
        for line in s.split('\n'):
            hm = re.match(r'^===+\s*(.+?)\s*===+', line)
            if hm:
                D = dates(hm.group(1)) if 'rder' in hm.group(1) else []
                cur = None
                continue
            l = re.sub(r'<ref.*?</ref>|<ref[^>]*/>', '', line)
            l = re.sub(r'\[\[(?:[^|\]]*\|)?([^\]]*)\]\]', r'\1', l)
            cm = re.match(r'^\*\s*([IVXL]+) Corps\s*(?:\(([^)]*)\))?', l)
            if cm:
                th = (cm.group(2) or '').split(',')[0].split(';')[0].strip()
                cur = [cm.group(1), th]
                continue
            if cur and re.match(r'^\*\*', l) and D:
                nums = [int(x) for x in re.findall(r'\b(\d{1,2})(?:st|nd|rd|th) (?:Infantry )?Division', l)]
                if nums:
                    for d in D:
                        rows.append((d, cur[0], cur[1], nums, os.path.basename(f)[2:-4]))
    # 同じ日付・軍団の行をまとめる
    M = {}
    for d, c, th, nums, src in rows:
        k = (d, c, th)
        M.setdefault(k, [])
        M[k] += [n for n in nums if n not in M[k]]
    with open(ROOT + '/data/ot_oob.txt', 'w', encoding='utf-8') as w:
        w.write('# オスマン軍の軍団の戦域と師団（英語版ウィキペディアの各軍団の記事の「Order of Battle」の節。Erickson『Ordered to Die』による）\n')
        w.write('# scripts/extract_otwiki.py で生成。日付|軍団|戦域|師団番号\n')
        for (d, c, th), nums in sorted(M.items()):
            w.write(f"{d}|{c}|{th}|{','.join(map(str, nums))}\n")
    print(len(M), 'entries,', len({n for v in M.values() for n in v}), 'divisions')


if __name__ == '__main__':
    main(sys.argv[1])
