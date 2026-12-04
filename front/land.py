import os as _os
ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
import json,subprocess,sys
from shapely.geometry import box,Polygon
from shapely.ops import unary_union
res=sys.argv[1] if len(sys.argv)>1 else '50m'
geo=json.loads(subprocess.check_output(['node','-e',f"const t=require('{ROOT}/template/node_modules/topojson-client');const w=require('{ROOT}/template/node_modules/world-atlas/land-{res}.json');process.stdout.write(JSON.stringify(t.feature(w,w.objects.land)))"]))
B=box(-32,18,80,77)
parts=[]
for f in geo['features']:
    g=f['geometry'];polys=g['coordinates'] if g['type']=='MultiPolygon' else [g['coordinates']]
    for poly in polys:
        ring=poly[0]
        xs=[p[0] for p in ring]
        if max(xs)-min(xs)>300:  # 日付変更線をまたぐユーラシア: 西半球側の点を180度に寄せる
            ring=[(180.0 if x<-100 else x,y) for x,y in ring]
        P=Polygon(ring).buffer(0)
        if P.intersects(B): parts.append(P.intersection(B))
U=unary_union(parts).simplify(0.015 if res=='50m' else 0.008)
rings=[]
for p in getattr(U,'geoms',[U]):
    if p.geom_type!='Polygon' or p.area<0.004: continue
    rings.append(' '.join(f'{round(x,2)},{round(y,2)}' for x,y in p.exterior.coords))
    for i in p.interiors:
        if Polygon(i).area>0.05: rings.append(' '.join(f'{round(x,2)},{round(y,2)}' for x,y in i.coords))
s='|'.join(rings)
open(ROOT+('/template/land.txt' if res=='50m' else '/template/land10.txt'),'w').write(s)
print(res,len(rings),len(s))
