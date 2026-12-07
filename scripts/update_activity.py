"""Regenerates assets/activity.svg from live GitHub data (run daily by the workflow).
   Local test without network:  python scripts/update_activity.py --demo"""
import os, sys, json, urllib.request, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from svgtext import text, width

BG='#050505'; TX='#F2F4F1'; CL='#4C7DFF'
SF='CormorantGaramond-Medium.ttf'; SANS='Inter-Regular.otf'; SANSB='Inter-SemiBold.otf'; MONO='JetBrainsMono-Medium.ttf'
LEVELS=['#14161d','#14307a','#173FAD','#4C7DFF','#9BBCFF']
LANG_COLORS=['#173FAD','#4C7DFF','#78A2FF','#9BBCFF','#2A3A6B']
EXCLUDE_LANGS=['Kotlin','C++','Swift','Objective-C','Ruby','CMake','Shell','Dockerfile','HTML','CSS']
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','assets','activity.svg')

QUERY='''query($login:String!){user(login:$login){
 followers{totalCount}
 repositories(ownerAffiliations:OWNER,first:100,privacy:PUBLIC){totalCount nodes{stargazerCount languages(first:10,orderBy:{field:SIZE,direction:DESC}){edges{size node{name}}}}}
 contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{contributionCount date weekday}}}}}}'''

def fetch(login, token):
    req=urllib.request.Request('https://api.github.com/graphql',data=json.dumps({'query':QUERY,'variables':{'login':login}}).encode(),
        headers={'Authorization':f'bearer {token}','Content-Type':'application/json','User-Agent':'readme-activity'})
    d=json.load(urllib.request.urlopen(req,timeout=30))
    if 'errors' in d: raise SystemExit(d['errors'])
    u=d['data']['user']; cal=u['contributionsCollection']['contributionCalendar']
    langs={}
    excluded=set(EXCLUDE_LANGS)
    for r in u['repositories']['nodes']:
        for e in r['languages']['edges']:
            name=e['node']['name']
            if name in excluded: continue
            langs[name]=langs.get(name,0)+e['size']
    return dict(total=cal['totalContributions'],weeks=[[d['contributionCount'] for d in w['contributionDays']] for w in cal['weeks']],
        starts=[w['contributionDays'][0]['date'] for w in cal['weeks']],
        repos=u['repositories']['totalCount'],followers=u['followers']['totalCount'],
        stars=sum(r['stargazerCount'] for r in u['repositories']['nodes']),langs=langs)

def demo():
    import random; random.seed(3); today=datetime.date.today(); start=today-datetime.timedelta(days=371)
    weeks=[[random.choice([0,0,1,2,3,5,8]) for _ in range(7)] for _ in range(53)]
    starts=[(start+datetime.timedelta(weeks=i)).isoformat() for i in range(53)]
    return dict(total=1803,weeks=weeks,starts=starts,repos=14,followers=10,stars=3,langs={'Dart':380,'Python':270,'C':200,'JavaScript':100,'HTML':50})

def quartile_thresholds(weeks):
    nz=sorted(n for w in weeks for n in w if n>0)
    if not nz: return (0,0,0)
    def pct(p):
        k=(len(nz)-1)*p; lo=int(k); hi=min(lo+1,len(nz)-1)
        return nz[lo]+(nz[hi]-nz[lo])*(k-lo)
    return (pct(0.25),pct(0.50),pct(0.75))

def level(n,th):
    if n==0: return 0
    p25,p50,p75=th
    if n<=p25: return 1
    if n<=p50: return 2
    if n<=p75: return 3
    return 4

def render(d):
    W=900; px=48; parts=[]; add=parts.append
    e,_=text(MONO,'ACTIVITY',12,px,60,CL,spacing=1.7); add(e)
    h,_=text(SF,'Activity.',60,px,128,TX); add(h)
    # stat tiles
    stats=[(f"{d['total']:,}",'CONTRIBUTIONS / YEAR'),(str(d['repos']),'REPOSITORIES'),(str(d['followers']),'FOLLOWERS'),(str(d['stars']),'STARS EARNED')]
    tw=(W-2*px-3*12)/4; y=160
    for i,(n,l) in enumerate(stats):
        x=px+i*(tw+12)
        add(f'<rect x="{x+.5:.1f}" y="{y+.5}" width="{tw-1:.1f}" height="88" rx="16" fill="#fff" fill-opacity=".06" stroke="#fff" stroke-opacity=".12"/>')
        nn,_=text(SF,n,44,x+20,y+50,TX,features=('lnum',)); add(nn); ll,_=text(MONO,l,10,x+20,y+74,CL,spacing=1.2); add(ll)
    # contribution graph
    y2=y+88+14; ch=204
    add(f'<rect x="{px+.5}" y="{y2+.5}" width="{W-2*px-1}" height="{ch}" rx="16" fill="#fff" fill-opacity=".06" stroke="#fff" stroke-opacity=".12"/>')
    t,_=text(SF,f"{d['total']:,} contributions in the last year",26,px+20,y2+40,TX,features=('lnum',)); add(t)
    right=W-px-20; mw=width(SANS,'More',11); bx=right-mw-8-5*14+3
    for i,c in enumerate(LEVELS): add(f'<rect x="{bx+i*14}" y="{y2+26}" width="11" height="11" rx="3" fill="{c}"/>')
    lt,_=text(SANS,'Less',11,bx-8,y2+36,TX,anchor='end',opacity=.6); add(lt)
    mt,_=text(SANS,'More',11,right,y2+36,TX,anchor='end',opacity=.6); add(mt)
    weeks=d['weeks'][:53]; th=quartile_thresholds(weeks); gx=px+20; gy=y2+84-14+14; last=-1
    for wi,w in enumerate(weeks):
        m=int(d['starts'][wi][5:7])
        if m!=last and wi<51:
            mn=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][m-1]
            ml,_=text(MONO,mn,10,gx+wi*14,y2+72,TX,opacity=.6); add(ml); last=m
        for di,n in enumerate(w):
            add(f'<rect x="{gx+wi*14}" y="{gy+di*14}" width="11" height="11" rx="3" fill="{LEVELS[level(n,th)]}"/>')
    # languages
    y3=y2+ch+14; lh=132
    add(f'<rect x="{px+.5}" y="{y3+.5}" width="{W-2*px-1}" height="{lh}" rx="16" fill="#fff" fill-opacity=".06" stroke="#fff" stroke-opacity=".12"/>')
    t,_=text(SF,'Most used languages',26,px+20,y3+40,TX); add(t)
    excluded=set(EXCLUDE_LANGS)
    langs=sorted(((k,v) for k,v in d['langs'].items() if k not in excluded),key=lambda kv:-kv[1])
    tot=sum(v for _,v in langs) or 1
    top=langs[:4]; other=sum(v for _,v in langs[4:])
    if other: top.append(('Other',other))
    bw=W-2*px-40; x=px+20; add(f'<clipPath id="bar"><rect x="{x}" y="{y3+58}" width="{bw}" height="12" rx="6"/></clipPath><g clip-path="url(#bar)">')
    cx=x
    for i,(n,v) in enumerate(top):
        w=bw*v/tot; add(f'<rect x="{cx:.1f}" y="{y3+58}" width="{max(w-2,1):.1f}" height="12" fill="{LANG_COLORS[i%5]}"/>'); cx+=w
    add('</g>'); cx=x
    for i,(n,v) in enumerate(top):
        add(f'<rect x="{cx:.1f}" y="{y3+90}" width="11" height="11" rx="3" fill="{LANG_COLORS[i%5]}"/>')
        lab=f"{n} {v*100/tot:.0f}%"; tt,w=text(SANS,lab,13,cx+19,y3+100,TX,opacity=.85); add(tt); cx+=w+19+26
    H=y3+lh+22
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="GitHub activity: contributions, repositories, followers, stars and most used languages"><rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="22" fill="{BG}" stroke="#fff" stroke-opacity=".12"/>{"".join(parts)}</svg>'

if __name__=='__main__':
    if '--demo' in sys.argv: data=demo()
    else:
        data=fetch(os.environ.get('GH_USER') or os.environ['GITHUB_REPOSITORY_OWNER'],os.environ['GITHUB_TOKEN'])
    open(OUT,'w').write(render(data)); print('wrote',OUT)
