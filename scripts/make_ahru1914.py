"""オーストリア＝ハンガリー軍とロシア軍の師団の、開戦時（1914年7〜9月）の編制と所在の概略を作り、data/src/ah.json・ru.json に書く。

典拠
- 墺洪軍：ルミャンツェフ『1914年8月の動員後のオーストリア＝ハンガリー軍の編制と構成の便覧』（grwar.ru の資料庫）の
  表4・7・10（常備軍・ラントヴェーア・ホンヴェードの歩兵師団と、所属する軍団）。
- ロシア軍：ズヴェギンツォフ『1914年のロシア軍 詳細配置』（grwar.ru の資料庫）の「軍管区と軍団の構成」と各師団の司令部所在地。
- 軍団の軍への配属と、8月の集結地・会戦の場所は一般的な戦史（墺洪公刊戦史『Österreich-Ungarns letzter Krieg』第1巻、
  ロシアの『大戦戦略概説』第1部など）による概略。

開戦後の所在はまだ取り込んでいないので、1914年10月1日以降は「所在は未収録」として地図から外す。
使い方: python3 scripts/make_ahru1914.py <ah_divs.json> <ru_corps.json> <ru_divs.json>"""
import os, re, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gaz import build, lookup

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
I = build()
ALIAS = {'Новогеоргиевск': (52.43, 20.71), 'Проскуров': (49.42, 26.99), 'Тифлис': (41.72, 44.79), 'Темир Хан Шура': (42.82, 47.12), 'Вильна': (54.69, 25.28),
         'Ковно': (54.9, 23.9), 'Ахалцых': (41.64, 42.98), 'Екатеринослав': (48.46, 35.05), 'Ивангород': (51.56, 21.86), 'Каменец-Подольск': (48.68, 26.58),
         'Новоград-Волынск': (50.59, 27.62), 'Александрополь': (40.79, 43.85), 'Кутаис': (42.27, 42.7), 'Елисаветполь': (40.68, 46.36), 'Брест-Литовск': (52.1, 23.7),
         'Ревель': (59.44, 24.75), 'Митава': (56.65, 23.72), 'Юрьев': (58.38, 26.72), 'Ровно': (50.62, 26.25), 'Луцк': (50.75, 25.33), 'Остров.': (52.82, 21.89),
         'Остров': (52.82, 21.89), 'Ковель': (51.22, 24.71), 'Белосток': (53.13, 23.16), 'Холм': (51.14, 23.47), 'Царицын': (48.71, 44.51), 'Владикавказ': (43.02, 44.68),
         'Ставрополь': (45.04, 41.97), 'Симбирск': (54.31, 48.4), 'Нижний Новгород': (56.33, 44.0), 'Ярославль': (57.63, 39.87), 'Тверь': (56.86, 35.9)}
ALIAS_LAT = {'Kraków': 'Kraków', 'Wien': 'Vienna', 'Graz': 'Graz', 'Budapest': 'Budapest', 'Pozsony': 'Bratislava', 'Kassa': 'Košice', 'Temesvár': 'Timișoara',
             'Prag': 'Prague', 'Leitmeritz': 'Litoměřice', 'Przemyśl': 'Przemyśl', 'Lemberg': 'Lviv', 'Nagyszeben': 'Sibiu', 'Agram': 'Zagreb', 'Innsbruck': 'Innsbruck',
             'Sarajevo': 'Sarajevo', 'Ragusa': 'Dubrovnik', 'Kaschau': 'Košice'}


def pt(name):
    if name in ALIAS:
        return ALIAS[name]
    g = lookup(I, ALIAS_LAT.get(name, name))
    return (g[0], g[1]) if g else None


ROM = {'I': 1, 'II': 2, 'III': 3, 'IV': 4, 'V': 5, 'VI': 6, 'VII': 7, 'VIII': 8, 'IX': 9, 'X': 10, 'XI': 11, 'XII': 12, 'XIII': 13, 'XIV': 14, 'XV': 15, 'XVI': 16, 'XVII': 17}
# ---------------------------------------------------------------- 墺洪
AH_CORPS_HQ = {'I': 'Kraków', 'II': 'Wien', 'III': 'Graz', 'IV': 'Budapest', 'V': 'Pozsony', 'VI': 'Kassa', 'VII': 'Temesvár', 'VIII': 'Prag', 'IX': 'Leitmeritz',
               'X': 'Przemyśl', 'XI': 'Lemberg', 'XII': 'Nagyszeben', 'XIII': 'Agram', 'XIV': 'Innsbruck', 'XV': 'Sarajevo', 'XVI': 'Ragusa', 'XVII': 'Kraków'}
# 表で軍団が空欄の師団（便覧の表から読み取れなかったもの）
AH_FILL = {'ID7': 'XIII', 'ID11': 'XI', 'ID12': 'I', 'ID47': 'XVI', 'LID43': 'XI', 'HID20': 'VII', 'HID40': 'IV', 'HID41': 'XVII', 'HID23': 'XII', 'ID19': 'XVII'}
# 1914年8月の軍団 → 軍、集結地、会戦の場所（8月下旬）、9月中旬の位置（ガリツィアからの退却後）
AH_ARMY = {'I': 1, 'V': 1, 'X': 1, 'II': 4, 'VI': 4, 'IX': 4, 'XVII': 4, 'III': 3, 'XI': 3, 'XIV': 3, 'IV': 2, 'VII': 2, 'XII': 2, 'VIII': 5, 'XIII': 5, 'XV': 6, 'XVI': 6}
AH_POS = {  # 軍: [(日付, 地名, 緯度, 経度), …]
    1: [('1914-08-15', 'ロズヴァドゥフ（集結地）', 50.58, 22.05), ('1914-08-24', 'クラシニク', 50.92, 22.22), ('1914-09-15', 'サン川（ニスコ付近）', 50.52, 22.14)],
    4: [('1914-08-15', 'ヤロスワフ（集結地）', 50.02, 22.68), ('1914-08-28', 'コマルフ', 50.63, 23.47), ('1914-09-15', 'サン川（ヤロスワフ付近）', 50.02, 22.68)],
    3: [('1914-08-15', 'レンベルク（集結地）', 49.84, 24.03), ('1914-08-28', 'ズウォタ・リパ川', 49.6, 24.6), ('1914-09-15', 'サン川（プシェミシル付近）', 49.78, 22.77)],
    2: [('1914-08-15', 'シルミア（ドナウ・サヴァ川）', 44.95, 19.9), ('1914-08-30', 'スタニスラウ', 48.92, 24.71), ('1914-09-15', 'ドゥクラ峠付近', 49.4, 21.7)],
    5: [('1914-08-12', 'ドリナ川（ズヴォルニク付近）', 44.39, 19.1), ('1914-08-18', 'ツェル山', 44.62, 19.47), ('1914-09-08', 'ドリナ川', 44.45, 19.2)],
    6: [('1914-08-12', 'サラエヴォ（集結地）', 43.85, 18.36), ('1914-09-08', 'ドリナ川上流（ヴィシェグラード）', 43.78, 19.29)],
}
AH_ARMY_JA = {1: '墺第1軍', 2: '墺第2軍', 3: '墺第3軍', 4: '墺第4軍', 5: '墺第5軍', 6: '墺第6軍'}


def build_ah(src):
    D = json.load(open(src))
    out = []
    for k, v in D.items():
        m = re.match(r'(ID|LID|HID|KD)(\d+)', k)
        if not m:
            continue
        kind, n = m.group(1), int(m.group(2))
        if kind == 'KD':
            continue  # 騎兵師団は軍団に属さず、軍への配属を確かめてから入れる
        corps = v['corps'] or AH_FILL.get(k)
        if not corps:
            continue
        hq = AH_CORPS_HQ[corps]
        p = pt(hq)
        rows = [['1914-01-01', hq, p[0], p[1], 'X', '', '']] if p else []
        a = AH_ARMY.get(corps)
        for ds, nm, la, lo in AH_POS.get(a, []):
            rows.append([ds, '', la, lo, '', '', nm])
        ja = {'ID': f'第{n}歩兵師団', 'LID': f'第{n}ラントヴェーア歩兵師団', 'HID': f'第{n}ホンヴェード歩兵師団'}[kind]
        orig = {'ID': f'k.u.k. {n}. Infanteriedivision', 'LID': f'k.k. {n}. Landwehr-Infanteriedivision', 'HID': f'k.u. {n}. Honvéd-Infanteriedivision'}[kind]
        ty = 'inf' if kind == 'ID' else 'pzg'
        if n in (1, 18, 47, 48) and kind == 'ID':
            ty = 'mtn'
        ob = [['1914-01-01', f'墺第{ROM[corps]}軍団']]
        out.append({'key': k, 'ja': ja, 't': ty, 'orig': orig, 'rows': rows, 'ob': ob, 'end': '1914-10-01', 'garr': f'平時は第{ROM[corps]}軍団の司令部の所在地（{hq}）に置いた'})
    arm = {f'墺第{ROM[c]}軍団': [['1914-08-01', AH_ARMY_JA[a]]] for c, a in AH_ARMY.items()}
    return out, arm


# ---------------------------------------------------------------- ロシア
RU_ARMY = {'1': 2, '2': 1, '3': 1, '4': 1, '20': 1, '6': 2, '13': 2, '15': 2, '23': 2, 'Гр.': 4, '14': 4, '16': 4, '5': 5, '17': 5, '19': 5, '25': 5,
           '9': 3, '10': 3, '11': 3, '21': 3, '7': 8, '8': 8, '12': 8, '24': 8, 'Гв.': 9, '18': 9, '22': 6, '1-й Кавк.': 'K', '2-й Кавк.': 'K', '3-й Кавк.': 'K'}
RU_POS = {
    1: [('1914-08-10', 'ヴィルナ〜コヴノ（集結地）', 54.75, 24.5), ('1914-08-20', 'グンビンネン', 54.6, 22.2), ('1914-09-08', 'マズーリ湖', 54.1, 21.8)],
    2: [('1914-08-12', 'ナレフ川（集結地）', 53.0, 21.0), ('1914-08-27', 'タンネンベルク（アレンシュタイン南方）', 53.55, 20.2), ('1914-09-05', 'ナレフ川（オストロウェンカ）', 53.08, 21.57)],
    4: [('1914-08-12', 'ルブリン（集結地）', 51.25, 22.57), ('1914-08-24', 'クラシニク', 50.95, 22.3), ('1914-09-12', 'サン川（ニスコ北方）', 50.65, 22.15)],
    5: [('1914-08-12', 'ホルム（集結地）', 51.14, 23.47), ('1914-08-28', 'コマルフ', 50.65, 23.6), ('1914-09-12', 'タルノグルト', 50.37, 22.74)],
    3: [('1914-08-12', 'ドゥブノ〜ロヴノ（集結地）', 50.4, 25.75), ('1914-08-28', 'ズウォタ・リパ川', 49.65, 24.8), ('1914-09-12', 'レンベルク西方（グルデク）', 49.8, 23.5)],
    8: [('1914-08-12', 'プロスクロフ（集結地）', 49.42, 26.99), ('1914-08-29', 'グニワ・リパ川', 49.4, 24.6), ('1914-09-12', 'ストルイ北方', 49.4, 23.9)],
    9: [('1914-08-25', 'ルブリン西方（ヴィスワ川）', 51.25, 22.1), ('1914-09-08', 'タルノグルト北方', 50.6, 22.5)],
    6: [('1914-08-10', 'ペトログラード〜バルト海沿岸', 59.5, 28.5)],
    'K': [('1914-11-02', 'ケプリュキョイ（コーカサス国境）', 39.97, 41.69)],
}
RU_ARMY_JA = {1: '露第1軍', 2: '露第2軍', 3: '露第3軍', 4: '露第4軍', 5: '露第5軍', 6: '露第6軍', 8: '露第8軍', 9: '露第9軍', 'K': '露コーカサス軍'}
RU_FRONT = {1: '露北西方面軍', 2: '露北西方面軍', 3: '露南西方面軍', 4: '露南西方面軍', 5: '露南西方面軍', 8: '露南西方面軍', 9: '露南西方面軍', 6: '露大本営直轄', 'K': '露大本営直轄'}


def corps_ja(c):
    if c == 'Гв.':
        return '露近衛軍団'
    if c == 'Гр.':
        return '露擲弾兵軍団'
    m = re.match(r'(\d+)-й Кавк\.', c)
    if m:
        return f'露第{m.group(1)}コーカサス軍団'
    m = re.match(r'(\d+)', c)
    return f'露第{m.group(1)}軍団'


def corps_key(c):
    if c.startswith('Гв'):
        return 'Гв.'
    if c.startswith('Гр'):
        return 'Гр.'
    m = re.match(r'(\d+)-й Кавк', c)
    if m:
        return f'{m.group(1)}-й Кавк.'
    m = re.match(r'(\d+)', c)
    return m.group(1) if m else c


def build_ru(corps_src, divs_src):
    C = json.load(open(corps_src))
    Dv = json.load(open(divs_src))
    HQ = {}
    for v in Dv:
        HQ[(v['kind'], v['n'])] = v
    out = []
    seen = set()
    for c in C:
        if not c.get('district') or 'округ' not in (c['district'] or ''):
            continue
        ck = corps_key(c['corps'].replace(' арм.', '').strip())
        if ck not in RU_ARMY:
            continue
        for d in re.split(r',\s*', c['div']):
            d = d.strip()
            if not d:
                continue
            m = re.match(r'(\d+)-я\s*(гв\.|Гр\.|гр\.|Кавк\.\s*Гр\.)?', d)
            if 'Кавк.Гр' in d.replace(' ', ''):
                kind, n, ja, orig, ty = 'кавк.гр', 1, 'カフカス擲弾兵師団', 'Кавказская гренадерская дивизия', 'ss'
            elif m and m.group(2) and m.group(2).startswith('гв'):
                n = int(m.group(1)); kind = 'гвардейская пех.'; ja, orig, ty = f'近衛第{n}歩兵師団', f'{n}-я гвардейская пехотная дивизия', 'ss'
            elif m and m.group(2) and m.group(2).lower().startswith('гр'):
                n = int(m.group(1)); kind = 'гренадерская'; ja, orig, ty = f'第{n}擲弾兵師団', f'{n}-я гренадерская дивизия', 'inf'
            elif m:
                n = int(m.group(1)); kind = 'пех.'; ja, orig, ty = f'第{n}歩兵師団', f'{n}-я пехотная дивизия', 'inf'
            else:
                continue
            if (kind, n) in seen:
                continue
            seen.add((kind, n))
            h = HQ.get((kind, n))
            city = h['city'] if h else {('кавк.гр', 1): 'Тифлис', ('пех.', 6): 'Остров'}.get((kind, n))
            p = pt(city) if city else None
            rows = []
            if p:
                rows.append(['1914-01-01', city, p[0], p[1], 'X', '', ''])
            a = RU_ARMY[ck]
            for ds, nm, la, lo in RU_POS.get(a, []):
                rows.append([ds, '', la, lo, '', '', nm])
            if not rows:
                continue
            out.append({'key': f'{kind}{n}'.replace(' ', '').replace('.', ''), 'ja': ja, 't': ty, 'orig': orig, 'rows': rows, 'ob': [['1914-01-01', corps_ja(c['corps'])]],
                        'end': '1914-10-01' if a != 'K' else '1915-01-01', 'garr': f'平時の師団司令部は{city}' if city else ''})
    # 第二線の師団（動員で母体の師団の要員から編成）：母体の司令部所在地に置く
    for v in Dv:
        if v['kind'] == 'пех.' and 53 <= v['n'] <= 84:
            m = re.search(r'(\d+)-й (Гренад|пех)', v['city'])
            if not m:
                continue
            par = HQ.get(('гренадерская' if m.group(2) == 'Гренад' else 'пех.', int(m.group(1))))
            if not par:
                continue
            p = pt(par['city'])
            if not p:
                continue
            out.append({'key': f'пех{v["n"]}', 'ja': f'第{v["n"]}歩兵師団（第二線）', 't': 'pzg', 'orig': f'{v["n"]}-я пехотная дивизия', 'start': '1914-07-31',
                        'rows': [['1914-07-31', par['city'], p[0], p[1], 'X', '', '']], 'ob': [['1914-07-31', '露・上級部隊の記録なし']], 'end': '1914-10-01',
                        'garr': f'動員で第{m.group(1)}{"擲弾兵" if m.group(2) == "Гренад" else "歩兵"}師団の要員から編成。編成地（母体の師団の司令部所在地、{par["city"]}）に置いた'})
    arm = {}
    for ck, a in RU_ARMY.items():
        arm[corps_ja(ck if ck in ('Гв.', 'Гр.') or 'Кавк' in ck else ck + '-й')] = [['1914-08-01', RU_ARMY_JA[a]]]
    for a, f in RU_FRONT.items():
        arm[RU_ARMY_JA[a]] = [['1914-08-01', f]]
    return out, arm


if __name__ == '__main__':
    ah, arm1 = build_ah(sys.argv[1])
    ru, arm2 = build_ru(sys.argv[2], sys.argv[3])
    json.dump({'units': ah, 'arm': arm1}, open(ROOT + '/data/src/ah.json', 'w'), ensure_ascii=False, indent=0)
    json.dump({'units': ru, 'arm': arm2}, open(ROOT + '/data/src/ru.json', 'w'), ensure_ascii=False, indent=0)
    print('ah', len(ah), 'ru', len(ru))
    miss = [u['key'] for u in ru if u['rows'][0][1] and u['rows'][0][4] != 'X']
    print([u['orig'] for u in ru if len(u['rows']) < 2][:20])
