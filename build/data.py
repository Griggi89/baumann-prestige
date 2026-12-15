import json, re, collections, statistics, datetime
from decimal import Decimal, ROUND_HALF_UP
import sys
SRC=sys.argv[1] if len(sys.argv)>1 else '/home/claude/lux/listings.json'
d=json.load(open(SRC)); L=d['listings']
REG=[('byron','Byron Shire','Byron Shire'),('nr','Northern Rivers – surroundings','Northern Rivers'),('gc','Gold Coast','Gold Coast'),('sc','Sunshine Coast','Sunshine Coast and Noosa'),('bne','Brisbane','Brisbane')]
MON=['January','February','March','April','May','June','July','August','September','October','November','December']
def fdate(s):
    y,m,dd=int(s[:4]),int(s[5:7]),int(s[8:10]); return f'{dd} {MON[m-1]} {y}'
def parts(a):
    m=re.match(r'^(.*),\s*([^,]+),\s*(NSW|Qld|QLD)\s*(\d{4})\s*$',a); return m.group(1).strip(),m.group(2).strip()
def short(a):
    st,sub=parts(a); return f'{st}, {sub}'
def money(v):
    m=Decimal(v)/Decimal(1000000); q=m.quantize(Decimal('0.1'),rounding=ROUND_HALF_UP)
    s=str(q); s=s[:-2] if s.endswith('.0') else s
    return f'${s}m'
def full(v): return '${:,.0f}'.format(v)
def tidy(p):
    p=re.sub(r'\s+',' ',p).strip()
    if p.isupper(): p=p.capitalize()
    return p
def typ(t): return {'New Apartments':'New apartments','Duplex/Semi-detached':'Duplex'}.get(t,t)
OUT={}
for key,name,label in REG:
    R=[x for x in L if x['f']['region']==name]
    live=[x for x in R if 'live' in x['v']]
    pl=[x for x in live if 'priced' in x['v']]
    assert len(pl)==sum(1 for x in R if 'priced' in x['v']), (key,len(pl))
    assert all(x['n'].get('mid') for x in pl) and all(x['n'].get('mid') is None for x in live if x not in pl)
    mids=[x['n']['mid'] for x in pl]; top=max(pl,key=lambda x:x['n']['mid'])
    new=[x for x in R if 'new' in x['v']]; cuts=[x for x in R if 'cuts' in x['v']]; gone=[x for x in R if 'gone' in x['v']]
    assert all('live' in x['v'] for x in new) and all('live' in x['v'] for x in cuts), key
    subs=collections.defaultdict(list)
    for x in live: subs[parts(x['addr'])[1].replace(' Of ',' of ')].append(x)
    rows=[]
    for s,xs in subs.items():
        pr=[x for x in xs if 'priced' in x['v']]
        rows.append({'name':s,'live':len(xs),'priced':len(pr),'noprice':len(xs)-len(pr),'ten':sum(1 for x in pr if x['n']['mid']>=10e6),'five':sum(1 for x in pr if x['n']['mid']>=5e6),'top':max([x['n']['mid'] for x in pr],default=None)})
    rows.sort(key=lambda r:(-r['live'],r['name']))
    big=max(r['live'] for r in rows)
    for r in rows:
        r['share']=str(int(Decimal(r['live']*100/len(live)).quantize(Decimal('1'),rounding=ROUND_HALF_UP)))+'%'; r['bar']=round(r['live']*100/big)
        r['topTxt']=full(r['top']) if r['top'] else 'No price shown'
    allrows=rows
    if len(rows)>18:
        keep=rows[:17]; rest=rows[17:]
        keep.append({'name':f'{len(rest)} other suburbs','live':sum(r['live'] for r in rest),'priced':sum(r['priced'] for r in rest),'noprice':sum(r['noprice'] for r in rest),'ten':sum(r['ten'] for r in rest),'five':sum(r['five'] for r in rest),
                     'share':str(int(Decimal(sum(r['live'] for r in rest)*100/len(live)).quantize(Decimal('1'),rounding=ROUND_HALF_UP)))+'%','bar':round(sum(r['live'] for r in rest)*100/big) if sum(r['live'] for r in rest)<=big else 100,'top':None,'topTxt':''})
        rows=keep
    def ex(x,k): return dict(x['extra']).get(k) or ''
    def hist(x):
        h=[e.split(': ',1) for e in ex(x,'Price history').split('; ') if ': ' in e]; return h
    newRows=[]
    for x in sorted(new,key=lambda x:-x['n']['seen']):
        note=ex(x,'Notes'); m=re.match(r'listed (\d{4}-\d{2}-\d{2})',note)
        when=fdate(m.group(1)) if m else 'First seen '+fdate(x['scan'])
        newRows.append({'addr':short(x['addr']),'url':x['url'],'type':typ(x['f']['type']),'when':when,'price':tidy(x['price']),'agency':ex(x,'Agency')})
    cutRows=[]
    for x in cuts:
        h=hist(x); assert len(h)>=2,(x['addr'],h)
        cutRows.append({'addr':short(x['addr']),'url':x['url'],'type':typ(x['f']['type']),'when':fdate(h[-1][0]),'_k':h[-1][0],'was':tidy(h[0][1]),'now':tidy(h[-1][1]),'agency':ex(x,'Agency')})
    cutRows.sort(key=lambda r:r['_k'],reverse=True)
    goneRows=[]
    for x in gone:
        m=re.match(r'Not in search since (\d{4}-\d{2}-\d{2})',ex(x,'Status')); assert m,(x['addr'],ex(x,'Status'))
        h=hist(x); last=h[-1][1] if h else x['price']
        priced=[p for _,p in h if re.search(r'\d',p)]
        goneRows.append({'addr':short(x['addr']),'url':x['url'],'type':typ(x['f']['type']),'when':fdate(m.group(1)),'_k':m.group(1),'price':tidy(priced[-1] if priced else x['price']),'agency':ex(x,'Agency')})
    goneRows.sort(key=lambda r:r['_k'],reverse=True)
    for r in cutRows+goneRows: r.pop('_k')
    med=statistics.median(mids)
    OUT[key]={'key':key,'name':label,'live':len(live),'nsub':len(subs),'priced':len(pl),'noprice':len(live)-len(pl),'nopct':str(round((len(live)-len(pl))*100/len(live)))+'%',
      'median':money(med),'medianFull':full(med),'ten':sum(1 for v in mids if v>=10e6),'fifteen':sum(1 for v in mids if v>=15e6),'five':sum(1 for v in mids if v>=5e6),'under5':sum(1 for v in mids if v<5e6),
      'max':money(top['n']['mid']),'maxFull':full(top['n']['mid']),'maxAddr':short(top['addr']),'maxUrl':top['url'],
      'new':len(new),'cuts':len(cuts),'gone':len(gone),'areas':rows,'areasFull':allrows,'allAreas':[(r['name'],r['live']) for r in allrows],'newRows':newRows,'cutRows':cutRows,'goneRows':goneRows}
    o=OUT[key]; print(key,'|',label,'| live',o['live'],'subs',o['nsub'],'priced',o['priced'],'noprice',o['noprice'],o['nopct'],'median',o['median'],o['medianFull'],'ten',o['ten'],'fifteen',o['fifteen'],'max',o['max'],o['maxAddr'],'| new',o['new'],'cuts',o['cuts'],'gone',o['gone'],'| area rows',len(rows))
json.dump(OUT,open('mw_data.json','w'),ensure_ascii=False,indent=0)
B=OUT['byron']
print('byron areas:',[(r['name'],r['live'],r['priced'],r['noprice'],r['ten'],r['share'],r['bar'],r['topTxt']) for r in B['areas']])
print('byron new:',B['newRows']); print('byron cuts:',B['cutRows']); print('byron gone:',B['goneRows'])
print('new first-seen range:',min(x['n']['seen'] for x in L if 'new' in x['v']),max(x['n']['seen'] for x in L if 'new' in x['v']))
print('total check live',sum(OUT[k]['live'] for k in OUT),'new',sum(OUT[k]['new'] for k in OUT),'cuts',sum(OUT[k]['cuts'] for k in OUT),'gone',sum(OUT[k]['gone'] for k in OUT),'priced',sum(OUT[k]['priced'] for k in OUT))
print('json bytes',len(json.dumps(OUT,ensure_ascii=True,separators=(',',':'))))
