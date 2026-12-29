"""Fabrique les sons, la musique et les textures du jeu (tout est original)."""
import numpy as np, wave, os
from PIL import Image, ImageFilter
R=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','assets');SR=32000;rng=np.random.default_rng(1)
def save(n,x,g=.8):
    x=np.asarray(x);x=x/(abs(x).max()+1e-9)*g
    w=wave.open(f'{R}/snd/{n}.wav','wb');w.setnchannels(1);w.setsampwidth(2);w.setframerate(SR);w.writeframes((x*32767).astype('<i2').tobytes());w.close()
def T(d): return np.arange(int(SR*d))/SR
def sweep(f0,f1,d,k=6,shape='sin'):
    t=T(d);f=f1+(f0-f1)*np.exp(-t*k);p=2*np.pi*np.cumsum(f)/SR
    return np.sin(p) if shape=='sin' else np.sign(np.sin(p))*.5+np.sin(p)*.5 if shape=='sq' else 2*((p/2/np.pi)%1)-1
def env(d,a=.003,k=8):
    t=T(d);return np.minimum(1,t/a)*np.exp(-t*k)*np.minimum(1,(d-t)/.01)
def noise(d): return rng.uniform(-1,1,int(SR*d))
def lp(x,a):
    n=max(1,int(1/a));return np.convolve(x,np.hanning(n+2)[1:-1]/np.hanning(n+2).sum(),'same')
save('w1',sweep(1900,420,.2,18,'sq')*env(.2,k=16)+.2*noise(.2)*env(.2,k=60))
save('w2',sweep(1300,300,.11,26,'saw')*env(.11,k=26)+.5*noise(.11)*env(.11,k=50),.6)
save('w3',(sweep(700,90,.4,14,'saw')+.8*noise(.4)*np.exp(-T(.4)*14))*env(.4,k=9))
t=T(.4);save('w4',(np.sin(2*np.pi*230*t)+.6*np.sin(2*np.pi*467*t+3*np.sin(2*np.pi*35*t))+.3*np.sin(2*np.pi*930*t))*np.hanning(len(t))**.3,.35)
save('w5',(sweep(260,60,.55,7)+.6*lp(noise(.55),.2))*env(.55,k=6))
save('w6',(sweep(3200,120,.75,9,'saw')*.7+sweep(1600,60,.75,6)+.4*noise(.75)*np.exp(-T(.75)*20))*env(.75,k=5))
save('w7',(sweep(300,900,.25,10)+.3*sweep(600,1800,.25,10))*env(.25,k=12))
save('w8',(sweep(90,340,.6,4)+.4*sweep(181,683,.6,4))*env(.6,.05,4))
save('w9',(sweep(4200,200,.5,12,'saw')+.5*noise(.5)*np.exp(-T(.5)*25))*env(.5,k=7))
b=(lp(noise(1.1),.05)*2.5+sweep(140,32,1.1,7)*1.4+.5*noise(1.1)*np.exp(-T(1.1)*18))*env(1.1,k=4.5);save('boom',np.tanh(b*1.6),.95)
save('bigboom',np.tanh(2*(lp(noise(2.4),.02)*4+sweep(110,24,2.4,3)*1.5)*env(2.4,k=2)),.98)
t=T(1.6);save('hole',(np.sin(2*np.pi*55*t+6*np.sin(2*np.pi*3*t))+.5*lp(noise(1.6),.1)*2)*np.hanning(len(t))**.5,.7)
save('hit',(np.sin(2*np.pi*1250*T(.09))+.4*np.sin(2*np.pi*2500*T(.09)))*env(.09,k=35),.6)
save('head',(np.sin(2*np.pi*1760*T(.22))+.6*np.sin(2*np.pi*2637*T(.22)))*env(.22,k=16),.7)
save('kill',np.concatenate([np.sin(2*np.pi*f*T(.09))*env(.09,k=14) for f in(660,990)]+[np.sin(2*np.pi*1320*T(.2))*env(.2,k=12)]),.6)
save('hurt',(sweep(320,150,.2,10,'saw')*.6+lp(noise(.2),.2))*env(.2,k=14),.7)
save('die',(sweep(520,70,.6,5,'sq'))*env(.6,k=5),.6)
save('jump',sweep(260,480,.14,12)*env(.14,k=14),.35)
save('djump',(sweep(380,820,.2,10)+.3*noise(.2)*np.exp(-T(.2)*20))*env(.2,k=11),.4)
save('dash',lp(noise(.28),.35)*np.hanning(int(SR*.28)),.5)
save('pad',(sweep(120,900,.45,5)+.4*sweep(240,1800,.45,5))*env(.45,k=6),.6)
save('step',lp(noise(.07),.12)*env(.07,k=45),.35)
save('land',(lp(noise(.14),.06)*2+sweep(120,55,.14,14))*env(.14,k=22),.5)
save('pick',np.concatenate([np.sin(2*np.pi*f*T(.07))*env(.07,k=12) for f in(523,784,1046)]),.45)
save('weapon',np.concatenate([(np.sign(np.sin(2*np.pi*f*T(.06)))*.4+np.sin(2*np.pi*f*T(.06)))*env(.06,k=12) for f in(392,587,784)]),.45)
save('spawn',(sweep(200,1200,.5,3)+.5*sweep(300,1800,.5,3))*np.hanning(int(SR*.5)),.4)
save('empty',np.sign(np.sin(2*np.pi*180*T(.05)))*env(.05,k=50),.3)
save('beep',np.sin(2*np.pi*1000*T(.08))*env(.08,k=20),.55)
save('ui',np.sin(2*np.pi*720*T(.05))*env(.05,k=40),.3)
save('ok',np.concatenate([np.sin(2*np.pi*f*T(.06))*env(.06,k=20) for f in(600,900)]),.35)
def ch(fs,d=.5,k=5): return sum((np.sin(2*np.pi*f*T(d))+.3*np.sin(4*np.pi*f*T(d))) for f in fs)*env(d,.005,k)
save('good',np.concatenate([ch((392,494,587),.16,6),ch((494,587,784),.16,6),ch((587,784,988),.6,4)]),.6)
save('bad',np.concatenate([ch((392,466,554),.2,6),ch((330,392,466),.6,4)]),.5)
save('go',np.concatenate([ch((440,660),.5,5)]),.6)
save('streak',np.concatenate([ch((f,f*1.5),.09,8) for f in(440,554,659,880)]),.5)
# musiques
def note(n): return 440*2**((n-69)/12)
def song(name,bpm,chords,arp,lead,drum=True,g=.6):
    b=60/bpm;L=int(SR*b*4*len(chords));o=np.zeros(L+SR*2)
    def put(x,at,v=1.):
        i=int(at*SR);o[i:i+len(x)]+=x[:len(o)-i]*v
    kick=sweep(150,42,.28,22)*env(.28,k=11);hat=np.diff(noise(.05),prepend=0)*env(.05,k=60);sn=(lp(noise(.2),.6)+.5*sweep(260,170,.2,20))*env(.2,k=18)
    for c,(root,sh) in enumerate(chords):
        t0=c*4*b
        for s in range(16):
            t=t0+s*b/4;f=note(root-24+(12 if s%8 in(3,6) else 0));d=b/4*.95
            x=sum(((f*k*T(d))%1*2-1) for k in(1,1.005));put(lp(x,.09)*env(d,k=7),t,.55)
            n=root+sh[arp[s]%len(sh)]+12*(arp[s]//len(sh));x=np.sign(np.sin(2*np.pi*note(n)*T(b*.4)))*.5+np.sin(2*np.pi*note(n)*T(b*.4));put(lp(x,.25)*env(b*.4,k=11),t,.13);put(lp(x,.12)*env(b*.4,k=11),t+b*.75,.05)
            if drum and s%2: put(hat,t,.16)
        pd=sum(np.sin(2*np.pi*note(root+q)*T(4*b)*(1+dt)) for q in sh for dt in(-.002,.002));put(pd*np.hanning(len(pd))**.4,t0,.05)
        if drum:
            for q in range(4): put(kick,t0+q*b,.95)
            for q in(1,3): put(sn,t0+q*b,.4)
        for s,n,ln in lead[c%len(lead)]:
            d=ln*b;tt=T(d);x=np.sin(2*np.pi*note(n)*tt+.8*np.sin(2*np.pi*note(n)*2*tt)+.12*np.sin(2*np.pi*5.5*tt));put(x*env(d,.02,1.6),t0+s*b,.2);put(x*env(d,.02,1.6),t0+s*b+b*.75,.07)
    o[:SR*2]+=o[L:L+SR*2];save(name,np.tanh(o[:L]*1.1),g)
m=(0,3,7,10);M=(0,4,7,11)
song('music1',126,[(57,m),(53,M),(60,M),(55,(0,4,7,9))]*2,[0,2,4,1,3,5,2,4,0,3,5,2,4,6,3,1],[[(0,76,1.5),(2,72,1),(3,74,1)],[(0,72,2),(2.5,69,1.4)],[(0,79,1.5),(2,76,1.5)],[(0,74,3)],[(0,76,.7),(1,79,.7),(2,81,1.8)],[(0,77,2),(2.5,76,1.4)],[(0,72,1),(1,76,1),(2,79,2)],[(0,74,1.5),(2,71,2)]])
song('music2',140,[(52,m),(52,m),(48,M),(50,(0,4,7,9))]*2,[0,0,3,0,5,0,2,4,0,0,3,0,6,5,3,2],[[],[(2,71,.5),(2.5,74,.5),(3,76,1)],[(0,79,1.5),(2,76,1.5)],[(0,74,1),(1,69,2)],[(0,76,3)],[],[(0,72,.7),(1,76,.7),(2,79,1.6)],[(0,78,1),(1.5,74,2)]])
song('menu',96,[(57,m),(60,M),(53,M),(52,m)]*2,[0,3,5,3,2,4,6,4,0,3,5,3,1,4,5,2],[[],[(0,72,2),(2,76,2)],[(0,77,3)],[(0,71,2),(2,74,2)],[(0,76,3)],[(0,79,2),(2.5,76,1.5)],[(0,72,1),(1,74,1),(2,77,2)],[(0,71,4)]],True,.5)
# textures (niveaux de gris, raccordables)
S=512
def tile_noise(cells,seed):
    g=np.random.default_rng(seed).uniform(0,1,(cells,cells));i=np.arange(S)*cells/S;a=i.astype(int);f=i-a;f=f*f*(3-2*f);b=(a+1)%cells
    A=g[a][:,a];B=g[a][:,b];C=g[b][:,a];D=g[b][:,b];fx=f[None];fy=f[:,None];return (A*(1-fx)+B*fx)*(1-fy)+(C*(1-fx)+D*fx)*fy
fb=sum(tile_noise(c,c)*w for c,w in((4,.4),(8,.25),(16,.15),(64,.12),(256,.08)))
def out(n,h,albedo):
    Image.fromarray((np.clip(albedo,0,1)*255).astype('uint8')).save(f'{R}/tex/{n}.png')
    dx=(np.roll(h,-1,1)-np.roll(h,1,1))*4;dy=(np.roll(h,-1,0)-np.roll(h,1,0))*4;l=np.sqrt(dx*dx+dy*dy+1)
    Image.fromarray(((np.dstack([-dx/l,-dy/l,1/l])*.5+.5)*255).astype('uint8')).save(f'{R}/tex/{n}_n.png')

y,x=np.mgrid[0:S,0:S]
n=np.random.default_rng(5).uniform(0,1,(S,S));wv=(np.sin(x*2*np.pi/4)*np.sin(y*2*np.pi/4))*.5+.5
gr=np.clip(.45+.35*(fb-.5)*2+.18*(n-.5)+.16*(wv-.5),0,1);Image.fromarray((np.dstack([gr,np.clip(fb*1.2-.1+.25*(n-.5),0,1),n])*255).astype('uint8')).save(f'{R}/tex/grain.png')
