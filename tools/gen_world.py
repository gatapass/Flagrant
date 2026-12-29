"""Habille chaque carte : architecture, objets d'epoque, enseignes, puis calcule la lumiere (ciel, neons, occlusion)."""
import numpy as np, json, math, os, sys, struct, numba
import gen_maps as GM
RAW=os.path.join(os.path.dirname(os.path.abspath(__file__)),'raw');AT=json.load(open(RAW+'/atlas.json'))
def hx(c): return tuple(int(c[i:i+2],16)/255 for i in(0,2,4))
def lin(c): return np.array([v**2.2 for v in c])
Y=np.array([0,1.,0])
PK,CY,YE,VI,OR,GR,WH=[hx(c) for c in('ff2fa0','18e0e0','ffe135','8a4dff','ff7a1f','3df58a','fff4e6')]
T0,T1=hx('ff8a2b'),hx('19c8c0')
SC=dict(beton=5,bitume=6,piscine=3.2,damier=4,moquette=5,crepi=5,brique=3.2,planches=4.8,tole=4,ondulee=3,strie=2.6,roche=6,glace=8,panneau=4,terrazzo=4,immeuble=38,lisse=2,tissu=1.5,feuille=1)
class Geo:
    def __init__(s): s.d={};s.em=[];s.xf=[np.eye(4)];s.rng=np.random.default_rng(1)
    def b(s,m): return s.d.setdefault(m,dict(p=[],n=[],u=[],c=[],i=[],k=0))
    def push(s,o=(0,0,0),yaw=0,R=None):
        M=np.eye(4);a=math.radians(yaw);M[:3,:3]=np.array([[math.cos(a),0,math.sin(a)],[0,1,0],[-math.sin(a),0,math.cos(a)]]) if R is None else R;M[:3,3]=o;s.xf.append(s.xf[-1]@M)
    def pop(s): s.xf.pop()
    def add(s,m,P,N,U,I,tint=(1,1,1),e=0.):
        M=s.xf[-1];B=s.b(m);P=np.asarray(P,float)@M[:3,:3].T+M[:3,3];N=np.asarray(N,float)@M[:3,:3].T;N/=np.maximum(np.linalg.norm(N,axis=1),1e-9)[:,None]
        B['p'].append(P);B['n'].append(N);B['u'].append(np.asarray(U,float));t=np.asarray(tint,float);t=np.tile(t,(len(P),1)) if t.ndim==1 else t
        B['c'].append(np.concatenate([t,np.full((len(P),1),e/4)],1));B['i'].append(np.asarray(I).reshape(-1,3)+B['k']);B['k']+=len(P)
    def quad(s,m,o,u,v,tint=(1,1,1),e=0.,st=1.2,uv=None,sc=None,flip=False,off=(0,0)):
        """rectangle o + a*u + b*v ; normale = u x v"""
        o,u,v=map(lambda q:np.asarray(q,float),(o,u,v));lu,lv=np.linalg.norm(u),np.linalg.norm(v)
        if lu<1e-4 or lv<1e-4: return
        nu,nv=max(1,int(math.ceil(lu/st))),max(1,int(math.ceil(lv/st)))
        a,b=np.meshgrid(np.linspace(0,1,nu+1),np.linspace(0,1,nv+1));a=a.ravel();b=b.ravel();P=o+a[:,None]*u+b[:,None]*v;n=np.cross(u,v);n/=np.linalg.norm(n)
        if uv is not None: U=np.stack([uv[0]+(uv[2]-uv[0])*a,uv[3]+(uv[1]-uv[3])*b],1)
        else:
            sc=sc or SC.get(m,2);W=P@s.xf[-1][:3,:3].T+s.xf[-1][:3,3];wn=s.xf[-1][:3,:3]@n
            if abs(wn[1])>.6: U=W[:,[0,2]]/sc
            elif abs(wn[0])>.6: U=np.stack([W[:,2]*np.sign(wn[0])*-1,-W[:,1]],1)/sc
            else: U=np.stack([W[:,0]*np.sign(wn[2]),-W[:,1]],1)/sc
            U=U+np.asarray(off)
        I=[]
        for j in range(nv):
            for i in range(nu): q=j*(nu+1)+i;I+=[q,q+nu+2,q+1,q,q+nu+1,q+nu+2]
        s.add(m,P,np.tile(n,(len(P),1)),U,I,tint,e)
        if e>0:
            W=(o+u/2+v/2);k=max(1,int(round(lu/1.6)));kv=max(1,int(round(lv/1.6)))
            for i in range(k):
                for j in range(kv): s.em.append((s.xf[-1][:3,:3]@(o+u*(i+.5)/k+v*(j+.5)/kv)+s.xf[-1][:3,3],s.xf[-1][:3,:3]@n,lin(tint)*e*lu*lv/(k*kv)))
    def box(s,m,c,h,tint=(1,1,1),e=0.,bev=0.,st=1.2,skip='',tm=None,sc=None,tt=None):
        """boite centree c, demi-tailles h, aretes chanfreinees"""
        c=np.asarray(c,float);h=np.asarray(h,float);bev=min(bev,min(h)*.6)
        for ax in range(3):
            for sg in(1,-1):
                nm='xyz'[ax]+('+' if sg>0 else '-')
                if nm in skip: continue
                a,b=(ax+1)%3,(ax+2)%3;u=np.zeros(3);v=np.zeros(3);u[a]=2*(h[a]-bev);v[b]=2*(h[b]-bev)
                if sg<0:u,v=v,u
                n=np.zeros(3);n[ax]=sg*h[ax];mm=tm if tm and nm=='y+' else m;s.quad(mm,c+n-u/2-v/2,u,v,tt if tt is not None and nm=='y+' else tint,e,st,sc=sc)
        if bev>0:
            for ax in range(3):
                a,b=(ax+1)%3,(ax+2)%3
                for sa in(1,-1):
                    for sb in(1,-1):
                        d=np.zeros(3);d[ax]=2*(h[ax]-bev);p=np.zeros(3);p[ax]=-(h[ax]-bev);p1=p.copy();p2=p.copy();p1[a]=sa*h[a];p1[b]=sb*(h[b]-bev);p2[a]=sa*(h[a]-bev);p2[b]=sb*h[b];n=np.zeros(3);n[a]=sa;n[b]=sb
                        w=p2-p1
                        if np.cross(d,w)@n<0: s.quad(m,c+p2,-w,d,tint,0,st*2,sc=sc) if np.cross(-w,d)@n>0 else s.quad(m,c+p1,w,d,tint,0,st*2,sc=sc)
                        else: s.quad(m,c+p1,d,w,tint,0,st*2,sc=sc)
    def rod(s,m,a,b,r0,r1=None,n=12,tint=(1,1,1),e=0.,caps=True,st=1.5):
        a=np.asarray(a,float);b=np.asarray(b,float);r1=r0 if r1 is None else r1;d=b-a;L=np.linalg.norm(d);d/=L;x=np.cross(d,[1,0,0] if abs(d[0])<.8 else [0,0,1]);x/=np.linalg.norm(x);z=np.cross(x,d);k=max(1,int(L/st));P=[];N=[];U=[];I=[]
        for j in range(k+1):
            t=j/k
            for i in range(n+1):
                q=2*math.pi*i/n;o=x*math.cos(q)+z*math.sin(q);P.append(a+d*L*t+o*(r0+(r1-r0)*t));N.append(o+d*(r0-r1)/L);U.append((i/n*max(1,round(2*math.pi*r0/1.5)),t*L/1.5))
        for j in range(k):
            for i in range(n): q=j*(n+1)+i;I+=[q,q+1,q+n+2,q,q+n+2,q+n+1]
        s.add(m,P,N,U,I,tint,e)
        if caps:
            for c,r,sg in((a,r0,-1),(b,r1,1)):
                P=[c]+[c+(x*math.cos(2*math.pi*i/n)+z*math.sin(2*math.pi*i/n))*r for i in range(n)];I=[]
                for i in range(n): I+=[0,1+(i+1)%n,1+i] if sg<0 else [0,1+i,1+(i+1)%n]
                s.add(m,P,[d*sg]*(n+1),[(p@x,p@z) for p in P],np.array(I).reshape(-1,3)[:,::-1] if False else I,tint,e)
        if e>0:
            for j in range(max(1,int(L/1.2))): s.em.append((s.xf[-1][:3,:3]@(a+d*L*(j+.5)/max(1,int(L/1.2)))+s.xf[-1][:3,3],np.zeros(3),lin(tint)*e*2*math.pi*r0*L/max(1,int(L/1.2))*.6))
    def ball(s,m,c,r,tint=(1,1,1),e=0.,n=16,sq=(1,1,1),noise=0.):
        P=[];N=[];U=[];I=[];k=n//2
        for j in range(k+1):
            for i in range(n+1):
                a=math.pi*j/k;b=2*math.pi*i/n;o=np.array([math.sin(a)*math.cos(b),math.cos(a),math.sin(a)*math.sin(b)]);f=1+noise*(math.sin(o[0]*5+c[0])*math.cos(o[1]*6+c[2])+.5*math.sin(o[2]*11));P.append(np.asarray(c)+o*r*f*np.asarray(sq));N.append(o/np.asarray(sq));U.append((i/n*2,j/k))
        for j in range(k):
            for i in range(n): q=j*(n+1)+i;I+=[q,q+n+2,q+1,q,q+n+1,q+n+2]
        s.add(m,P,N,U,np.array(I).reshape(-1,3)[:,::-1],tint,e)
        if e>0:s.em.append((s.xf[-1][:3,:3]@np.asarray(c,float)+s.xf[-1][:3,3],np.zeros(3),lin(tint)*e*4*r*r))
    def torus(s,m,c,R,r,ax='y',tint=(1,1,1),e=0.,n=40,k=8,arc=(0,360)):
        f={'y':lambda a:np.array([math.cos(a),0,math.sin(a)]),'z':lambda a:np.array([math.cos(a),math.sin(a),0]),'x':lambda a:np.array([0,math.cos(a),math.sin(a)])}[ax];w={'y':Y,'z':np.array([0,0,1.]),'x':np.array([1.,0,0])}[ax];P=[];N=[];U=[];I=[]
        for i in range(n+1):
            a=math.radians(arc[0]+(arc[1]-arc[0])*i/n);o=f(a)
            for j in range(k+1): b=2*math.pi*j/k;q=o*math.cos(b)+w*math.sin(b);P.append(np.asarray(c)+o*R+q*r);N.append(q);U.append((i/n*8,j/k))
        for i in range(n):
            for j in range(k): q=i*(k+1)+j;I+=[q,q+1,q+k+2,q,q+k+2,q+k+1]
        I=np.array(I).reshape(-1,3);P=np.array(P);fn=np.cross(P[I[0,1]]-P[I[0,0]],P[I[0,2]]-P[I[0,0]]);s.add(m,P,N,U,I[:,::-1] if fn@N[I[0,0]]>0 else I,tint,e)
        if e>0:
            for i in range(0,n,4): s.em.append((s.xf[-1][:3,:3]@P[i*(k+1)]+s.xf[-1][:3,3],np.zeros(3),lin(tint)*e*2*math.pi*r*R*2*math.pi/(n/4)*.6))
    def extr(s,m,poly,w,tint=(1,1,1),e=0.,sm=False,side=None):
        """profil (z,y) extrude le long de x sur +-w"""
        n=len(poly);ar=sum(poly[i][0]*poly[(i+1)%n][1]-poly[(i+1)%n][0]*poly[i][1] for i in range(n))
        if ar<0: poly=poly[::-1]
        for i in range(n):
            (z0,y0),(z1,y1)=poly[i],poly[(i+1)%n];s.quad(m,(-w,y0,z0),(0,y1-y0,z1-z0),(2*w,0,0),tint,e,1.2)
        c=np.mean(poly,0)
        for sg in(1,-1):
            P=[(sg*w,c[1],c[0])]+[(sg*w,p[1],p[0]) for p in poly];I=[]
            for i in range(n):
                t=[0,1+i,1+(i+1)%n];I+=t if sg>0 else t[::-1]
            q=np.array(P);f=np.cross(q[I[1]]-q[I[0]],q[I[2]]-q[I[0]])[0]*sg;I=np.array(I).reshape(-1,3);s.add(side or m,P,[(sg,0,0)]*(n+1),[(p[2],-p[1]) for p in P],I[:,::-1] if f>0 else I,tint,0)
    # --- raccourcis
    def tube(s,a,b,c,e=2.2,r=.028): s.rod('neon',a,b,r,n=6,tint=c,e=e,caps=False,st=9)
    def pic(s,n,o,u,v,e=0.,tint=(1,1,1)): s.quad('atlas',o,u,v,tint,e,3,uv=AT[n]) if e==0 else s._pe(n,o,u,v,e,tint)
    def _pe(s,n,o,u,v,e,tint):
        k=len(s.em);s.quad('atlas',o,u,v,(1,1,1),e*(.52 if n in SIGN else 1),3,uv=AT[n]);c=SIGN.get(n,(.6,.5,.7));s.em[k:]=[(p,q,lin(c)*np.linalg.norm(x)/1.732*.42) for p,q,x in s.em[k:]]
SIGN={'fluo':PK,'arcade':CY,'video':YE,'glaces':PK,'snack':OR,'disco':VI,'laser':GR,'roller':PK,'pizza':OR,'coiffure':CY,'disques':YE,'drive':PK,'lagon':CY,'flamingo':PK,'polaro':CY,'volcan':OR,'ouvert':hx('ff4a4a'),'hotel':PK,'plume':CY,'skate':GR}
G=None
def P(*a): return np.array(a,float)
# ================= objets (remplissent exactement leur boite de collision ; repere : centre au sol, w=x, d=z, h)
def cabine(w,d,h,c=(PK,WH)):
    n=max(3,int(round(w/.32)));m=max(3,int(round(d/.32)))
    for ax,k,L,D in((0,n,w,d),(1,m,d,w)):
        for i in range(k):
            for sg in(1,-1):
                a=-L/2+L*(i+.5)/k;q=(a,h*.45,sg*(D/2-.05)) if ax==0 else (sg*(D/2-.05),h*.45,a);hh=(L/k/2-.006,h*.45-.02,.03) if ax==0 else (.03,h*.45-.02,L/k/2-.006);G.box('crepi',q,hh,c[i%2],bev=.012,sc=3)
    for sx in(1,-1):
        for sz in(1,-1): G.box('lisse',(sx*(w/2-.05),h*.46,sz*(d/2-.05)),(.05,h*.46,.05),WH,bev=.015)
    G.box('lisse',(0,h-.09,0),(w/2,.09,d/2),c[0],bev=.03);G.box('lisse',(0,.05,0),(w/2,.05,d/2),(.25,.22,.3),bev=.01)
    for sg in(1,-1):
        G.box('lisse',(0,h*.42,sg*(d/2-.012)),(.40,h*.40,.012),(.16,.13,.22));G.box('crepi',(0,h*.42,sg*(d/2-.004)),(.36,h*.385,.012),c[1],bev=.012,sc=3);[G.box('lisse',(0,h*.42+y,sg*(d/2+.010)),(.24,h*.14,.006),c[0],bev=.005) for y in(-h*.19,h*.19)];G.ball('chrome',(.27,h*.42,sg*(d/2+.02)),.032,n=10);G.tube((-w/2+.1,h-.02,sg*(d/2+.02)),(w/2-.1,h-.02,sg*(d/2+.02)),c[0] if c[0]!=WH else PK)
def comptoir(w,d,h,c=PK):
    if d>w: G.push(yaw=90);comptoir(d,w,h,c);G.pop();return
    G.box('damier',(0,h*.45,0),(w/2-.10,h*.45-.0,d/2-.10),sc=1.6);G.box('chrome',(0,h-.035,0),(w/2,.035,d/2),bev=.015);G.box('lisse',(0,h-.13,0),(w/2-.04,.06,d/2-.04),c,bev=.02);G.box('chrome',(0,.06,0),(w/2-.05,.06,d/2-.05),bev=.01)
    for sg in(1,-1):
        G.tube((-w/2+.1,h-.21,sg*(d/2-.085)),(w/2-.1,h-.21,sg*(d/2-.085)),c)
        for i in range(max(2,int(w/.9))): x=-w/2+w*(i+.5)/max(2,int(w/.9));G.box('chrome',(x,h*.4,sg*(d/2-.092)),(.018,h*.30,.012))
def arcade(w,d,h):
    if d>w: G.push(yaw=90);arcade(d,w,h);G.pop();return
    two=d>1.5;dd=d/2 if two else d;n=max(1,int(round(w/.78)));cw=w/n
    for s in((1,-1) if two else (1,)):
        G.push((0,0,0),0 if s>0 else 180)
        for i in range(n):
            x=-w/2+cw*(i+.5);c=[PK,CY,VI,OR,GR,YE][int(G.rng.integers(6))];G.push((x,0,0 if two else -d/2));z=dd
            prof=[(.0,0),(z*.86,0),(z*.90,h*.05),(z*.90,h*.40),(z*1.0,h*.43),(z*.985,h*.475),(z*.66,h*.53),(z*.52,h*.80),(z*.74,h*.835),(z*.74,h*.965),(z*.70,h),(0,h)]
            q=cw/2-.004
            for sg in(1,-1): G.push((sg*(q-.022),0,0));G.extr('lisse',prof,.022,c);G.pop()
            inn=[(a-.02 if a>.1 else a,b) for a,b in prof];G.extr('lisse',[(a,min(b,h-.02)) for a,b in inn],q-.044,(.055,.05,.085))
            sw=q-.06;a,b=P(0,h*.53+.03,z*.66-.012),P(0,h*.80-.03,z*.52-.006);G.pic(f'ecr{int(G.rng.integers(6))}',(-sw,a[1],a[2]+.012),(2*sw,0,0),b-a,1.5)
            G.pic(['arcade','laser','fluo','disco','roller','skate'][int(G.rng.integers(6))],(-sw,h*.845,z*.74-.012),(2*sw,0,0),(0,h*.11,0),1.6)
            for k,cc in enumerate((hx('ff3b3b'),YE,CY,GR)): G.rod('lisse',(.02+k*.07,h*.448,z*.86),(.02+k*.07,h*.448+.022,z*.866),.022,n=8,tint=cc)
            G.rod('chrome',(-.16,h*.45,z*.84),(-.16,h*.45+.09,z*.85),.010,n=6);G.ball('lisse',(-.16,h*.45+.105,z*.852),.028,hx('ff3b3b'),n=10);G.box('chrome',(0,h*.24,z*.90-.006),(.11,.14,.010),bev=.004);G.box('lisse',(-.04,h*.27,z*.90+.004),(.012,.03,.004),hx('ff3b3b'))
            G.pop()
        G.pop()
def distrib(w,d,h):
    if d>w: G.push(yaw=90);distrib(d,w,h);G.pop();return
    n=max(1,int(round(w/1.0)));cw=w/n
    for i in range(n):
        x=-w/2+cw*(i+.5);G.box('lisse',(x,h/2,0),(cw/2-.012,h/2,d/2),[hx('d81f6f'),hx('0f8fb0')][i%2],bev=.035)
        for sg in(1,-1): q=cw/2-.05;G.pic(f'vend{i%2}',(x-q*sg,.06,sg*(d/2+.004)),(2*q*sg,0,0),(0,h-.12,0),.85)
def casier(w,d,h):
    if d>w: G.push(yaw=90);casier(d,w,h);G.pop();return
    n=max(2,int(round(w/.42)));cw=w/n;G.box('tole',(0,h/2,0),(w/2,h/2,d/2-.02),(.35,.33,.42),bev=.01)
    for sg in(1,-1):
        for i in range(n):
            for r in range(2):
                x=-w/2+cw*(i+.5);y=h*(.255+.485*r);c=[CY,PK,YE,(.93,.9,.96)][(i*3+r+int(G.rng.integers(2)))%4];G.box('tole',(x,y,sg*(d/2-.012)),(cw/2-.014,h*.232,.012),c,bev=.006,sc=3)
                for k in range(4): G.box('lisse',(x,y+h*.13+k*.03,sg*(d/2+.001)),(cw*.24,.006,.002),(.05,.05,.08))
                G.box('chrome',(x+cw*.30*sg,y-.02,sg*(d/2+.008)),(.012,.05,.010))
def caisse(w,d,h,c=None):
    c=c or hx('241f38');G.box('lisse',(0,h/2,0),(w/2-.018,h/2-.018,d/2-.018),c)
    for sx in(1,-1):
        for sz in(1,-1): G.rod('chrome',(sx*(w/2-.025),.0,sz*(d/2-.025)),(sx*(w/2-.025),h,sz*(d/2-.025)),.025,n=8)
        for y in(.025,h*.72,h-.025): G.rod('chrome',(sx*(w/2-.022),y,-d/2),(sx*(w/2-.022),y,d/2),.020,n=6)
    for sz in(1,-1):
        for y in(.025,h*.72,h-.025): G.rod('chrome',(-w/2,y,sz*(d/2-.022)),(w/2,y,sz*(d/2-.022)),.020,n=6)
        for k in range(max(1,int(w/1.2))):
            x=-w/2+w*(k+.5)/max(1,int(w/1.2));G.box('chrome',(x,h*.72,sz*(d/2-.006)),(.09,.055,.014),bev=.008);G.box('chrome',(x,h*.36,sz*(d/2-.012)),(.16,.07,.006));G.rod('lisse',(x-.09,h*.36,sz*(d/2+.002)),(x+.09,h*.36,sz*(d/2+.002)),.014,n=6,tint=(.05,.05,.07))
        if w>2: G.pic('fluo' if sz>0 else 'disco',(-sz*w*.20,h*.44,sz*(d/2-.016)),(sz*w*.40,0,0),(0,min(h*.22,w*.1),0),.9)
def enceinte(w,d,h):
    if d>w: G.push(yaw=90);enceinte(d,w,h);G.pop();return
    n=max(1,int(round(w/1.1)));cw=w/n
    for i in range(n):
        x=-w/2+cw*(i+.5);G.box('lisse',(x,h/2,0),(cw/2-.008,h/2,d/2-.02),(.10,.09,.14),bev=.03)
        for sg in(1,-1):
            z=sg*(d/2-.018);r=min(cw*.42,h*.24)
            for y,q in((h*.27,r),(h*.70,r*.72)):
                G.pic('hp',(x-q*sg,y-q,z+sg*.004),(2*q*sg,0,0),(0,2*q,0));G.torus('chrome',(x,y,z+sg*.008),q,.018,'z',n=28,k=6);G.torus('neon',(x,y,z+sg*.012),q*1.07,.012,'z',[PK,CY,VI][(i+int(y>h/2))%3],1.8,n=28,k=5)
            G.box('chrome',(x,h*.92,z),(cw*.36,.018,.012))
def jardin(w,d,h):
    b=min(h,.62) if h>1.15 else h*.55;G.box('terrazzo',(0,b/2,0),(w/2,b/2,d/2),bev=.05);G.box('lisse',(0,b-.03,0),(w/2-.09,.04,d/2-.09),(.12,.08,.06));G.tube((-w/2+.1,b*.5,d/2+.012),(w/2-.1,b*.5,d/2+.012),PK);G.tube((-w/2+.1,b*.5,-d/2-.012),(w/2-.1,b*.5,-d/2-.012),PK)
    # haie taillee jusqu'a la hauteur de collision, puis feuillage souple au-dessus
    G.box('feuille',(0,(b+h)/2-.03,0),(w/2-.17,(h-b)/2-.02,d/2-.17),hx('2c8f4e'),bev=.09,sc=.6)
    C=[hx('58c96f'),hx('7fe08a'),hx('3aa85a'),hx('a6ec8c')]
    for i in range(int(w*d*70)):
        x,z=G.rng.uniform(-w/2+.10,w/2-.10),G.rng.uniform(-d/2+.10,d/2-.10);leaf(P(x,h-.09,z),G.rng.uniform(0,360),G.rng.uniform(10,70),G.rng.uniform(.13,.26),.055,C[i%4],2)
    for i in range(int((w+d)*2*(h-b)*75)):
        t=G.rng.uniform(-1,1);yy=G.rng.uniform(b,h-.04);u=G.rng.uniform()*(w+d)
        if u<w: sg=1 if G.rng.uniform()<.5 else -1;q=P(t*(w/2-.12),yy,sg*(d/2-.16));a=0 if sg>0 else 180
        else: sg=1 if G.rng.uniform()<.5 else -1;q=P(sg*(w/2-.16),yy,t*(d/2-.12));a=90*sg
        leaf(q,a+G.rng.uniform(-55,55),G.rng.uniform(-20,60),G.rng.uniform(.10,.20),.05,C[i%4],2)
    for i in range(int((w+d)*3)): x,z=G.rng.uniform(-w/2+.15,w/2-.15),G.rng.uniform(-d/2+.15,d/2-.15);G.ball('lisse',(x,h+.03,z),.045,[PK,YE,WH][i%3],n=6)
def leaf(o,yaw,el,L,w,c,seg=3,bend=40):
    a=math.radians(yaw);e=math.radians(el);p=np.array(o,float);f=P(math.sin(a),0,math.cos(a));r=P(math.cos(a),0,-math.sin(a));V=[];U=[]
    for i in range(seg+1):
        t=i/seg;k=w*math.sin(math.pi*min(.92,t*.85+.12));V+=[p-r*k,p+r*k];U+=[(0,t),(1,t)];d=f*math.cos(e)+Y*math.sin(e);p=p+d*L/seg;e-=math.radians(bend/seg)
    I=[]
    for i in range(seg): q=2*i;I+=[q,q+3,q+1,q,q+2,q+3]
    n=np.cross(r,f);G.add('feuille',V,[Y*.8+f*.3]*len(V),U,I,c)
def palme(o,h,lean=0.,yaw=0,s=1.):
    o=P(*o);p=o.copy();a=math.radians(yaw);k=9
    for i in range(k):
        t=i/k;q=p+P(math.sin(a)*lean*t*2/k,h/k,math.cos(a)*lean*t*2/k);G.rod('planches',p,q,.17*s*(1-.45*t)+.02,.145*s*(1-.45*t),n=9,tint=hx('a88560'),caps=False);p=q
    for i in range(11):
        yw=i*32.7+G.rng.uniform(-8,8);el=G.rng.uniform(15,62);L=2.7*s*G.rng.uniform(.85,1.1);aa=math.radians(yw);f=P(math.sin(aa),0,math.cos(aa));r=P(math.cos(aa),0,-math.sin(aa));q=p.copy();e=math.radians(el);n=13;c=[hx('2e9b57'),hx('3fb368'),hx('23804a')][i%3]
        for j in range(n):
            t=j/n;d=f*math.cos(e)+Y*math.sin(e);q2=q+d*L/n;w=.62*s*math.sin(math.pi*(t*.86+.10));V=[];
            for sg in(1,-1):
                tip=q2+r*sg*w+f*w*.45-Y*w*(.35+.3*t);b0=q;b1=q+(q2-q)*.62;nn=np.cross(tip-b0,b1-b0)*-sg;nn=nn/np.linalg.norm(nn);nn=nn*(1 if nn[1]>0 else -1);G.add('feuille',[b0,b1,tip],[nn*.6+Y*.5]*3,[(0,0),(1,0),(.5,2)],[0,1,2],c)
            q=q2;e-=math.radians(118/n)
    for i in range(3): G.ball('lisse',p+P(math.cos(i*2.1)*.16,-.12,math.sin(i*2.1)*.16)*s,.11*s,hx('6b4a2c'),n=8)
def clim(w,d,h):
    G.box('tole',(0,h*.5+.05,0),(w/2,h/2-.05,d/2),(.72,.76,.82),bev=.04);n=max(1,int(round(w/1.1)));m=max(1,int(round(d/1.1)))
    for i in range(n):
        for j in range(m): x=-w/2+w*(i+.5)/n;z=-d/2+d*(j+.5)/m;r=min(w/n,d/m)*.42;G.pic('ventilo',(x-r,h+.006,z+r),(2*r,0,0),(0,0,-2*r));G.torus('chrome',(x,h+.004,z),r,.012,'y',n=24,k=5)
    for sz in(1,-1):
        for k in range(int(h/.11)-3): G.box('lisse',(0,.25+k*.11,sz*(d/2+.004)),(w/2-.15,.030,.010),(.42,.45,.52))
    for sx in(1,-1):
        for sz in(1,-1): G.box('lisse',(sx*(w/2-.12),.05,sz*(d/2-.12)),(.07,.05,.07),(.1,.1,.12))
def conteneur(w,d,h,c=None):
    if d>w: G.push(yaw=90);conteneur(d,w,h,c);G.pop();return
    c=c or PK;G.box('ondulee',(0,h/2,0),(w/2-.05,h/2-.04,d/2-.05),c)
    for sx in(1,-1):
        for sz in(1,-1): G.box('tole',(sx*(w/2-.05),h/2,sz*(d/2-.05)),(.05,h/2,.05),c,bev=.01)
        for y in(.06,h-.06): G.box('tole',(sx*(w/2-.05),y,0),(.05,.06,d/2-.05),c,bev=.01)
        for k in(-.62,-.22,.22,.62): G.rod('chrome',(sx*(w/2-.012),.12,k*d/2),(sx*(w/2-.012),h-.12,k*d/2),.016,n=6)
    for sz in(1,-1):
        for y in(.06,h-.06): G.box('tole',(0,y,sz*(d/2-.05)),(w/2-.05,.06,.05),c,bev=.01)
        G.pic('mur0' if sz>0 else 'mur1',(-sz*w*.44,h*.14,sz*(d/2-.010)),(sz*w*.88,0,0),(0,h*.70,0))
    G.box('tole',(0,h-.02,0),(w/2-.02,.02,d/2-.02),(.75,.72,.8))
def rack(w,d,h):
    if w>d: G.push(yaw=90);rack(d,w,h);G.pop();return
    n=max(2,int(round(d/2.4)));bl=d/n
    for i in range(n+1):
        z=-d/2+.05+(d-.10)*i/n
        for sx in(-1,0,1): G.box('tole',(sx*(w/2-.05),h/2,z),(.045,h/2,.045),hx('ff7a1f'),bev=.006,sc=2)
    L=[.10,.95,1.78]
    for y in L:
        for sx in(1,-1): G.box('tole',(sx*(w/2-.03),y,0),(.03,.055,d/2),hx('2f6fd0'),sc=2)
        G.box('planches',(0,y+.03,0),(w/2-.05,.02,d/2-.02),(.95,.92,.88),sc=2)
    G.box('strie',(0,h-.05,0),(w/2,.05,d/2),(1,1.05,1.15))
    for y in L:
        top=min([q for q in L+[h] if q>y+.1])-.12
        for i in range(n):
            for sx in(-1,1):
                z=-d/2+bl*(i+.5);k=int(G.rng.integers(5))
                if k==0: continue
                hh=(top-y-.06)*G.rng.uniform(.62,.96);
                if k<4: carton(P(sx*w*.245,y+.05,z),w*.21,hh,bl*.42)
                else:
                    for q in range(3): G.rod('lisse',(sx*w*.245,y+.05,z-bl*.28+q*bl*.28),(sx*w*.245,y+.05+min(hh,.55),z-bl*.28+q*bl*.28),.26,.23,n=14,tint=[PK,CY,YE][q])
def carton(o,hx_,h,hz):
    n=max(1,int(round(h/.42)));m=max(1,int(round(hz*2/.62)));l=max(1,int(round(hx_*2/.62)))
    for a in range(n):
        for b in range(m):
            for c in range(l):
                if a==n-1 and n>1 and G.rng.uniform()<.22: continue
                ex,ez,ey=hx_/l-.012,hz/m-.012,h/n/2-.004;q=o+P(-hx_+2*hx_*(c+.5)/l,h*(a+.5)/n,-hz+2*hz*(b+.5)/m)
                for ax,u,v in((P(1,0,0),P(0,0,-1),Y),(P(-1,0,0),P(0,0,1),Y),(P(0,0,1),P(1,0,0),Y),(P(0,0,-1),P(-1,0,0),Y),(Y,P(1,0,0),P(0,0,-1))):
                    H=abs(ax)@P(ex,ey,ez);U=abs(u)@P(ex,ey,ez);V=abs(v)@P(ex,ey,ez);G.pic('carton',q+ax*H-u*U-v*V,u*2*U,v*2*V)
def cartons(w,d,h): carton(P(0,0,0),w/2,h,d/2);G.box('planches',(0,.02,0),(w/2,.02,d/2),(.9,.85,.8))
def pompe(w,d,h):
    G.box('beton',(0,.09,0),(w/2,.09,d/2),bev=.03)
    for sx in(-1,1):
        x=sx*w*.27;G.box('lisse',(x,h/2+.09,0),(w*.17,h/2-.09,d*.34),(.93,.90,.95),bev=.05);G.box('lisse',(x,h*.86,0),(w*.185,h*.075,d*.37),PK if sx<0 else CY,bev=.02)
        for sz in(1,-1):
            z=sz*(d*.34+.004);G.box('lisse',(x,h*.62,z),(w*.125,h*.095,.008),(.05,.05,.07));G.pic('prix',(x-sz*w*.11,h*.545,z+sz*.010),(sz*w*.22,0,0),(0,h*.15,0),.9)
            G.box('lisse',(x,h*.36,z),(w*.13,h*.10,.006),YE if sx<0 else VI)
        G.torus('lisse',(x+sx*w*.17,h*.42,0),.24,.022,'x',(.05,.05,.07),n=20,k=6,arc=(-90,90));G.box('chrome',(x+sx*w*.185,h*.62,.0),(.028,.09,.05),bev=.01)
    G.rod('chrome',(0,.18,0),(0,h,0),.035,n=8)
def roue(x,z,r,w):
    G.push((x,r,z));G.rod('lisse',(-w/2,0,0),(w/2,0,0),r,n=22,tint=(.045,.045,.055));sg=1 if x>0 else -1
    G.rod('chrome',(sg*w/2,0,0),(sg*(w/2+.012),0,0),r*.62,r*.55,n=18);G.rod('lisse',(sg*(w/2+.010),0,0),(sg*(w/2+.018),0,0),r*.22,n=10,tint=(.1,.1,.12))
    for k in range(5): a=k*1.257;G.box('lisse',(sg*(w/2+.013),math.sin(a)*r*.38,math.cos(a)*r*.38),(.004,.035,.035),(.06,.06,.08))
    G.pop()
def corps(sec,mat,tint):
    """carrosserie lissee : sections (z, demi-largeur bas, demi-largeur haut, y bas, y haut, arrondi)"""
    n=20;R=[]
    for z,wb,wt,y0,y1,r in sec:
        L=[]
        for i in range(n+1):
            a=math.pi*i/n;cx=math.cos(a);cy=math.sin(a);q=2/ (2+r);X=np.sign(cx)*abs(cx)**(2/r);Yy=abs(cy)**(2/r);w=wb+(wt-wb)*Yy;L.append((X*w,y0+(y1-y0)*Yy,z))
        R.append(L)
    R=np.array(R);m=len(sec);V=R.reshape(-1,3);I=[]
    for j in range(m-1):
        for i in range(n): q=j*(n+1)+i;I+=[q,q+n+2,q+1,q,q+n+1,q+n+2]
    I=np.array(I).reshape(-1,3);N=np.zeros_like(V);f=np.cross(V[I[:,1]]-V[I[:,0]],V[I[:,2]]-V[I[:,0]]);ce=V.mean(0)
    for k in range(3): np.add.at(N,I[:,k],f)
    if (N*(V-ce)).sum()<0: N=-N
    else: I=I[:,::-1]
    G.add(mat,V,N,V[:,[2,1]]/2,I,tint)
    for j,sg in((0,-1),(m-1,1)):
        c=R[j].mean(0);Q=np.vstack([[c],R[j]]);T=[]
        for i in range(n): T+=[0,1+i,2+i]
        T+=[0,n+1,1]
        T=np.array(T).reshape(-1,3);fz=np.cross(Q[T[4,1]]-Q[0],Q[T[4,2]]-Q[0])[2];G.add(mat,Q,[(0,0,sg)]*len(Q),Q[:,[0,1]],T[:,::-1] if fz*sg>0 else T,tint)
def voiture(w,d,h,c=None):
    if w>d: G.push(yaw=90);voiture(d,w,h,c);G.pop();return
    c=c or hx('e0287a');a=w/2-.03;L=d/2;r=.33;b=.20;bl=h*.60
    corps([(-L,a*.80,a*.76,b+.05,bl*.80,5),(-L+.12,a*.94,a*.88,b,bl*.90,6),(-L*.55,a,a*.92,b,bl*.96,7),(0,a,a*.93,b,bl,7),(L*.5,a,a*.92,b,bl,7),(L-.12,a*.95,a*.90,b,bl*.98,6),(L,a*.86,a*.84,b+.05,bl*.92,5)],'vernis',c)
    corps([(-L*.30,a*.86,a*.80,bl-.06,bl-.02,6),(-L*.02,a*.86,a*.70,bl-.06,h*.985,6),(L*.36,a*.86,a*.70,bl-.06,h,6),(L*.78,a*.86,a*.78,bl-.06,bl,6)],'verre',(.10,.12,.18))
    corps([(-L*.03,a*.70,a*.66,h*.93,h*.992,6),(L*.38,a*.70,a*.66,h*.93,h*1.002,6)],'vernis',c)
    for sx in(1,-1):
        for z in(-L*.60,L*.60): roue(sx*(a-.09),z,r,.20)
        G.box('lisse',(sx*(a-.004),b+.22,0),(.010,.035,L*.80),YE);G.box('lisse',(sx*(a-.004),b+.29,0),(.010,.018,L*.80),CY);G.box('vernis',(sx*(a+.01),bl+.02,-L*.24),(.045,.06,.09),c,bev=.02)
        G.box('neon',(sx*a*.60,b+bl*.42,-L-.004),(a*.20,.065,.012),(1,.96,.80),1.5);G.box('neon',(sx*a*.56,b+bl*.48,L+.004),(a*.28,.055,.012),hx('ff2030'),1.5)
    for z in(-L-.0,L+.0): G.box('chrome',(0,b+.06,z*.994),(a*.90,.06,.05),bev=.02)
    G.box('lisse',(0,b+bl*.42,-L-.006),(a*.36,.05,.010),(.04,.04,.05))
def van(w,d,h,c=None):
    if w>d: G.push(yaw=90);van(d,w,h,c);G.pop();return
    c=c or hx('18b4c0');a=w/2-.03;L=d/2;r=.38;b=.24
    corps([(-L,a*.90,a*.84,b+.05,h*.46,6),(-L+.10,a*.97,a*.90,b,h*.54,7),(-L+.55,a,a*.90,b,h*.62,8),(-L+1.15,a,a*.90,b,h*.97,9),(-L+1.7,a,a*.90,b,h,9),(L-.12,a,a*.90,b,h,9),(L,a*.96,a*.86,b+.05,h*.96,8)],'vernis',c)
    G.quad('verre',(a*.80,h*.63,-L+.555),(-2*a*.80,0,0),(0,h*.30,.555),(.10,.12,.18))
    for sx in(1,-1):
        for z in(-L*.62,L*.58): roue(sx*(a-.11),z,r,.24)
        x=sx*(a*.985);z0=-L+1.25;G.quad('verre',(x*.965+sx*.022,h*.60,z0+(.9 if sx>0 else 0)),(0,0,-.9*sx),(-sx*.05,h*.27,0),(.10,.12,.18));G.pic('mur2' if sx>0 else 'mur0',(x*.985+sx*.026,h*.36,L*.92 if sx>0 else -L*.10),(0,0,-sx*L*1.02),(-sx*.052,h*.46,0))
        G.box('lisse',(sx*(a-.002),b+.13,0),(.012,.05,L*.86),YE);G.box('vernis',(sx*(a+.01),h*.60,-L+1.0),(.05,.10,.05),c,bev=.02)
        G.box('neon',(sx*a*.62,h*.34,-L-.004),(.13,.09,.012),(1,.96,.80),1.6);G.box('neon',(sx*a*.80,h*.44,L+.004),(.07,.16,.012),hx('ff2030'),1.5)
    G.box('chrome',(0,b+.05,-L+.01),(a*.92,.08,.05),bev=.02);G.box('chrome',(0,b+.05,L-.01),(a*.92,.08,.05),bev=.02);G.box('lisse',(0,h*.34,-L-.004),(a*.40,.08,.010),(.04,.04,.05))
    for sx in(1,-1): G.rod('chrome',(sx*a*.72,h+.0,-L+1.8),(sx*a*.72,h+.0,L-.3),.02,n=6)
def roche(w,d,h,c=(1,.92,.9)):
    from skimage.measure import marching_cubes
    st=max(.11,max(w,d,h)/26);H=P(w/2,h/2,d/2);ax=[np.arange(-H[i]-st*1.5,H[i]+st*2.5,st) for i in range(3)];g=np.stack(np.meshgrid(*ax,indexing='ij'),-1);sd=G.rng.uniform(0,50,3)
    def F(p):
        ra=min(w,d,h)*.24;q=abs(p)-(H-ra);f=np.linalg.norm(np.maximum(q,0),axis=-1)+np.minimum(q.max(-1),0)-ra;k=p+sd
        n=np.sin(k[...,0]*2.3+np.sin(k[...,1]*1.7+k[...,2]*1.1))*.5+np.sin(k[...,1]*2.9+np.sin(k[...,2]*2.2))*.3+np.sin(k[...,2]*4.1+k[...,0]*2.7)*.2;top=np.clip((p[...,1]-H[1]+.5)/.5,0,1)
        return f+(.06+.055*n)*min(1,min(w,d,h)/1.6)*(1-.85*top)
    V,I,_,_=marching_cubes(F(g),0);V=V*st+np.array([a[0] for a in ax]);e=st*.6;N=np.stack([F(V+e*a)-F(V-e*a) for a in np.eye(3)],-1);N/=np.maximum(np.linalg.norm(N,axis=1),1e-6)[:,None]
    T=V[I].reshape(-1,3);TN=N[I].reshape(-1,3);fn=np.cross(T[1::3]-T[::3],T[2::3]-T[::3]);k=np.repeat(abs(fn).argmax(1),3);U=np.where((k==0)[:,None],T[:,[2,1]],np.where((k==1)[:,None],T[:,[0,2]],T[:,[0,1]]))/3.4;J=np.arange(len(T)).reshape(-1,3);fl=(fn*TN[::3]).sum(1)>0;J=np.where(fl[:,None],J[:,::-1],J)
    G.add('roche',T+P(0,h/2,0),TN,U,J,np.array(c)*1.25)
def pilier(w,d,h):
    G.rod('piscine',(0,0,0),(0,h,0),w*.5,n=24,st=.6)
    for y in(.15,h-.15): G.torus('neon',(0,y,0),w*.52,.03,'y',CY,2.)
PROP={k:globals()[k] for k in 'cabine comptoir arcade distrib casier caisse enceinte jardin clim conteneur rack cartons pompe voiture van roche pilier'.split()}
# ================= architecture
def barriere(b,t):
    c=T0 if t==0 else T1;s=b['s'];p=b['p'];L=max(s[0],s[2]);th=min(s[0],s[2]);h=s[1];G.push((p[0],p[1]-h/2,p[2]),0 if s[0]>=s[2] else 90)
    G.box('beton',(0,.12,0),(L/2,.12,th/2),bev=.03);G.box('vernis',(0,h*.55,0),(L/2,h*.45-.0,th*.34),c,bev=.04);G.box('chrome',(0,h-.03,0),(L/2,.03,th*.42),bev=.012)
    n=max(1,int(L/1.6))
    for sg in(1,-1):
        for i in range(n): x=-L/2+L*(i+.5)/n;q=min(.62,L/n*.42);G.pic('chev',(x-sg*q,h*.42,sg*(th*.34+.004)),(sg*2*q,0,0),(0,h*.30,0))
        G.tube((-L/2+.05,h*.86,sg*(th*.34+.02)),(L/2-.05,h*.86,sg*(th*.34+.02)),c,2.6)
    G.pop()
def auvent(b,c,mat='vernis'):
    s=b['s'];p=b['p'];G.box('tole',p,(s[0]/2,s[1]/2,s[2]/2),(.85,.83,.9),bev=.04);y=p[1]
    for sx,sz,L in((0,1,s[0]),(0,-1,s[0]),(1,0,s[2]),(-1,0,s[2])):
        a=P(p[0]+sx*(s[0]/2+.02)-(L/2 if sx==0 else 0),y,p[2]+sz*(s[2]/2+.02)-(L/2 if sz==0 else 0));d=P(L if sx==0 else 0,0,L if sz==0 else 0);G.tube(a+Y*s[1]*.30,a+d+Y*s[1]*.30,c,2.4);G.tube(a-Y*s[1]*.30,a+d-Y*s[1]*.30,PK if c!=PK else CY,2.4)
    n=max(1,int(s[0]/4));m=max(1,int(s[2]/4))
    for i in range(n):
        for j in range(m): x=p[0]-s[0]/2+s[0]*(i+.5)/n;z=p[2]-s[2]/2+s[2]*(j+.5)/m;G.quad('neon',(x-.8,y-s[1]/2-.012,z-.14),(1.6,0,0),(0,0,.28),(1,.93,.86),1.6)
def boutique(L,name,seed,tint,h=3.5):
    """vitrine ; repere : le long de +x sur L, face vers +z, au ras du mur (z=0)"""
    g=np.random.default_rng(seed);c=SIGN.get(name,PK);w=L-.5
    G.box('lisse',(0,.18,.03),(w/2,.18,.05),(.16,.13,.22),bev=.015)
    for x in(-w/2,w/2): G.box('lisse',(x,h*.42,.045),(.09,h*.42,.06),tint,bev=.02)
    G.box('lisse',(0,2.62,.045),(w/2,.09,.06),tint,bev=.02);dx=w*(.5 if g.uniform()<.5 else -.5)*.55
    G.quad('interieur',(-w/2+.09,.36,.012),(w-.18,0,0),(0,2.18,0),np.array(c)*.45+.25,.62,3)
    for y in(.82,1.42): G.box('chrome',(0,y,.022),(w/2-.12,.014,.012))
    for y in(.36,.834,1.434):
        x=-w/2+.2
        while x<w/2-.25:
            a,b=g.uniform(.05,.13),g.uniform(.10,.19)
            if g.uniform()<.82: G.box('lisse',(x+a,y+b,.022),(a*.86,b,.010),[PK,CY,YE,VI,OR,GR,WH][int(g.integers(7))],bev=.004)
            x+=a*2+g.uniform(.02,.12)
    n=max(2,int(w/1.3))
    for i in range(1,n): G.box('chrome',(-w/2+w*i/n,1.45,.035),(.022,1.10,.022))
    for i in range(n):
        x=-w/2+w*(i+.5)/n;k=int(g.integers(4))
        if k==0: q=.32;G.pic(f'aff{int(g.integers(8))}',(x-q,1.0,.038),(2*q,0,0),(0,3*q,0),.35)
        elif i==n-1: G.pic('ouvert',(x-.42,2.10,.038),(.84,0,0),(0,.21,0),1.5)
    # store raye
    a0,a1=P(-w/2,3.02,.06),P(-w/2,2.66,.62);m=max(4,int(w/.42))
    for i in range(m): cc=tint if i%2 else WH;o=P(-w/2+w*i/m,2.66,.62);G.quad('tissu',o,(w/m,0,0),(0,.36,-.56),cc,0,2);G.quad('tissu',o+P(w/m,0,-.0),(-w/m,0,0),(0,.36,-.56),np.array(cc)*.6,0,2);G.quad('tissu',o+P(0,-.16,.0),(w/m,0,0),(0,.16,0),cc,0,2)
    sw=min(w*.80,3.6);sh=sw*.25;G.box('lisse',(0,3.18+sh/2,.10),(sw/2+.06,sh/2+.06,.07),(.05,.045,.09),bev=.03);G.pic(name,(-sw/2,3.18,.175),(sw,0,0),(0,sh,0),2.0)
def surmur(m,b,th):
    """decor des grands murs : soubassement, pilastres, corniche, puis panneaux donnes par le theme"""
    s=b['s'];p=b['p'];h=s[1];y0=p[1]-h/2
    for ax in(0,2):
        o=2-ax
        if s[o]<6 : continue
        for sg in(1,-1):
            f=p[ax]+sg*s[ax]/2;q=P(0,0,0);q[ax]=f+sg*.3;q[1]=y0+1.;q[o]=p[o]
            # visible depuis le terrain ?
            gr=GM.ground(m,q[0],q[1]-.5,q[2]) if True else None
            ok=any(GM.ground(m,*(P(q[0],y0+.2,q[2])+P(k if o==0 else 0,0,k if o==2 else 0))) is not None for k in(-s[o]*.35,0,s[o]*.35))
            if not ok: continue
            yaw={(2,1):0,(2,-1):180,(0,1):90,(0,-1):-90}[(ax,sg)];c=P(p[0],y0,p[2]);c[ax]=f;yield c,yaw,s[o],h
def panneau_mur(m,b,th,k):
    for c,yaw,L,h in surmur(m,b,th):
        if h<6: continue
        G.push(c,yaw);G.box('lisse',(0,.14,.03),(L/2-.02,.14,.035),th['pl'],bev=.012);G.box('lisse',(0,h-.12,.05),(L/2-.02,.12,.06),th['pl'],bev=.02);G.tube((-L/2+.2,h-.30,.06),(L/2-.2,h-.30,.06),th['n1'],2.4)
        n=max(1,int(round(L/th.get('pas',5.5))));w=L/n
        for i in range(n+1): 
            x=max(-L/2+.16,min(L/2-.16,-L/2+w*i));G.box(th['wall'][0],(x,h/2,.055),(.16,h/2-.26,.06),th['pl'],bev=.02)
        for i in range(n): G.push((-L/2+w*(i+.5),0,0));bord=i in(0,n-1) and th['mur'].__qualname__.startswith('mur_fresques');th['mur'](w,h,(k*7+i)*3+2 if bord else k*7+i,i);G.pop()
        G.pop()
def libre(m,o,yaw,w): return True
def mur_boutiques(noms):
    def f(w,h,k,i):
        n=noms[k%len(noms)];cs=[PK,CY,VI,OR,YE,GR];boutique(w-.4,n,k,cs[k%6])
        if h>7:
            for x in(-w*.22,w*.22): G.box('lisse',(x,5.9,.03),(w*.17,.78,.04),(.92,.88,.95),bev=.02);G.quad('interieur',(x-w*.15,5.24,.076),(w*.30,0,0),(0,1.32,0),lin([PK,CY,YE][(k+int(x>0))%3])*.4+.12,.6,3)
    return f
def mur_fresques(noms,g=True):
    def f(w,h,k,i):
        if k%3==0 and h>4.5: sw=min(w*.8,4.2);G.box('lisse',(0,h*.62,.09),(sw/2+.07,sw/8+.07,.08),(.05,.045,.09),bev=.03);G.pic(noms[k%len(noms)],(-sw/2,h*.62-sw/8,.175),(sw,0,0),(0,sw/4,0),2.);G.tube((-w*.4,.9,.05),(w*.4,.9,.05),CY)
        elif k%3==1: q=min(w*.46,(h-1.6)*1.2);G.pic(f'mur{k%3}' if k%2 else 'mur2',(-q,1.0,.012),(2*q,0,0),(0,min(q*.62,h-2.2),0))
        else:
            for j in range(3): x=-w*.28+j*w*.28;G.box('lisse',(x,1.95,.03),(.46,.68,.02),(.08,.07,.12));G.pic(f'aff{(k+j*3)%8}',(x-.41,1.33,.055),(.82,0,0),(0,1.23,0),.12)
            G.tube((-w*.38,2.85,.06),(w*.38,2.85,.06),[PK,YE,VI][k%3])
    return f
def mur_froid(w,h,k,i):
    if k%2==0: G.box('tole',(0,2.0,.05),(w*.36,2.0,.05),(.80,.88,.95),bev=.02);[G.box('chrome',(0,.5+j*.75,.11),(w*.34,.02,.015)) for j in range(5)];G.box('chrome',(w*.28,1.9,.14),(.04,.28,.05),bev=.015);G.tube((-w*.36,4.12,.08),(w*.36,4.12,.08),CY)
    else: 
        for j in range(3): G.box('chrome',(0,5.2+j*.42,.14),(w*.44,.05,.08),bev=.02)
        G.pic('polaro',(-min(w*.4,2),2.4,.03),(min(w*.8,4),0,0),(0,min(w*.2,1),0),1.7)
def mur_roche(w,h,k,i):
    for j in range(3):
        x=-w*.33+j*w*.33;hh=G.rng.uniform(1.6,h*.62);G.push((x,0,-.30));roche(w*.36,.9,hh,(.95,.85,.84));G.pop()
    if k%3==0: sw=min(w*.8,4.4);G.box('planches',(0,h*.74,.12),(sw/2+.2,sw/8+.18,.06),(.8,.6,.45),bev=.03);G.pic('volcan',(-sw/2,h*.74-sw/8,.19),(sw,0,0),(0,sw/4,0),2.)
    elif k%3==1:
        for x in(-w*.3,w*.3): G.rod('planches',(x,3.4,.10),(x,4.1,.42),.05,n=8,tint=(.6,.42,.3));G.ball('neon',(x,4.28,.46),.15,OR,2.6,sq=(1,1.5,1))
W1=(1,1,1)
def TH(**k):
    d=dict(floor=('beton',W1),wall=('crepi',W1),trim=('brique',W1),metal=('strie',W1),pl=(.9,.87,.93),n1=PK,n2=CY,mur=mur_fresques(['fluo','disco']),wside=None);d.update(k);return d
THEME=dict(
 quai=TH(floor=('planches',(1.02,.96,.94)),fside=('planches',(.62,.5,.46)),wall=('crepi',hx('ff9fb6')),wtop=('terrazzo',W1),trim=('planches',(.75,.62,.55)),metal=('planches',(.95,.86,.80)),n1=PK,n2=YE,mur=mur_boutiques(['flamingo','glaces','arcade','disques'])),
 bocal=TH(floor=('piscine',(.80,.86,.90)),wall=('crepi',hx('8fe0dc')),trim=('piscine',(.92,.98,1)),ttop=('terrazzo',W1),metal=('planches',(1,.93,.86)),n1=CY,n2=PK,mur=mur_fresques(['lagon','glaces','ouvert','snack'])),
 marche=TH(floor=('damier',W1),wall=('crepi',hx('e4dce8')),wtop=('moquette',(1.25,1.25,1.3)),trim=('strie',(1,1,1.05)),n1=PK,n2=CY,pas=5.2,mur=mur_boutiques(['video','coiffure','disques','roller','pizza','glaces','laser','fluo','snack'])),
 relais=TH(floor=('bitume',(1.35,1.35,1.45)),wall=('tole',hx('ffd9ea')),trim=('brique',hx('8e6cc0')),metal=('tole',hx('d9d4ee')),n1=PK,n2=CY,mur=mur_fresques(['drive','hotel','snack','roller'])),
 usine=TH(floor=('roche',(1.08,1.04,1.06)),wall=('roche',(1.0,.92,.98)),trim=('roche',(1.02,.95,.98)),ttop=('planches',(.95,.8,.7)),metal=('planches',(.98,.82,.70)),pl=hx('6d4a44'),n1=OR,n2=YE,mur=mur_roche,pas=6.4),
 frigo=TH(floor=('glace',(.60,.68,.76)),wall=('panneau',(.86,.96,1.04)),trim=('tole',hx('9fc4dc')),n1=CY,n2=WH,mur=mur_froid,pl=(.62,.74,.84),pas=6.2),
 plume=TH(floor=('panneau',(.92,.90,1.06)),wall=('damier',W1),trim=('tole',hx('7a72b8')),metal=('strie',(1.05,1.05,1.25)),n1=VI,n2=CY),
 toits=TH(floor=('beton',(.72,.76,.90)),wall=('brique',hx('d98a78')),wtop=('beton',(.7,.74,.86)),trim=('immeuble',W1),ttop=('beton',W1),metal=('strie',(1,1.05,1.2)),n1=YE,n2=PK),
 skate=TH(floor=('beton',(1.05,1.02,1.04)),wall=('brique',hx('ffc2a2')),trim=('beton',hx('ffd6e4')),ttop=('beton',(1.06,1.02,1.04)),n1=GR,n2=PK,mur=mur_fresques(['skate','roller','fluo','snack'])))
ENV=dict(
 quai=dict(top='241a5e',hor='ff8a5c',gnd='6a2a6e',sun='ffb27a',sun_dir=[-24,-52],energy=1.25,sky=1.0,fog='e0718a',fogd=.0035,disc='ffe08a',disc2='ff3f93',stars=.4,mer=1),
 bocal=dict(top='1b4fae',hor='ffd7b0',gnd='4fa9b8',sun='fff0d2',sun_dir=[-52,35],energy=.95,sky=.80,fog='bfe6e6',fogd=.002,nuages=1),
 marche=dict(top='2a2468',hor='e89ab0',gnd='4a3370',sun='ffd2b8',sun_dir=[-56,40],energy=.75,sky=.85,fog='c987c0',fogd=.004,nuages=1),
 relais=dict(top='0a0726',hor='a5307e',gnd='1c1038',sun='8f9cff',sun_dir=[-48,150],energy=.65,sky=.95,fog='4e1f66',fogd=.006,disc='ffd23f',disc2='ff2f86',stars=1,ville=1,mini=.14),
 usine=dict(top='1d1240',hor='d0605a',gnd='4a2030',sun='ffd2a8',sun_dir=[-50,-140],energy=1.05,sky=1.25,fog='7a3a50',fogd=.004,stars=.6,mini=.10),
 frigo=dict(top='9fc8e8',hor='e4f3fb',gnd='a8c8dc',sun='f4fbff',sun_dir=[-62,20],energy=.38,sky=.46,fog='a8cfe4',fogd=.006),
 plume=dict(top='05041a',hor='3a1f7a',gnd='0a0826',sun='e6e0ff',sun_dir=[-40,70],energy=1.1,sky=.80,fog='201050',fogd=.002,stars=1.6,planete=1,mini=.20),
 toits=dict(top='070a2a',hor='5a2f96',gnd='1a1040',sun='9fb4ff',sun_dir=[-42,-30],energy=.65,sky=.80,fog='35206e',fogd=.004,stars=1,ville=2,mini=.20),
 skate=dict(top='2f52b8',hor='ffc48a',gnd='7a5a8a',sun='ffe2b4',sun_dir=[-34,-125],energy=1.45,sky=.95,fog='f0b898',fogd=.002,nuages=1,ville=3))
def deco_quai(m):
    for s in(1,-1):
        G.push(yaw=0 if s>0 else 180);c=T0 if s>0 else T1
        for x in(-13,-4.5,4.5,13):
            for z in(36,45,54): G.rod('planches',(x,-30,z),(x,-2,z),.42,.36,n=10,tint=(.5,.38,.34),st=4)
        for z in(36,45,54): G.box('planches',(0,-3.2,z),(14,.18,.16),(.5,.38,.34))
        for x in(22.6,25.4):
            for z in(-3.2,3.2): G.rod('planches',(x,-30,z),(x,-1,z),.34,.30,n=10,tint=(.5,.38,.34),st=4)
        for y in(-6,-14): G.box('planches',(24,y,0),(.14,.16,3.4),(.5,.38,.34));[G.box('planches',(24,y,z),(1.6,.16,.14),(.5,.38,.34)) for z in(-3.2,3.2)]
        for x in(-4.2,4.2): G.rod('planches',(x,-30,5),(x,-4,5),.42,.36,n=10,tint=(.5,.38,.34),st=4)
        for x in(-2.5,2.5): G.rod('planches',(x+6,-30,12),(x+6,-.6,12),.25,n=8,tint=(.5,.38,.34),st=4);G.rod('planches',(x+6,-30,26),(x+6,-.6,26),.25,n=8,tint=(.5,.38,.34),st=4)
        for x in(3.85,8.15):
            for z in np.arange(11.5,33,3.5): G.rod('lisse',(x,-.3,z),(x,.42,z),.035,n=8,tint=WH);G.ball('neon',(x,.47,z),.075,[PK,YE,CY][int(z)%3],2.2,n=10)
        # grande roue au loin et mats a fanions
        G.push((-42,-4,62),18);R=17
        for z in(-1,1):
            G.torus('lisse',(0,R+2,z),R,.22,'z',WH,n=56,k=6);G.torus('neon',(0,R+2,z*1.18),R,.10,'z',PK if z>0 else CY,2.4,n=56,k=5)
            for k in range(14): a=k*math.pi/7;G.rod('lisse',(0,R+2,z),(math.cos(a)*R,R+2+math.sin(a)*R,z),.08,n=6,tint=WH,st=99)
            for sx in(-1,1): G.rod('lisse',(sx*9,-26,z*2.4),(0,R+2,z*1.4),.40,.28,n=8,tint=c,st=99)
        for k in range(14): a=k*math.pi/7;p=P(math.cos(a)*R,R+2+math.sin(a)*R-1.3,0);G.box('vernis',p,(.95,.65,.9),[PK,CY,YE,OR][k%4],bev=.2);G.rod('lisse',p+Y*.6,p+Y*1.5,.06,n=6)
        G.pop()
        for x in(-16.2,16.2): palme((x,0,50.0),6.2,.6,90 if x<0 else -90)
        for x in(-15.8,15.8): G.rod('lisse',(x,0,34.0),(x,5.2,34.0),.07,n=8,tint=WH);G.ball('neon',(x,5.35,34.0),.22,YE,2.6)
        for i in range(17):
            t0,t1=i/17,(i+1)/17;f=lambda t:P(-15.8+31.6*t,5.1-3.6*t*(1-t)*.55,34.0);G.rod('lisse',f(t0),f(t1),.012,n=4,tint=(.1,.08,.12),caps=False);q=f((t0+t1)/2);col=[PK,CY,YE,OR][i%4];G.add('tissu',[q+P(-.22,0,0),q+P(.22,0,0),q+P(0,-.5,0)]*2,[(0,0,1)]*3+[(0,0,-1)]*3,[(0,0),(1,0),(.5,1)]*2,[0,1,2,5,4,3],col)
        G.pop()
    # flamant geant stylise, cree pour Flagrant : anneaux neon
def deco_bocal(m):
    for s in(1,-1):
        G.push(yaw=0 if s>0 else 180)
        for i,x in enumerate((-13.5,-9,-2.2,4)):
            c=[PK,YE,OR,CY][i];G.rod('chrome',(x,4,21.45),(x,6.5,21.45),.03,n=8);n=12
            for k in range(n):
                a0,a1=2*math.pi*k/n,2*math.pi*(k+1)/n;q=P(x,6.72,21.0);v=[q,P(x+1.25*math.cos(a0),6.18,21.0+.95*math.sin(a0)),P(x+1.25*math.cos(a1),6.18,21.0+.95*math.sin(a1))];col=c if k%2 else WH;G.add('tissu',v+v,[(0,1,0)]*3+[(0,-1,0)]*3,[(0,0),(1,0),(0,1)]*2,[0,1,2,3,5,4],col)
        for x in(-20.8,20.8): palme((x,4 if x*s*s>0 or True else 0,21.2),5.6,.5,0,.95)
        # lignes d'eau peintes au fond
        for x in(-14,-5,5,14): G.quad('lisse',(x-.12,.012,1.2),(0,0,13.5),(.24,0,0),hx('0f6fa0'),0,1.2)
        # toboggan en colimacon, hors des murs
        for k in range(46):
            a0,a1=k*.26,(k+1)*.26;f=lambda a:P(31+4.2*math.cos(a),17-a*1.0,12+4.2*math.sin(a));G.rod('vernis',f(a0),f(a1),.95,n=12,tint=[PK,YE,CY][k//6%3],caps=False)
        for a in(0,2.1,4.2): G.rod('lisse',(31+4.2*math.cos(a),0,12+4.2*math.sin(a)),(31+4.2*math.cos(a),17,12+4.2*math.sin(a)),.22,n=8,tint=WH,st=99)
        for k in range(5): palme((-34+k*17,-1,30+G.rng.uniform(0,6)),G.rng.uniform(10,15),1.5,G.rng.uniform(0,360),1.5)
        for sg in(-1,1): G.tube((sg*2.24,3.75,2),(sg*2.24,3.75,15.9),PK)
        G.pop()
def deco_marche(m):
    # verriere : fermes metalliques et globes
    for z in range(-30,31,6):
        for k in range(12):
            f=lambda t:P(-20+40*t,8.0+4.2*math.sin(math.pi*t),z);G.rod('tole',f(k/12),f((k+1)/12),.10,n=6,tint=(.93,.86,.95),caps=False,st=99)
        for t in(.25,.5,.75):
            q=P(-20+40*t,8.0+4.2*math.sin(math.pi*t),z);G.rod('lisse',q,q-Y*1.1,.015,n=4,tint=(.2,.2,.25));G.ball('neon',q-Y*1.35,.27,[PK,CY,YE][int(t*4+z//6)%3],1.7)
    for t in(.12,.31,.5,.69,.88): q=P(-20+40*t,8.0+4.2*math.sin(math.pi*t)+.1,-33);G.rod('tole',q,q+P(0,0,66),.07,n=6,tint=(.93,.86,.95),caps=False,st=99)
    for s in(1,-1):
        G.push(yaw=0 if s>0 else 180)
        for sg in(-1,1):
            G.push((sg*6,0,0),90*sg)
            for i,n in enumerate(['snack','pizza','glaces']):G.push((-6.4+i*6.4,0,0));boutique(5.6,n,i+20,[OR,GR,PK][i],3.4) if s>0 else None;G.pop()
            G.pop()
        for x in(-5.4,5.4): G.box('chrome',(x*.52,2.3,15),(.03,.03,.03))
        for x in(-3.6,3.6):
            G.rod('lisse',(x,4,-6.4),(x,4.72,-6.4),.05,n=8,tint=(.2,.2,.25));G.rod('terrazzo',(x,4.72,-6.4),(x,4.77,-6.4),.55,n=22)
        G.pop()
def deco_relais(m):
    for s in(1,-1):
        G.push(yaw=0 if s>0 else 180)
        for i in range(6): G.quad('lisse',(-18.6+i*2.6,.012,19.4),(0,0,4.6),(.12,0,0),(.93,.9,.95),0,1.5)
        for i in range(9): G.quad('lisse',(18.0-i*.0,.012,-22+i*5.2),(0,0,2.4),(.16,0,0),YE,0,1.5)
        G.pic('drive',(-3.6,3.52,5.03),(7.2,0,0),(0,.01,0),0) if 0 else None
        G.box('lisse',(0,4.62,4.60) if 0 else (0,4.0,5.02),(2.6,.02,.02),(.1,.1,.1))
        # totem du resto
        G.rod('lisse',(-17.2,0,23.6),(-17.2,9.4,23.6),.16,n=10,tint=WH);G.box('lisse',(-17.2,8.4,23.6),(2.3,.70,.20),(.05,.045,.09),bev=.05)
        for z,q in((1,0),(-1,180)): G.push((-17.2,8.4,23.6),q);G.pic('drive',(-2.15,-.54,.21),(4.3,0,0),(0,1.075,0),2.2);G.pop()
        # tabourets et banquettes dans le resto
        for x in(-1.8,-.6,.6,1.8): pass
        for k in range(3): palme((-26+k*22,-1,33+k%2*4),12,1.8,k*70,1.5)
        for sg in(-1,1): G.tube((sg*1.62,3.2,5.03),(sg*7,3.2,5.03),PK);G.tube((sg*1.62,2.95,5.03),(sg*7,2.95,5.03),CY)
        G.tube((7.03,3.75,-1.8),(7.03,3.75,4.9),PK)
        G.pop()
def deco_usine(m):
    for s in(1,-1):
        G.push(yaw=0 if s>0 else 180)
        # guirlandes de fete foraine tendues entre des mats
        for a,b in((P(-22,7.4,22),P(-9,6.6,9)),(P(22,7.4,22),P(9,6.6,9)),(P(-9,6.6,9),P(9,6.6,9)),(P(-22,7.4,3),P(-9,6.6,9))):
            n=int(np.linalg.norm(b-a)/1.1)
            for i in range(n):
                t0,t1=i/n,(i+1)/n;f=lambda t:a+(b-a)*t-Y*4*1.1*t*(1-t);G.rod('lisse',f(t0),f(t1),.012,n=4,tint=(.08,.06,.08),caps=False);G.ball('neon',f((t0+t1)/2)-Y*.08,.085,[YE,PK,CY,OR][i%4],3.2,n=8)
        for x in(-9,9): G.rod('planches',(x,0,9),(x,6.7,9),.11,.08,n=8,tint=(.7,.5,.42))
        for x in(-7.9,7.9):
            for z in(2.2,5,7.8): G.rod('planches',(x,0,z),(x,.0+.02,z),.08,n=6)
        # montagnes russes derriere les murs
        for k in range(60):
            f=lambda t:P(-52+104*t,15+7*math.sin(t*13)+3*math.sin(t*31),34+5*math.sin(t*9));a,b=f(k/60),f((k+1)/60)
            for dz in(-.7,.7): G.rod('vernis',a+P(0,0,dz),b+P(0,0,dz),.16,n=6,tint=PK if s>0 else CY,caps=False,st=99)
            G.rod('neon',a-Y*.3,b-Y*.3,.09,n=5,tint=YE,e=1.6,caps=False,st=99)
            if k%4==0:
                for dz in(-2,2): G.rod('planches',a+P(0,-.2,0),P(a[0],-6,a[2]+dz),.18,n=6,tint=(.55,.42,.40),st=99)
        for q in(P(-13.6,0,9.6),P(13.6,0,14.5)): palme(q+P(0,0,0),0.01,0,0,.01) if 0 else None
        G.pop()
    # cone du volcan
    n=36;V=[];N=[];U=[];I=[]
    for j in range(9):
        t=j/8;r=46*(1-t)**1.5+7
        for i in range(n+1): a=2*math.pi*i/n;q=1+.10*math.sin(a*7+j)+.06*math.sin(a*13);V.append((r*q*math.cos(a),-14+62*t,-120+r*q*math.sin(a)));N.append((math.cos(a),.6,math.sin(a)));U.append((i/n*14,t*7))
    for j in range(8):
        for i in range(n): q=j*(n+1)+i;I+=[q,q+n+2,q+1,q,q+n+1,q+n+2]
    I=np.array(I).reshape(-1,3);V=np.array(V);f=np.cross(V[I[0,1]]-V[I[0,0]],V[I[0,2]]-V[I[0,0]])@np.array(N[0]);G.add('roche',V,N,U,I[:,::-1] if f>0 else I,(.62,.48,.50));G.rod('neon',(0,47,-120),(0,48.4,-120),7.2,6.6,n=24,tint=OR,e=3)
    for a in(.9,1.5,2.2):
        for j in range(7): t,t2=j/8,(j+1)/8;R=lambda t:(46*(1-t)**1.5+7)*1.05;G.rod('neon',(R(t2)*math.cos(a+.05*math.sin(j)),-14+62*t2,-120+R(t2)*math.sin(a)),(R(t)*math.cos(a),-14+62*t,-120+R(t)*math.sin(a)),1.1,1.5,n=6,tint=OR,e=2.2,caps=False,st=99)
def deco_frigo(m):
    for s in(1,-1):
        G.push(yaw=0 if s>0 else 180)
        for x in(-15,-5,5,15): G.box('tole',(x,9.4,10),(.14,.22,20),(.75,.84,.92),bev=.02);[G.quad('neon',(x-.5,8.9,z),(1.0,0,0),(0,0,2.4),(.86,.97,1),1.7) for z in(1,9,17,25)];[G.box('lisse',(x,8.98,z+1.2),(.56,.06,1.26),(.9,.93,.96)) for z in(1,9,17,25)]
        for z in(4,14,24): G.box('tole',(0,9.75,z),(21,.16,.14),(.75,.84,.92))
        for x in(-17.6,-9.2,9.2,17.6): G.quad('lisse',(x,.012,1),(0,0,26),(.14,0,0),YE,0,1.5)
        for i in range(26): x=-20.6+G.rng.uniform(0,41);G.rod('glace',(x,9.2,30.86),(x,9.2-G.rng.uniform(.3,1.1),30.86),.09,.008,n=6)
        G.pop()
def deco_plume(m):
    for s in(1,-1):
        G.push(yaw=0 if s>0 else 180);c=T0 if s>0 else T1
        for y,r in((-1.1,1.0),(-2.4,.8)): pass
        G.rod('tole',(0,-4,34),(0,-13,34),3.6,1.2,n=20,tint=hx('9a92d8'));G.rod('neon',(0,-13,34),(0,-13.5,34),1.1,.6,n=16,tint=CY,e=3)
        for x in(-12.0,12.0):
            for z in(26,34,42): G.box('tole',(x*1.02,-.5,z),(.2,.34,1.2),hx('9a92d8'),bev=.06)
        # piste de danse lumineuse
        for i in range(6):
            for j in range(4):
                if (i+j)%2==0: G.quad('neon',(-3+i*1.0+.05,.012,25.9+j*1.0),(0,0,.9),(.9,0,0),[PK,CY,VI,YE][(i*2+j)%4],.55)
        # boule a facettes geante et antennes
        G.rod('lisse',(-10.5,0,42.4),(-10.5,6.5,42.4),.09,n=8,tint=WH);G.torus('neon',(-10.5,6.9,42.4),.5,.05,'z',CY,2.4,n=24)
        G.box('lisse',(0,4.2,43.75),(3.2,.95,.14),(.05,.045,.09),bev=.05);[G.rod('lisse',(x,1.1,43.75),(x,3.3,43.75),.08,n=8) for x in(-2.4,2.4)];G.pic('plume',(3.0,3.45,43.60),(-6.0,0,0),(0,1.5,0),2.1)
        G.box('panneau',(40,6,-26),(14,.4,5),(.5,.5,.8));G.box('panneau',(40,6,26),(14,.4,5),(.5,.5,.8))
        G.pop()
    G.rod('tole',(0,-1,0),(0,-11,0),3.2,1.0,n=20,tint=hx('9a92d8'))
    for sg in(-1,1): G.torus('neon',(0,5,sg*3.04),1.35,.06,'z',PK,2.6);G.torus('neon',(sg*3.04,5,0),1.35,.06,'x',CY,2.6)
    G.ball('facettes',(0,15,0),1.7,n=30);G.rod('lisse',(0,16.6,0),(0,30,0),.05,n=6,st=99)
    for k in range(4): a=k*math.pi/2+.78;G.rod('tole',(math.cos(a)*30,-20,math.sin(a)*30),(0,30,0),.14,n=6,tint=hx('9a92d8'),st=99)
def cabanon(x0,x1,y0,y1,z0,z1):
    """finitions d'un edicule de toit : couvertine, soubassement"""
    cx,cz,hx_,hz=(x0+x1)/2,(z0+z1)/2,(x1-x0)/2,(z1-z0)/2
    for y,hh,e,t in((y1-.10,.10,.09,(.62,.64,.76)),(y0+.12,.12,.04,(.40,.41,.50))):
        for sg in(-1,1): G.box('beton',(cx,y,cz+sg*(hz+e/2)),(hx_+e,hh,e/2),t);G.box('beton',(cx+sg*(hx_+e/2),y,cz),(e/2,hh,hz),t)
def grille(x,y,w,h):
    G.box('tole',(x,y,.03),(w/2,h/2,.03),(.42,.44,.54));G.box('lisse',(x,y,.062),(w/2-.06,h/2-.06,.004),(.05,.05,.08));n=int(h/.13)
    for i in range(n): G.box('tole',(x,y-h/2+.06+(h-.12)*(i+.5)/n,.078),(w/2-.07,.022,.016),(.55,.57,.68))
def porte(x,y):
    G.box('tole',(x,y+1.0,.03),(.56,1.04,.03),(.42,.44,.54));G.box('lisse',(x,y+.98,.065),(.48,.97,.012),(.16,.17,.30));G.ball('chrome',(x+.36,y+.98,.11),.045,n=8);G.box('lisse',(x,y+2.22,.09),(.22,.07,.09),(.08,.08,.12));G.box('neon',(x,y+2.14,.10),(.18,.012,.06),YE,2.2)
def deco_toits(m):
    for s in(1,-1):
        G.push(yaw=0 if s>0 else 180);c=T0 if s>0 else T1
        G.box('lisse',(0,5.2,45.2),(5.2,1.42,.16),(.05,.045,.09),bev=.05);[G.rod('tole',(x,0,45.65),(x,6.4,45.65),.09,n=6,tint=(.4,.42,.5)) for x in(-4.6,0,4.6)];G.pic('hotel',(5.0,3.98,45.03),(-10,0,0),(0,2.5,0),2.3)
        # chateau d'eau
        G.push((20.6,3,-7.9) if 0 else (30,-4,38));[G.rod('planches',(1.5*math.cos(a),0,1.5*math.sin(a)),(1.2*math.cos(a),7,1.2*math.sin(a)),.13,n=6,tint=(.5,.4,.38)) for a in(.8,2.4,3.9,5.5)];G.rod('planches',(0,7,0),(0,10.6,0),1.9,n=24,tint=(.75,.55,.45));G.rod('tole',(0,10.6,0),(0,12.2,0),2.05,.05,n=24,tint=(.6,.62,.72));G.pop()
        G.box('immeuble',(30,-34,38),(6,30,6),bev=0,st=6,tm='beton')
        for x in(9.5,22.5): G.rod('tole',(x,3,-9.4),(x,3.0+.02,-9.4),.02,n=5)
        G.box('lisse',(16,7.6,-1.86) if 0 else (16,4.5,2.03),(1.55,.46,.03),(.05,.045,.09));G.pic('disques',(14.55,4.14,2.07),(2.9,0,0),(0,.72,0),2.)
        G.tube((-3.9,2.45,33.97),(3.9,2.45,33.97),PK);G.pic('fluo',(1.6,1.2,33.985),(-3.2,0,0),(0,.8,0),2.);G.box('lisse',(-2.7,1.0,33.98),(.48,1.0,.03),(.2,.2,.28));
        cabanon(-4,4,0,2.6,34,38);cabanon(14,18,3,6,-2,2)
        G.push((0,0,38));grille(-2.3,1.35,1.5,1.0);grille(2.3,1.35,1.5,1.0);G.pop()
        for yw,q in((90,4),(-90,-4)): G.push((q,0,36),yw);grille(0,1.3,1.6,1.1);G.pop()
        G.push((16,3,-2),180);porte(0,.0);G.pop()
        for yw,q in((90,18),(-90,14)): G.push((q,3,0),yw);grille(-.9,1.6,1.2,1.2);G.rod('tole',(1.2,.24,.09),(1.2,2.8,.09),.05,n=8,tint=(.5,.52,.62));G.pop()
        for sg in(-1,1): G.tube((-7.9,2.62,sg*1.64),(7.9,2.62,sg*1.64),CY) if s>0 else None
        G.pop()
def deco_skate(m):
    for s in(1,-1):
        G.push(yaw=0 if s>0 else 180);c=T0 if s>0 else T1
        # bordures chromees, lignes peintes
        G.rod('chrome',(-9.9,2.8,22),(9.9,2.8,22),.05,n=8,st=1);G.rod('chrome',(-4,1.6,3),(4,1.6,3),.05,n=8,st=1);G.rod('chrome',(15.5,2.4,-6.9),(15.5,2.4,6.9),.05,n=8,st=1)
        for r in(3.4,3.0): n=40;[G.quad('lisse',(-14.5+r*math.cos(a),.012,14+r*math.sin(a)),(.10*math.cos(a),0,.10*math.sin(a)),(r*2*math.pi/n*math.sin(a)*1.02,0,-r*2*math.pi/n*math.cos(a)*1.02),PK if r>3.2 else YE) for a in np.arange(n)*2*math.pi/n]
        G.push((0,0,22),180);G.pic('mur1',(-1.9,.25,.02),(3.8,0,0),(0,2.2,0)) if 0 else None;G.pop()
        G.push((15.5,0,0),-90);G.pic('mur0',(-6.4,.25,.012),(12.8,0,0),(0,1.95,0));G.pop()
        for x in(-20.2,20.2): G.rod('tole',(x,0,28.3),(x,10.5,28.3),.12,n=8,tint=(.5,.52,.6));G.box('lisse',(x,10.6,28.1),(1.1,.42,.18),(.2,.2,.26),bev=.05);G.quad('neon',(x+.95,10.28,27.91),(-1.9,0,0),(0,.64,0),(1,.95,.85),1.8)
        for k in range(4): palme((-30+k*19,-1,34+k%2*5),12+k%3*2,1.6,k*80,1.5)
        G.pop()
def ville(k):
    g=np.random.default_rng(k)
    for r0,r1,n in((58,80,26),(95,140,30)):
        for i in range(n):
            a=i/n*2*math.pi+g.uniform(-.05,.05);d=g.uniform(r0,r1)*(1.25 if k==1 else 1);h=g.uniform(18,46) if r0<90 else g.uniform(34,80);w=g.uniform(6,11);b=-60 if k==2 else -2;h=h if k!=2 else h+34;x,z=d*math.cos(a),d*math.sin(a)*1.15;G.box('immeuble',(x,b+h/2,z),(w,h/2,w*.8),(1.2,1.1,1.4),st=14,tm='beton',tt=(.2,.18,.3),skip='y-')
            t=b+h
            if i%2: G.rod('tole',(x,t,z),(x,t+g.uniform(5,12),z),.22,.05,n=5,tint=(.4,.4,.5),st=99);G.ball('neon',(x,t+5,z),.3,hx('ff3040'),2.5,n=6)
            if i%4==0:
                nm=['disco','fluo','hotel','video','arcade','roller'][int(g.integers(6))];yw=math.degrees(math.atan2(-x,-z));G.push((x-math.sin(math.radians(yw+180))*-0,t+1.9,z),yw);G.box('lisse',(0,0,0),(5.4,1.5,.2),(.05,.045,.09));G.pic(nm,(-5.2,-1.3,.22),(10.4,0,0),(0,2.6,0),2.2);G.pop()
            for q in(1,-1):
                if i%3==0: G.tube((x-w,t+.1,z+q*w*.8),(x+w,t+.1,z+q*w*.8),[PK,CY,VI][i//3%3],2.5,.09)
# ================= lumiere
@numba.njit(parallel=True,fastmath=True,cache=True)
def bake(V,N,BP,BR,BH,BC,EP,EN,EC,dirs,top,hor,gnd,sky,amb,mini=np.zeros(3)):
    n=len(V);out=np.zeros((n,3));nb=len(BP);ne=len(EP);nd=len(dirs)
    for q in numba.prange(n):
        nx,ny,nz=N[q,0],N[q,1],N[q,2];ox=V[q,0]+nx*.03;oy=V[q,1]+ny*.03;oz=V[q,2]+nz*.03;r=g=b=0.;ws=0.;D=V[q,0]**2+V[q,2]**2
        far=D>50**2*1.8
        for k in range(nd):
            dx,dy,dz=dirs[k,0],dirs[k,1],dirs[k,2];c=dx*nx+dy*ny+dz*nz
            if c<=.02: continue
            ws+=c;tb=1e9;ib=-1
            if not far:
                for i in range(nb):
                    t0=-1e18;t1=1e18
                    for a in range(3):
                        lo=(ox-BP[i,0])*BR[i,0,a]+(oy-BP[i,1])*BR[i,1,a]+(oz-BP[i,2])*BR[i,2,a];ld=dx*BR[i,0,a]+dy*BR[i,1,a]+dz*BR[i,2,a]
                        if abs(ld)<1e-9: ld=1e-9
                        u=(-BH[i,a]-lo)/ld;v=(BH[i,a]-lo)/ld
                        if u>v:u,v=v,u
                        if u>t0:t0=u
                        if v<t1:t1=v
                    if t1>=t0 and t0>-.004 and t0<tb: tb=max(t0,0.);ib=i
            if ib>=0:
                f=c*(.10+.55*min(tb/9.,1.))*amb*.55;r+=f*BC[ib,0];g+=f*BC[ib,1];b+=f*BC[ib,2]
            else:
                if dy>0: m=min(1.,dy*1.5);r+=c*(hor[0]*(1-m)+top[0]*m)*sky;g+=c*(hor[1]*(1-m)+top[1]*m)*sky;b+=c*(hor[2]*(1-m)+top[2]*m)*sky
                else: r+=c*gnd[0]*sky*.6;g+=c*gnd[1]*sky*.6;b+=c*gnd[2]*sky*.6
        if ws>0:r/=ws;g/=ws;b/=ws
        for k in range(ne):
            dx=EP[k,0]-ox;dy=EP[k,1]-oy;dz=EP[k,2]-oz;d2=dx*dx+dy*dy+dz*dz
            if d2>400.: continue
            d=math.sqrt(d2)+1e-6;c=(dx*nx+dy*ny+dz*nz)/d
            if c<=0: continue
            e2=EN[k,0]**2+EN[k,1]**2+EN[k,2]**2;ce=1. if e2<.1 else max(0.,-(dx*EN[k,0]+dy*EN[k,1]+dz*EN[k,2])/d)*2.
            w=c*ce/(d2+.22)*.318
            if w*(EC[k,0]+EC[k,1]+EC[k,2])<.0012: continue
            sh=False;ux,uy,uz=dx/d,dy/d,dz/d
            for i in range(nb):
                t0=-1e18;t1=1e18
                for a in range(3):
                    lo=(ox-BP[i,0])*BR[i,0,a]+(oy-BP[i,1])*BR[i,1,a]+(oz-BP[i,2])*BR[i,2,a];ld=ux*BR[i,0,a]+uy*BR[i,1,a]+uz*BR[i,2,a]
                    if abs(ld)<1e-9: ld=1e-9
                    u=(-BH[i,a]-lo)/ld;v=(BH[i,a]-lo)/ld
                    if u>v:u,v=v,u
                    if u>t0:t0=u
                    if v<t1:t1=v
                if t1>=t0 and t0>-.004 and t0<d-.16: sh=True;break
            if not sh: r+=w*EC[k,0];g+=w*EC[k,1];b+=w*EC[k,2]
        out[q,0]=r+mini[0];out[q,1]=g+mini[1];out[q,2]=b+mini[2]
    return out
def sphere(n):
    i=np.arange(n)+.5;p=np.arccos(1-2*i/n);t=math.pi*(1+5**.5)*i;return np.stack([np.cos(t)*np.sin(p),np.cos(p),np.sin(t)*np.sin(p)],1)
def build(f):
    global G
    m=f();GM.prep(m);G=Geo();k=m.key;th=THEME[k];ev=ENV[k];bc=[]
    for bi,b in enumerate(m.boxes):
        c=b['c'];s=b['s'];p=b['p'];hh=P(*s)/2;G.rng=np.random.default_rng(bi+7)
        R=m.R[bi];col=(.5,.5,.5)
        if c.startswith('p:'):
            G.push((p[0],p[1]-hh[1],p[2]),180 if p[2]<0 else 0);n=c[2:];a={}
            pal=[PK,CY,YE,OR,VI];kw={'cabine':dict(c=([PK,CY,OR][bi//2%3],WH)),'comptoir':dict(c=[PK,CY][bi//2%2]),'conteneur':dict(c=[PK,CY][bi%2]),'voiture':dict(c=[hx('e0287a'),hx('2a6cf0')][bi%2]),'van':dict(c=[hx('18b4c0'),hx('ff8a3c')][bi%2])}.get(n,{})
            PROP[n](s[0],s[2],s[1],**kw);G.pop();col=(.5,.35,.45)
        elif c in('t0','t1'):
            t=int(c[1]);col=[T0,T1][t]
            if s[1]<=1.45 and min(s[0],s[2])<=1.0: barriere(b,t)
            elif s[1]>1.2 and min(s[0],s[2])<1.2 and p[1]>3:
                G.box('vernis',p,hh,[T0,T1][t],bev=.05);[G.tube((p[0]-hh[0]+.2,p[1]+y,p[2]+sz*(hh[2]+.02)),(p[0]+hh[0]-.2,p[1]+y,p[2]+sz*(hh[2]+.02)),PK) for y in(-hh[1]*.6,hh[1]*.6) for sz in(1,-1)]
            else: auvent(b,[T0,T1][t])
        elif b['r']!=[0,0]:
            mt,ti=th['metal'] if c=='metal' else (th.get('ttop',th['trim']) if c=='trim' else th['floor'])
            if k=='marche': mt,ti='strie',(1,1,1.1)
            G.push(p,R=R);G.box(mt,(0,0,0),hh,ti,bev=.02,st=.8)
            for sx in(1,-1): G.box('chrome',(sx*(hh[0]-.035),hh[1]+.012,0),(.035,.016,hh[2]-.02));G.tube((sx*(hh[0]+.018),hh[1]-.10,-hh[2]+.05),(sx*(hh[0]+.018),hh[1]-.10,hh[2]-.05),th['n1'],2.2)
            nb=int(s[2]/1.1)
            for i in range(nb): G.box('lisse',(0,hh[1]+.006,-hh[2]+s[2]*(i+.5)/nb),(hh[0]-.10,.007,.035),(.95,.85,.3) if k in('relais','marche','toits','plume') else (.35,.28,.30))
            G.pop();col=ti
        else:
            mt,ti=th[c];top=dict(floor=None,wall=th.get('wtop'),trim=th.get('ttop'),metal=None)[c];sd=th.get('fside') if c=='floor' else None
            big=s[1]>5 and min(s[0],s[2])<1.1
            if mt=='immeuble' : G.box(mt,p,hh,ti,st=5,tm='beton',sc=16)
            else:
                m0,t0_=(sd or (mt,ti));G.box(m0,p,hh,t0_,bev=.0 if s[1]<.3 else .035,st=.62 if c=='floor' and hh[1]<=1 else .85,tm=top[0] if top else (mt if sd else None),tt=top[1] if top else (ti if sd else None))
            col=np.minimum(np.array(ti)*{'damier':.45,'bitume':.18,'moquette':.12,'roche':.35,'immeuble':.1}.get(mt,.6),1)
            if big and p[1]>0 and c in('wall','trim'): panneau_mur(m,b,th,bi)
            elif k=='marche' and c=='wall' and s[1]==5: 
                for sg in(1,-1):
                    G.push((p[0],0,p[2]+sg*hh[2]),0 if sg>0 else 180);L=s[0];G.box('lisse',(0,.13,.02),(L/2-.03,.13,.03),th['pl'],bev=.01);G.tube((-L/2+.2,3.35,.05),(L/2-.2,3.35,.05),PK if sg>0 else CY)
                    if L>9: 
                        for x in(-6.4,6.4): q=1.9;G.box('lisse',(x,1.95,.02),(q+.08,1.03,.025),(.93,.89,.95),bev=.01);G.pic('mur1' if x*sg>0 else 'mur0',(x-q,1.0,.048),(2*q,0,0),(0,1.9,0))
                        for j in range(4): x=-2.55+j*1.7;G.box('lisse',(x,1.95,.025),(.60,.90,.025),(.08,.07,.12));G.pic(f'aff{(j+bi+(sg>0)*3)%8}',(x-.55,1.12,.052),(1.1,0,0),(0,1.65,0),.12)
                    else:
                        q=min(1.9,L*.38);G.box('lisse',(0,1.95,.02),(q+.08,1.03,.025),(.93,.89,.95),bev=.01);G.pic('mur2',(-q,1.0,.048),(2*q,0,0),(0,1.9,0))
                    G.pop()
            elif c in('floor','metal') and p[1]+hh[1]>-.1 and k in('quai','plume','toits') or c=='metal' or (c=='wall' and k in('quai','plume') and s[1]<4.2):
                y=p[1]+hh[1]-min(.14,s[1]/2);cc=th['n1'] if c!='metal' else th['n2']
                for ax,L in((0,s[0]),(2,s[2])):
                    for sg in(1,-1): a=P(*p);a[1]=y;a[2-ax]+=sg*(hh[2-ax]+.02);d=np.zeros(3);d[ax]=L/2-.05;G.tube(a-d,a+d,cc,2.2)
            if k=='quai' and c=='wall' and s[1]==4:
                for sg in((-1,) if p[2]>0 else (1,)):
                    G.push((0,0,p[2]+sg*hh[2]),180 if sg<0 else 0)
                    for i,nn in enumerate(['glaces','flamingo','arcade','disques']): G.push((-7.6+i*5.05,0,0));boutique(4.9,nn,i+3,[PK,OR,CY,VI][i],3.3);G.pop()
                    G.pop()
            if k=='bocal' and c=='trim':
                sg=-1 if p[2]>0 else 1;z=p[2]+sg*(hh[2]+.004);G.push((0,0,z),180 if sg<0 else 0)
                for x in(-11.5,-6,0,6): G.pic('mur1' if x%4 else 'mur0',(x-2.2,.9,.0),(4.4,0,0),(0,1.9,0))
                G.tube((-15,3.55,.03),(21.5,3.55,.03),CY);G.pop()
        bc.append(np.clip(np.array(col,float),0,1.2))
    globals()['deco_'+k](m)
    if ev.get('ville'): ville(ev['ville'])
    if ev.get('mer'): pass
    # cuisson
    E=[e for e in G.em if np.linalg.norm(e[0])<95];EP=np.array([e[0] for e in E]) if E else np.zeros((0,3));EN=np.array([e[1] for e in E]).reshape(-1,3);EC=np.array([e[2] for e in E]).reshape(-1,3)*6.2
    if m.env.get('lava'):
        q=[(x,z) for x in(-5.5,-2.5,2.5,5.5) for z in(-6,-2,2,6)];EP=np.vstack([EP,[(x,m.env['lava']+.3,z) for x,z in q]]);EN=np.vstack([EN,[(0,1.,0)]*16]);EC=np.vstack([EC,[lin(hx('ff6a1a'))*60]*16])
    dirs=sphere(110);nm=[];tot=0
    L_=lambda c:(lambda v:v*.62+v.mean()*.38)(lin(hx(c)));buf=b''
    for mt,B in G.d.items():
        V=np.concatenate(B['p']);N=np.concatenate(B['n']);U=np.concatenate(B['u']);C=np.concatenate(B['c']);I=np.concatenate(B['i']).astype('<i4')
        Lb=bake(V,N,m.P,m.R,m.H,np.array(bc),EP,EN,EC,dirs,L_(ev['top'])*1.25+.03,L_(ev['hor']),L_(ev['gnd']),ev['sky']*1.25,ev['sky']*.9+.12+ev['energy']*.62,L_(ev['hor'])*ev.get('mini',.05)+ev.get('mini',.05)*.35) if mt!='neon' else np.ones((len(V),3))
        buf+=struct.pack('<i',len(mt))+mt.encode()+struct.pack('<2i',len(V),I.size)+V.astype('<f4').tobytes()+N.astype('<f4').tobytes()+U.astype('<f4').tobytes()+(np.clip(C,0,1.6)/1.6*255).astype('u1').tobytes()+Lb.astype('<f4').tobytes()+I.tobytes();tot+=I.size//3
    open(f'{RAW}/map_{k}.bin','wb').write(struct.pack('<i',len(G.d))+buf)
    # quelques vraies lampes pour eclairer les personnages : les enseignes les plus fortes, bien reparties
    pick=[];o=np.argsort(-EC.sum(1)) if len(EC) else []
    for i in o:
        if abs(EP[i][0])<30 and abs(EP[i][2])<62 and all(np.linalg.norm(EP[i]-q[0])>9 for q in pick): pick.append((EP[i],EC[i]))
        if len(pick)>=14: break
    j=os.path.join(GM.ROOT,k+'.json');J=json.load(open(j));J['name']=m.name;e={q:v for q,v in m.env.items() if q in('grav','fric','kill','lava','desc')};e.update(ev);e['n1']='%02x%02x%02x'%tuple(int(v*255) for v in th['n1']);J['env']=e;J['lampes']=[[*[round(float(v),2) for v in a],*[round(float(v),3) for v in c/ max(c.max(),1e-6)]] for a,c in pick];json.dump(J,open(j,'w'),ensure_ascii=False)
    print(k,'triangles',tot,'lumieres',len(EP),'materiaux',list(G.d),flush=True)
def menu():
    """terrasse du menu"""
    global G
    m=GM.Map('menu','',GM.E(kill=-50));m.box(-9,9,-.6,0,-7,4,'floor',False);m.box(-6.4,-3.6,0,1.95,-5.2,-4.2,'x',False);m.box(3.3,5.9,0,2.0,-5.4,-4.3,'x',False);GM.prep(m);G=Geo();ev=dict(ENV['quai'],sky=1.0)
    G.box('damier',(0,-.3,-1.5),(9,.3,5.5),st=.35,bev=.03,tm='damier');[G.tube((-9,-.14+y,4.03),(9,-.14+y,4.03),c) for y,c in((0,PK),(-.16,CY))];[G.tube((-9,-.14+y,-7.03),(9,-.14+y,-7.03),c) for y,c in((0,PK),(-.16,CY))]
    G.push((-5,0,-4.7));arcade(2.8,1.0,1.95);G.pop();G.push((4.6,0,-4.85));enceinte(2.6,1.1,2.0);G.pop()
    for x,z,h in((-8,-6,5.4),(7.9,-6.2,6.2),(8.3,1.2,4.4)): palme((x,0,z),h,.6,40*x,.95)
    for x in np.arange(-8.4,8.5,1.4): G.rod('chrome',(x,0,-6.7),(x,1.0,-6.7),.03,n=8)
    G.rod('chrome',(-8.6,1.0,-6.7),(8.6,1.0,-6.7),.045,n=8)
    G.rod('terrazzo',(1.55,0,0),(1.55,.16,0),1.15,1.08,n=48,st=.2);G.torus('neon',(1.55,.10,0),1.17,.035,'y',PK,2.4,n=64);G.torus('neon',(1.55,.03,0),1.22,.025,'y',CY,2.2,n=64)
    for i in range(26):
        x=-150+i*12+G.rng.uniform(-3,3);w=G.rng.uniform(4,7);h=G.rng.uniform(16,52);z=-150-G.rng.uniform(0,40);G.box('immeuble',(x,-30+h/2,z),(w,h/2,w),(1.1,.9,1.3),st=30,tm='beton',tt=(.2,.15,.3))
    E=G.em;EP=np.array([e[0] for e in E]);EN=np.array([e[1] for e in E]);EC=np.array([e[2] for e in E])*6.2;L_=lambda c:(lambda v:v*.62+v.mean()*.38)(lin(hx(c)));buf=b''
    for mt,B in G.d.items():
        V=np.concatenate(B['p']);N=np.concatenate(B['n']);U=np.concatenate(B['u']);C=np.concatenate(B['c']);I=np.concatenate(B['i']).astype('<i4');Lb=bake(V,N,m.P,m.R,m.H,np.full((len(m.P),3),.4),EP,EN,EC,sphere(110),L_(ev['top'])*1.25+.03,L_(ev['hor']),L_(ev['gnd']),1.0,.9)
        buf+=struct.pack('<i',len(mt))+mt.encode()+struct.pack('<2i',len(V),I.size)+V.astype('<f4').tobytes()+N.astype('<f4').tobytes()+U.astype('<f4').tobytes()+(np.clip(C,0,1.6)/1.6*255).astype('u1').tobytes()+Lb.astype('<f4').tobytes()+I.tobytes()
    open(f'{RAW}/map_menu.bin','wb').write(struct.pack('<i',len(G.d))+buf);print('menu')
if __name__=='__main__':
    if len(sys.argv)<2 or 'menu' in sys.argv[1:]: menu()
    for f in GM.ALL:
        if len(sys.argv)<2 or f.__name__ in sys.argv[1:]: build(f)
