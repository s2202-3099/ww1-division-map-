"""テンプレート＋データ → docs/（GitHub Pages で配信する一式）"""
import os, json, shutil, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
t = open(ROOT + '/template/template.html', encoding='utf-8').read()
data = open(ROOT + '/data/data.json', encoding='utf-8').read()
D = json.loads(data)
divs = [d for d in D['divs'] if d['t'] != 'hq']
by_nat = collections.Counter(D['nats'][d['nt']][1] for d in divs)
nat_txt = '、'.join(f'{k}{v}' for k, v in by_nat.most_common())

ABOUT = f'''
  <p>第一次世界大戦（1914年8月〜1918年11月）の各国の陸軍の師団について、師団の概略の所在と上級部隊を日ごと・月ごとにたどれるようにしたものです。日本陸軍版（rikugun-shidan-map）・ドイツ軍版（wehrmacht-division-map, 1935〜45年）と同じ仕組みで作っています。いまは{len(divs)}個（{nat_txt}）を収めています。イタリア・ブルガリア・ルーマニア・セルビア・ベルギーの師団はまだ入っていません。</p>
  <p><b>地図</b>は年月スライダーの時点の所在、<b>立体</b>は地図を床に置いて時間を上へ積み上げた時空図で、線の一本が一個師団の軌跡です。印と線の色は国を表します。<b>一覧</b>から師団を選ぶと、所在と上級部隊の推移が出ます。</p>
  <p><b>ドイツ軍の典拠</b>は、米国陸軍省が1920年に出した『Histories of Two Hundred and Fifty-One Divisions of the German Army which Participated in the War (1914–1918)』です。米海外派遣軍（AEF）総司令部情報部の記録をもとに、ドイツ軍の師団ごとに年ごとの経過を文章で書いたもので、Project Gutenberg の校正済みの本文（電子書籍55620番）を用いました。本文の日付（「8月15日」「9月の初め」「月末」など）と地名を機械的に拾って並べたため、取りこぼしや読み違いがあります。地名は本文の地域見出し（「CHAMPAGNE」「SOMME」「RUSSIA」など）の代表点の近くで地名辞典（GeoNames）から引き、引けない段落は見出しの地域の代表点に置いています。日付のない文から拾った所在は、前後の日付の間に均して並べました。連合国の情報部から見た記録なので、ドイツ側の公式記録とは食い違うことがあります。</p>
  <p><b>フランス軍の典拠</b>は、フランス陸軍の公刊戦史『Les Armées françaises dans la Grande Guerre』第10巻（大部隊の戦闘序列）の師団ごとの経過です。この巻は機械で読める形では手に入らないため、その経過をほぼそのまま載せている仏語版ウィキペディアの各師団の記事（「Historique」と「Rattachements」の節）から取りました。「5 – 13 août : transport par V.F. dans la région d'Aubenton」のような期間ごとの行から、期間の初めの日付と、主な所在（「secteur（受け持ち区画）」の後の最初の地名、なければ最後の地名）を拾っています。地名は記事のリンク先の市町村名を地名辞典で引き、前の所在の近くにあるものを選びました。鉄道や車での輸送でない行は、前の所在から130km以内に限っています。軍への配属は「Rattachements」の期間の表によるもので、表にない期間は「総司令部予備または移動中」としました。軍団は平時からの所属（Affectation organique）だけを詳細に書き添えています。</p>
  <p><b>イギリス軍の典拠</b>は、英国公刊戦史の一冊、A. F. Becke『Order of Battle of Divisions』（第1・2A・2B・3A・3B部、1935〜45年）の各師団の「Formation, Battles, and Engagements」です。archive.org の OCR 本文では日付と戦闘名の列が崩れていることが多いため、戦闘名を英国の戦闘呼称委員会（1921年）の呼称に当て、その期間の初めの日と戦場の地点に置きました。行の頭に日付が読めたときはそちらを使っています。上級部隊は、戦闘ごとに添えられた［軍団, 軍］から取りました。英軍の所在は戦闘に加わった時点しかわからないので、戦闘と戦闘の間は直前の戦場に置いたままになります。OCR で師団の見出しを読み落とした所では、隣の師団の戦闘が混じることがあり、前後と遠く離れた戦域の行は外しています。</p>
  <p><b>アメリカ軍の典拠</b>は、米陸軍が1931年に出した『Order of Battle of the United States Land Forces in the World War』第2巻（海外派遣軍の師団）の各師団の「Record of Events」です。archive.org の OCR 本文から、文の頭の日付と、「Cantigny Sector」「near Toul」のような地名、「area of the Fr XXXII Corps (Fr First Army)」のような配属先の軍団・軍を拾いました。OCR が崩れている所が多く、所在はほかの国より疎らです。</p>
  <p><b>英連邦の自治領とインドの師団</b>（カナダ・オーストラリア・ニュージーランド・インドの師団、ANZAC騎兵師団など）は、英語版ウィキペディアの各師団の記事の本文に出る戦闘名を、英軍と同じく戦闘呼称委員会の呼称（とガリポリ・パレスチナなどの補い）に当てて期間・地点を出しました。記事が触れた戦闘をそのまま拾うので、加わっていない戦闘が混じることがあります。軍団（カナダ軍団、第1・第2ANZAC軍団、オーストラリア軍団、インド軍団など）への配属は一般的な戦史による概略です。</p>
  <p><b>オーストリア＝ハンガリー軍とロシア軍</b>は、開戦時の編制を grwar.ru（「Русская армия в Великой войне」）に載る便覧、ルミャンツェフ『1914年8月の動員後のオーストリア＝ハンガリー軍の編制と構成の便覧』とズヴェギンツォフ『1914年のロシア軍 詳細配置』から取りました。1914年8〜9月の集中地・会戦地・退却先は一般的な戦史による概略です。</p>
  <p><b>1914年10月以降の墺洪軍・ロシア軍とオスマン軍</b>は、師団ごとの経過の記録が手に入らないため、「その時どの軍（オスマン軍は戦域）に属していたか」をたどり、その軍の戦区の前線に沿って師団を約12km間隔で並べ、自軍の側へ約15km下げた点に置いています。地名が「露第8軍の戦区（ルーツク西方付近）」のようになっているのがそれで、<b>師団の実際の位置ではありません</b>。どの軍に属したかの典拠は次のとおりです。墺洪軍は、独語版ウィキペディアの各軍の記事などに載る日付つきの戦闘序列（多くは墺洪公刊戦史『Österreich-Ungarns letzter Krieg』による）と、その公刊戦史の第3・4・6巻（archive.org の OCR）の本文で師団の言及のすぐ近くに出てくる軍を機械的に拾ったもの。ロシア軍は、軍団の軍への配属の推移（露語版ウィキペディアの各軍団・各軍の記事）と、師団の平時の所属軍団。オスマン軍は、英語版ウィキペディアの各軍団の記事に載る日付別の戦闘序列（Erickson『Ordered to Die』による）。記録と記録の間は前の配属のまま続くものとし、最後の記録から1年を過ぎた師団は「所在は未収録」として地図から外しています。軍の戦区の代表点の推移は一般的な戦史による概略です。ロシア軍の第二線師団の多くと、開戦後に編成された師団の多くは、まだ入っていません。</p>
  <p><b>上級部隊</b>は、ドイツ軍については1914年8月の動員時の軍団・軍だけを載せています（一般的な戦史による）。251 Divisions の本文には軍団・軍への隷属がほとんど書かれていないためで、1914年11月以降は「上級部隊の記録なし」としています。開戦前（1914年1〜7月）の常設師団は、平時の師団司令部の所在地に置いています。</p>
  <p><b>勢力圏と前線</b>は、中央同盟国（ドイツ・オーストリア＝ハンガリー・オスマン帝国・ブルガリア）の本国と占領地、西部戦線・東部戦線・イタリア戦線・マケドニア戦線の前線を、主な時点ごとに手で引いた線とその間の補間による概略で描いています。国の形は historical-basemaps（A. Ourednik、GPL-3.0）の1914年の世界図をもとにしています。中東（メソポタミア・パレスチナ・ヒジャーズ・アルメニア）は、連合国が取った範囲をオスマン帝国の領域から抜いて示しています。<b>包囲・孤立</b>した要塞と橋頭堡（プシェミシル、クート・アル＝アマラ、ガリポリ、メディナ、リガ橋頭堡など）は赤い破線で囲みました。</p>
  <p><b>前線と部隊の所在の食い違い</b>：前線は主な時点の線を補間した粗いもので、師団の所在も「〜付近」の概略なので、そのままでは師団が前線の向こう側に出てしまうことがあります。そこで、前線から60km以内で敵側に出た師団と、前線から6km以内の師団は、前線から自軍側へ9km下げた地点に置き直しています（地名の後に「＊」の付いたもの）。実際の位置ではなく、表示のための補正です。また、地図の上で近くの師団をまとめる印は、中央同盟国と連合国で別々にまとめ、両軍が一つの印に混ざらないようにしています。</p>
  <p><b>作戦・戦闘</b>は __NE__ 件を載せています。参加した部隊は、その期間に地点の近くにいた部隊を自動で拾ったもので、関わっていない部隊が混じることがあります。</p>
  <p>所在・前線とも概略で、誤りを含む可能性があります。研究に使う場合は原典で確認してください。</p>
  <p>主な出典：A. F. Becke, <i>Order of Battle of Divisions</i>, Parts 1–3B, London: HMSO, 1935–45（archive.org）、Ministère de la Guerre, État-major de l'armée, Service historique, <i>Les Armées françaises dans la Grande Guerre</i>, t. X（仏語版ウィキペディアの各師団の記事による）、U.S. War Department, <i>Histories of Two Hundred and Fifty-One Divisions of the German Army which Participated in the War (1914–1918)</i>, Washington, 1920（Project Gutenberg #55620）、U.S. Army, <i>Order of Battle of the United States Land Forces in the World War</i>, vol. 2, 1931（archive.org）、grwar.ru 所収のルミャンツェフ、ズヴェギンツォフの便覧、英語版ウィキペディアの自治領・インドの師団の記事、Österreichisches Bundesministerium für Heereswesen und Kriegsarchiv, <i>Österreich-Ungarns letzter Krieg 1914–1918</i>, Bd. III, IV, VI, Wien 1930–36（archive.org）、各国語版ウィキペディアの墺洪軍の各軍・ロシア軍の各軍団と軍・オスマン軍の各軍団の記事。地名の座標は GeoNames。作戦・戦闘の期間と経過は一般的な戦史によります。</p>
'''
t = t.replace('__ABOUT__', ABOUT)
t = t.replace('const DATA=__DATA__;', 'const DATA=window.DATA;').replace('const LAND="__LAND__";', '').replace('__NE__', str(len(D['events'])))
t = t.replace('<script>__THREE__</script>',
              '<script src="three.min.js"></script><script src="land.js"></script><script src="borders.js"></script><script src="land10.js" defer></script><script src="front.js"></script><script src="data.js"></script>')
t = t.replace('<meta charset="utf-8">', '<meta charset="utf-8"><link rel="icon" href="data:,">', 1)
OG = ('<meta name="description" content="第一次世界大戦の各国の師団の所在と上級部隊を、1914年から1918年まで地図・時空キューブ・編制図でたどる。">'
      '<meta property="og:title" content="第一次世界大戦 師団所在図 1914–1918"><meta property="og:type" content="website">'
      '<meta property="og:description" content="師団の所在、勢力圏と前線、包囲された要塞を地図と時空キューブで。">'
      '<meta name="twitter:card" content="summary_large_image">')
t = t.replace('</title>', '</title>' + OG, 1)
assert '__' not in t.replace('__proto__', ''), [x for x in ('__ABOUT__', '__N__', '__NE__') if x in t]
os.makedirs(ROOT + '/docs', exist_ok=True)
open(ROOT + '/docs/index.html', 'w', encoding='utf-8').write(t)
open(ROOT + '/docs/land.js', 'w').write('window.LAND="' + open(ROOT + '/template/land.txt').read() + '";')
open(ROOT + '/docs/borders.js', 'w').write('window.BORDERS="' + open(ROOT + '/template/borders.txt').read() + '";')
open(ROOT + '/docs/land10.js', 'w').write('window.LAND10="' + open(ROOT + '/template/land10.txt').read() + '";')
open(ROOT + '/docs/data.js', 'w', encoding='utf-8').write('window.DATA=' + data + ';')
open(ROOT + '/docs/front.js', 'w', encoding='utf-8').write('window.FRONT=' + open(ROOT + '/front/front.json', encoding='utf-8').read() + ';')
_t = ROOT + '/template/node_modules/three/build/three.min.js'
if os.path.exists(_t):
    shutil.copy(_t, ROOT + '/docs/three.min.js')
open(ROOT + '/docs/.nojekyll', 'w').write('')
print(len(t), len(divs))
