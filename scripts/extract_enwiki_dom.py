"""英語版ウィキペディアの、英連邦の自治領（カナダ・オーストラリア・ニュージーランド）とインドの師団の記事から、
第一次大戦の部分の本文に出る戦闘名を、戦闘呼称委員会の呼称など（data/bn_battles.txt）に当てて、日付と地点を拾う。
年は本文の直前に出てきた年（1914〜1918）で決める。記事が通りすがりに触れた戦闘も拾うので、Becke より粗い。
軍団への配属は、一般的な戦史による師団ごとの概略（DOM の表）。
使い方: python3 scripts/extract_enwiki_dom.py <記事の生テキストのフォルダ>"""
import os, re, sys, json
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT + '/scripts')
from extract_frwiki import clean, links
from extract_becke import load_bn

# キー: (日本語名, 種別, 原名, 国の区分, [(日付, 軍団)])
DOM = {
    'ca1': ('第1カナダ師団', 'pz', '1st Canadian Division', 'カナダ', [('1915-02-15', '英・上級部隊の記録なし'), ('1915-09-13', '英カナダ軍団')]),
    'ca2': ('第2カナダ師団', 'pz', '2nd Canadian Division', 'カナダ', [('1915-09-13', '英カナダ軍団')]),
    'ca3': ('第3カナダ師団', 'pz', '3rd Canadian Division', 'カナダ', [('1916-01-01', '英カナダ軍団')]),
    'ca4': ('第4カナダ師団', 'pz', '4th Canadian Division', 'カナダ', [('1916-08-01', '英カナダ軍団')]),
    'au1': ('第1オーストラリア師団', 'pz', '1st Division (Australia)', 'オーストラリア', [('1915-04-25', '英オーストラリア・ニュージーランド軍団'), ('1916-03-28', '英第1アンザック軍団'), ('1917-11-01', '英オーストラリア軍団')]),
    'au2': ('第2オーストラリア師団', 'pz', '2nd Division (Australia)', 'オーストラリア', [('1915-08-20', '英オーストラリア・ニュージーランド軍団'), ('1916-03-28', '英第1アンザック軍団'), ('1917-11-01', '英オーストラリア軍団')]),
    'au3': ('第3オーストラリア師団', 'pz', '3rd Division (Australia)', 'オーストラリア', [('1916-11-22', '英第2アンザック軍団'), ('1917-11-01', '英オーストラリア軍団')]),
    'au4': ('第4オーストラリア師団', 'pz', '4th Division (Australia)', 'オーストラリア', [('1916-06-01', '英第1アンザック軍団'), ('1917-11-01', '英オーストラリア軍団')]),
    'au5': ('第5オーストラリア師団', 'pz', '5th Division (Australia)', 'オーストラリア', [('1916-06-01', '英第2アンザック軍団'), ('1916-08-01', '英第1アンザック軍団'), ('1917-11-01', '英オーストラリア軍団')]),
    'nz': ('ニュージーランド師団', 'pz', 'New Zealand Division', 'ニュージーランド', [('1916-05-01', '英第2アンザック軍団'), ('1918-03-26', '英第4軍団')]),
    'aumtd': ('オーストラリア騎兵師団', 'cav', 'Australian Mounted Division', 'オーストラリア', [('1917-06-21', '英砂漠騎兵軍団')]),
    'in3': ('第3（ラホール）師団', 'pz', '3rd (Lahore) Division', 'インド', [('1914-10-20', '英インド軍団'), ('1915-12-10', '英・上級部隊の記録なし'), ('1917-12-01', '英・上級部隊の記録なし')]),
    'in7': ('第7（メーラト）師団', 'pz', '7th (Meerut) Division', 'インド', [('1914-10-29', '英インド軍団'), ('1915-12-10', '英・上級部隊の記録なし'), ('1917-11-01', '英第21軍団')]),
    'in6': ('第6（プーナ）師団', 'pz', '6th (Poona) Division', 'インド', [('1914-11-06', '英・上級部隊の記録なし')]),
    'in14': ('第14インド師団', 'pz', '14th Indian Division', 'インド', [('1916-05-01', '英第3インド軍団')]),
    'in17': ('第17インド師団', 'pz', '17th Indian Division', 'インド', [('1917-08-01', '英第1インド軍団')]),
    'in18': ('第18インド師団', 'pz', '18th Indian Division', 'インド', [('1917-08-01', '英第1インド軍団')]),
    'in10': ('第10インド師団', 'pz', '10th Indian Division', 'インド', [('1914-12-01', '英・上級部隊の記録なし')]),
    'in12': ('第12インド師団', 'pz', '12th Indian Division', 'インド', [('1915-03-01', '英・上級部隊の記録なし')]),
    'incav1': ('第1インド騎兵師団', 'cav', '1st Indian Cavalry Division', 'インド', [('1914-11-01', '英インド騎兵軍団')]),
    'incav2': ('第2インド騎兵師団', 'cav', '2nd Indian Cavalry Division', 'インド', [('1914-12-01', '英インド騎兵軍団')]),
}


def ww1_part(t):
    m = re.search(r'^==+\s*(Inter-?war|Interwar|Between the wars|Second World War|World War II|Post-?war|Disband|Legacy|See also|References|Notes)', t, re.M | re.I)
    return t[:m.start()] if m else t


def main():
    src = sys.argv[1]
    B = load_bn()
    out = []
    for k, (ja, ty, orig, dom, ob) in DOM.items():
        f = os.path.join(src, k + '.txt')
        if not os.path.exists(f):
            continue
        t = ww1_part(open(f, encoding='utf-8').read())
        t = links(clean(t))[0]
        rows = []
        seen = set()
        year = None
        for m in re.finditer(r'\b(191[4-8])\b|' + '|'.join(f'(?:{b[1].pattern})' for b in B), t):
            if m.group(1):
                year = int(m.group(1))
                continue
            if not year:
                continue
            w = m.group(0)
            for by, pat, s, e, la, lo, bja in B:
                if by == year and pat.fullmatch(w) or (by == year and pat.search(w)):
                    if (s, bja) not in seen:
                        seen.add((s, bja))
                        rows.append([s, '', la, lo, '', '', bja])
                    break
        rows.sort(key=lambda r: r[0])
        # 到着より前の戦闘（記事が前史として触れたもの）と、その師団が行っていない戦域の戦闘を外す
        first = ob[0][0]
        rows = [r for r in rows if r[0] >= first[:7]]
        MESO = ('in6', 'in14', 'in17', 'in18', 'in12')
        if k in MESO:
            rows = [r for r in rows if r[3] > 40]
        if k in ('aumtd', 'in10'):
            rows = [r for r in rows if r[3] > 30]
        if k in ('in3', 'in7'):
            rows = [r for r in rows if (r[0] < '1915-12' and r[3] < 10) or (r[0] >= '1915-12' and r[3] > 30)]
        if k.startswith('ca'):
            rows = [r for r in rows if r[3] < 10]
        # 総称（ソンム・百日攻勢など）は、同じ月に個々の戦闘があれば外す
        GEN = {'ソンム', '百日攻勢', 'ドイツ軍の春季攻勢', '第三次イープル', 'アラス', 'パッシェンデール', 'ガリポリ', 'リス川', '第二次イープル'}
        rows = [r for r in rows if not (r[6] in GEN and any(x[0][:7] == r[0][:7] and x[6] not in GEN for x in rows))]
        if rows:
            out.append({'key': k, 'ja': ja, 't': ty, 'orig': orig, 'dom': dom, 'rows': rows, 'ob': ob})
    json.dump(out, open(ROOT + '/data/src/dom.json', 'w'), ensure_ascii=False, indent=0)
    print(len(out), 'divisions', sum(len(u['rows']) for u in out), 'rows')


if __name__ == '__main__':
    main()
