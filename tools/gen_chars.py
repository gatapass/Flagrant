"""Sculpte personnages, coiffures et armes (volumes implicites -> maillages .bin). Tout est original."""
import numpy as np, struct, os, sys, json, math
from skimage.measure import marching_cubes
from concurrent.futures import ProcessPoolExecutor
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'raw')
V=lambda *a:np.array(a,np.float32)
# ---- masques de couleur : 0 equipe,1 accent,2 peau,3 blanc,4 lumiere,5 noir brillant,6 cheveux,7 base (sombre)
TEAM,ACC,SKIN,WHITE,GLOW,BLACK,HAIR,BASE=range(8)
def ln(p): return np.sqrt((p*p).sum(-1))
def cone(p,a,b,ra,rb):
    ba=b-a;t=np.clip(((p-a)@ba)/(ba@ba),0,1);return ln(p-a-t[...,None]*ba)-(ra+(rb-ra)*t)
def ell(p,c,r):
    q=(p-c)/r;k=ln(q);return (k-1)*min(r) if np.ndim(r)==0 else k*(k-1)/np.maximum(ln((p-c)/(r*r)),1e-6)
def rbox(p,c,h,r,R=None):
    q=p-c
    if R is not None:q=q@R
    q=abs(q)-(np.asarray(h)-r);return ln(np.maximum(q,0))+np.minimum(q.max(-1),0)-r
def cyl(p,c,ax,r,h,rd=.004):
    q=p-c;y=q@ax;d=np.sqrt(np.maximum((q*q).sum(-1)-y*y,0));a=d-r+rd;b=abs(y)-h+rd
    return np.sqrt(np.maximum(a,0)**2+np.maximum(b,0)**2)+np.minimum(np.maximum(a,b),0)-rd
def tor(p,c,ax,R,r):
    q=p-c;y=q@ax;d=np.sqrt(np.maximum((q*q).sum(-1)-y*y,0))-R;return np.sqrt(d*d+y*y)-r
def su(a,b,k):
    h=np.clip(.5+.5*(b-a)/k,0,1);return b+(a-b)*h-k*h*(1-h)
def ss(a,b,k): return -su(-a,b,k)
def rot(ax,deg):
    a=math.radians(deg);c,s=math.cos(a),math.sin(a)
    return np.array({'x':[[1,0,0],[0,c,-s],[0,s,c]],'y':[[c,0,s],[0,1,0],[-s,0,c]],'z':[[c,-s,0],[s,c,0],[0,0,1]]}[ax],np.float32)
def noise(p,f):
    q=p*f;return (np.sin(q[...,0]*1.7+np.sin(q[...,1]*1.3+q[...,2]))+np.sin(q[...,1]*1.9+np.sin(q[...,2]*1.6+q[...,0]*.7))+np.sin(q[...,2]*1.8+np.sin(q[...,0]*1.2-q[...,1]*1.1)))/3
X=V(1,0,0);Y=V(0,1,0);Z=V(0,0,1)
LIP=8
def expand(E):
    """(sdf, couche[, decoupes]) -> pieces [(sdf decoupe, couche, sdf d'origine)] : chaque piece a son propre maillage, donc des bords nets"""
    out=[]
    for e in E:
        d=e[0];r=d
        for z,sl in (e[2] if len(e)>2 else []): out.append((np.maximum(r,z),sl,d));r=np.maximum(r,-z)
        out.append((r,e[1],d))
    return out
def mesh(layers,lo,hi,h,skin=None,joints=()):
    lo=np.array(lo);n=np.ceil((np.array(hi)-lo)/h).astype(int)+1
    ax=[(lo[i]+h*np.arange(n[i])).astype(np.float32) for i in range(3)]
    g=np.stack(np.meshgrid(*ax,indexing='ij'),-1);P=[(a.astype(np.float32),b) for a,b,_ in expand(layers(g))];del g
    allf=lambda p:np.stack([e[0] for e in layers(p)])
    res=[]
    for k,(F,slot) in enumerate(P):
        if F.min()>=-1e-5: continue
        v,f,_,_=marching_cubes(F,0,allow_degenerate=False);v=(v*h+lo).astype(np.float32);bf=lambda p:expand(layers(p))[k][2]
        grad=lambda p,e:np.stack([bf(p+e*a)-bf(p-e*a) for a in(X,Y,Z)],-1)/(2*e)
        cf=lambda p:expand(layers(p))[k][0]
        for _ in range(2):
            G=np.stack([cf(v+h*.2*a)-cf(v-h*.2*a) for a in(X,Y,Z)],-1)/(h*.4);v=v-np.clip(cf(v),-h*.6,h*.6)[:,None]*G/np.maximum((G*G).sum(-1),.3)[:,None]
        on=abs(bf(v))<h*.35                            # sinon : tranche de decoupe, cachee
        N=grad(v,h*.3);N/=np.maximum(ln(N),1e-6)[:,None]
        fn=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]);G=np.stack([cf(v+h*.3*a)-cf(v-h*.3*a) for a in(X,Y,Z)],-1);bad=(fn*(G[f[:,0]]+G[f[:,1]]+G[f[:,2]])).sum(-1)<0
        f=f.copy();f[~bad]=f[~bad][:,::-1]
        # retire ce qui est enfoui sous une autre piece, ou les tranches internes
        A=allf(v);oth=A.min(0);hid=oth>-h*1.1
        for c,rr in joints: hid|=ln(v-c)<rr       # autour des articulations on garde tout : ca se decouvre en bougeant
        keep=(ln(fn)>1e-10)&hid[f].any(1)&on[f].any(1);f=f[keep]
        if len(f)==0: continue
        u,inv=np.unique(f,return_inverse=True);v=v[u];N=N[u];f=inv.reshape(-1,3)
        ao=np.ones(len(v))
        for q in(.012,.03,.06,.11): ao-=np.maximum(0,q-allf(v+N*q).min(0))/q*.13
        ao=np.clip(ao,.5,1)
        for c,rr in joints: ao=np.maximum(ao,.93-.43*np.clip((ln(v-c)-rr*.6)/(rr*.7),0,1))
        W=np.zeros((len(v),8),np.float32);W[:,SKIN if slot==LIP else slot]=1
        if slot==LIP: ao=ao*.62
        B,BW=skin(v) if skin else (np.zeros((len(v),4),np.int32),np.tile(np.array([1,0,0,0],np.float32),(len(v),1)))
        res.append((v,N,W,ao.astype(np.float32),B,BW,f))
    return merge(res)
def skinmesh(layers,lo,hi,h,skin,joints=()):
    """une seule peau continue, coupee au ras des coutures : aucune couche dessous, donc rien ne perce quand ca plie"""
    lo=np.array(lo);n=np.ceil((np.array(hi)-lo)/h).astype(int)+1
    ax=[(lo[i]+h*np.arange(n[i])).astype(np.float32) for i in range(3)]
    g=np.stack(np.meshgrid(*ax,indexing='ij'),-1);E0=layers(g);F=E0[0][0].copy()
    for e in E0[1:]: F=np.minimum(F,e[0])
    del g,E0
    A=lambda p:np.stack([a for a,_,_ in expand(layers(p))]);al=lambda p:np.stack([e[0] for e in layers(p)]).min(0);lab=lambda p:A(p).argmin(0)
    slots=np.array([b for _,b,_ in expand(layers(np.zeros((1,3),np.float32)))])
    v,f,_,_=marching_cubes(F.astype(np.float32),0,allow_degenerate=False);v=(v*h+lo).astype(np.float32)
    def proj(v,m,it=3):
        for _ in range(it):
            G=np.stack([al(v+h*.15*a)-al(v-h*.15*a) for a in(X,Y,Z)],-1)/(h*.3);v=v-(np.clip(al(v),-m,m)[:,None]*G/np.maximum((G*G).sum(-1),.3)[:,None]).astype(np.float32)
        return v
    v=proj(v,h*.5)
    def edges(f):
        e=np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),1);u,inv=np.unique(e,axis=0,return_inverse=True);return u,inv.reshape(3,-1).T
    for r in range(3):                                   # affine la ou une bande etroite passe entre deux points
        u,te=edges(f);a,b=v[u[:,0]],v[u[:,1]];S=slots[np.stack([lab(a+(b-a)*t) for t in np.linspace(0,1,9 if r==0 else 5)])]
        m=((S[1:]!=S[:-1]).sum(0)>1)&(ln(a-b)>h*.12)
        if not m.any(): break
        id=np.full(len(u),-1);id[m]=len(v)+np.arange(m.sum());v=np.concatenate([v,proj((a[m]+b[m])/2,h*.1,2)]).astype(np.float32)
        t=id[te];c=(t>=0).sum(1);out=[f[c==0]]
        for k in range(3):
            q=lambda M:(np.roll(f[M],-k,1).T,np.roll(t[M],-k,1).T)
            (A0,B0,C0),(x,_,_)=q((c==1)&(t[:,k]>=0));out+=[np.stack([A0,x,C0],1),np.stack([x,B0,C0],1)]
            (A0,B0,C0),(x,y,_)=q((c==2)&(t[:,(k+2)%3]<0));out+=[np.stack([x,B0,y],1),np.stack([A0,x,y],1),np.stack([A0,y,C0],1)]
        M=c==3;(A0,B0,C0),(x,y,z)=f[M].T,t[M].T;out+=[np.stack(w,1) for w in((A0,x,z),(x,B0,y),(z,y,C0),(x,y,z))]
        f=np.concatenate(out)
    # coupe exacte le long des coutures
    L=slots[lab(v)];u,te=edges(f);d=L[u[:,0]]!=L[u[:,1]];a,b=v[u[d,0]].copy(),v[u[d,1]].copy();la=L[u[d,0]]
    for _ in range(9):
        c=(a+b)/2;s_=slots[lab(c)]==la;a=np.where(s_[:,None],c,a);b=np.where(s_[:,None],b,c)
    id=np.full(len(u),-1);id[d]=len(v)+np.arange(d.sum());v=np.concatenate([v,(a+b)/2]).astype(np.float32);t=id[te];T=[];K=[]
    def add(l,*w): T.append(np.stack(w,1));K.append(l)
    c=(t>=0).sum(1);add(L[f[c==0][:,0]],*f[c==0].T)
    for k in range(3):
        M=(c==2)&(t[:,(k+2)%3]<0);A0,B0,C0=np.roll(f[M],-k,1).T;x,y,_=np.roll(t[M],-k,1).T
        add(L[B0],x,B0,y);add(L[A0],A0,x,y);add(L[A0],A0,y,C0)
    M=c==3;f3,t3=f[M],t[M];ce=len(v)+np.arange(M.sum());v=np.concatenate([v,v[f3].mean(1)]).astype(np.float32)
    for k in range(3): add(L[f3[:,k]],f3[:,k],t3[:,k],ce);add(L[f3[:,k]],f3[:,k],ce,t3[:,(k+2)%3])
    T=np.concatenate(T);K=np.concatenate(K)
    res=[]
    for sl in np.unique(K):
        u,inv=np.unique(T[K==sl],return_inverse=True);p=v[u];f=inv.reshape(-1,3)
        def fs(p):
            return np.stack([dd for (r,b,dd) in expand(layers(p)) if b==sl]).min(0)
        N=np.stack([fs(p+h*.3*a)-fs(p-h*.3*a) for a in(X,Y,Z)],-1);N/=np.maximum(ln(N),1e-6)[:,None]
        fn=np.cross(p[f[:,1]]-p[f[:,0]],p[f[:,2]]-p[f[:,0]]);f=f[ln(fn)>1e-11]
        fn=np.cross(p[f[:,1]]-p[f[:,0]],p[f[:,2]]-p[f[:,0]])
        gn=np.zeros_like(p)                              # normale du maillage, en secours si la formule est ambigue
        for i in range(3): np.add.at(gn,f[:,i],fn)
        gn/=np.maximum(ln(gn),1e-12)[:,None]
        if (gn*N).sum()<0: gn=-gn
        else: f=f[:,::-1]
        w=(gn*N).sum(-1)<.35;N[w]=gn[w]
        ao=np.ones(len(p))
        for q in(.012,.03,.06,.11): ao-=np.maximum(0,q-al(p+N*q))/q*.13
        ao=np.clip(ao,.5,1)
        for c,rr in joints: ao=np.maximum(ao,.93-.43*np.clip((ln(p-c)-rr*.6)/(rr*.7),0,1))
        W=np.zeros((len(p),8),np.float32);W[:,sl]=1;B,BW=skin(p);res.append((p.astype(np.float32),N.astype(np.float32),W,ao.astype(np.float32),B,BW,f))
    return merge(res)
def merge(ms):
    o=0;out=[[] for _ in range(7)]
    for m in ms:
        for i in range(6): out[i].append(m[i])
        out[6].append(m[6]+o);o+=len(m[0])
    return [np.concatenate(a) for a in out]
def save(name,m):
    v,N,W,ao,B,BW,f=m
    with open(f'{OUT}/{name}.bin','wb') as F:
        F.write(struct.pack('<2i',len(v),len(f)*3))
        F.write(v.astype('<f4').tobytes());F.write(N.astype('<f4').tobytes())
        F.write((W[:,:4]*255).astype('u1').tobytes())             # COLOR
        F.write((W[:,4:8]*255).astype('u1').tobytes())            # CUSTOM0
        F.write(ao.astype('<f4').tobytes())
        F.write(B.astype('<i4').tobytes());F.write(BW.astype('<f4').tobytes());F.write(f.astype('<i4').tobytes())
    return name,len(v),len(f)

# ================= squelette (partage avec avatar.gd via models/rig.json)
def rig(g):
    sx=.178 if g==0 else .150;d=V(.60,-.80,0);d/=np.linalg.norm(d)
    J=dict(hips=V(0,.95,0),spine=V(0,1.07,.005),chest=V(0,1.22,.012),head=V(0,1.485,.012))
    for s,n in((-1,'l'),(1,'r')):
        k=V(s,1,1);sh=V(sx,1.405,.015)
        J['ua'+n]=sh*k;J['fa'+n]=(sh+d*.265)*k;J['ha'+n]=(sh+d*.265+d*.245+V(0,0,-.012))*k
        hx=.092 if g==0 else .096
        J['th'+n]=V(hx,.915,.0)*k;J['sh'+n]=V(hx+.008,.495,-.008)*k;J['fo'+n]=V(hx+.012,.085,.022)*k
    return J
BONES=['hips','spine','chest','head','ual','fal','hal','uar','far','har','thl','shl','fol','thr','shr','for']
PAR=[-1,0,1,2,2,4,5,2,7,8,0,10,11,0,13,14]
def ends(J):
    d=lambda n:(J['fa'+n]-J['ua'+n])/.265
    e=dict(hips=(J['hips']+V(0,-.05,0),J['spine'],.12),spine=(J['spine'],J['chest'],.11),chest=(J['chest'],V(0,1.40,.01),.125),head=(V(0,1.50,.005),V(0,1.68,0),.07))
    for n in'lr':
        e['ua'+n]=(J['ua'+n],J['fa'+n],.045);e['fa'+n]=(J['fa'+n],J['ha'+n],.037);e['ha'+n]=(J['ha'+n]+d(n)*.03,J['ha'+n]+d(n)*.15,.035)
        e['th'+n]=(J['th'+n],J['sh'+n],.075);e['sh'+n]=(J['sh'+n],J['fo'+n],.05);e['fo'+n]=(J['fo'+n]+V(0,-.03,0),J['fo'+n]+V(0,-.05,-.14),.045)
    return e
def skinner(J):
    E=ends(J)
    def f(v):
        D=np.stack([cone(v,E[b][0],E[b][1],E[b][2],E[b][2]) for b in BONES],1)
        s=v[:,0]
        for i,b in enumerate(BONES):          # pas d'influence d'un cote sur l'autre
            if b[-1]=='l' and i>3: D[:,i]+=np.maximum(0,s+.0)*6
            if b[-1]=='r' and i>3: D[:,i]+=np.maximum(0,-s)*6
        sh=np.minimum(ln(v-J['ual']),ln(v-J['uar']));sg=(.013+.030*np.clip(1.25-sh/.13,0,1))[:,None]
        w=np.exp(-(D-D.min(1,keepdims=True))/sg);ix=np.argsort(-w,1)[:,:4];q=np.take_along_axis(w,ix,1);q/=q.sum(1,keepdims=True);return ix.astype(np.int32),q.astype(np.float32)
    return f
HEADSKIN=lambda v:(np.tile(np.array([3,0,0,0],np.int32),(len(v),1)),np.tile(np.array([1,0,0,0],np.float32),(len(v),1)))

# ================= tete
def head_layers(g):
    f=g==1;jw=.050 if f else .058
    def L(p):
        q=p.copy();q[...,0]=abs(q[...,0])
        d=ell(p,V(0,1.655,.012),V(.076,.094,.094))
        d=su(d,ell(p,V(0,1.592,-.024),V(jw,.058,.06)),.035)
        d=su(d,ln(p-V(0,1.549,-.060))-(.017 if f else .021),.03)
        if not f: d=su(d,ln(q-V(.036,1.560,-.022))-.018,.03)
        d=su(d,ln(q-V(.041,1.613,-.056))-(.024 if f else .022),.022)
        d=su(d,cone(q,V(.0,1.660,-.079),V(.045,1.657,-.064),.012,.012),.016 if f else .012)
        d=ss(d,ln(q-V(.031,1.638,-.099))-.0165,.012)
        n=cone(p,V(0,1.650,-.084),V(0,1.609,-.1065 if f else -.111),.0068,.0098 if f else .0115);n=su(n,ln(q-V(.0095,1.604,-.097))-.0068,.007)
        d=su(d,n,.008)
        d=su(d,cone(q,V(0,1.5795,-.0895),V(.0195,1.577,-.0815),.0062 if f else .005,.0025),.006)
        d=su(d,cone(q,V(0,1.5715,-.0885),V(.017,1.5735,-.081),.0066 if f else .0055,.0025),.005)
        d=ss(d,cone(q,V(0,1.5758,-.0968),V(.021,1.5755,-.0868),.0012,.0008),.003)
        ear=ell((q-V(.079,1.628,.012))@rot('y',18)@rot('x',-8),V(0,0,0),V(.0075,.029,.0185));ear=ss(ear,ell(q,V(.089,1.631,.006),V(.006,.018,.010)),.006);d=su(d,ear,.008)
        d=su(d,cone(p,V(0,1.40,.022),V(0,1.56,.012),.052 if f else .062,.047 if f else .057),.022)
        eye=ln(q-V(.0305,1.637,-.0715))-.0148
        lid=np.maximum(ln(q-V(.0305,1.637,-.0715))-.0166,-(q[...,1]-1.6415)-(q[...,0]-.03)*.12)
        lo=np.maximum(ln(q-V(.0305,1.637,-.0715))-.0162,(q[...,1]-1.6295))
        d=su(d,np.minimum(lid,lo),.003)
        br=cone(q,V(.0155,1.6605,-.0905),V(.034,1.6665,-.0845),.0032 if f else .0042,.0036 if f else .0045);br=np.minimum(br,cone(q,V(.034,1.6665,-.0845),V(.0495,1.6605,-.069),.0036 if f else .0045,.0018))
        r=np.sqrt((q[...,0]-.0300)**2+(q[...,1]-1.6366)**2);gl=np.sqrt((p[...,0]-np.sign(p[...,0])*.0300-.0022)**2+(p[...,1]-1.6390)**2)-.0013
        lip=np.maximum(np.maximum(abs(p[...,1]-1.5757)-.0070+q[...,0]*.17,q[...,0]-.0190),p[...,2]+.078)
        return [(d,SKIN,[(lip,LIP)]),(eye,WHITE,[(gl,WHITE),(r-.0034,BLACK),(r-.0068,HAIR)]),(br,HAIR)]
    return L
def build_head(g):
    return save(f'head{g}',mesh(head_layers(g),(-.105,1.40,-.13),(.105,1.765,.125),.0036,HEADSKIN))

# ================= coiffures (6e = rase, sans maillage)
def hair(k):
    def strands(p,amp,fr): return amp*np.sin(np.arctan2(p[...,0],p[...,2]-.01)*fr+p[...,1]*60)
    def cap(p,gr=.0085,line=1.683):
        d=ell(p,V(0,1.657,.015),V(.076+gr,.095+gr,.095+gr));cut=(line-p[...,1])*.8+(-p[...,2]-.03)*.0
        front=np.maximum(0,-p[...,2]-.005)*.16;back=np.maximum(0,p[...,2]+.005)*1.25
        return np.maximum(d,(line-p[...,1])+front-back)
    def L(p):
        q=p.copy();q[...,0]=abs(q[...,0])
        if k==0:   # brosse degradee, dessus en brosse
            d=su(cap(p,.006),rbox(p,V(0,1.752,-.004),(.055,.020,.072),.018),.02)+strands(p,.0014,34)
        elif k==1: # meche asymetrique
            d=cap(p,.011);
            for i in range(6): d=su(d,cone(p,V(.03-.012*i,1.752,-.045+.004*i),V(-.035-.009*i,1.700-.005*i,-.098+.010*i),.017,.006),.012)
            d+=strands(p,.0016,26)
        elif k==2: # queue haute sur le cote + frange
            d=cap(p,.010)
            for i in range(-3,4): d=su(d,cone(p,V(.012*i,1.735,-.066),V(.016*i,1.681,-.095+abs(i)*.005),.012,.007),.008)
            t=cone(p,V(.03,1.735,.085),V(.055,1.775,.135),.018,.024);t=su(t,cone(p,V(.055,1.775,.135),V(.075,1.66,.175),.030,.030),.02);t=su(t,cone(p,V(.075,1.66,.175),V(.07,1.50,.150),.030,.007),.02)
            d=np.minimum(su(d,t,.008)+strands(p,.0018,24),9)
        elif k==3: # crete en pics
            d=cap(p,.0035)+.0
            for i in range(9):
                a=math.radians(-62+i*24);c=V(0,1.657+.095*math.cos(a),.015+.095*math.sin(a));e=c+V(0,math.cos(a),math.sin(a))*(.074-.0035*abs(i-3)**1.5);d=su(d,cone(p,c,e,.017,.003),.012)
        elif k==4: # grosse permanente bouclee
            d=su(cap(p,.018,1.675),ell(p,V(0,1.675,.030),V(.118,.105,.108)),.02);d=np.maximum(d,-(ell(p,V(0,1.607,-.082),V(.066,.083,.070))))
            d=su(d,ell(q,V(.093,1.585,.028),V(.036,.080,.055)),.03);c=np.sin(p*150);d=d-.0075*(c[...,0]*c[...,1]*c[...,2])*1.5-.004*noise(p,90)
        return [(d,HAIR)]+([(tor(p,V(.045,1.752,.106),V(.3,.6,.74)/1.0,.021,.0065),TEAM)] if k==2 else [])
    m=mesh(L,(-.17,1.42,-.15),(.17,1.87,.23),.0050,HEADSKIN);return save(f'hair{k}',m)

# ================= accessoires de tete, un par tenue
def gear(o):
    def L(p):
        q=p.copy();q[...,0]=abs(q[...,0]);skull=lambda r:ell(p,V(0,1.657,.012),V(.077+r,.096+r,.096+r))
        if o==0: # visiere laser
            sh=ell(p,V(0,1.645,-.012),V(.092,.06,.108));band=np.maximum(np.maximum(sh,abs(p[...,1]-1.6415)-.0215+np.maximum(0,p[...,2]+.02)*.12),-(ell(p,V(0,1.645,-.008),V(.084,.058,.099))))
            front=np.maximum(band,p[...,2]+.030);side=np.maximum(np.maximum(sh-.002,abs(p[...,1]-1.6415)-.012),-(p[...,2]+.032));side=np.maximum(side,-(ell(p,V(0,1.645,-.008),V(.084,.058,.099))))
            ear=cyl(q,V(.091,1.637,.012),X,.022,.012);return [(front,GLOW),(side,BASE),(ear,WHITE),(cyl(q,V(.104,1.637,.012),X,.012,.004,.002),GLOW),(np.maximum(np.maximum(band-.0035,abs(abs(p[...,1]-1.6415)-.0215)-.003),p[...,2]+.028),BLACK)]
        if o==1: # casque de skate ouvert
            s=skull(.026);s=np.maximum(s,-(p[...,1]-1.672)-np.maximum(0,p[...,2]+.01)*.42);s=np.maximum(s,-skull(.013));v=9
            for i in(-1,0,1): v=np.minimum(v,rbox(p,V(.034*i,1.775,-.01),(.0085,.05,.036),.008))
            s=np.maximum(s,-v);st=cone(q,V(.083,1.675,.0),V(.052,1.545,-.018),.0045,.0045);st=np.minimum(st,cone(q,V(.052,1.545,-.018),V(0,1.530,-.040),.0045,.0045));return [(s,TEAM),(np.maximum(skull(.0275),abs(p[...,1]-1.676+np.maximum(0,p[...,2]+.01)*.42)-.005),ACC),(st,BLACK)]
        if o==2: # bandeau eponge
            s=np.maximum(skull(.0125),abs(p[...,1]-1.694-p[...,2]*.12)-.017);return [(np.maximum(s,-skull(.002)),TEAM),(np.maximum(np.maximum(skull(.0138),abs(p[...,1]-1.694-p[...,2]*.12)-.0045),-skull(.002)),WHITE)]
        if o==3: # casque integral de pilote
            s=su(ell(p,V(0,1.660,.010),V(.112,.125,.130)),ell(p,V(0,1.585,-.040),V(.080,.062,.090)),.05);s=np.maximum(s,1.515-p[...,1]);op=rbox(p,V(0,1.645,-.13),(.090,.036,.075),.026);sh=np.maximum(s-.004,-1.0*0+op+.006)
            inn=ell(p,V(0,1.655,.0),V(.094,.108,.108));sp=np.maximum(s-.0022,abs(p[...,0])-.018);sp=np.maximum(sp,-(p[...,1]-1.69));vis=np.maximum(s-.001,op-.001)
            vent=9*np.ones(p.shape[:-1])
            for i in(-1,0,1): vent=np.minimum(vent,rbox(p,V(.021*i,1.575,-.127),(.0062,.011,.012),.004))
            return [(np.maximum(s,-op),TEAM),(np.maximum(sp,-op),WHITE),(vis,BLACK),(np.maximum(np.maximum(s-.0035,abs(op)-.004),-9),ACC),(vent,BASE),(cyl(q,V(.112,1.645,.005),X,.017,.006),ACC)]
        if o==4: # casque audio
            b=np.maximum(tor(p,V(0,1.655,.012),Z,.097,.0075),-(p[...,1]-1.64));return [(b,ACC),(cyl(q,V(.094,1.630,.012),X,.032,.014,.008),TEAM),(cyl(q,V(.081,1.630,.012),X,.033,.008,.006),BLACK),(cyl(q,V(.108,1.630,.012),X,.014,.003,.002),GLOW)]
        # lunettes papillon
        f=rbox(q,V(.034,1.640,-.0985),(.0275,.0185,.005),.0045,rot('y',-10)@rot('z',9));le=rbox(q,V(.034,1.640,-.101),(.0225,.0135,.0045),.0045,rot('y',-10)@rot('z',9));br=cone(p,V(-.01,1.645,-.102),V(.01,1.645,-.102),.0035,.0035);t=cone(q,V(.060,1.647,-.090),V(.081,1.645,.012),.0032,.0032)
        return [(np.minimum(np.minimum(f,br),t),TEAM),(le,BLACK)]
    m=mesh(L,(-.16,1.49,-.19),(.16,1.83,.17),.0042,HEADSKIN);return save(f'gear{o}',m)

# ================= corps habille
def body(g,o):
    J=rig(g);f=g==1
    def limb(p,a,b,c,ra,rb,rc,k=.02): return su(cone(p,a,b,ra,rb),cone(p,b,c,rb,rc),k)
    def torso(p,e=0.):
        if f:
            d=ell(p,V(0,1.305,.012),V(.132+e,.140,.092+e));d=su(d,ell(p,V(0,1.13,.006),V(.098+e,.13,.078+e)),.06);d=su(d,ell(p,V(0,.945,.012),V(.146+e,.105,.104+e)),.07)
            q=p.copy();q[...,0]=abs(q[...,0]);d=su(d,ln(q-V(.055,1.285,-.060))-.047-e,.035)
        else:
            d=ell(p,V(0,1.315,.014),V(.165+e,.140,.108+e));d=su(d,ell(p,V(0,1.13,.004),V(.128+e,.13,.090+e)),.06);d=su(d,ell(p,V(0,.955,.008),V(.138+e,.095,.100+e)),.06)
            q=p.copy();q[...,0]=abs(q[...,0]);d=su(d,ell(q,V(.066,1.325,-.072),V(.066+e,.050,.032+e)),.03)
        q=p.copy();q[...,0]=abs(q[...,0]);d=su(d,cone(q,V(.03,1.445,.022),V(J['uar'][0]-.012,1.408,.016),.044+e*.6,.050+e),.03);return d
    def L(p):
        q=p.copy();q[...,0]=abs(q[...,0])
        sh,el,wr=J['uar'],J['far'],J['har'];h,k,a=J['thr'],J['shr'],J['for'];ad=(el-sh)/.265;s=.88 if f else 1.
        wr0=noise(p,34)*.6;n2=noise(p,75)*.6
        arm=lambda e,e2=None:su(limb(q,sh,el,wr,.056*s+e,.043*s+e,.033*s+(e if e2 is None else e2)),ln(q-sh-ad*.03)-.056*s-e,.03)
        leg=lambda e,e2=None:su(cone(q,h+V(-.004,.02,.0),k,.086+e,.056+e),su(cone(q,k,a+V(0,.02,0),.055+e,.040+(e if e2 is None else e2)),ell(q,k+V(.0,-.13,.028),V(.048+e,.10,.045+e)),.03),.02)
        def sole(e):
            u=q-(a+V(.002,-.066,-.061));bx,bz=.0415+e,.1235+e;ro=.036;x_=np.maximum(abs(u[...,0]+.006*np.clip(-u[...,2]/.12,-1,1))-(bx-ro),0);z_=np.maximum(abs(u[...,2])-(bz-ro),0);d2=np.hypot(x_,z_)-ro+.005;dy=abs(u[...,1])-.0135
            return np.minimum(np.maximum(d2,dy),0)+np.hypot(np.maximum(d2,0),np.maximum(dy,0))-.005
        shoe=lambda e:su(rbox(q,a+V(.002,-.034,-.062),(.040+e,.031+e,.122+e),.03),cone(q,a+V(0,-.03,.004),a+V(0,.035,.004),.047+e,.046+e),.03)
        out=[]
        def drape(e,ah,bh,lo):                           # tissu qui tombe de la taille jusque par-dessus le pantalon
            t=np.clip((1.13-p[...,1])/.165,0,1);t=t*t*(3-2*t);a_=(.098 if f else .128)*(1-t)+ah*t+e;b_=(.078 if f else .090)*(1-t)+bh*t+e
            return np.maximum((np.sqrt((p[...,0]/a_)**2+((p[...,2]-.007)/b_)**2)-1)*b_,np.maximum(p[...,1]-1.14,lo-p[...,1]))
        neck=cone(p,V(0,1.41,.022),V(0,1.50,.014),.050 if f else .060,.046 if f else .056)
        belt=lambda y,e,hh:np.maximum(torso(p,e),abs(p[...,1]-y)-hh)
        if o==0:   # armure laser
            out+=[(np.minimum(su(torso(p,.004),leg(.004),.03),arm(.004))-.0012*n2,BASE),(neck,SKIN)]
            pl=np.maximum(torso(p,.026),-(torso(p,.008)));cutv=np.maximum(np.maximum(1.165-p[...,1]-abs(p[...,0])*.25,p[...,1]-1.415),abs(p[...,0])-(.128 if f else .155)-.0);pl=np.maximum(pl,cutv);gr=abs(abs(p[...,0])-.052-np.maximum(0,1.30-p[...,1])*.25)-.0035
            out+=[(np.maximum(pl,-gr),TEAM),(np.maximum(np.maximum(torso(p,.021),cutv),gr),GLOW)]
            out+=[(np.maximum(belt(1.10,.017,.012),-torso(p,.0)),BLACK),(belt(.995,.016,.022),BLACK),(rbox(p,V(0,.995,-.112),(.028,.021,.012),.006),GLOW)]
            sp=ell(q,sh+V(.018,.012,0),V(.088*s,.080*s,.088*s));sp=np.maximum(sp,(q-sh)@V(.75,-.66,0)-.052);out+=[(sp,TEAM),(np.maximum(sp-.004,abs((q-sh)@V(.75,-.66,0)-.050)-.005),WHITE)]
            fa=np.maximum(cone(q,el+ad*.055,wr-ad*.02,.054*s,.046*s),-cone(q,el,wr,.043*s,.033*s));fa=np.maximum(np.maximum(fa,-((q-el)@ad-.055)),(q-el)@ad-.205);out+=[(fa,TEAM),(np.maximum(fa-.0025,abs((q-el)@ad-.13)-.007),GLOW)]
            kn=np.maximum(ell(q,k+V(0,.0,-.024),V(.062,.066,.055)),p[...,2]-.0);sg=np.maximum(np.maximum(cone(q,k+V(0,-.07,-.012),a+V(0,.05,-.012),.063,.053),-(leg(.003))),np.maximum(q[...,1]-(k[1]-.075),(a[1]+.045)-q[...,1]));sg=np.maximum(sg,p[...,2]-.018);out+=[(kn,WHITE),(sg,TEAM),(np.maximum(np.maximum(sg-.003,abs(q[...,0]-k[0]-.002)-.0045),p[...,2]+.01),GLOW)]
            tp=np.maximum(np.maximum(cone(q,h+V(.01,-.09,-.006),k+V(.005,.1,-.004),.096,.076),-leg(.004)),np.maximum(q[...,1]-(h[1]-.10),k[1]+.12-q[...,1]));tp=np.maximum(tp,.02-(q[...,0]-h[0]));out+=[(tp,TEAM)]
            bt=su(shoe(.006),cone(q,a+V(0,-.01,.002),a+V(0,.075,.0),.053,.056),.02);out+=[(bt,BLACK),(sole(.004),WHITE)]
            bp=rbox(p,V(0,1.31,.132),(.085,.095,.034),.018);out+=[(bp,BLACK),(rbox(q,V(.045,1.31,.166),(.012,.07,.008),.006),GLOW),(cyl(p,V(0,1.31,.168),Z,.022,.008),TEAM)]
        elif o==1: # skate : t-shirt large, short, protections
            sb=np.minimum(torso(p,.012),su(cone(q,h+V(.004,.03,0),k+V(.006,0,0),.094,.088),ell(p,V(0,.93,.008),V(.15,.09,.110)),.03));tee=np.maximum(su(torso(p,.013),drape(.012,.192,.120,.5),.02),.905-p[...,1]+.005*np.sin(p[...,0]*22));tee=np.maximum(tee,-(cone(p,V(0,1.47,-.01),V(0,1.60,-.02),.055,.10)));sl=np.maximum(su(cone(q,sh,el,.073*s,.074*s),ln(q-sh-ad*.01)-.068*s,.03),(q-sh)@ad-.17);tee=su(tee,sl,.03)-.0045*wr0
            out+=[(np.minimum(arm(0.),neck),SKIN),(leg(.0),SKIN),(tee,TEAM)]
            so=np.maximum(sb,np.maximum(p[...,1]-.935,k[1]+.07-p[...,1]))-.004*noise(p,30);out+=[(so,BASE)]
            sk=np.maximum(leg(.006),np.maximum(q[...,1]-(k[1]-.15),a[1]-q[...,1]));out+=[(sk,WHITE)]
            for y0 in(.175,.200): out+=[(np.maximum(leg(.0085),abs(q[...,1]-(k[1]-y0))-.007),TEAM)]
            for c0,r0,e0 in((k,.058,leg),(el,.049*s,arm)): 
                ax=Y if c0 is k else ad;b=np.maximum(e0(.008),abs((q-c0)@ax)-.055);c1=c0+V(0,0,-.036 if c0 is k else .030)
                sh1=ell(q,c1,V(r0*.95,r0*1.05,.030));out+=[(b,BLACK),(sh1,ACC),(ell(q,c1+V(0,0,-.014 if c0 is k else .014),V(r0*.5,r0*.55,.022)),WHITE)]
            out+=[(su(shoe(.006),cone(q,a+V(0,-.01,0),a+V(0,.045,0),.053,.052),.02),ACC),(sole(.006),WHITE),(np.maximum(np.maximum(shoe(.0085),abs(q[...,2]-a[2]+.045)-.028),a[1]-.03-q[...,1]),WHITE)]
        elif o==2: # survetement bouffant
            pb=np.minimum(torso(p,.016),su(cone(q,h+V(.004,.02,0),k,.096,.084),cone(q,k,a+V(0,.05,0),.086,.062),.03));jk=np.maximum(su(torso(p,.030),drape(.020,.196,.124,.5),.03),.950-p[...,1]);jk=su(jk,su(limb(q,sh,el,wr-ad*.015,.078*s,.070*s,.056*s),ln(q-sh-ad*.03)-.076*s,.03),.035)-.0055*wr0*np.clip((p[...,1]-1.0)/.08,0,1)-.0022*n2;jk=np.maximum(jk,-(cone(p,V(0,1.47,-.03),V(0,1.60,-.06),.045,.10)))
            pt=np.maximum(pb,np.maximum(p[...,1]-.945,a[1]+.028-p[...,1]))-.0075*wr0-.002*n2
            out+=[(jk,TEAM),(pt,BASE),(neck,SKIN),(arm(-.003),SKIN),(np.maximum(drape(.0235,.196,.124,.5),abs(p[...,1]-.935)-.020),ACC),(np.maximum(arm(.020*s),abs((q-wr)@ad+.018)-.015),ACC)]
            col=np.maximum(np.maximum(cone(p,V(0,1.425,.018),V(0,1.505,.005),.075 if not f else .066,.082 if not f else .073),-cone(p,V(0,1.40,.018),V(0,1.52,.005),.063 if not f else .055,.074 if not f else .065)),np.maximum(p[...,1]-1.492+p[...,2]*.25,1.42-p[...,1]));col=np.maximum(col,np.minimum(.010-abs(p[...,0]),-p[...,2]));out+=[(col,ACC)]
            out+=[(np.maximum(np.maximum(torso(p,.0345),abs(p[...,0])-.0045),np.maximum(p[...,2]+.02,np.maximum(.96-p[...,1],p[...,1]-1.42))),WHITE),(shoe(.010),WHITE),(sole(.010),ACC),(np.maximum(shoe(.0125),abs((q-a)@V(0,.5,.86)+.045)-.012),TEAM)]
        elif o==3: # combinaison de pilote
            su_=su(torso(p,.014),leg(.013,.016),.03);su_=np.minimum(su(su_,arm(.012,.012),.03),su_)-.0035*wr0-.0015*n2;out+=[(su_,TEAM),(cone(p,V(0,1.41,.022),V(0,1.516,.013),.062 if not f else .054,.063 if not f else .054),BASE)]
            col=np.maximum(np.maximum(cone(p,V(0,1.42,.02),V(0,1.49,.012),.070,.066),-cone(p,V(0,1.40,.02),V(0,1.50,.012),.058,.056)),p[...,1]-1.482);out+=[(col,WHITE)]
            out+=[(belt(1.035,.022,.019),BLACK),(rbox(p,V(0,1.035,-.112 if not f else -.103),(.020,.016,.010),.005),WHITE)]
            ep=np.maximum(ell(q,sh+V(.006,.018,.0),V(.080*s,.064,.080*s)),(q-sh)@V(.75,-.66,0)-.045);out+=[(ep,WHITE)]
            kp=np.maximum(leg(.026),abs(q[...,1]-k[1])-.062);kp=np.maximum(kp,q[...,2]+.02);rib=np.abs(((q[...,1]-k[1])/.021+.5)%1-.5)*.021-.003;out+=[(np.maximum(kp,-rib-.0),BLACK)]
            ek=np.maximum(np.maximum(arm(.021*s),abs((q-el)@ad)-.045),-q[...,2]+.012);out+=[(ek,BLACK)]
            bt=su(shoe(.007),su(cone(q,a,a+V(0,.17,.0),.058,.066),q[...,1]*0+9,.01),.02);bt=np.maximum(bt,q[...,1]-(a[1]+.165));out+=[(bt,WHITE),(sole(.006),BLACK),(np.maximum(bt-.004,np.minimum(abs(q[...,1]-a[1]-.06),abs(q[...,1]-a[1]-.125))-.009),ACC)]
        elif o==4: # fitness : body, collants, guetres
            out+=[(np.minimum(arm(0.),neck),SKIN),(np.maximum(torso(p,.001),1.33-p[...,1]),SKIN),(np.maximum(leg(.002),-9),BASE)]
            by=torso(p,.006);cut=p[...,1]-1.395+abs(abs(p[...,0])-.088)*1.1+np.maximum(0,-p[...,2])*.35;by=np.maximum(by,cut);low=(.905-p[...,1]+q[...,0]*1.0-.05) if f else .97-p[...,1];out+=[(np.maximum(by,low),TEAM),(np.maximum(torso(p,.0035),.88-p[...,1]),BASE)]
            out+=[(belt(1.06,.013,.018),ACC),(rbox(p,V(0,1.06,-.10),(.018,.022,.008),.005),WHITE)]
            gw=cone(q,a+V(0,.03,.004),k+V(0,-.13,.014),.066,.069)-.0045*np.sin(q[...,1]*150)-.003*wr0;gw=np.maximum(gw,np.maximum(a[1]+.018-q[...,1],q[...,1]-(k[1]-.125)));out+=[(gw,ACC),(np.maximum(arm(.010),abs((q-wr)@ad+.028)-.028),TEAM),(shoe(.007),WHITE),(sole(.008),TEAM)]
            if not f: 
                so=np.maximum(su(cone(q,h+V(.002,.02,0),k,.098,.082),torso(p,.012),.03),np.maximum(p[...,1]-1.0,h[1]-.12-p[...,1]))-.003*wr0;out+=[(so,WHITE)]
        else:      # rockeur : gilet jean clouté, bottes
            vs=np.maximum(torso(p,.021),1.016-p[...,1]);vs=su(vs,ln(q-sh+ad*.012)-.066*s,.02)-.0012*n2;arm_h=cyl(q,sh+ad*.030,ad,.053*s,.04,.004);vs=np.maximum(vs,-arm_h);op=abs(p[...,0])-.022-np.maximum(0,p[...,1]-1.20)*.24;vs=np.maximum(vs,-np.maximum(op,p[...,2]+.02))
            out+=[(np.minimum(arm(0.),neck),SKIN),(np.maximum(torso(p,.007),.96-p[...,1])-.0015*wr0,BLACK),(vs,TEAM)]
            jn=np.minimum(torso(p,.009),leg(.009,.012));jn=np.maximum(jn,p[...,1]-1.0)-.0045*wr0-.0015*n2;out+=[(jn,BASE),(belt(.992,.018,.018),BLACK),(rbox(p,V(0,.992,-.108),(.026,.020,.010),.005),WHITE)]
            for i in range(3): c=sh+V(-.055+.028*i,.058-.005*i-.004*abs(i-1),.012);out+=[(cone(q,c,c+V(.004,.034,0),.0095,.0015),WHITE)]
            out+=[(np.maximum(arm(.012),abs((q-wr)@ad+.035)-.022),BLACK)]
            for i in range(-2,3): out+=[(ln(q-(wr-ad*.035+V(.022*i*.6,.0,-.044*s+abs(i)*.006)))-.0062,WHITE)]
            bt=np.maximum(su(shoe(.008),cone(q,a,a+V(0,.19,.004),.057,.067),.02),q[...,1]-(a[1]+.185))-.002*wr0;out+=[(bt,BLACK),(sole(.008),BLACK),(np.maximum(bt-.0035,abs(q[...,1]-a[1]-.15)-.008),ACC)]
        return out
    def deco(p,E):
        q=p.copy();q[...,0]=abs(q[...,0]);x,y,z=p[...,0],p[...,1],p[...,2];qx=q[...,0];sh,el=J['uar'],J['far'];ad=(el-sh)/.265;arm=(q-sh)@ad;T=qx-(sh[0]-.030);mx=lambda *a:np.maximum.reduce(a)
        ys=[J['for'][1],J['shr'][1],J['thr'][1]];xc=np.interp(y,ys,[J['for'][0],J['shr'][0],J['thr'][0]]).astype(np.float32);zc=np.interp(y,ys,[J['for'][2]-.01,J['shr'][2],J['thr'][2]]).astype(np.float32);cote=mx(abs(z-zc)-.021,xc+.02-qx)
        D={}
        if o==1:
            tri=abs((x*17)%1-.5)*.09-.022;D={TEAM:[(mx(abs(y-1.262-tri)-.013,T),ACC),(mx(abs(y-1.222-tri)-.010,T),WHITE)]}
        if o==2:
            dg=(y-1.235-x*.32)/1.05;D={TEAM:[(mx(abs(dg)-.018,T),ACC),(mx(dg,T),WHITE),(mx(abs(arm-.185)-.020,-(qx-sh[0]-.028)),WHITE),(mx(abs(arm-.245)-.040,-(qx-sh[0]-.028)),ACC)],BASE:[(cote,TEAM)]}
        if o==3: D={TEAM:[(mx(cote,y-.93),WHITE),(mx(abs(qx-.062)-.012,1.06-y,qx-.13),WHITE),(mx(abs(z-.01)-.030,1.07-y,y-1.33,T),ACC)]}
        if o==4: D={TEAM:[(mx(abs(y-1.24+x*.55)*.876-.020,1.09-y),ACC),(mx(abs(y-1.19+x*.55)*.876-.011,1.09-y),WHITE)]}
        if o==5: r=np.sqrt(x*x+(y-1.27)**2);D={TEAM:[(mx(abs(r-.062)-.008,.05-z),WHITE),(mx(r-.050,abs(y-1.27-qx*.9+.02)*.74-.012,.05-z),ACC)]}
        seen=set();R=[]
        for e in E:
            if e[1] in D and e[1] not in seen: seen.add(e[1]);R.append((e[0],e[1],D[e[1]]))
            else: R.append(e)
        return R
    ms=[skinmesh(lambda p:deco(p,L(p)),(-.60,.0,-.215),(.60,1.525,.215),.0095,skinner(J),[(J[b],q) for b,q in(('ual',.15),('uar',.15),('fal',.09),('far',.09),('thl',.17),('thr',.17),('shl',.11),('shr',.11),('fol',.08),('for',.08))])]
    # mains : paume + doigts repliés sur une poignée
    for s,n in((-1,'l'),(1,'r')):
        w=J['ha'+n];ad=(J['fa'+n]-J['ua'+n])/.265;k=V(s,1,1);fw=V(0,0,-1);side=np.cross(ad,fw);sc=.88 if f else 1.
        col=[WHITE,BLACK,SKIN,BLACK,SKIN,BLACK][o]
        def H(p):
            q=p-w;u=q@ad;t=q@fw;e=(q@side)*-s
            c=np.stack([t,u,e],-1).astype(np.float32)/sc
            d=rbox(c,V(0,.052,0),(.039,.042,.0145),.013);d=su(d,cone(c,V(0,-.02,0),V(0,.02,0),.029,.027),.02)
            for i in range(4):
                a=V(.0285-.019*i,.088-.0035*abs(i-1),0);b=a+V(0,.027,.010);g1=b+V(0,.007,.026);g2=g1+V(0,-.018,.012);r=.0098-.0006*i
                d=su(d,cone(c,a,b,r,r*.96),.006);d=su(d,cone(c,b,g1,r*.96,r*.9),.004);d=su(d,cone(c,g1,g2,r*.9,r*.8),.004)
            a=V(.034,.028,.004);b=a+V(.018,.024,.016);d=su(d,cone(c,a,b,.0130,.0112),.01);d=su(d,cone(c,b,b+V(-.004,.024,.012),.0112,.0088),.005)
            out=[(d*sc,col)]
            if col!=SKIN: out+=[(cyl(c,V(0,-.008,0),Y,.042 if o==0 else .037,.012,.005)*sc,[GLOW,ACC,0,ACC,0,ACC][o]),(rbox(c,V(0,.055,-.0145),(.026,.022,.006),.005)*sc,TEAM)]
            return out
        c=w+ad*.055;B=BONES.index('ha'+n)
        def hs(v,B=B,w=w,ad=ad):
            t=np.clip(((v-w)@ad+.03)/.04,0,1);ix=np.zeros((len(v),4),np.int32);ix[:,0]=B;ix[:,1]=B-1;q=np.zeros((len(v),4),np.float32);q[:,0]=t;q[:,1]=1-t;return ix,q
        ms.append(mesh(H,c-.12,c+.12,.0056,hs))
    M=merge(ms);arm=np.isin(M[4],[BONES.index(b) for b in('fal','hal','far','har')]);w=(M[5]*arm).sum(1);ul=(M[5]*(M[4]==BONES.index('ual'))).sum(1);ur=(M[5]*(M[4]==BONES.index('uar'))).sum(1);w=w+ul;F=M[6][(w[M[6]]>.6).all(1)];u,inv=np.unique(F,return_inverse=True);save(f'arms{g}_{o}',[a[u] for a in M[:6]]+[inv.reshape(-1,3)])
    return save(f'body{g}_{o}',M)

# ================= armes : poignee a l'origine, canon vers -Z
def gun(w):
    tip={}
    def L(p):
        q=p.copy();q[...,0]=abs(q[...,0]);O=[]
        grip=lambda c=BLACK:O.extend([(rbox(p,V(0,-.055,.014),(.0165,.062,.023),.012,rot('x',14)),c),(np.maximum(rbox(p,V(0,-.058,.014),(.0185,.045,.018),.009,rot('x',14)),np.abs((p[...,1]/.012)%1-.5)*.012-.003),BASE),(np.maximum(tor(p,V(0,-.018,-.042),X,.024,.004),-9),BLACK),(cone(p,V(0,.0,-.036),V(0,-.026,-.041),.004,.0035),WHITE)])
        B=lambda c,h,r,s:O.append((rbox(p,V(*c),h,r),s));C=lambda c,ax,r,h,s,rd=.004:O.append((cyl(p,V(*c),ax,r,h,rd),s))
        S=lambda c,h,r,s:O.append((rbox(q,V(*c),h,r),s))
        def cut(c,h,r):
            d=rbox(q,V(*c),h,r);O[:]=[(np.maximum(a,-d),s) if s in(WHITE,TEAM) else (a,s) for a,s in O]
        grip()
        if w==1:
            B((0,.036,-.070),(.024,.034,.125),.014,WHITE);cut((.026,.036,-.07),(.006,.012,.07),.004);S((.0225,.036,-.07),(.0025,.008,.062),.002,GLOW);B((0,.074,-.085),(.010,.010,.075),.005,ACC);C((0,.038,-.21),Z,.0165,.035,BLACK);C((0,.038,-.235),Z,.021,.010,ACC);C((0,.038,-.246),Z,.0105,.005,GLOW,.002);B((0,.075,.035),(.012,.008,.010),.004,BLACK);S((.0235,.020,.030),(.003,.012,.018),.003,ACC)
        elif w==2:
            B((0,.040,-.055),(.030,.042,.150),.018,WHITE);cut((.032,.045,-.06),(.007,.014,.085),.006);S((.0275,.045,-.06),(.003,.009,.078),.003,BASE)
            for i in range(5): S((.031,.045,-.125+.032*i),(.002,.0075,.006),.002,GLOW)
            for i in range(3): a=i*2.094+.5;C((.017*math.cos(a),.043+.017*math.sin(a),-.30),Z,.0082,.115,BLACK,.003)
            C((0,.043,-.225),Z,.034,.022,TEAM);C((0,.043,-.33),Z,.0315,.007,ACC);C((0,.043,-.40),Z,.0315,.009,GLOW);C((0,-.022,-.115),X,.040,.021,ACC,.007);C((0,-.022,-.115),X,.020,.0245,GLOW,.003);B((0,.092,-.05),(.011,.009,.075),.005,BLACK);B((0,.030,.135),(.016,.030,.045),.012,BLACK);B((0,-.026,-.205),(.017,.018,.036),.012,BLACK)
        elif w==3:
            B((0,.036,-.045),(.032,.040,.135),.016,WHITE);S((.031,.036,-.03),(.004,.018,.060),.004,TEAM);d=rbox(p,V(0,.045,-.265),(.060,.036,.085),.020);d=np.maximum(d,-rbox(p,V(0,.045,-.345),(.050,.026,.075),.014));O.append((d,WHITE))
            for i in range(-1,2): O.append((rbox(p,V(.031*i,.045,-.29),(.011,.018,.045),.006,rot('z',45)),GLOW))
            B((0,.088,-.255),(.046,.006,.070),.004,ACC);B((0,.004,-.255),(.046,.007,.070),.004,ACC)
            for i in range(4): C((0,.010,-.165+.0*i),Z,.0,.0,BLACK) if 0 else None
            C((0,-.004,-.165),Z,.021,.060,BLACK,.008);B((0,.028,.125),(.018,.032,.045),.013,BLACK);B((0,.080,-.03),(.012,.010,.05),.005,BLACK)
        elif w==4:
            C((0,.040,-.035),Z,.041,.130,WHITE,.012);S((.036,.040,-.03),(.009,.013,.075),.007,TEAM);C((0,.040,-.255),Z,.0125,.115,BLACK)
            for i in range(4): O.append((tor(p,V(0,.040,-.190-.043*i),Z,.034-.0045*i,.0068),GLOW if i%2==0 else ACC))
            for a in(0,2.094,4.188): O.append((cone(p,V(.040*math.sin(a),.040+.040*math.cos(a),-.150),V(.014*math.sin(a),.040+.014*math.cos(a),-.350),.0050,.0040),BLACK))
            C((0,.095,-.035),Z,.0175,.070,ACC,.007);C((0,.095,-.035),Z,.0195,.018,BLACK);O.append((cone(p,V(0,.095,-.105),V(0,.055,-.155),.006,.006),BLACK));B((0,.030,.125),(.015,.028,.045),.012,BLACK);C((0,.040,-.378),Z,.009,.010,GLOW,.003);B((0,-.020,-.135),(.015,.020,.034),.011,BLACK)
        elif w==5:
            tb=np.maximum(cyl(p,V(0,.060,-.110),Z,.060,.225,.012),-cyl(p,V(0,.060,-.30),Z,.043,.15,.006));O.append((tb,WHITE));O.append((np.maximum(cyl(p,V(0,.060,-.335),Z,.072,.028,.010),-cyl(p,V(0,.060,-.34),Z,.045,.06,.003)),TEAM));C((0,.060,-.235),Z,.030,.010,GLOW);C((0,.060,-.02),Z,.0645,.014,ACC);C((0,.060,-.165),Z,.0645,.009,ACC);S((.060,.062,-.090),(.007,.022,.045),.006,BLACK)
            for i in range(3): S((.066,.062,-.115+.025*i),(.003,.014,.005),.002,GLOW)
            C((0,.060,.122),Z,.050,.016,BLACK,.008);B((0,.132,-.075),(.011,.016,.050),.007,BLACK);C((0,.140,-.13),Z,.013,.010,ACC);B((0,-.024,-.175),(.017,.036,.022),.012,BLACK)
        elif w==6:
            B((0,.032,-.030),(.023,.036,.155),.014,WHITE);S((.0225,.030,-.05),(.003,.012,.085),.003,TEAM);S((.0145,.036,-.36),(.0055,.018,.185),.005,WHITE);B((0,.036,-.355),(.0055,.010,.180),.004,GLOW)
            for i in range(4): B((0,.036,-.225-.085*i),(.024,.024,.009),.006,BLACK if i<3 else ACC)
            C((0,.098,-.055),Z,.0205,.095,BLACK,.006);C((0,.098,-.145),Z,.027,.018,BLACK);C((0,.098,-.160),Z,.021,.004,GLOW,.002);C((0,.098,.038),Z,.024,.014,BLACK);C((0,.098,.052),Z,.017,.003,GLOW,.001);S((.0,.074,-.02),(.008,.012,.010),.004,ACC);S((.0,.074,-.09),(.008,.012,.010),.004,ACC);st=rbox(p,V(0,.022,.175),(.015,.034,.070),.012);st=np.maximum(st,-rbox(p,V(0,.016,.165),(.03,.014,.034),.010));O.append((st,WHITE));B((0,.018,.248),(.017,.042,.010),.007,BLACK);B((0,-.018,-.150),(.013,.022,.030),.010,BLACK)
        elif w==7:
            B((0,.030,-.040),(.029,.036,.125),.016,WHITE);C((0,.036,-.235),Z,.039,.080,TEAM,.010);O.append((np.maximum(cyl(p,V(0,.036,-.315),Z,.046,.016,.006),-cyl(p,V(0,.036,-.33),Z,.031,.05,.003)),ACC));C((0,.036,-.302),Z,.030,.006,GLOW);g=cyl(p,V(0,.095,-.075),Z,.048,.040,.014);g=np.maximum(g,p[...,1]*0-9);O.append((np.maximum(g,-(abs(p[...,2]+.075)-.026)),BLACK))
            for i in range(5): a=i*1.257+.3;O.append((ln(p-V(.026*math.cos(a),.095+.026*math.sin(a),-.075))-.0165,GLOW))
            O.append((tor(p,V(0,.095,-.075),Z,.046,.004),BLACK));B((0,.028,.110),(.016,.030,.045),.012,BLACK);B((0,-.018,-.215),(.016,.022,.040),.012,BLACK)
        elif w==8:
            B((0,.032,-.030),(.028,.036,.120),.015,WHITE);S((.027,.034,-.03),(.004,.014,.070),.004,TEAM);C((0,.036,-.160),Z,.045,.018,BLACK,.007);O.append((ln(p-V(0,.036,-.262))-.036,BLACK));O.append((tor(p,V(0,.036,-.262),(Z+Y*.5)/1.118,.057,.0058),GLOW));O.append((tor(p,V(0,.036,-.262),(Z-X*.7)/1.2207,.049,.0048),GLOW))
            for a in(.52,2.618,4.712): O.append((cone(p,V(.040*math.cos(a),.036+.040*math.sin(a),-.165),V(.070*math.cos(a),.036+.070*math.sin(a),-.265),.0085,.0075),WHITE));O.append((cone(p,V(.070*math.cos(a),.036+.070*math.sin(a),-.265),V(.042*math.cos(a),.036+.042*math.sin(a),-.345),.0075,.004),ACC))
            C((0,.088,-.025),X,.022,.018,ACC,.006);C((0,.088,-.025),X,.011,.021,GLOW,.002);B((0,.028,.110),(.016,.030,.045),.012,BLACK);B((0,-.020,-.120),(.015,.020,.030),.011,BLACK)
        else:
            B((0,.034,-.030),(.027,.038,.145),.014,BLACK);S((.026,.036,-.04),(.004,.016,.095),.004,TEAM)
            for s in(-1,1): B((0,.036+.027*s,-.325),(.016,.0095,.165),.006,WHITE)
            B((0,.036,-.32),(.005,.007,.160),.003,GLOW)
            for i in range(5): B((0,.036,-.205-.062*i),(.020,.043,.006),.004,ACC if i%2 else BLACK)
            C((0,.090,-.03),Z,.014,.085,GLOW,.006);C((0,.090,-.03),Z,.017,.012,BLACK);C((0,.090,-.105),Z,.018,.010,BLACK);C((0,.090,.045),Z,.018,.010,BLACK);B((0,.028,.135),(.017,.034,.050),.013,WHITE);B((0,-.018,-.150),(.014,.020,.034),.011,BLACK)
        return O
    m=mesh(L,(-.10,-.14,-.58),(.10,.17,.27),.0045);return save(f'gun{w}',m)
def job(a): return globals()[a[0]](*a[1:])
if __name__=='__main__':
    os.makedirs(OUT,exist_ok=True)
    json.dump({'bones':BONES,'parents':PAR,'joints':[[[round(float(x),4) for x in rig(g)[b]] for b in BONES] for g in(0,1)]},open(f'{OUT}/rig.json','w'))
    jobs=[('build_head',g) for g in(0,1)]+[('hair',k) for k in range(5)]+[('gear',o) for o in range(6)]+[('body',g,o) for g in(0,1) for o in range(6)]+[('gun',w) for w in range(1,10)]
    flt=sys.argv[1:]
    jobs=[j for j in jobs if not flt or j[0] in flt or ''.join(map(str,j)) in flt]
    with ProcessPoolExecutor(2) as ex:
        for r in ex.map(job,jobs): print(*r,flush=True)
