"""Regional maps for Market Watch -> maps.json (+ previews).
Byron Shire keeps its OpenStreetMap geometry (geo.json + labels.json). The other regions are drawn from
Geoscape Administrative Boundaries localities (2017 release, copy at /home/claude/gh/data)."""
import json, math, re, warnings, os
warnings.filterwarnings('ignore')
from shapely.geometry import shape, box, Point, Polygon
from shapely.ops import unary_union, polylabel, transform
from shapely.strtree import STRtree
HERE=os.path.dirname(os.path.abspath(__file__)); G=os.environ.get('MW_WORK',HERE+'/work')+'/'; A=HERE+'/assets/'
data=json.load(open(G+'mw_data.json'))
feats=[]
for st,name,geom in json.load(open(A+'boundaries.json')):   # Geoscape localities within 1.2 degrees of a market centre (trimmed copy of suburb-10-qld/nsw.geojson)
    g=shape(geom)
    if not g.is_valid: g=g.buffer(0)
    feats.append((st,name,g))
geoms=[f[2] for f in feats]; tree=STRtree(geoms)
REG={'byron':('NSW',(153.55,-28.62)),'nr':('NSW',(153.52,-28.55)),'gc':('QLD',(153.40,-28.00)),'sc':('QLD',(153.07,-26.60)),'bne':('QLD',(153.03,-27.47))}
SEA={'byron':[77,45.5],'nr':[74,45],'gc':[74,3],'sc':None,'bne':None}
# estates and neighbourhoods that agents use as a suburb name -> the gazetted suburb they sit in
ALIAS={'SOVEREIGN ISLANDS':'PARADISE POINT','SANCTUARY COVE':'HOPE ISLAND','ISLE OF CAPRI':'SURFERS PARADISE','CHEVRON ISLAND':'SURFERS PARADISE','PARADISE WATERS':'SURFERS PARADISE',
       'CRONIN ISLAND':'SURFERS PARADISE','BUDDS BEACH':'SURFERS PARADISE','RIO VISTA':'BROADBEACH WATERS','FLORIDA GARDENS':'BROADBEACH WATERS','MIAMI KEYS':'BROADBEACH WATERS','SORRENTO':'BUNDALL',
       'ROYAL PINES':'BENOWA','BENOWA WATERS':'BENOWA','KIRRA':'COOLANGATTA','RAINBOW BAY':'COOLANGATTA','NOOSA WATERS':'NOOSAVILLE','NOOSA SPRINGS':'NOOSA HEADS','NOOSA SOUND':'NOOSA HEADS',
       'KAWANA ISLAND':'PARREARRA','BRISBANE':'BRISBANE CITY','STONES CORNER':'GREENSLOPES','SOUTH BANK':'SOUTH BRISBANE'}
W=460; HMAX=560; Z=[1,1.6,2.5,4]
def find(name,st,centre):
    c=[(g.centroid.distance(Point(centre)),g) for s,n,g in feats if n==name and s==st]
    if not c: return None
    d,g=min(c,key=lambda t:t[0]); return g if d<1.0 else None
def title(n):
    t=n.title(); t=re.sub(r"\b(Of|And)\b",lambda m:m.group(1).lower(),t); return re.sub(r"\bMac([a-z])",lambda m:'Mac'+m.group(1).upper(),t) if t.startswith('Mac') else t
def key(n):
    p=[x for x in re.split(r'[^A-Za-z0-9]+',n) if x]; return p[0].lower()+''.join(w.capitalize() for w in p[1:])
def lbox(x,y,r,w,side):
    return {'right':(x+r+5,y-8,x+r+5+w,y+8),'left':(x-r-5-w,y-8,x-r-5,y+8),'above':(x-w/2,y-r-19,x+w/2,y-r-3),'below':(x-w/2,y+r+3,x+w/2,y+r+19),
            'bl':(x-w,y+r+3,x,y+r+19),'br':(x,y+r+3,x+w,y+r+19),'al':(x-w,y-r-19,x,y-r-3),'ar':(x,y-r-19,x+w,y-r-3)}[side]
def hit(b,c,pad=2): return not (b[2]+pad<=c[0] or c[2]+pad<=b[0] or b[3]+pad<=c[1] or c[3]+pad<=b[1])
def path(g,tol,holes=True):
    g=g.simplify(tol,preserve_topology=True); polys=g.geoms if g.geom_type in('MultiPolygon','GeometryCollection') else [g]; d=[]
    for p in polys:
        if p.geom_type!='Polygon' or p.area<1.5: continue
        for r in [p.exterior]+([i for i in p.interiors if Polygon(i).area>6] if holes else []):
            c=list(r.coords)[:-1]; d.append('M'+' '.join(('%.1f %.1f'%(x,y)).replace('.0 ',' ').replace('.0','') if False else '%.1f %.1f'%(x,y) for x,y in c)+'Z')
    return ''.join(d)
def l3of(live,top): return (('Guide ' if live==1 else 'Top guide ')+'${:,.0f}'.format(top)) if top else 'No guide shown'
OUT={}
bg=json.load(open(A+'geo.json'))   # Byron Shire window, land and shire outline from OpenStreetMap (same framing as the first Byron map)
# ---------------------------------------------------------------- the other regions
for rk,(st,centre) in REG.items():
    rows=data[rk]['areasFull']; groups={}; missing=[]
    for r in rows:
        up=r['name'].upper(); target=ALIAS.get(up,up); g=find(target,st,centre)
        if g is None: g=find(target,'NSW' if st=='QLD' else 'QLD',centre)
        if g is None: missing.append((r['name'],r['live'])); continue
        Gp=groups.setdefault(target,{'g':g,'names':[],'live':0,'priced':0,'noprice':0,'top':None})
        Gp['names'].append(r['name']); Gp['live']+=r['live']; Gp['priced']+=r['priced']; Gp['noprice']+=r['noprice']
        if r['top'] and (Gp['top'] is None or r['top']>Gp['top']): Gp['top']=r['top']
    if rk=='byron':
        lon0,lat0,cos,K,H=bg['LON0'],bg['LAT0'],bg['COS'],bg['K'],bg['H']; lon1=lon0+W/(K*cos); lat1=lat0-H/K
    else:
        b=unary_union([Gp['g'] for Gp in groups.values()]).bounds
        cos=math.cos(math.radians((b[1]+b[3])/2)); pad=0.06*max((b[2]-b[0])*cos,(b[3]-b[1]))
        lon0,lon1,lat0,lat1=b[0]-pad/cos,b[2]+pad/cos,b[3]+pad,b[1]-pad
        K=min(W/((lon1-lon0)*cos),HMAX/(lat0-lat1)); H=round((lat0-lat1)*K)
        extra=(W/K/cos-(lon1-lon0))/2; lon0-=extra; lon1+=extra
    def proj(g): return transform(lambda x,y,z=None:((x-lon0)*cos*K,(lat0-y)*K),g)
    view=box(-30,-30,W+30,H+30); win=box(lon0-0.03,lat1-0.03,lon1+0.03,lat0+0.03)
    if rk=='byron': land=None
    else:
        near=[geoms[i] for i in tree.query(win) if geoms[i].intersects(win)]
        land=unary_union([proj(g).buffer(1.2) for g in near]).buffer(-1.2).intersection(view)
    f=min(1.0,math.sqrt(18/len(groups)))
    areas=[]
    for target,Gp in groups.items():
        pg=proj(Gp['g']).buffer(0).intersection(view)
        if pg.is_empty or pg.area<2: missing.append((Gp['names'][0]+' (outside the map window)',Gp['live'])); continue
        big=max((pg.geoms if pg.geom_type=='MultiPolygon' else [pg]),key=lambda p:p.area)
        pl=polylabel(big,tolerance=0.5); own=[n for n in Gp['names'] if n.upper()==target]
        name=own[0] if own else title(target); incl=[n for n in Gp['names'] if n.upper()!=target]
        dia=min(56,max(15,round((14+7.5*math.sqrt(Gp['live']))*f)))
        areas.append({'name':name,'incl':incl,'rows':Gp['names'],'d':path(pg,0.35),'x':pl.x,'y':pl.y,'ox':pl.x,'oy':pl.y,'dia':dia,'w':round(6.6*len(name)+1),
                      'live':Gp['live'],'priced':Gp['priced'],'noprice':Gp['noprice'],'l3':l3of(Gp['live'],Gp['top'])})
    areas.sort(key=lambda a:(-a['live'],a['name']))
    for it in range(200):                                              # ease overlapping circles apart, at most 14 px from the true spot
        moved=False
        for i in range(len(areas)):
            for j in range(i+1,len(areas)):
                a,c=areas[i],areas[j]; dx,dy=c['x']-a['x'],c['y']-a['y']; dist=math.hypot(dx,dy) or 0.01; need=(a['dia']+c['dia'])/2+1.5
                if dist<need:
                    push=(need-dist)/2; ux,uy=dx/dist,dy/dist; wa=c['dia']/(a['dia']+c['dia']); wc=1-wa
                    a['x']-=ux*push*2*wa; a['y']-=uy*push*2*wa; c['x']+=ux*push*2*wc; c['y']+=uy*push*2*wc; moved=True
        for a in areas:
            dx,dy=a['x']-a['ox'],a['y']-a['oy']; d=math.hypot(dx,dy)
            if d>14: a['x']=a['ox']+dx/d*14; a['y']=a['oy']+dy/d*14
            a['x']=min(W-a['dia']/2-2,max(a['dia']/2+2,a['x'])); a['y']=min(H-a['dia']/2-2,max(a['dia']/2+2,a['y']))
        if not moved: break
    over=[(W-56,H-106,W,H),(0,H-44,140,H)]
    if SEA[rk]: sx,sy=SEA[rk][0]*W/100,SEA[rk][1]*H/100; over.append((sx-2,sy-2,sx+104,sy+18))
    for zi,z in enumerate(Z):
        bub=[(a['x']*z-a['dia']/2,a['y']*z-a['dia']/2,a['x']*z+a['dia']/2,a['y']*z+a['dia']/2) for a in areas]
        placed=[lbox(a['x']*z,a['y']*z,a['dia']/2,a['w'],a['side']) for a in areas if 'side' in a]
        for i,a in enumerate(areas):
            if 'side' in a: continue
            for side in ['right','left','below','above','br','bl','ar','al']:
                bx=lbox(a['x']*z,a['y']*z,a['dia']/2,a['w'],side)
                if zi==0 and (bx[0]<3 or bx[1]<3 or bx[2]>W-3 or bx[3]>H-3 or any(hit(bx,o,0) for o in over)): continue
                if any(hit(bx,c) for j,c in enumerate(bub) if j!=i) or any(hit(bx,c) for c in placed): continue
                a['side']=side; a['z']=zi; placed.append(bx); break
    seen=set(); outA=[]
    for a in areas:
        if 'side' not in a: a['side']='right'; a['z']=len(Z)
        k=key(a['name'])
        while k in seen: k+='x'
        seen.add(k); rad=a['dia']/2
        outA.append({'key':k,'name':a['name'],'incl':a['incl'],'rows':a['rows'],'d':a['d'],'x':round(a['x'],1),'y':round(a['y'],1),'px':round(a['x']/W*100,2),'py':round(a['y']/H*100,2),'dia':a['dia'],
                     'side':a['side'],'off':math.ceil(rad)+(5 if a['side'] in('right','left') else 3),'z':a['z'],'live':a['live'],'priced':a['priced'],'noprice':a['noprice'],'l3':a['l3'],'w':a['w']})
    OUT[rk]={'W':W,'H':H,'pxkm':round(K/111.19,3),'land':bg['land'] if rk=='byron' else path(land,0.5,holes=False),'shire':bg['shire'] if rk=='byron' else '','sea':SEA[rk],'src':'geo+osm' if rk=='byron' else 'geo','areas':outA,'onMap':sum(a['live'] for a in outA),'missing':missing}
# ---------------------------------------------------------------- report
for rk,m in OUT.items():
    AR=m['areas']; H=m['H']
    print('%-6s H %d px/km %.1f | areas %d | labels by zoom %s | homes on map %d of %d | missing %s | merged %s | chars land %d suburbs %d'%(rk,H,m['pxkm'],len(AR),[sum(1 for a in AR if a['z']<=i) for i in range(len(Z))],
          m['onMap'],data[rk]['live'],m['missing'],[(a['name'],a['incl']) for a in AR if a['incl']],len(m['land']),sum(len(a['d']) for a in AR)))
for m in OUT.values():
    for a in m['areas']: a.pop('w',None)
json.dump(OUT,open(G+'maps.json','w'),separators=(',',':'))
import os; print('maps.json bytes',os.path.getsize(G+'maps.json'))
