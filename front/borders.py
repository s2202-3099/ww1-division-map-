"""開戦前（1914年）の国境線を template/borders.txt に書く。
historical-basemaps（Ourednik, GPL-3.0）の world_1914 を土台にし、
ロシア帝国のザカフカース・フィンランドの境は消す。海岸線は land.txt に任せ、陸上の国境だけを残す。
引数: world_1914.geojson のパス（既定は front/world_1914.geojson）"""
import json, os, sys
from shapely.geometry import shape, box, LineString, MultiLineString
from shapely.ops import unary_union, linemerge

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = sys.argv[1] if len(sys.argv) > 1 else ROOT + '/front/world_1914.geojson'
B = box(-14, 26, 52, 72)
SAME = {'Georgia': 'Russian Empire', 'Armenia': 'Russian Empire', 'Azerbaijan': 'Russian Empire', 'Grand Duchy of Finland': 'Russian Empire'}

F = json.load(open(SRC))
states = {}
for f in F['features']:
    p = f['properties']
    n = p.get('NAME')
    if not n:
        continue
    g = shape(f['geometry']).buffer(0)
    if not g.intersects(B):
        continue
    sub = p.get('SUBJECTO') or n
    k = SAME.get(n) or n
    states.setdefault(k, []).append(g.intersection(B))
polys = {k: unary_union(v).buffer(0.002).buffer(-0.002) for k, v in states.items()}
ks = sorted(polys)
lines = []
for i, a in enumerate(ks):
    ba = polys[a].boundary
    for b in ks[i + 1:]:
        if not polys[a].buffer(0.08).intersects(polys[b]):
            continue
        seg = ba.intersection(polys[b].buffer(0.08))
        if not seg.is_empty:
            lines.append(seg)
L = unary_union(lines)
L = linemerge(L) if L.geom_type == 'MultiLineString' else L
L = L.simplify(0.02)
out = []
for ln in getattr(L, 'geoms', [L]):
    if ln.geom_type != 'LineString' or ln.length < 0.08:
        continue
    out.append(' '.join(f'{x:.2f},{y:.2f}' for x, y in ln.coords))
open(ROOT + '/template/borders.txt', 'w').write('|'.join(out))
print(sorted(polys), len(out), os.path.getsize(ROOT + '/template/borders.txt'))
