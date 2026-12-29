"""Genere et verifie les cartes (maps/*.json). Usage : python3 tools/gen_maps.py [dossier_apercus]"""
import json, math, sys, os
import numpy as np
G=20.0
ROOT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','maps')

class Map:
    def __init__(s,key,name,env):
        s.key=key;s.name=name;s.env=env;s.boxes=[];s.spawns=[];s.flags=[None,None];s.picks=[];s.pads=[];s.deco=[];s.sites=[[],[]];s.zones=[]
    def box(s,x0,x1,y0,y1,z0,z1,c,m=True):
        b=dict(p=[(x0+x1)/2,(y0+y1)/2,(z0+z1)/2],s=[x1-x0,y1-y0,z1-z0],r=[0,0],c=c)
        s.boxes.append(b)
        if m: s.boxes.append(dict(p=[-b['p'][0],b['p'][1],-b['p'][2]],s=b['s'],r=[0,0],c={'t0':'t1'}.get(c,c)))
    def ramp(s,x,w,z0,y0,z1,y1,c,m=True):
        """surface de (z0,y0) a (z1,y1)"""
        L=math.hypot(z1-z0,y1-y0);t=.5;a=math.atan2(y1-y0,abs(z1-z0));sg=1 if z1>z0 else -1
        n=np.array([0,math.cos(a),-math.sin(a)*sg]);c0=np.array([x,(y0+y1)/2,(z0+z1)/2])-n*t/2
        # Rx(p) envoie +z vers (0,-sin p,cos p)
        for k in ([1,-1] if m else [1]):
            s.boxes.append(dict(p=[c0[0]*k,c0[1],c0[2]*k],s=[w,t,L],r=[-math.degrees(a)*sg*k,0],c=c))
    def neon(s,x0,x1,y0,y1,z0,z1,m=True):
        for k in ((1,-1) if m else (1,)):
            s.deco.append(dict(k='b',p=[(x0+x1)/2*k,(y0+y1)/2,(z0+z1)/2*k],s=[x1-x0,y1-y0,z1-z0],c='glow',e=1))
    def edge(s,x0,x1,y,z0,z1):
        d=.06
        s.neon(x0,x1,y-.07,y+.07,z0-d,z0);s.neon(x0,x1,y-.07,y+.07,z1,z1+d);s.neon(x0-d,x0,y-.07,y+.07,z0,z1);s.neon(x1,x1+d,y-.07,y+.07,z0,z1)
    def city(s,seed,r0,r1,base=-40):
        g=np.random.default_rng(seed)
        for i in range(60):
            a=i/60*2*math.pi+g.uniform(-.04,.04);d=g.uniform(r0,r1);h=g.uniform(35,80)+(-20 if base<-50 else 0);w=g.uniform(6,11)
            x,z=d*math.cos(a),d*math.sin(a)
            s.deco.append(dict(k='b',p=[x,base+h/2+10,z],s=[w,h,w],c='trim',e=0))
            s.deco.append(dict(k='b',p=[x,base+h+10.2,z],s=[w*.7,.4,w*.7],c=['glow','ff4fa0','19c8c0'][i%3],e=1))
    def site(s,x,y,z): s.sites[0].append([x,y,z]);s.sites[1].append([-x,y,-z])
    def spawn(s,x,y,z,yaw):
        s.spawns.append(dict(p=[x,y,z],yaw=yaw,team=0));s.spawns.append(dict(p=[-x,y,-z],yaw=(yaw+180)%360,team=1))
    def flag(s,x,y,z): s.flags=[[x,y,z],[-x,y,-z]]
    def pick(s,t,x,y,z,m=True):
        s.picks.append(dict(t=t,p=[x,y,z]))
        if m: s.picks.append(dict(t=t,p=[-x,y,-z]))
    def pad(s,a,b,T):
        G=s.env['grav'];v=[(b[0]-a[0])/T,(b[1]-a[1]+G/2*T*T)/T,(b[2]-a[2])/T]
        for k in (1,-1):
            s.pads.append(dict(p=[a[0]*k,a[1],a[2]*k],to=[b[0]*k,b[1],b[2]*k],v=[v[0]*k,v[1],v[2]*k]))

def E(**k):
    d=dict(grav=20,fric=1.0,kill=-24,fogd=.003,energy=1.2,amb=.8);d.update(k);return d
def quai():
    m=Map('quai','Jetée Flamingo',E(desc="Deux jetées face à face, la mer tout en bas, une passerelle en zigzag.",top='2b3f8f',hor='ffb27a',gnd='c98aa8',sun='ffd2a0',sun_dir=[-32,-60],fog='e8a48c',kill=-28,
      pal=dict(floor='5d6480',wall='e9dcc6',trim='3c4260',crate='b8703f',metal='8a93ad',glow='ffe08a')))
    m.box(-17,17,-2,0,33,59,'floor')
    m.box(-17,17,0,4,51,59,'wall')
    for x in(-13,13): m.ramp(x,5,41,0,51,4,'floor')
    m.box(-5,5,4,5.1,51.1,51.6,'t0')
    for x in(-8,8):
        for z in(52.2,57.6): m.box(x-.4,x+.4,4,9,z-.4,z+.4,'metal')
    m.box(-9,9,9,9.6,51,58.6,'t0')
    m.box(-16.4,16.4,4,5.1,58.4,58.9,'trim')
    for x in(-16.9,16.4): m.box(x,x+.5,4,5.1,51.2,58.9,'trim')
    m.box(-9,-5.5,0,2.4,38,40,'p:cabine'); m.box(9.5,12.5,0,1.2,37.5,39,'p:comptoir'); m.box(-2,1.5,0,2.2,44,45.6,'p:arcade')
    m.box(4,8,-.6,0,10,33,'metal')
    m.box(-9,9,-1.2,0,-10,10,'floor',False); m.box(-5,5,-4,-1.2,-6,6,'trim',False)
    m.box(-6.3,-3.5,0,2.4,-5.5,-.9,'p:cabine')
    m.box(20,28,1.5,2.5,-7,7,'wall'); m.box(22,26,-1,1.5,-4,4,'trim'); m.box(27.4,27.9,2.5,3.6,-6.9,6.9,'t0')
    m.pad((14,0,36),(24,2.5,4.5),1.8); m.pad((-14,0,36),(-24,2.5,4.5),1.8); m.pad((21,2.5,0),(5.5,0,-5),1.2)
    for x,z in((-10,55),(10,55),(-10,43.5),(6,48.5),(-6,48.5),(4,43)): m.spawn(x,4 if z>51 else 0,z,0)
    m.flag(0,4,55); m.site(-10,4,54.5); m.site(0,0,41); m.zones=[[0,0,6.5],[0,0,41],[0,0,-41],[24,2.5,3],[-24,2.5,-3]]
    m.pick('w5',0,0,0,False);m.pick('w6',25.5,2.5,0);m.pick('arm',0,0,8.5);m.pick('w2',-3,0,36);m.pick('w3',14,4,56);m.pick('w4',-14,4,56);m.pick('hp',7,0,41);m.pick('hp',6,0,22);m.pick('hp',-9,0,42)
    return m
def bocal():
    m=Map('bocal','Aquaparc Lagon',E(desc="La grande piscine est vidée : deux plages en hauteur, une passerelle au milieu.",top='0d3b4f',hor='5fd0c5',gnd='0b2a3a',sun='e6fff6',sun_dir=[-58,35],energy=1.0,amb=.9,fog='2c7f88',fogd=.006,
      pal=dict(floor='35566b',wall='7fb0b5',trim='1e3646',crate='d9784f',metal='a9c4c9',glow='7dfff0')))
    m.box(-23,23,-1,0,-23,23,'floor',False)
    m.box(-23,23,0,11,22,23,'wall'); m.box(22,23,0,11,-22,22,'wall')
    m.box(-22,22,0,4,16,22,'trim'); m.ramp(-18,5,6,0,16,4,'floor')
    m.box(-2.2,2.2,3.5,4,-16,16,'metal',False)
    m.box(-.8,.8,0,3.5,-.8,.8,'p:pilier',False)
    m.box(6,9,0,2.3,3.4,6,'p:cabine'); m.box(-10.5,-7,0,1.2,8,9.6,'p:comptoir'); m.box(12.6,15.6,0,2.2,8.4,9.8,'p:casier')
    m.box(5,8,4,5.1,16.1,16.5,'t0'); m.box(12,20,4,5.1,16.1,16.5,'t0'); m.box(-14,-6,4,5.1,16.1,16.5,'t0')
    m.pad((10,0,12.5),(10,4,18.5),1.15)
    for x,y,z in((-8,4,19.5),(4,4,20),(17,4,18.4),(-19,4,20),(3,0,12),(-12,0,13)): m.spawn(x,y,z,0)
    m.flag(16,4,20); m.site(17,4,19); m.site(-3,0,12); m.zones=[[0,4,0],[-4.5,0,12],[4.5,0,-12],[18,0,0],[-18,0,0]]
    m.pick('w4',0,4,0,False);m.pick('w5',19.5,0,12);m.pick('w3',4,0,0);m.pick('w2',-12,4,19);m.pick('w6',-20.5,4,18);m.pick('arm',19,0,-2);m.pick('hp',-4,0,13);m.pick('hp',12,0,3)
    return m
def marche():
    m=Map('marche','Galerie Fluo',E(desc="Un centre commercial déserté : trois allées de boutiques, la terrasse du snack au centre.",top='3f7fd0',hor='fbe6b8',gnd='caa46a',sun='fff0cc',sun_dir=[-48,40],energy=1.0,expo=.66,fog='f2d9a8',
      pal=dict(floor='b08a5c',wall='dcc7a0',trim='8c5a3c',crate='4f8f78',metal='b9b0a0',glow='ffd15c')))
    m.box(-21,21,-1,0,-34,34,'floor',False)
    m.box(-21,21,0,8,33,34,'wall'); m.box(20,21,0,8,-33,33,'wall')
    m.box(-20,-14.5,0,5,22,23,'wall'); m.box(-9.5,9.5,0,5,22,23,'wall'); m.box(14.5,20,0,5,22,23,'wall')
    m.box(-14.5,-9.5,3.6,5,22.1,22.9,'t0'); m.box(9.5,14.5,3.6,5,22.1,22.9,'t0')
    m.box(-6,6,0,4,-10,10,'wall',False); m.ramp(0,5,20,0,10,4,'trim')
    m.box(-5.9,-3,4,5.1,9.4,9.9,'t0'); m.box(3,5.9,4,5.1,9.4,9.9,'t0'); m.box(-1.6,1.6,4,5.2,2,3.2,'p:jardin')
    m.box(11,15,0,2.3,5.5,9.5,'p:arcade');
    m.box(-15,-11,0,1.1,12.4,14.6,'p:jardin'); m.box(-15.4,-12.6,0,2.3,-1.2,1.2,'p:cabine')
    m.box(-6,-3,0,2.1,26,27.1,'p:distrib'); m.box(3,6,0,2.1,26,27.1,'p:distrib')
    m.pad((9,0,0),(3,4,-3.5),1.15)
    for x,z in((-16,30),(-9,30),(9,30),(16,30),(-12,26),(12,26)): m.spawn(x,0,z,0)
    m.flag(0,0,30); m.site(-10,0,28); m.site(-9,0,7); m.zones=[[0,4,-6.5],[-17,0,10],[17,0,-10],[12,0,26],[-12,0,-26]]
    m.pick('w5',0,4,0,False);m.pick('w4',18,0,16);m.pick('w6',0,4,8);m.pick('w2',-12,0,19);m.pick('w3',12,0,19);m.pick('arm',18,0,1);m.pick('hp',-18,0,8);m.pick('hp',18,0,26)
    return m
def relais():
    m=Map('relais','Drive-In 88',E(desc="Un resto de bord de route, deux pompes à essence, la nuit : petit et nerveux.",top='120a33',hor='7a2f86',gnd='1a1030',sun='b9a6ff',sun_dir=[-50,150],energy=.8,amb=1.1,fog='4a1f66',fogd=.005,
      pal=dict(floor='3a3d57',wall='c9c3e6',trim='54486e',crate='7d5bd0',metal='9aa0c4',glow='ff4fa0')))
    m.box(-20,20,-1,0,-26,26,'floor',False)
    m.box(-20,20,0,7,25,26,'trim'); m.box(19,20,0,7,-25,25,'trim')
    m.box(-7,-1.6,0,3.5,4.5,5,'wall'); m.box(1.6,7,0,3.5,4.5,5,'wall')
    m.box(6.5,7,0,3.5,1.6,4.5,'wall'); m.box(6.5,7,0,3.5,-4.5,-1.6,'wall')
    m.box(-7,7,3.5,4,-5,5,'metal',False)
    m.box(-2.4,2.4,0,1.1,-.5,.5,'p:comptoir',False)
    m.box(7,10.4,3.5,4,-5,-2,'metal'); m.ramp(8.7,3.4,8,0,-2,4,'trim')
    m.box(-6.8,-2,4,5,4.4,4.8,'t0'); m.box(2,6.8,4,5,4.4,4.8,'t0')
    m.box(-9,3,5,5.5,13,17,'t0')
    for x in(-7,1): m.box(x-.3,x+.3,0,5,14.7,15.3,'metal'); 
    m.box(-4.2,-1.8,0,1.8,14.5,15.5,'p:pompe')
    m.box(12.4,14.8,0,2.3,12.4,17.8,'p:van'); m.box(-15.6,-13.6,0,1.35,5.8,10.4,'p:voiture')
    m.pad((4.5,0,8.5),(4.5,4,1.8),1.2)
    for x,z in((-15,22),(-8,22.5),(0,22.5),(8,22),(16,22),(-15,16)): m.spawn(x,0,z,0)
    m.flag(4,0,21); m.site(8,0,17); m.site(-11,0,13); m.zones=[[0,4,0],[-11.5,0,13],[11.5,0,-13],[16,0,2],[-16,0,-2]]
    m.pick('w5',0,4,0,False);m.pick('w4',4.5,0,0);m.pick('w3',17,0,14);m.pick('w2',-11,0,18.5);m.pick('w6',5,4,-3);m.pick('arm',-17,0,2);m.pick('hp',0,0,9);m.pick('hp',17,0,8)
    return m
def usine():
    m=Map('usine','Volcan Park',E(desc="Une attraction de fête foraine qui a mal tourné : la lave est vraie.",top='1b1012',hor='a8481f',gnd='ff6a1f',sun='ffc48a',sun_dir=[-55,-140],energy=.9,amb=1.0,fog='7a3018',fogd=.006,kill=-3.2,lava=-4,
      pal=dict(floor='4b4a52',wall='6d5f5c',trim='34323a',crate='c25a2c',metal='8f8a88',glow='ffab3d')))
    m.box(-23,23,-1.5,0,8,23,'floor'); m.box(8,23,-1.5,0,-8,8,'floor')
    m.box(-24,24,-6,11,23,24,'wall'); m.box(23,24,-6,11,-23,23,'wall')
    m.box(-1.6,1.6,-.6,0,-8,8,'metal',False)
    m.box(15,23,0,4.5,-8,8,'trim'); m.ramp(19,5,19,0,8,4.5,'metal'); m.ramp(20,5,-19,0,-8,4.5,'metal')
    m.box(-15,15,4,4.5,-1.6,1.6,'metal',False)
    m.box(-12,-9.8,0,2.6,11,13,'p:roche'); m.box(9.8,12,0,2.6,11,13,'p:roche')
    m.box(-4,-1,0,1.2,13.2,14.8,'p:caisse'); m.box(3,7,0,2.3,12.5,14.5,'p:roche'); m.box(-19,-16,0,2.2,21.3,22.7,'p:arcade')
    m.box(15.1,15.6,4.5,5.6,2.4,7.6,'t0'); m.box(15.1,15.6,4.5,5.6,-7.6,-2.4,'t0')
    m.pad((12.5,0,4),(18,4.5,3),1.2)
    for x,z in((-13,20),(-7,20),(7,20),(13,20),(-4,18),(4,18)): m.spawn(x,0,z,0)
    m.flag(0,0,21); m.site(-7,0,16); m.site(20,4.5,4); m.zones=[[0,4.5,0],[0,0,17],[0,0,-17],[20,4.5,0],[-20,4.5,0]]
    m.pick('w5',0,4.5,0,False);m.pick('w4',0,0,4);m.pick('w6',21.5,4.5,0);m.pick('w3',-9,0,9.7);m.pick('w2',9,0,17);m.pick('arm',10.5,0,0);m.pick('hp',-15,0,12);m.pick('hp',17,4.5,-5)
    return m
def frigo():
    m=Map('frigo','Entrepôt Polaro',E(desc="La réserve d'un marchand de glaces, moins vingt : le sol glisse entre les rayonnages.",top='9fd4f2',hor='c4e4f4',gnd='b9dcee',sun='ffffff',sun_dir=[-65,20],energy=.75,amb=.8,expo=.62,fog='cfeaf7',fogd=.006,fric=.28,
      pal=dict(floor='7fb2cc',wall='b9d3e0',trim='5f86a3',crate='e2574c',metal='7fa0b8',glow='4fc3ff')))
    m.box(-22,22,-1,0,-32,32,'floor',False)
    m.box(-22,22,0,10,31,32,'wall'); m.box(21,22,0,10,-31,31,'wall')
    for x0,x1,z0,z1 in((-15,-12,3,19),(-7,-4,-10,6),(1.5,4.5,11.6,21),(8,11,2,14)): m.box(x0,x1,0,2.6,z0,z1,'p:rack')
    m.box(15,18,0,2.6,6,18,'p:rack')
    for x0,z0 in((-14.6,5),(2,14),(8.6,4),(15.6,14)): m.box(x0,x0+1.8,2.6,3.7,z0,z0+1.8,'p:cartons')
    m.box(-8,8,0,1.2,24,24.8,'t0')
    m.pad((0,0,7),(9.5,2.6,10.5),1.1); m.pad((-10,0,14),(-13.5,2.6,14),1.05); m.pad((13,0,19),(16.5,2.6,10),1.1)
    for x,z in((-17,28),(-11,28),(-5,28),(5,28),(11,28),(17,28)): m.spawn(x,0,z,0)
    m.flag(0,0,28.5); m.site(-10,0,25.5); m.site(12,0,24); m.zones=[[0,0,0],[-1.5,0,17],[1.5,0,-17],[17,0,1],[-17,0,-1]]
    m.pick('w5',0,0,2.5);m.pick('w6',9.5,2.6,12.5);m.pick('w4',-13.5,2.6,17.5);m.pick('w3',-18,0,12);m.pick('w2',6,0,17);m.pick('arm',16.5,2.6,8);m.pick('hp',-9.5,0,7);m.pick('hp',19.5,0,22)
    return m
def plume():
    m=Map('plume','Station Plume',E(desc="Une boîte de nuit en orbite. Gravité légère : on saute très haut, on tombe très bas.",top='05061a',hor='1d2a6b',gnd='0a0c25',sun='dfe8ff',sun_dir=[-40,70],energy=1.3,amb=.9,fog='141a45',fogd=.002,grav=8,kill=-30,stars=1,
      pal=dict(floor='6a72a0',wall='dfe3f5',trim='3d4377',crate='c78bff',metal='97a0cc',glow='8be9ff')))
    m.box(-12,12,-1,0,24,44,'floor'); m.box(-8,8,-4,-1,28,40,'trim')
    m.box(-12,12,0,1.1,43.5,44,'trim'); m.box(-5,-2,0,2.2,34.4,35.8,'p:enceinte'); m.box(4,8,0,1.2,36.5,38,'p:caisse')
    m.box(-10,10,2,3,-10,10,'wall',False); m.box(-6,6,-1,2,-6,6,'trim',False)
    m.ramp(-6,4,24,0,10,3,'metal')
    m.box(-3,3,3,7,-3,3,'floor',False)
    m.box(5,7,3,4.3,4,7,'p:caisse')
    m.box(18,27,4,5,-6,6,'floor'); m.box(20,25,2,4,-3,3,'trim'); m.box(26.4,26.9,5,6.1,-5.9,5.9,'t0')
    m.box(16,24,1,2,18,26,'floor')
    m.pad((9,0,29),(0,7,1.5),2.8); m.pad((8.3,3,0),(21.5,5,0),2.2); m.pad((19,5,-4),(6,3,-6.5),1.8); m.pad((-10,0,29),(-21.5,5,3),2.8)
    m.pad((10,0,34),(20,2,23),1.8); m.pad((20,2,20),(21.5,5,3.5),2.2); m.pad((17.5,2,24),(8.5,0,31.6),1.6)
    for x,z in((-9,40),(-3,40),(3,41),(9,41),(-9,33),(1,33)): m.spawn(x,0,z,0)
    m.flag(0,0,41); m.site(-7.5,0,37); m.site(1,0,29); m.zones=[[-1.5,3,6.5],[0,0,30],[0,0,-30],[23,5,1],[-23,5,-1]]
    m.pick('w5',0,7,0,False);m.pick('w6',24.5,5,0);m.pick('w4',5,3,1.5);m.pick('w3',-9.5,0,25.5);m.pick('w2',3,0,33);m.pick('arm',22.5,2,24);m.pick('hp',-8.5,3,3);m.pick('hp',8,0,42)
    return m
def toits():
    m=Map('toits','Toits Néon',E(desc="De toit en toit au-dessus de la ville, sous les enseignes.",top='07142e',hor='2f6fa0',gnd='0a1a30',sun='bcd8ff',sun_dir=[-45,-30],energy=.9,amb=1.05,fog='1d4a70',fogd=.004,kill=-22,
      pal=dict(floor='46566e',wall='b7c6d8',trim='2c3a52',crate='d8a23c',metal='8aa0b8',glow='ffe14d')))
    m.box(-14,14,-1,0,26,46,'floor'); m.box(-13,13,-60,-1,27,45,'trim')
    m.box(8,24,2,3,-10,10,'floor'); m.box(9,23,-60,2,-9,9,'trim')
    m.box(-8,8,2.5,3,-1.6,1.6,'metal',False)
    m.ramp(11,4,26,0,10,3,'metal'); m.ramp(-11,4,26,0,10,3,'metal')
    m.box(-13.9,-9.5,0,1.1,26.1,26.1+.5,'t0') if 0 else None
    m.box(-7,7,0,1.1,26.1,26.6,'t0')
    m.box(-4,4,0,2.6,34,38,'wall')
    m.box(-13.9,13.9,0,1.1,45.4,45.9,'trim')
    m.box(-11,-8,0,1.3,33,35,'p:clim'); m.box(8,10.4,0,2.2,37,39.4,'p:clim')
    m.box(14,18,3,6,-2,2,'wall'); m.box(12,14,3,4.3,5,7,'p:clim'); m.box(23.4,23.9,3,4.1,-9.9,9.9,'t0')
    m.pad((6,0,31),(16,6,0),2.0); m.pad((-6,0,31),(-20,3,5),1.9)
    for x,z in((-10,42),(-4,42),(4,42),(10,42),(-10,38),(6.2,35.5)): m.spawn(x,0,z,0)
    m.flag(0,0,43); m.site(-8,0,40); m.site(0,0,30); m.zones=[[0,3,0],[0,0,30],[0,0,-30],[20,3,4],[-20,3,-4]]
    m.pick('w5',0,3,0,False);m.pick('w6',16,6,0);m.pick('w4',21.5,3,-7);m.pick('w3',12,0,42.5);m.pick('w2',-12.3,0,31);m.pick('arm',21.5,3,7.5);m.pick('hp',10,3,0);m.pick('hp',0,0,32)
    return m
def skate():
    m=Map('skate','Skate City',E(desc="Un skatepark bétonné entre deux immeubles : des rampes partout, on prend de la hauteur.",kill=-20,pal={}))
    m.box(-22,22,-1,0,-30,30,'floor',False)
    m.box(-22,22,0,8,29,30,'wall'); m.box(21,22,0,8,-29,29,'wall')
    m.box(-10,10,0,2.8,22,29,'trim'); m.ramp(-6,8,15,0,22,2.8,'floor'); m.ramp(6,8,15,0,22,2.8,'floor')
    m.box(-2,2,2.8,3.8,22.1,22.6,'t0'); m.box(-10,-9.6,2.8,3.8,22.4,28.8,'t0'); m.box(9.6,10,2.8,3.8,22.4,28.8,'t0')
    m.box(-4,4,0,1.6,-3,3,'trim',False); m.ramp(0,8,8,0,3,1.6,'floor')
    m.box(-1.8,1.8,1.6,2.7,-.35,.35,'t0',False)
    m.box(15.5,21,0,2.4,-7,7,'trim'); m.ramp(18.2,5,13,0,7,2.4,'floor'); m.ramp(18.2,5,-13,0,-7,2.4,'floor')
    m.box(15.6,16.1,2.4,3.5,-6.8,-2,'t0')
    m.box(-13.4,-11,0,2.4,3,9,'p:conteneur'); m.box(9,12.4,0,2.2,10.6,11.9,'p:enceinte'); m.box(-19,-16.6,0,2.3,18.5,23.9,'p:van'); m.box(14,17,0,1.2,20,21.4,'p:caisse')
    m.pad((12,0,4),(17.5,2.4,3),1.1)
    for x,y,z in((-7,2.8,27),(7,2.8,27),(0,2.8,24.5),(-14,0,26.5),(14,0,26.5),(18.5,0,24)): m.spawn(x,y,z,0)
    m.flag(0,2.8,27); m.site(4.5,2.8,25.5); m.site(-14.5,0,14); m.zones=[[2.6,1.6,1.8],[18.5,2.4,0],[-18.5,2.4,0],[-9,0,12],[9,0,-12]]
    m.pick('w5',-2.8,1.6,1.6);m.pick('w4',18.5,2.4,4.5);m.pick('w6',-7,2.8,24);m.pick('w2',12.5,0,17.5);m.pick('w3',-9,0,0);m.pick('arm',-18.5,0,14.5);m.pick('hp',9,0,7.5);m.pick('hp',-14.4,0,0)
    return m
ALL=(quai,bocal,marche,relais,usine,frigo,plume,toits,skate)

def overlaps(m):
    """Faces coplanaires de meme sens qui se recouvrent = scintillement"""
    A=[(np.array(b['p'])-np.array(b['s'])/2,np.array(b['p'])+np.array(b['s'])/2,b) for b in m.boxes if b['r']==[0,0]]
    for i in range(len(A)):
        for j in range(i+1,len(A)):
            a,b=A[i],A[j]
            ov=np.minimum(a[1],b[1])-np.maximum(a[0],b[0])
            for k in range(3):
                o=[q for q in range(3) if q!=k]
                if ov[o[0]]>.02 and ov[o[1]]>.02 and (abs(a[1][k]-b[1][k])<.004 or abs(a[0][k]-b[0][k])<.004) and ov[k]>.001:
                    print('  !! faces superposees axe',k,a[2]['p'],a[2]['c'],'/',b[2]['p'],b[2]['c'])
            if (ov>.02).all(): print('  !! blocs encastres',a[2]['p'],a[2]['c'],'/',b[2]['p'],b[2]['c'])

def prep(m):
    B=m.boxes;R=[]
    for b in B:
        p=math.radians(b['r'][0]);R.append([[1,0,0],[0,math.cos(p),-math.sin(p)],[0,math.sin(p),math.cos(p)]])
    m.R=np.array(R,float);m.P=np.array([b['p'] for b in B],float);m.H=np.array([b['s'] for b in B],float)/2
import numba
@numba.njit(cache=True)
def _cast(P,R,H,o,d,far):
    n=len(o);T=np.full(n,far);I=np.full(n,-1);N=np.zeros((n,3))
    for q in range(n):
        for i in range(len(P)):
            t0=-1e18;t1=1e18;ka=0;sg=1.
            for k in range(3):
                lo=0.;ld=0.
                for a in range(3): lo+=(o[q,a]-P[i,a])*R[i,a,k];ld+=d[q,a]*R[i,a,k]
                if abs(ld)<1e-9: ld=1e-9
                a0=(-H[i,k]-lo)/ld;b0=(H[i,k]-lo)/ld
                if a0>b0:a0,b0=b0,a0
                if a0>t0:t0=a0;ka=k;sg=-1. if ld>0 else 1.
                if b0<t1:t1=b0
            if t1>=t0 and t0>1e-4 and t0<T[q]:
                T[q]=t0;I[q]=i
                for a in range(3):N[q,a]=R[i,a,ka]*sg
    return T,I,N
def cast(m,o,d,far=400.): return _cast(m.P,m.R,m.H,np.asarray(o,float),np.asarray(d,float),float(far))
def cast_old(m,o,d,far=400.):
    """o,d (N,3) -> t, idx, normale"""
    n=len(o);T=np.full(n,float(far));I=np.full(n,-1);N=np.zeros((n,3))
    for i in range(len(m.P)):
        lo=(o-m.P[i])@m.R[i];ld=d@m.R[i];ld=np.where(abs(ld)<1e-9,1e-9,ld)
        a=(-m.H[i]-lo)/ld;b=(m.H[i]-lo)/ld;mn=np.minimum(a,b);t0=mn.max(1);t1=np.maximum(a,b).min(1)
        h=(t1>=t0)&(t0>1e-4)&(t0<T);k=mn.argmax(1)
        ln=np.zeros((n,3));ln[np.arange(n),k]=-np.sign(ld[np.arange(n),k])
        T[h]=t0[h];I[h]=i;N[h]=(ln@m.R[i].T)[h]
    return T,I,N
def grounds(m,x,z):
    out=[];y=30.
    while y>-15:
        t,i,_=cast(m,np.array([[x,y,z]]),np.array([[0,-1.,0]]),60)
        if i[0]<0: break
        y=y-t[0];out.append(y);y-=.01
        # sortir du volume
        while inside(m,(x,y,z)): y-=.1
    return out
def inside(m,p,r=0.):
    l=np.einsum('ij,ijk->ik',np.array(p)-m.P,m.R);return bool((abs(l)<=m.H+r).all(1).any())
def ground(m,x,y,z):
    t,i,_=cast(m,np.array([[x,y+.6,z]]),np.array([[0,-1.,0]]),2.);return y+.6-t[0] if i[0]>=0 else None
def free(m,x,y,z,r=.45):
    for h in(.75,1.2,1.75):
        l=np.einsum('ij,ijk->ik',np.array([x,y+h,z])-m.P,m.R);q=np.maximum(abs(l)-m.H,0)
        if (np.linalg.norm(q,axis=1)<r).any(): return False
    return True
def stand(m,x,y,z):
    if not free(m,x,y,z): return False
    for a in range(0,360,45):
        g=ground(m,x+.5*math.cos(math.radians(a)),y,z+.5*math.sin(math.radians(a)))
        if g is None or abs(g-y)>.55: return False
    return True
def walk(m,a,b,padok):
    n=max(2,int(math.dist(a,b)/.3));y=a[1]
    for i in range(n+1):
        t=i/n;x=a[0]+(b[0]-a[0])*t;z=a[2]+(b[2]-a[2])*t
        g=ground(m,x,y,z)
        if g is None or abs(g-y)>.25: return False
        y=g
        if not stand(m,x,y,z): return False
        for k,p in enumerate(m.pads):
            if k not in padok and math.dist((x,y,z),p['p'])<1.7: return False
    return abs(y-b[1])<.3
def drop(m,a,b):
    n=max(3,int(math.dist((a[0],a[2]),(b[0],b[2]))/.3))
    for i in range(n+1):
        t=i/n;x=a[0]+(b[0]-a[0])*t;z=a[2]+(b[2]-a[2])*t
        if not free(m,x,a[1]+.05,z): return False
        t0,i0,_=cast(m,np.array([[x,a[1]+.6,z]]),np.array([[0,-1.,0]]),30.)
        if i0[0]<0 or a[1]+.6-t0[0]<b[1]-.3: return False
        for p in m.pads:
            if math.dist((x,b[1],z),p['p'])<1.7 or math.dist((x,a[1],z),p['p'])<1.7: return False
    y=a[1]
    while y>b[1]+.1:
        if not free(m,b[0],y,b[2]): return False
        y-=.5
    return True
def nav(m):
    N=[];kind=[]
    def add(p,k=-1): N.append([round(float(v),2) for v in p]);kind.append(k);return len(N)-1
    padn=[(add(p['p'],i),add(p['to'])) for i,p in enumerate(m.pads)]
    for f in m.flags:add(f)
    for q in m.picks:add(q['p'])
    for q in m.spawns:add(q['p'])
    for q in m.sites[0]+m.sites[1]+m.zones:add(q)
    key=len(N)
    for x in np.arange(-28,28.1,2.8):
        for z in np.arange(-58.8,58.9,2.8):
            for y in grounds(m,x,z):
                if stand(m,x,y,z) and all(math.dist((x,y,z),p['p'])>1.9 for p in m.pads) and all(math.dist((x,y,z),q)>.9 for q in N): add((x,y,z))
    L=[]
    for i in range(len(N)):
        for j in range(i+1,len(N)):
            if math.dist(N[i],N[j])<4.4 and walk(m,N[i],N[j],(kind[i],kind[j])): L.append([i,j,0])
    for a,b in padn:L.append([a,b,1])
    linked={(a,b) for a,b,_ in L}|{(b,a) for a,b,_ in L}
    for i in range(len(N)):
        if kind[i]>=0: continue
        c=[]
        for j in range(len(N)):
            dy=N[i][1]-N[j][1];h=math.dist((N[i][0],N[i][2]),(N[j][0],N[j][2]))
            if 1.1<dy<9 and h<6 and kind[j]<0 and (i,j) not in linked: c.append((h,j))
        c.sort();k=0
        for h,j in c[:14]:
            if k>=2: break
            if drop(m,N[i],N[j]): L.append([i,j,2]);k+=1
    adj=[[] for _ in N];rad=[[] for _ in N]
    for a,b,k in L:
        adj[a].append(b);rad[b].append(a)
        if not k: adj[b].append(a);rad[a].append(b)
    def reach(g,s):
        S={s};st=[s]
        while st:
            for v in g[st.pop()]:
                if v not in S:S.add(v);st.append(v)
        return S
    f0=len(padn)*2;good=reach(adj,f0)&reach(rad,f0)
    bad=[(i,N[i]) for i in range(key) if i not in good]
    keep=sorted(good);ix={o:n for n,o in enumerate(keep)}
    m.nodes=[N[i] for i in keep];m.links=[[ix[a],ix[b],k] for a,b,k in L if a in ix and b in ix]
    for q in m.spawns+[dict(p=f) for f in m.flags]+m.picks+[dict(p=q) for q in m.sites[0]+m.sites[1]+m.zones]:
        if not stand(m,*q['p']): print('  !! pas debout',q)
    # trajectoires des tremplins
    G=m.env['grav']
    for p in m.pads:
        if not free(m,*p['p'],.6): print('  !! tremplin colle au mur',p['p'])
        T=2*p['v'][1]/G
        for t in np.arange(.1,6,.03):
            q=[p['p'][0]+p['v'][0]*t,p['p'][1]+p['v'][1]*t-G/2*t*t,p['p'][2]+p['v'][2]*t]
            if p['v'][1]-G*t<0 and q[1]<p['to'][1]+.1:break
            if not free(m,q[0],q[1],q[2],.4): print('  !! tremplin bloque',p['p'],np.round(q,1));break
    print(m.key,len(m.boxes),'blocs',len(m.nodes),'noeuds',len(m.links),'liens; inaccessibles:',bad)
def render(m,eye,at,path,w=960,h=540,fov=70):
    from PIL import Image
    eye=np.array(eye,float);f=np.array(at)-eye;f/=np.linalg.norm(f);r=np.cross(f,[0,1,0]);r/=np.linalg.norm(r);u=np.cross(r,f)
    s=math.tan(math.radians(fov/2));X,Y=np.meshgrid((np.arange(w)+.5)/w*2-1,1-(np.arange(h)+.5)/h*2)
    d=(f+X[...,None]*s*w/h*r+Y[...,None]*s*u).reshape(-1,3);d/=np.linalg.norm(d,axis=1)[:,None]
    o=np.repeat(eye[None],len(d),0);t,i,n=cast(m,o,d)
    hx=lambda c:np.array([int(c[k:k+2],16) for k in(0,2,4)])/255
    pal={k:hx(v) for k,v in m.env['pal'].items()};pal['t0']=hx('ff8a2b');pal['t1']=hx('19c8c0')
    C=np.array([pal[b['c']] for b in m.boxes]);e=m.env
    sky=hx(e['hor'])+(hx(e['top'])-hx(e['hor']))*np.clip(d[:,1:2]*1.6,0,1);sky=np.where(d[:,1:2]<0,hx(e['hor'])+(hx(e['gnd'])-hx(e['hor']))*np.clip(-d[:,1:2]*3,0,1),sky)
    p,y=map(math.radians,e['sun_dir']);L=np.array([math.sin(y)*math.cos(p),-math.sin(p),math.cos(y)*math.cos(p)])
    hit=i>=0;P=o+d*t[:,None];sh=np.zeros(len(d),bool);st,si,_=cast(m,P[hit]+n[hit]*.01,np.repeat(L[None],hit.sum(),0));sh[hit]=si>=0
    lam=np.clip(n@L,0,1)*np.where(sh,0,1)
    col=C[i]*(.45+.15*n[:,1:2]+.6*lam[:,None])
    img=np.where(hit[:,None],col,sky);Image.fromarray((np.clip(img,0,1).reshape(h,w,3)*255).astype('uint8')).save(path)
def jumps(m):
    """Toute surface ou l'on tient debout doit etre atteignable (marche, chute, tremplin ou double saut)."""
    g=m.env['grav'];H=(8.2**2+7.8**2)/(2*g)-.35;pts=[]
    for i,b in enumerate(m.boxes):
        if b['r']!=[0,0] or min(b['s'][0],b['s'][2])<.35: continue
        y=b['p'][1]+b['s'][1]/2;hx,hz=b['s'][0]/2,b['s'][2]/2;nx=max(1,int(hx*2/1.6));nz=max(1,int(hz*2/1.6))
        for a in range(nx):
            for c in range(nz):
                x=b['p'][0]-hx+(a+.5)*2*hx/nx;z=b['p'][2]-hz+(c+.5)*2*hz/nz
                if free(m,x,y,z,.38): pts.append((x,y,z,i))
    N=np.array(m.nodes);P=np.array([p[:3] for p in pts]);ok=np.zeros(len(P),bool);A=N.copy()
    for _ in range(30):
        D=np.hypot(P[:,None,0]-A[None,:,0],P[:,None,2]-A[None,:,2]);dy=P[:,None,1]-A[None,:,1]
        new=((D<3.2)&(dy<H)|((D<1.8)&(dy<.3))).any(1)&~ok
        if not new.any(): break
        ok|=new;A=np.concatenate([A,P[new]])
    bad={}
    for q,p in zip(ok,pts):
        if not q: bad.setdefault(p[3],p)
    walls=[k for k in bad if m.boxes[k]['p'][1]+m.boxes[k]['s'][1]/2>=4.9 and (m.boxes[k]['c'] in('wall','t0','t1','trim','metal'))]
    print('   sauts : hauteur max %.2f m ; surfaces inaccessibles :'%H,[(np.round(m.boxes[k]['p'],1).tolist(),m.boxes[k]['s'],m.boxes[k]['c']) for k in bad if k not in walls],'| hauts de murs/toits interdits :',len(walls))
    m.noclimb=walls
if __name__=='__main__':
    cams=dict(quai=((38,26,62),(-2,0,2)),bocal=((20,10,20),(-6,0,-6)),marche=((17,13,31),(-4,0,-4)),relais=((17,12,24),(-4,0,-4)),usine=((-21,10,21),(4,0,-3)),frigo=((19,9.5,30),(-6,0,-4)),plume=((38,24,50),(0,0,0)),toits=((40,26,48),(0,0,0)))
    os.makedirs(ROOT,exist_ok=True)
    import hashlib
    for f in ALL:
        if len(sys.argv)>1 and f.__name__ not in sys.argv[1:]: continue
        m=f();prep(m);overlaps(m);p=os.path.join(ROOT,m.key+'.json')
        h=hashlib.md5(json.dumps([[b['p'],b['s'],b['r']] for b in m.boxes]+[m.pads,m.spawns,m.flags,m.picks,m.sites,m.zones,m.env['grav'],3],default=float).encode()).hexdigest()
        old=json.load(open(p)) if os.path.exists(p) else {}
        if old.get('h')==h: m.nodes,m.links=old['nodes'],old['links'];print(m.key,'navigation inchangee')
        else: nav(m)
        jumps(m)
        m.env.pop('pal',None)
        json.dump(dict(h=h,key=m.key,name=m.name,env=m.env,boxes=m.boxes,noclimb=m.noclimb,spawns=m.spawns,flags=m.flags,pickups=m.picks,pads=m.pads,sites=m.sites,zones=m.zones,nodes=m.nodes,links=m.links),open(p,'w'),ensure_ascii=False)
