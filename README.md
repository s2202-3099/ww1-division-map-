# 第一次世界大戦 師団所在図 1914–1918

第一次世界大戦の各国の陸軍の師団について、概略の所在と上級部隊を日ごと・月ごとに地図・時空キューブ・編制の樹形図・一覧でたどれるページです。日本陸軍版（[rikugun-shidan-map](https://github.com/s2202-3099/rikugun-shidan-map)）・ドイツ軍版（[wehrmacht-division-map](https://github.com/s2202-3099/wehrmacht-division-map)）と同じ仕組みで作っています。

公開ページは `docs/` を GitHub Pages で配信します。

## 収録の状況

| 国 | 典拠 | 状況 |
|---|---|---|
| ドイツ | U.S. War Department, *Histories of Two Hundred and Fifty-One Divisions of the German Army* (1920)（Project Gutenberg #55620） | 248師団の経過を本文から機械的に抽出済み。上級部隊は1914年8月の動員時のみ |
| フランス | *Les Armées françaises dans la Grande Guerre* 第10巻（仏語版ウィキペディアの各師団の記事を経由） | 138師団。経過と軍への配属の期間を抽出済み（`scripts/extract_frwiki.py`） |
| イギリス帝国 | Becke, *Order of Battle of Divisions*（英国公刊戦史、archive.org の OCR） | 69師団（騎兵・乗馬師団を含む）。見出しの OCR 崩れは各部の師団の並びに当てて読み直す。戦闘名を戦闘呼称委員会の呼称（`data/bn_battles.txt`）に当てて期間・地点と軍団・軍を抽出（`scripts/extract_becke.py`）。自治領・インドの師団（約20個）は英語版ウィキペディアの記事から別に抽出（`scripts/extract_enwiki_dom.py`） |
| アメリカ | *Order of Battle of the United States Land Forces in the World War* 第2巻（archive.org の OCR） | 39師団。Record of Events の文から抽出。所在は疎ら（`scripts/extract_usoob.py`） |
| ロシア | ズヴェギンツォフ『1914年のロシア軍 詳細配置』（grwar.ru） | 101師団（シベリア狙撃兵師団を含む）。開戦時は師団と軍団・平時の司令部所在地と8〜9月の所在の概略（`scripts/make_ahru1914.py`）。1914年10月以降は軍団の軍への配属の推移（`data/ru_corps_army.txt`、露語版ウィキペディアの軍団・軍の記事）から属した軍をたどり、軍の戦区（`data/army_sectors.txt`）の前線沿いに並べた概略（`scripts/make_wartime.py`）。第二線師団の多くは1914年10月まで |
| オーストリア＝ハンガリー | ルミャンツェフ『1914年8月の動員後のオーストリア＝ハンガリー軍の編制と構成の便覧』（grwar.ru） | 74師団。開戦時はロシアと同じ。1914年10月以降は日付つきの戦闘序列（`data/ah_oob.txt`、独語版ウィキペディアの各軍の記事など）と、公刊戦史『Österreich-Ungarns letzter Krieg』第3・4・6巻の本文から機械的に拾った師団と軍の組（`data/ah_oulk.txt`、`scripts/extract_oulk.py`）で属した軍をたどり、ロシアと同じく軍の戦区に並べた概略 |
| オスマン帝国 | Erickson, *Ordered to Die*（英語版ウィキペディアの各軍団の記事の日付別戦闘序列を経由） | 52師団。軍団の戦域の推移（`data/ot_oob.txt`、`scripts/extract_otwiki.py`）から、戦域の代表点の周りに並べた概略 |

## 作り方

```
pip install -r requirements.txt
python3 scripts/extract_de251.py <55620-0.txt>   # 251 Divisions の本文 → data/src/de251.json
python3 scripts/extract_frwiki.py <記事の生テキストのフォルダ>   # 仏語版ウィキペディアの師団記事 → data/src/fr.json
python3 scripts/extract_becke.py <Becke の OCR>…    # 英 Becke → data/src/gb.json
python3 scripts/extract_usoob.py <v2.txt>        # 米公刊戦闘序列第2巻の OCR → data/src/us.json
python3 scripts/extract_enwiki_dom.py <記事の生テキストのフォルダ>   # 英語版ウィキペディアの自治領・インドの師団 → data/src/dom.json
python3 scripts/make_ahru1914.py <ah_divs.json> <ru_corps.json> <ru_divs.json>   # 墺洪・露の開戦時の編制 → data/src/ah.json, ru.json
python3 scripts/extract_oulk.py <v03.txt> <v04.txt> <v06.txt>   # 墺洪公刊戦史の本文から師団と軍の組 → data/ah_oulk.txt
python3 scripts/extract_otwiki.py <英語版の軍団記事のフォルダ>   # オスマン軍の戦闘序列 → data/ot_oob.txt
python3 scripts/make_wartime.py                  # 墺洪・露・土の開戦後の所在（軍の戦区に並べた概略） → data/src/ah2.json, ru2.json, ot.json
python3 front/make_front.py                      # 勢力圏・前線 → front/front.json
python3 front/borders.py                         # 1914年の国境 → template/borders.txt
python3 scripts/build_data.py                    # → data/data.json
python3 scripts/assemble.py                      # テンプレート＋データ → docs/
```

地名辞典は geonamescache（GeoNames の人口500以上の都市）と、GeoNames の郵便番号データ（仏・白・独・盧・波・伊・墺の市町村、`gaz/postal/` に置く。リポジトリには入れていない）を合わせて使います。

## ファイル

- `data/src/de251.json` ドイツ軍の師団ごとの所在の行（日付・地名・座標・地域見出し）
- `data/de_1914.txt` ドイツ軍の師団の平時の所在地と1914年8月の軍団・軍
- `data/regions.txt` 地域見出し・戦場名の代表点と日本語名
- `data/kana.txt` 地名の日本語表記
- `data/events.txt` 作戦・戦闘
- `data/routes.txt` 主要鉄道
- `front/make_front.py` 前線の折れ線（主な時点ごとに手で引き、間は10日ごとに補間）、勢力圏、包囲された要塞・橋頭堡
- `front/world_1914.geojson` historical-basemaps（A. Ourednik、GPL-3.0）の1914年の世界図

所在・前線とも概略で、誤りを含む可能性があります。研究に使う場合は原典で確認してください。
