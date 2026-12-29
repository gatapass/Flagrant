"""Textures et enseignes, toutes fabriquees ici (couleur + relief/rugosite)."""
import numpy as np, os, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy.ndimage import gaussian_filter as gf
R=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','assets','tex');S=1024
FB=os.path.join(R,'..','Poppins-Bold.ttf')
FD='/usr/share/fonts/truetype/google-fonts/ofl/archivoblack/';FD=[os.path.join(FD,f) for f in os.listdir(FD) if f.endswith('.ttf')][0]
FA='/usr/share/fonts/truetype/google-fonts/ofl/anton/';FA=[os.path.join(FA,f) for f in os.listdir(FA) if f.endswith('.ttf')][0]
y,x=np.mgrid[0:S,0:S].astype(np.float32)
def tn(c,seed,c2=None):
    c2=c2 or c;g=np.random.default_rng(seed).uniform(0,1,(c2,c))
    def ax(n):
        i=np.arange(S)*n/S;a=i.astype(int);f=i-a;return a,(a+1)%n,f*f*(3-2*f)
    a,b,fx=ax(c);d,e,fy=ax(c2);fy=fy[:,None]
    return ((g[d][:,a]*(1-fx)+g[d][:,b]*fx)*(1-fy)+(g[e][:,a]*(1-fx)+g[e][:,b]*fx)*fy).astype(np.float32)
def fbm(seed,o=((3,.35),(7,.25),(15,.17),(34,.12),(90,.07),(256,.04))): return sum(tn(c,seed+c)*w for c,w in o)
def hx(c): return np.array([int(c[i:i+2],16)/255 for i in(0,2,4)],np.float32)
def col(*c): return np.broadcast_to(hx(c[0]),(S,S,3)).copy()
def mix(a,b,t): return a+(b-a)*np.clip(t,0,1)[...,None]
def st(a,b,v): t=np.clip((v-a)/(b-a),0,1);return t*t*(3-2*t)
def out(n,c,h,r,k=6.):
    """c couleur 0-1, h relief, r rugosite"""
    Image.fromarray((np.clip(c,0,1)*255).astype('uint8')).save(f'{R}/{n}.png')
    dx=(np.roll(h,-1,1)-np.roll(h,1,1))*k;dy=(np.roll(h,-1,0)-np.roll(h,1,0))*k;l=np.sqrt(dx*dx+dy*dy+1)
    Image.fromarray((np.dstack([-dx/l*.5+.5,-dy/l*.5+.5,np.clip(r,0,1)])*255).astype('uint8')).save(f'{R}/{n}_n.png')
def grid(px,py,ox=0,oy=0):
    X=(x+ox)%px;Y=(y+oy)%py;return np.minimum(np.minimum(X,px-X),np.minimum(Y,py-Y))
def cellrnd(px,py,seed,off=None):
    i=((x+(0 if off is None else off))//px).astype(int)%int(S/px);j=(y//py).astype(int)%int(S/py);return np.random.default_rng(seed).uniform(0,1,(int(S/py)+1,int(S/px)+1)).astype(np.float32)[j,i]
N=fbm(1);N2=fbm(50);fine=np.random.default_rng(3).normal(0,1,(S,S)).astype(np.float32);fine=gf(fine,.8,mode='wrap')*1.6
def scratches(seed,n=60,w=1):
    im=Image.new('L',(S,S));d=ImageDraw.Draw(im);g=np.random.default_rng(seed)
    for _ in range(n):
        a=g.uniform(0,S,2);t=g.uniform(0,6.3);l=g.uniform(20,170);d.line([tuple(a),(a[0]+l*math.cos(t),a[1]+l*math.sin(t))],int(g.uniform(60,220)),w)
    return np.asarray(im.filter(ImageFilter.GaussianBlur(.6)),np.float32)/255
def cracks(seed,k=7):
    g=np.random.default_rng(seed);P=g.uniform(0,S,(k*k,2));d1=np.full((S,S),1e9,np.float32);d2=d1.copy();wx=x+60*(N-.5)*2+18*(tn(40,seed)-.5);wy=y+60*(N2-.5)*2+18*(tn(40,seed+1)-.5)
    for q in P:
        dx=abs((wx-q[0])%S);dx=np.minimum(dx,S-dx);dy=abs((wy-q[1])%S);dy=np.minimum(dy,S-dy);d=np.hypot(dx,dy);m=d<d1;d2=np.where(m,d1,np.minimum(d2,d));d1=np.where(m,d,d1)
    return d2-d1
Cr=cracks(8,6)
# --- beton : dalles, coulures, fissures, gravillons
g=grid(512,512);j=st(2,7,g);cr=np.where(N2>.52,st(1.2,4.5,Cr),1);base=.60+.30*(N-.5)+.05*fine;stain=st(.52,.68,fbm(21));c=np.dstack([base*1.02,base,base*.97]);c*=(1-.28*stain)[...,None];c*=(.35+.65*j)[...,None];c*=(.45+.55*cr)[...,None];spk=tn(256,77);c*=(1-.25*(spk>.86))[...,None];out('beton',c,j*.8+cr*.5+N*.6+fine*.05,.80-.18*stain+.05*fine)
# --- bitume mouille par endroits
b=.17+.07*(N-.5)+.055*fine;c=np.dstack([b,b,b*1.06]);wet=st(.50,.62,fbm(33));cr=np.where(N>.5,st(1,4,Cr),1);c*=(1-.35*wet)[...,None];c*=(.5+.5*cr)[...,None];out('bitume',c,fine*.22*(1-wet*.8)+cr*.5,.92-.62*wet)
# --- carrelage piscine
g=grid(64,64);j=st(1.5,4,g);cr1=cellrnd(64,64,5);t=.80+.14*cr1;c=np.dstack([t*.70,t*.96,t*1.0]);band=(cellrnd(64,64,9)>.93);c=mix(c,col('19a7b8'),band*.75);dirt=st(.55,.75,fbm(61));c=mix(c,col('5f7d72'),dirt*.45);c=mix(col('8fa5a5')*.8,c,j);out('piscine',c,j*1.0+cr1*.12,.16+.55*(1-j)+.35*dirt)
# --- damier verni
s=((x//128).astype(int)+(y//128).astype(int))%2;g=grid(128,128);j=st(.8,2.5,g);c=np.where(s[...,None]==0,hx('e9e6ee'),hx('17151f'));scf=scratches(5,130);c=c*(.90+.2*(N-.5))[...,None];c=mix(c,col('8c8794'),scf*.35);c*=(.55+.45*j)[...,None];out('damier',c,j*.5,.12+.25*N+.4*scf)
# --- moquette de salle d'arcade
im=Image.new('RGB',(S,S),(17,13,40));d=ImageDraw.Draw(im);gg=np.random.default_rng(12);P=['ff2fa0','18e0e0','ffe135','8a4dff','ff7a1f','3df58a']
def wrapd(f):
    for ox in(-S,0,S):
        for oy in(-S,0,S): f(ox,oy)
for i in range(46):
    cx,cy=gg.uniform(0,S,2);a=gg.uniform(0,6.28);cc='#'+P[i%6];k=i%5;r=gg.uniform(26,58)
    def f(ox,oy):
        X,Y=cx+ox,cy+oy
        if k==0: d.line([(X+math.cos(a)*(t-3)*r*.42-math.sin(a)*(-1)**t*r*.3,Y+math.sin(a)*(t-3)*r*.42+math.cos(a)*(-1)**t*r*.3) for t in range(7)],cc,9,'curve')
        elif k==1: d.polygon([(X+r*.7*math.cos(a+q*2.094),Y+r*.7*math.sin(a+q*2.094)) for q in range(3)],outline=cc,width=7)
        elif k==2: d.arc([X-r*.7,Y-r*.7,X+r*.7,Y+r*.7],math.degrees(a),math.degrees(a)+230,cc,9)
        elif k==3:
            for q in range(4): d.ellipse([X+(q%2)*22-6,Y+(q//2)*22-6,X+(q%2)*22+6,Y+(q//2)*22+6],cc)
        else: d.line([(X,Y),(X+r*math.cos(a),Y+r*math.sin(a))],cc,13)
    wrapd(f)
c=np.asarray(im,np.float32)/255;c*=(.80+.35*(N-.5)+.10*fine)[...,None];w=st(.55,.72,fbm(71));c=mix(c,col('2a2436'),w*.45);out('moquette',c,fine*.3,.95+0*N)
# --- crepi pastel (teinte par la carte), taches et coulures
drip=st(.55,.8,tn(70,4,3)*.6+tn(23,5,4)*.4);b=.86+.16*(N-.5)+.05*fine;c=np.dstack([b,b*.985,b*.97]);c*=(1-.20*drip)[...,None];pe=st(.60,.63,fbm(91));c=mix(c,col('9a938c'),pe*.55);out('crepi',c,(1-pe)*.35+N*.5+fine*.13,.86+0*N)
# --- briques peintes
row=(y//64).astype(int);X=(x+(row%2)*64)%128;Y=y%64;gd=np.minimum(np.minimum(X,128-X),np.minimum(Y,64-Y))+2.2*(tn(100,8)-.5);j=st(2,6,gd);rr=cellrnd(128,64,17,(row%2)*64);b=.62+.30*rr+.16*(N-.5)+.04*fine;c=np.dstack([b,b*.97,b*.95]);c=mix(col('8d8780'),c,j);pe=st(.58,.62,fbm(95));c=mix(c,np.dstack([.62+.2*rr,.36+.15*rr,.28+.1*rr]),pe*j*.75);out('brique',c,j*1.1+rr*.25+fine*.08,.88-.05*j)
# --- planches de jetee
pw=128;X=x%pw;j=st(1.5,5,np.minimum(X,pw-X));rr=cellrnd(pw,S,31);off=(rr*S).astype(int);yy=(y+off)%S;e=st(1.5,5,np.minimum(yy%512,512-yy%512));grn=tn(128,41,6)*.5+tn(256,42,10)*.3+np.sin((x+12*tn(9,44,5))*.55)*.10;b=.60+.26*(rr-.5)+.34*(grn-.45)+.03*fine;c=np.dstack([b*1.0,b*.80,b*.62]);gry=st(.45,.65,fbm(45));c=mix(c,np.dstack([b*.80,b*.79,b*.78]),gry*.7);nail=np.minimum(np.hypot(X-24,yy%512-26),np.hypot(X-104,yy%512-26));c*=(.22+.78*j*e)[...,None];c=mix(c,col('33302e'),1-st(4,6,nail));out('planches',c,j*e*1.0+grn*.35,.80+.1*grn)
# --- tole peinte, rivets, rouille
g=grid(512,256);j=st(1.5,5,g);rx=np.minimum(x%512,512-x%512);ry=np.minimum(y%256,256-y%256);riv=st(7,4,np.hypot(np.abs((x%64)-32),ry-16))*(ry<30);sc=scratches(9,150);ru=st(.60,.66,fbm(101)+.10*(1-st(4,26,g)));b=.82+.13*(N-.5)+.02*fine;c=np.dstack([b,b,b*1.01]);c=mix(c,np.dstack([.42+.2*N2,.23+.1*N2,.13+.05*N2]),ru*.85);c=mix(c,col('b9bcc4'),sc*.5);c*=(.35+.65*j)[...,None];out('tole',c,j*.9+riv*.9-ru*.2,.38+.45*ru+.10*N)
# --- tole ondulee
w=np.sin(x*2*np.pi/64);h=np.clip(w*1.8,-1,1);sc=scratches(19,120);ru=st(.60,.67,fbm(111)+.06*(y/S));b=.80+.10*(N-.5)+.10*h;c=np.dstack([b,b,b]);c=mix(c,np.dstack([.45+.2*N2,.25+.1*N2,.14+.05*N2]),ru*.85);c=mix(c,col('c9ccd2'),sc*.4);out('ondulee',c,h*2.2,.45+.4*ru,5)
# --- caillebotis metal strie
a=((x+y)%64);bb=((x-y)%64);dm=np.maximum(st(9,6,abs(((x+y)%128)-64))*(((x-y)%128)<70)*(((x-y)%128)>18),st(9,6,abs(((x-y+64)%128)-64))*(((x+y+64)%128)<70)*(((x+y+64)%128)>18));b=.46+.14*(N-.5)+.20*dm+.02*fine;gr=st(.55,.7,fbm(121));c=np.dstack([b,b*1.01,b*1.05]);c=mix(c,col('2f2a28'),gr*.5);out('strie',c,dm*1.0,.34+.4*gr)
# --- roche
h=.5*fbm(131,((4,.4),(9,.3),(20,.2),(60,.1)))+.35*st(0,40,Cr)+.15*fbm(141);b=.30+.55*(h-.3);c=np.dstack([b*1.08,b*.86,b*.78]);c=mix(c,col('2a1a1c'),1-st(1,14,Cr));out('roche',c,h*3,.92+0*N,8)
# --- glace
cr=st(.6,3.2,Cr);cr2=scratches(29,220);b=.80+.18*(N-.5);c=np.dstack([b*.78,b*.94,b*1.03]);c=mix(col('f4fbff'),c,cr);c=mix(c,col('f8fdff'),cr2*.6);fr=st(.56,.72,fbm(151));c=mix(c,col('eef6fa'),fr*.7);out('glace',c,cr*.25-cr2*.2+fr*fine*.1,.07+.6*fr+.3*cr2)
# --- panneau lunaire / labo
g=grid(256,256);j=st(1.5,6,g);g2=grid(64,64);sm=cellrnd(256,256,41)>.62;j2=np.where(sm,st(1,3,g2),1);ho=st(9,7,np.hypot(x%256-22,y%256-22))+st(9,7,np.hypot(x%256-234,y%256-234));sc=scratches(39,90);b=.80+.10*(cellrnd(256,256,42)-.5)+.08*(N-.5);c=np.dstack([b,b,b*1.03])*(.40+.60*j*j2)[...,None];c*=(1-.5*ho)[...,None];c=mix(c,col('8e90a0'),sc*.4);out('panneau',c,j*1.0+j2*.5-ho*.5,.32+.2*N)
# --- terrazzo
c=col('d9d2d6');gg=np.random.default_rng(6);im=Image.fromarray((c*255).astype('uint8'));d=ImageDraw.Draw(im)
for i in range(2300):
    X,Y=gg.uniform(0,S,2);r=gg.uniform(3,13);a=gg.uniform(0,6.3);cc=['#ff6fb5','#35c9c9','#f2c230','#6b4ab8','#8f8a94','#ffffff','#3a3546'][gg.integers(7)];P=[(r*(.6+.5*gg.uniform())*math.cos(a+k*1.257),r*(.6+.5*gg.uniform())*math.sin(a+k*1.257)) for k in range(5)]
    for ox in(-S,0,S):
        for oy in(-S,0,S):
            if -20<X+ox<S+20 and -20<Y+oy<S+20: d.polygon([(X+ox+q[0],Y+oy+q[1]) for q in P],cc)
c=np.asarray(im,np.float32)/255;g=grid(512,512);j=st(1.5,3.5,g);c*=(.92+.18*(N-.5))[...,None];c=mix(col('b98d3a'),c,j);out('terrazzo',c,j*.3,.14+.2*N)
# --- facades de nuit : fenetres allumees
im=Image.new('RGB',(S,S),(22,20,40));d=ImageDraw.Draw(im);em=Image.new('RGB',(S,S));de=ImageDraw.Draw(em);gg=np.random.default_rng(16)
for i in range(16):
    for k in range(16):
        X,Y=i*64,k*64;on=gg.uniform()<.42;cc=['#ffd08a','#ffb35c','#8fe9ff','#ff8ad0','#fff0c8'][gg.integers(5)];d.rectangle([X+12,Y+12,X+52,Y+50],'#0b0c18');d.line([X,Y+60,X+64,Y+60],'#2f2b52',4)
        if on:
            de.rectangle([X+13,Y+13,X+51,Y+49],cc)
            if gg.uniform()<.5: de.rectangle([X+13,Y+13,X+51,Y+13+int(gg.uniform(6,30))],'#201828')
            if gg.uniform()<.3: de.rectangle([X+24,Y+28,X+34,Y+49],'#201828')
        d.line([X+32,Y+12,X+32,Y+50],'#1b1a30',3);de.line([X+32,Y+12,X+32,Y+50],'#000000',3)
c=np.asarray(im,np.float32)/255*(.8+.5*(N-.3))[...,None];out('immeuble',c,0*N,.5+0*N);Image.fromarray((np.asarray(em,np.float32)*(.75+.5*N)[...,None]).clip(0,255).astype('uint8')).save(f'{R}/immeuble_e.png')
# --- plastique uni leger grain, feuillage, tissu raye
out('lisse',np.dstack([.90+.10*(N-.5)]*3),N*.1,.30+.2*N);out('tissu',np.dstack([np.where((x//128)%2==0,.95,.95)]*3)*(.9+.08*fine[...,None]),fine*.2+np.sin(y*.8)*.1,.9+0*N)
out('feuille',np.dstack([(.72+.5*(N-.5)+.10*np.sin(x*.4))]*3),np.sin(x*.4)*.2,.55+0*N)

# ================= atlas d'enseignes, affiches, ecrans (noms inventes)
A=2048;at=Image.new('RGB',(A,A),(0,0,0));pos={};cur=[0,0,0]
def place(n,im):
    w,h=im.size
    if cur[0]+w>A: cur[0]=0;cur[1]+=cur[2];cur[2]=0
    assert cur[1]+h<=A,n;at.paste(im,(cur[0],cur[1]));pos[n]=[(cur[0]+1.5)/A,(cur[1]+1.5)/A,(cur[0]+w-1.5)/A,(cur[1]+h-1.5)/A];cur[0]+=w;cur[2]=max(cur[2],h)
def neon(n,txt,c,c2=None,w=512,h=128,font=FD,frame=True,bg=(13,11,26)):
    im=Image.new('RGB',(w,h),bg);L=Image.new('RGB',(w,h));d=ImageDraw.Draw(L);sz=h
    while True:
        f=ImageFont.truetype(font,sz);bb=d.textbbox((0,0),txt,font=f)
        if bb[2]-bb[0]<w*.86 and bb[3]-bb[1]<h*.56: break
        sz-=2
    p=((w-bb[2]-bb[0])/2,(h-bb[3]-bb[1])/2);core=Image.new('RGB',(w,h));dc=ImageDraw.Draw(core);d.text(p,txt,font=f,fill='#'+c);dc.text(p,txt,font=f,fill='#ffffff')
    if frame: d.rounded_rectangle([7,7,w-8,h-8],18,outline='#'+(c2 or c),width=6);dc.rounded_rectangle([9,9,w-10,h-10],16,outline='#ffffff',width=2)
    l=np.asarray(L,np.float32);k=np.asarray(core.filter(ImageFilter.GaussianBlur(1.2)),np.float32);ero=np.asarray(core.filter(ImageFilter.MinFilter(5)),np.float32)
    gl=sum(np.dstack([gf(l[...,i],s) for i in range(3)])*q for s,q in((4,.55),(14,.45),(34,.35)));o=np.asarray(im,np.float32)+gl+l*.75+ero*.55
    place(n,Image.fromarray(o.clip(0,255).astype('uint8')))
for a in [('fluo','FLUO','ff2fa0','18e0e0'),('arcade','ARCADE','18e0e0','ff2fa0'),('video','VIDÉO CLUB','ffe135','ff2fa0'),('glaces','GLACES','ff7ac0','7df0ff'),('snack','SNACK','ff7a1f','ffe135'),('disco','DISCO','b06bff','ff2fa0'),('laser','LASER','3df58a','18e0e0'),('roller','ROLLER','ff2fa0','ffe135'),('pizza','PIZZA','ff5a3c','3df58a'),('coiffure','COIFFURE','7df0ff','b06bff'),('disques','DISQUES','ffb020','b06bff'),('drive','DRIVE-IN 88','ff2fa0','ffe135'),('lagon','LAGON','18e0e0','ffe135'),('flamingo','FLAMINGO','ff5ab0','ffb020'),('polaro','POLARO','7df0ff','ffffff'),('volcan','VOLCAN PARK','ff5a1f','ffe135'),('ouvert','OUVERT','ff4a4a','18e0e0'),('hotel','HÔTEL','ff2fa0','7df0ff'),('plume','PLUME-1','7df0ff','b06bff'),('skate','SKATE CITY','3df58a','ff2fa0')]: neon(*a)
def poster(n,seed,w=256,h=384,t=None):
    g=np.random.default_rng(seed);pal=[['#ff2fa0','#18e0e0','#ffe135','#241a52'],['#ff7a1f','#8a4dff','#3df58a','#fff4e0'],['#18c0d8','#ff5ab0','#ffe9a8','#1b1440'],['#ffd23f','#ff3b6b','#2b2a72','#8ff0ea']][seed%4];im=Image.new('RGB',(w,h),pal[3]);d=ImageDraw.Draw(im)
    if seed%3==0:
        for i in range(h): q=i/h;d.line([0,i,w,i],tuple(int(a*(1-q)+b*q) for a,b in zip((90,20,120),(255,120,90))))
        r=w*.33;cx,cy=w/2,h*.42;d.ellipse([cx-r,cy-r,cx+r,cy+r],'#ffe135')
        for i in range(6): d.rectangle([0,cy+r*.05+i*r*.17,w,cy+r*.05+i*r*.17+3+i*1.7],(190,70,110))
        d.rectangle([0,h*.70,w,h],'#1b1040')
        for i in range(-9,10): d.line([w/2+i*9,h*.70,w/2+i*60,h],'#18e0e0',2)
        for i in range(7): yy=h*.70+(h*.3)*(i/7)**1.8;d.line([0,yy,w,yy],'#18e0e0',2)
    else:
        for i in range(15):
            X,Y=g.uniform(0,w),g.uniform(0,h*.85);r=g.uniform(14,62);cc=pal[i%3];k=i%5
            if k==0:d.ellipse([X-r,Y-r,X+r,Y+r],cc)
            elif k==1:d.polygon([(X,Y-r),(X+r,Y+r*.7),(X-r,Y+r*.7)],cc)
            elif k==2:d.line([(X-r+q*r/3,Y+(-1)**q*r*.25) for q in range(8)],cc,9)
            elif k==3:
                for q in range(16):d.ellipse([X+(q%4)*13-3,Y+(q//4)*13-3,X+(q%4)*13+3,Y+(q//4)*13+3],cc)
            else:d.rectangle([X-r,Y-r*.35,X+r,Y+r*.35],cc)
    if t:
        f=ImageFont.truetype(FA,int(h*.15));bb=d.textbbox((0,0),t,font=f)
        while bb[2]>w*.92: f=ImageFont.truetype(FA,int(f.size*.93));bb=d.textbbox((0,0),t,font=f)
        d.rectangle([0,h*.80,w,h],'#120d28');d.text(((w-bb[2])/2,h*.90-(bb[3]+bb[1])/2),t,font=f,fill='#ffffff')
    a=np.asarray(im,np.float32);nn=np.asarray(Image.fromarray((N[:h,:w]*255).astype('uint8')),np.float32)/255 if w<=S else 1;a=a*(.80+.4*(nn[...,None]-.4));place(n,Image.fromarray(a.clip(0,255).astype('uint8')))
for i,t in enumerate(['TOURNÉE 1989','ZÉRO GRAVITÉ','NUIT FLUO','MÉGA BOUM','LASER GAME','GRAND PRIX','SODA ZOOM','STEREO MIX']): poster(f'aff{i}',i,t=t)
for i in range(6): # ecrans d'arcade
    g=np.random.default_rng(80+i);im=Image.new('RGB',(40,32),['#0a0820','#10041c','#04141c','#140a04','#04100a','#0c0c22'][i]);d=ImageDraw.Draw(im);P=['#ff2fa0','#18e0e0','#ffe135','#3df58a','#ff7a1f','#ffffff']
    if i%3==0:
        for r in range(3):
            for c0 in range(7):
                m=g.integers(0,2,(4,3));m[0,1]=1
                for a in range(4):
                    for b in range(5): 
                        if m[a,min(b,4-b)]: d.point((c0*5+3+b-(b>4),r*6+4+a),P[r])
        d.rectangle([18,27,22,28],'#ffffff');d.line([20,20,20,24],P[2])
    elif i%3==1:
        for k in range(-8,9): d.line([20+k,14,20+k*7,32],'#5a2fa0')
        for k in range(5): d.line([0,14+k*k,40,14+k*k],'#5a2fa0')
        d.ellipse([14,3,26,15],'#ffb020');d.rectangle([17,24,23,28],P[0]);d.rectangle([18,22,22,24],P[1])
    else:
        for c0 in range(8):
            for r in range(4): d.rectangle([c0*5,r*3+3,c0*5+3,r*3+4],P[(r+c0*i)%5])
        d.rectangle([14,29,24,29],'#fff');d.point((22,20),'#fff')
    im=im.resize((240,192),Image.NEAREST);a=np.asarray(im,np.float32);a[::6]*=.45;a=a+gf(a,(5,5,0))*.5;place(f'ecr{i}',Image.fromarray(a.clip(0,255).astype('uint8')))
def vend(n,c,t):
    im=Image.new('RGB',(200,384),c);d=ImageDraw.Draw(im);d.rectangle([14,60,140,330],'#1a1626');g=np.random.default_rng(len(t))
    for r in range(5):
        for k in range(4): X=22+k*30;Y=70+r*52;cc=['#ff3b6b','#18c0d8','#ffe135','#3df58a','#ff7a1f'][g.integers(5)];d.rounded_rectangle([X,Y,X+21,Y+38],4,cc);d.rectangle([X,Y+13,X+21,Y+22],'#ffffff')
        d.line([14,112+r*52,140,112+r*52],'#c8c8d8',4)
    d.rectangle([152,120,188,190],'#e8e8f0');[d.rectangle([156+k%3*10,128+k//3*13,163+k%3*10,137+k//3*13],'#33304a') for k in range(12)];d.rectangle([150,230,190,262],'#0d0b18');d.rectangle([30,342,130,374],'#0d0b18');f=ImageFont.truetype(FD,38);bb=d.textbbox((0,0),t,font=f);d.text(((200-bb[2])/2,6),t,font=f,fill='#ffffff');place(n,im)
vend('vend0','#d81f6f','ZOOM');vend('vend1','#0f8fb0','GLOU')
def mural(n,seed,w=1024,h=256):
    im=Image.new('RGB',(w,h));d=ImageDraw.Draw(im);g=np.random.default_rng(seed);A1,B1=[((255,70,150),(255,190,90)),((20,190,200),(120,80,230)),((255,120,60),(140,40,160))][seed%3]
    for i in range(w): q=i/w;d.line([i,0,i,h],tuple(int(a*(1-q)+b*q) for a,b in zip(A1,B1)))
    for i in range(34):
        X,Y=g.uniform(0,w),g.uniform(0,h);r=g.uniform(14,60);cc=['#ffe135','#18e0e0','#ff2fa0','#ffffff','#241a52'][i%5];k=i%6
        if k==0:d.ellipse([X-r,Y-r,X+r,Y+r],outline=cc,width=9)
        elif k==1:d.polygon([(X,Y-r),(X+r,Y+r*.7),(X-r,Y+r*.7)],cc)
        elif k==2:d.line([(X-r*2+q*r*.6,Y+(-1)**q*r*.3) for q in range(8)],cc,11)
        elif k==3:
            for q in range(25):d.ellipse([X+(q%5)*15-4,Y+(q//5)*15-4,X+(q%5)*15+4,Y+(q//5)*15+4],cc)
        elif k==4:d.pieslice([X-r,Y-r,X+r,Y+r],g.uniform(0,360),g.uniform(0,360)+180,cc)
        else:d.polygon([(X,Y),(X+r*2.4,Y-r*.4),(X+r*2.2,Y),(X-r*.2,Y+r*.4)],cc)
    a=np.asarray(im,np.float32)*(.72+.55*(np.asarray(Image.fromarray(N).resize((w,h)))[...,None]-.35));place(n,Image.fromarray(a.clip(0,255).astype('uint8')))
for i in range(3): mural(f'mur{i}',i)
im=Image.new('RGB',(256,256),(16,12,30));d=ImageDraw.Draw(im);d.ellipse([8,8,248,248],'#2a2638');d.ellipse([22,22,234,234],'#0d0b14');[d.ellipse([128-r,128-r,128+r,128+r],outline='#24202f',width=3) for r in range(46,100,9)];d.ellipse([84,84,172,172],'#3b3650');d.ellipse([96,92,150,140],'#5a5476');place('hp',im.filter(ImageFilter.GaussianBlur(1)))
im=Image.new('RGB',(256,128),(240,240,244));d=ImageDraw.Draw(im);[d.polygon([(i*64-64,128),(i*64,0),(i*64+32,0),(i*64-32,128)],'#1a1826') for i in range(6)];place('chev',im)
im=Image.new('RGB',(256,160),(238,232,222));d=ImageDraw.Draw(im);d.rectangle([0,52,256,108],'#ff5a9e');f=ImageFont.truetype(FD,44);d.text((28,52),'POLARO',font=f,fill='#ffffff');d.rectangle([118,0,138,52],'#cbb78f');d.rectangle([118,108,138,160],'#cbb78f');place('carton',im)
im=Image.new('RGB',(256,256),(30,26,44));d=ImageDraw.Draw(im);d.ellipse([10,10,246,246],'#8d8a9c');[d.pieslice([24,24,232,232],a,a+34,'#1b1926') for a in range(0,360,51)];d.ellipse([100,100,156,156],'#5b586c');[d.ellipse([r,r,256-r,256-r],outline='#6e6b80',width=3) for r in range(30,120,22)];place('ventilo',im)
im=Image.new('RGB',(256,128),(16,22,14));d=ImageDraw.Draw(im);f=ImageFont.truetype(FD,46)
for k,(t,y0) in enumerate((('19.89',8),('08.05',64))): d.rounded_rectangle([12,y0,244,y0+52],6,'#26331c');d.text((46,y0-6),t,font=f,fill='#c8ff5a')
place('prix',im)
at.save(f'{R}/atlas.png');import json;json.dump(pos,open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'raw','atlas.json'),'w'))
print(len(pos),'images dans l atlas, hauteur utilisee',cur[1]+cur[2])
