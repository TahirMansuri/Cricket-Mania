# असली इंसानी मॉडल तैयार करता है: MakeHuman (CC0) का शरीर + कपड़े + बाल -> खेल के लिए छोटी फ़ाइलें
# चलाना: python3 -I bake.py <humanforge/assets/human> <out>
import sys,json,gzip,struct,os
import numpy as np, cv2
from PIL import Image,ImageDraw,ImageFont
SRC,OUT=sys.argv[1],sys.argv[2];os.makedirs(OUT,exist_ok=True)
man=json.load(open(SRC+'/manifest.json'));N=man['vertexCount']
raw=np.frombuffer(gzip.open(f"{SRC}/{man['shapes']['file']}").read(),np.uint8).astype(np.int64)
def u16(at,n,s=False):
  v=np.cumsum(raw[at:at+n]|(raw[at+n:at+2*n]<<8))&0xffff;return np.where(v>32767,v-65536,v) if s else v
def u8(at,n):
  v=np.cumsum(raw[at:at+n])&0xff;return np.where(v>127,v-256,v)
sh=man['shapes'];BASE=np.stack([sh['baseMin'][k]+u16(sh['baseOffset']+k*N*2,N)*sh['baseScale'][k] for k in range(3)],1)
M={}
for m in sh['morphs']:
  c=m['count'];ix=u16(m['offset'],c);at=m['offset']+c*2;w=1 if m['bits']==8 else 2;M[m['name']]=(ix,np.stack([u8(at+k*c,c) if w==1 else u16(at+k*c*2,c,True) for k in range(3)],1)*m['scale'])
def shape(w):
  P=BASE.copy()
  for k,v in w.items():ix,d=M[k];P[ix]+=d*v
  P[:,1]-=P[man['groundVerts'],1].mean();return P
def glb(p):
  b=gzip.open(f'{SRC}/{p}').read();n=struct.unpack('<I',b[12:16])[0];j=json.loads(b[20:20+n]);bn=b[28+n:];pr=j['meshes'][0]['primitives'][0]
  def acc(i):
    a=j['accessors'][i];v=j['bufferViews'][a['bufferView']];dt={5120:np.int8,5121:np.uint8,5122:np.int16,5123:np.uint16,5125:np.uint32,5126:np.float32}[a['componentType']];k={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']];o=v.get('byteOffset',0)+a.get('byteOffset',0);st=v.get('byteStride',0) or np.dtype(dt).itemsize*k
    r=np.ndarray((a['count'],k),dt,bn,o,(st,np.dtype(dt).itemsize)).copy()
    return r.astype(float)/np.iinfo(dt).max if a.get('normalized') else r
  return {k:acc(v) for k,v in pr['attributes'].items()},acc(pr['indices']).reshape(-1,3).astype(int)
PX={f"{p['kind']}-{p['id']}":p for p in man['proxies']}
BN=[b['name'].replace('mixamorig:','') for b in man['bones']]
KEEP=['Hips','Spine','Spine1','Spine2','Neck','Head','LeftShoulder','LeftArm','LeftForeArm','LeftHand','RightShoulder','RightArm','RightForeArm','RightHand','LeftUpLeg','LeftLeg','LeftFoot','RightUpLeg','RightLeg','RightFoot']
def keep(n):
  if n in KEEP:return KEEP.index(n)
  if 'Toe' in n:return KEEP.index(n.replace('ToeBase','Foot'))
  return KEEP.index('LeftHand' if n.startswith('Left') else 'RightHand')
MAP=np.array([keep(n) for n in BN])
def rot(ax,a):
  x,y,z=ax/np.linalg.norm(ax);c,s=np.cos(a),np.sin(a);C=1-c;return np.array([[c+x*x*C,x*y*C-z*s,x*z*C+y*s],[y*x*C+z*s,c+y*y*C,y*z*C-x*s],[z*x*C-y*s,z*y*C+x*s,c+z*z*C]])
def vnormals(P,F,key):
  n=np.cross(P[F[:,1]]-P[F[:,0]],P[F[:,2]]-P[F[:,0]]);a=np.zeros((key.max()+1,3));[np.add.at(a,key[F[:,k]],n) for k in range(3)];v=a[key];return v/np.maximum(np.linalg.norm(v,axis=1,keepdims=True),1e-12)
# एटलस के खाने: x,y,w,h (ऊपर बाएँ से)
TILE=dict(head=(0,0,.5,.5),hair=(.5,0,.5,.5),skin=(0,.5,.5,.5),shoe=(.5,.5,.25,.25),hat=(.75,.5,.25,.25),eye=(.5,.75,.125,.125),brow=(.625,.75,.125,.125),lash=(.625,.875,.125,.125),cloth=(0,0,1,1),white=(.75,.75,.25,.25))
HB=(.632,.165,.368,.7)
def toTile(uv,t,box=(0,0,1,1)):
  x,y,w,h=TILE[t];q=(uv-np.array(box[:2]))/np.array(box[2:]);return np.clip(q,.002,.998)*np.array([w,h])+np.array([x,y])
def build(cfg):
  P=shape(cfg['w']);J={n:P[b['head']].mean(0) for n,b in zip(BN,man['bones'])};TL={n:P[b['tail']].mean(0) for n,b in zip(BN,man['bones'])}
  parts=[];hid=np.zeros(N,bool);ids=['clothes-'+cfg.get('cloth','male_casualsuit04'),'clothes-'+cfg.get('shoe','shoes05')]
  for i in ids:
    for a,b in PX[i]['deleteVerts']:hid[a:b+1]=1
  at,F=glb(man['body']['file']);mh=at['_MH'][:,0].astype(int);key=mh;p=P[mh];nr=vnormals(p,F,key);F=F[~hid[mh[F]].any(1)];uv=at['TEXCOORD_0'][:,:2].astype(float)
  # मुँह के अंदर के हिस्से (जीभ, मसूड़े) हटाएँ
  c=uv[F].mean(1);inner=((c[:,1]>.6)&(c[:,1]<.84)&(c[:,0]>.22)&(c[:,0]<.45))|((c[:,1]>.84)&(c[:,0]>.74))|((c[:,1]>.35)&(c[:,1]<.47)&(c[:,0]<.17));F=F[~inner]
  hd=uv[:,0]>.632;hd&=(uv[:,1]>.17)&(uv[:,1]<.86)&(np.abs(p[:,0])<.2)&(p[:,1]>J['Neck'][1]-.16);U=np.where(hd[:,None],toTile(uv,'head',HB),toTile(uv,'skin'));parts.append(('body',p,nr,U,at['JOINTS_0'].astype(int),at['WEIGHTS_0'],F,hd*1))
  def prox(i,tile,kind):
    a,f=glb(PX[i]['file']);r=a['_REFS'].astype(int);w=a['_REFW'];o=a['_OFFS'];s=np.array([abs(P[x,k]-P[y,k])/d for k,(x,y,d) in enumerate(PX[i]['scale'])]);q=(P[r]*w[:,:,None]).sum(1)+o*s;k=np.unique(np.round(q,5),axis=0,return_inverse=True)[1].ravel();u=a['TEXCOORD_0'][:,:2].astype(float)
    if kind=='eye':c=u[f].mean(1);f=f[~((c[:,0]>.86)&(c[:,1]>.86))]
    parts.append((kind,q,vnormals(q,f,k),toTile(u,tile),a['_JOINTS'].astype(int),a['_WEIGHTS'],f,u))
  prox(ids[0],'cloth','cloth');prox(ids[1],'shoe','shoe');prox('eyes-high-poly','eye','eye');prox('eyebrows-'+cfg.get('brow','eyebrow010'),'brow','brow');prox('eyelashes-eyelashes01','lash','brow')
  if cfg.get('hair'):prox('hair-'+cfg['hair'],'hair','hair')
  if cfg.get('hat'):prox('clothes-'+cfg['hat'],'hat','hat')
  # उँगलियाँ मोड़ना
  R=[np.eye(3)]*len(BN);O=[np.zeros(3)]*len(BN);par=[b['parent'] for b in man['bones']];G={}
  for sd,sx in(('Left',1),('Right',-1)):
    H=J[sd+'Hand'];kn=J[sd+'HandIndex1']-J[sd+'HandPinky1'];fd=J[sd+'HandMiddle1']-H;n=np.cross(kn,fd);n/=np.linalg.norm(n)
    if n@np.array([-sx*.6,-1,0])<0:n=-n
    G[sd]=dict(f=(fd/np.linalg.norm(fd)).tolist(),palm=n.tolist(),k=(kn/np.linalg.norm(kn)).tolist())
    for f in('Index','Middle','Ring','Pinky','Thumb'):
      for i in(1,2,3):
        nm=f'{sd}Hand{f}{i}';b=BN.index(nm);d=TL[nm]-J[nm];d/=np.linalg.norm(d);ang=np.radians(cfg['curl'][i-1]*(.45 if f=='Thumb' else 1));ax=np.cross(d,n) if f!='Thumb' else np.cross(d,n*.6-kn/np.linalg.norm(kn)*.8)
        pr=par[b];Rp,Op=R[pr],O[pr];r=rot(ax,ang);R[b]=Rp@r;O[b]=Rp@(J[nm]-r@J[nm])+Op
  R=np.array(R);O=np.array(O);out=[]
  for k,p,nr,U,jt,w,f,ex in parts:
    w=w/np.maximum(w.sum(1,keepdims=True),1e-9)
    if k=='body':q=np.einsum('nk,nkij,nj->ni',w,R[jt],p)+np.einsum('nk,nki->ni',w,O[jt]);nr=np.einsum('nk,nkij,nj->ni',w,R[jt],nr);nr/=np.maximum(np.linalg.norm(nr,axis=1,keepdims=True),1e-9);p=q
    if k in('eye','brow','hair','hat'):jt=np.full_like(jt,BN.index('Head'));w=np.tile([1.,0,0,0],(len(p),1))
    j2=MAP[jt];W=np.zeros((len(p),len(KEEP)));[np.add.at(W,(np.arange(len(p)),j2[:,c]),w[:,c]) for c in range(4)];o=np.argsort(-W,1)[:,:4];wt=np.take_along_axis(W,o,1);wt/=wt.sum(1,keepdims=True)
    out.append(dict(k=k,p=p,n=nr,u=U,j=o,w=wt,f=f,ex=ex))
  return dict(parts=out,J={n:J[n] for n in KEEP},T=dict(LeftHand=TL['LeftHand'],Head=TL['Head'],LeftFoot=TL['LeftToeBase'],RightFoot=TL['RightToeBase']),grip=G,P=P)
ind=dict(zip(['macro/sexM','macro/caucasianM','macro/africanM','macro/asianM'],[1,.56,.26,.18]))
V=dict(
 bat=dict(w={**ind,'macro/muscleUpM':.42,'macro/heightUpM':.05,'macro/ageYoungM':.15,'chin/chin-width-decr':.2,'head/head-fat-decr':.35,'cheek/l-cheek-volume-decr':.4,'cheek/r-cheek-volume-decr':.4},curl=(62,72,38),hair=None,brow='eyebrow001'),
 f1=dict(w={**ind,'macro/muscleUpM':.22,'macro/ageYoungM':.35,'nose/nose-scale-horiz-incr':.25,'mouth/mouth-lowerlip-volume-incr':.2},curl=(30,38,24),hair='short01',brow='eyebrow010'),
 f2=dict(w={**ind,'macro/africanM':.34,'macro/caucasianM':.48,'macro/muscleUpM':.25,'macro/weightUpM':.3,'head/head-square':.4,'chin/chin-prominent-incr':.3},curl=(30,38,24),hair='short02',brow='eyebrow001'),
 f3=dict(w={**ind,'macro/caucasianM':.7,'macro/africanM':.12,'macro/weightDownM':.3,'macro/muscleUpM':.12,'macro/ageYoungM':.4,'head/head-oval':.6,'nose/nose-hump-incr':.4},curl=(30,38,24),hair='culturalibre_hair_02',brow='eyebrow006'),
 ump=dict(w={**ind,'macro/caucasianM':.62,'macro/africanM':.2,'macro/weightUpM':.5,'macro/ageOldM':.32,'head/head-fat-incr':.35,'nose/nose-scale-horiz-incr':.3},curl=(30,38,24),hair='short02',brow='eyebrow001',cloth='male_casualsuit01',shoe='shoes03',hat='fedora01'))
import trimesh
def ao(P,Nn,F,n=72,R=.32): # हर बिंदु पर कितनी रोशनी पहुँचती है (बग़ल, गर्दन, टोपी के नीचे अँधेरा)
  m=trimesh.Trimesh(P,F,process=False);rs=np.random.RandomState(4);u=rs.rand(n,2);r_=np.sqrt(u[:,0]);d=np.stack([r_*np.cos(6.2832*u[:,1]),r_*np.sin(6.2832*u[:,1]),np.sqrt(1-u[:,0])],1);t=np.cross(Nn,np.where(np.abs(Nn[:,1:2])<.9,[[0,1,0]],[[1,0,0]]));t/=np.maximum(np.linalg.norm(t,axis=1,keepdims=True),1e-9);bt=np.cross(Nn,t);occ=np.zeros(len(P));o=P+Nn*.003
  for q in d:
    D=t*q[0]+bt*q[1]+Nn*q[2];loc,ir,_=m.ray.intersects_location(o,D,multiple_hits=False);dist=np.linalg.norm(loc-o[ir],axis=1);np.add.at(occ,ir,np.clip(1-dist/R,0,1)**.6)
  return np.clip(1-occ/n*1.25,.12,1)
SK=(24,9);SC=np.array([0,.116,.006])
def skull(b): # बिना बाल वाला सिर: टोपी इसी नाप से बनती है। पंक्ति = ऊपर से नीचे (0..2.0 रेडियन), स्तंभ = चारों ओर (पीछे से शुरू)
  q=b['parts'][0];m=trimesh.Trimesh(q['p'],q['f'],process=False);C=b['J']['Head']+SC;dr=np.array([[np.sin(a)*np.sin(t),np.cos(t),np.cos(a)*np.sin(t)] for t in np.linspace(.02,2.0,SK[1]) for a in (np.arange(SK[0])/SK[0]-.5)*6.2832]);loc,ir,_=m.ray.intersects_location(np.repeat(C[None],len(dr),0),dr,multiple_hits=True);o=np.zeros(len(dr));np.maximum.at(o,ir,np.linalg.norm(loc-C,axis=1));return o.round(4).tolist()
B={k:build(c) for k,c in V.items()}
for k in B: # टोपी के नीचे के बाल हटाएँ
  h=next((q for q in B[k]['parts'] if q['k']=='hat'),None)
  if h:
    q=next(q for q in B[k]['parts'] if q['k']=='hair');lo=np.percentile(h['p'][:,1],22);q['f']=q['f'][(q['p'][q['f']][:,:,1]<lo).all(1)]

for k,b in B.items():
  o=0;pp=[];ff=[]
  P,Nn,U,Jt,W,K=[],[],[],[],[],[]
  for q in b['parts']:
    P.append(q['p']);Nn.append(q['n']);U.append(q['u']);Jt.append(q['j']);W.append(q['w']);ff.append(q['f']+o);K.append(np.full(len(q['p']),['body','cloth','shoe','eye','brow','hair','hat'].index(q['k'])));o+=len(q['p'])
  P,Nn,U,Jt,W,K,F=[np.concatenate(x) for x in(P,Nn,U,Jt,W,K,ff)];A=ao(P,Nn,F);used,inv=np.unique(F,return_inverse=True);F=inv.reshape(-1,3)
  np.savez(f'{OUT}/{k}.npz',P=P[used].astype('f4'),N=Nn[used].astype('f4'),U=U[used].astype('f4'),J=Jt[used].astype('u1'),W=W[used].astype('f4'),K=K[used].astype('u1'),A=A[used].astype('f4'),F=F.astype('u4'))
  json.dump(dict(J={n:v.tolist() for n,v in b['J'].items()},T={n:v.tolist() for n,v in b['T'].items()},grip=b['grip'],bones=KEEP,sk=skull(b)),open(f'{OUT}/{k}.json','w'));print(k,len(used),len(F),{q['k']:len(q['f']) for q in b['parts']},'height',P[:,1].max().round(3))

# ---------- रंग-रूप: चमड़ी हर आदमी की अलग (s_*.webp), कपड़े हर वर्दी के अलग (c_*.webp)
S=2048
def rd(p,m='RGB'):return np.asarray(Image.open(f'{SRC}/{p}').convert(m)).astype(np.float32)/255
SKN={a[0]+k:rd(f'skins/{a}_{x}_male_2k.webp') for a in('young','middleage','old') for k,x in(('a','african'),('c','caucasian'),('s','asian'))}
def raster(part,size): # हर पिक्सेल की 3D जगह
  uv=part['ex']*size;P=part['p'];N_=part['n'];o=np.full((size,size,6),np.nan,np.float32);A=np.concatenate([P,N_],1)
  for f in part['f']:
    t=uv[f];x0,y0=np.floor(t.min(0)-1).astype(int);x1,y1=np.ceil(t.max(0)+1).astype(int);x0,y0=max(x0,0),max(y0,0);x1,y1=min(x1,size-1),min(y1,size-1)
    d=(t[1,0]-t[0,0])*(t[2,1]-t[0,1])-(t[2,0]-t[0,0])*(t[1,1]-t[0,1])
    if abs(d)<1e-9:continue
    Y,X=np.mgrid[y0:y1+1,x0:x1+1]+.5;b=((X-t[0,0])*(t[2,1]-t[0,1])-(t[2,0]-t[0,0])*(Y-t[0,1]))/d;c=((t[1,0]-t[0,0])*(Y-t[0,1])-(X-t[0,0])*(t[1,1]-t[0,1]))/d;a=1-b-c;e=-.04;k=(a>=e)&(b>=e)&(c>=e)
    if k.any():o[y0:y1+1,x0:x1+1][k]=a[k][:,None]*A[f[0]]+b[k][:,None]*A[f[1]]+c[k][:,None]*A[f[2]]
  return o
def fbm(p,s,seed=0):
  r=0;am=.5
  for i in range(4):
    q=p*s*2**i+seed*17.3+i*5.1;fl=np.floor(q);fr=q-fl;fr=fr*fr*(3-2*fr);g=0
    for c in range(8):
      o=np.array([c&1,c>>1&1,c>>2&1]);h=np.sin((fl+o)@np.array([127.1,311.7,74.7]))*43758.5453;h-=np.floor(h);g=g+h*np.prod(np.where(o,fr,1-fr),-1)
    r=r+am*g;am*=.5
  return r

hx=lambda s:np.array([int(s[i:i+2],16)/255 for i in(1,3,5)])
G=2048;OUTC=1024
def cset(b): # कपड़ों के हर पिक्सेल की 3D जगह
  q=next(q for q in B[b]['parts'] if q['k']=='cloth');A=raster(q,G);ok=~np.isnan(A[...,0]);A=np.nan_to_num(A);return A[...,:3],A[...,3:],ok
def big(im,interp=cv2.INTER_CUBIC):return np.clip(cv2.resize(im,(G,G),interpolation=interp),0,1)
wp,nn,ok=cset('f1');CL=big(rd('textures/clothes-male_casualsuit04.webp'));CN=big(rd('textures/clothes-male_casualsuit04_n.webp'))
yy=np.mgrid[0:G,0:G][0]/G;shirt=yy<.41;hem=wp[...,1][shirt&ok].min();top=wp[...,1][shirt&ok].max();JJ=B['f1']['J']
ridge=lambda n,p=2.2:np.clip(1-np.abs(2*n-1)*1.25,0,1)**p
def fold(p,ang,freq,stretch,seed): # एक दिशा में खिंची सिलवटें
  c,s_=np.cos(ang),np.sin(ang);a=p[...,0]*c+p[...,1]*s_;b=-p[...,0]*s_+p[...,1]*c;w=fbm(p,5,seed+3)-.45;return ridge(fbm(np.stack([(a+w*.05)*stretch,b+w*.06,p[...,2]*.6],-1),freq,seed))
sm=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
X,Y,Z=wp[...,0],wp[...,1],wp[...,2];sgn=np.sign(X);PA=np.stack([np.abs(X),Y,Z+sgn*.7],-1);vy=(Y-hem)/(top-hem);arm=np.abs(X)>.2
# कमीज़: बग़ल से पेट की ओर तिरछी, कमर पर आड़ी, आस्तीन पर घेरे वाली
h1=fold(PA,.95,9,.22,2)*(.35+.65*sm(.06,.17,np.abs(X)))*(.3+.7*sm(1.0,.55,vy));h2=fold(wp,.12,11,.3,9)*sm(.34,.05,vy);h3=fold(PA,-.75,13,.3,14)*arm;h4=fold(PA,-.5,8,.24,21)*(nn[...,2]<-.1)*.6
hs=(h1+h2*.8+h4*.7)*(~arm)+h3*.8
# पैंट: जाँघ के जोड़ से खिंची, घुटने के पीछे और टखने पर सिमटी
kn=JJ['LeftLeg'][1];an=JJ['LeftFoot'][1];hp=JJ['LeftUpLeg'][1]
t1=fold(PA,.8,10,.25,31)*sm(hp-.22,hp+.02,Y);t2=fold(PA,.15,12,.3,37)*np.exp(-((Y-kn)/.09)**2)*(.5+.5*(nn[...,2]<0));t3=fold(PA,-.1,15,.35,43)*sm(an+.24,an+.03,Y);t4=fold(PA,1.35,8,.16,49)*.45
hw=t1+t2+t3*1.1+t4;hgt=np.where(shirt,hs,hw).astype(np.float32);soft=(fbm(wp,9,61)-.45).astype(np.float32)*.8
def nmask(im,k):er=ok.astype(np.float32);return cv2.GaussianBlur(im*er,(0,0),k)/np.maximum(cv2.GaussianBlur(er,(0,0),k),.02)
H=nmask(hgt,3.2)+nmask(soft,6);cav=nmask(hgt,3)-nmask(hgt,26)
def nmap(H,amp,extra=None):
  gx=cv2.Sobel(H,cv2.CV_32F,1,0,ksize=3)*amp;gy=cv2.Sobel(H,cv2.CV_32F,0,1,ksize=3)*amp;n=np.stack([-gx,gy,np.ones_like(gx)],2)
  if extra is not None:n[...,:2]+=extra
  n/=np.linalg.norm(n,axis=2,keepdims=True);return n*.5+.5
# जर्सी के कपड़े की बुनाई
uy,ux=np.mgrid[0:G,0:G];knit=((np.sin(ux*np.pi/3)*np.sin(uy*np.pi/3))*.5+.5).astype(np.float32)
er=cv2.erode(ok.astype(np.uint8),np.ones((5,5)))>0;N1=nmap(H,5.5);N1=np.where(er[...,None],N1,[.5,.5,1.]);save=lambda im,n,q=88,z=OUTC:(Image.fromarray((np.clip(cv2.resize(im.astype(np.float32),(z,z),interpolation=cv2.INTER_AREA),0,1)*255).astype(np.uint8)).save(f'{OUT}/{n}.webp',quality=q,method=6),print(n,os.path.getsize(f'{OUT}/{n}.webp')//1000,'KB'))
save(N1,'folds',90)
def fill(out,ok): # टाँकों के बाहर रंग फैलाना, ताकि किनारे पर सफ़ेद लकीर न दिखे
  im=out.astype(np.float32);k=ok.astype(np.float32);a=im*k[...,None];w=k
  for r in(3,9,25):
    ga=cv2.blur(a,(r,r));gw=cv2.blur(w,(r,r));m=(w<.5)&(gw>1e-4);a=np.where(m[...,None],ga/np.maximum(gw,1e-4)[...,None],a);w=np.where(m,1,w)
  return np.where((w>0)[...,None],a,im[ok].mean(0))
def stamp(col,txt,z,cx,cy,w,back,color,line=None):
  f=ImageFont.truetype(sys.argv[3]+('/baloo_l.ttf' if txt.isdigit() else '/baloo.ttf'),z*2);bb=f.getbbox(txt,stroke_width=12);W_,H_=bb[2]-bb[0]+20,bb[3]-bb[1]+20;h=w*H_/W_;sx=-1 if back else 1;u=(X*sx-cx)/w+.5;v=(cy-Y)/h+.5
  for st,c in((12,line),(0,color)) if line is not None else((0,color),):
    im=Image.new('L',(W_,H_),0);ImageDraw.Draw(im).text((10-bb[0],10-bb[1]),txt,font=f,fill=255,stroke_width=st);im=cv2.GaussianBlur(np.asarray(im).astype(np.float32)/255,(0,0),1.6);s=cv2.remap(im,(u*W_-.5).astype(np.float32),(v*H_-.5).astype(np.float32),cv2.INTER_LINEAR);s=s*shirt*ok*((nn[...,2]<-.12) if back else (nn[...,2]>.12));col[:]=col*(1-s[...,None])+np.array(c)*s[...,None]
wr=fbm(wp*np.array([1,.45,1]),16,2);fine=fbm(wp,240,5)-.45;dirt=fbm(wp,7,71)
shade=1+np.clip(cav,-.3,.26)*1.7
def cloth(kit,name):
  lum=CL.mean(2)
  if kit.get('civil'):
    sh=np.repeat((.9+.12*(wr-.45))[...,None],3,2);out=np.where((shirt&ok)[...,None],sh,CL)
  else:
    a,b,c,pt=[hx(kit[k]) for k in('main','trim','dark','pants')];y=vy;ax=np.abs(X);lin=lambda s,q:np.clip(s,0,1)[...,None]*q;col=np.zeros((G,G,3))+a
    # नीचे से ऊपर हल्का होता गहरा रंग, तिरछी महीन धारियाँ
    gr=sm(.75,-.05,y)*.75;strp=(np.sin((X*.9+Y)*330)>(1-gr*1.5)).astype(np.float32);strp=cv2.GaussianBlur(strp,(0,0),1.1);k=np.where(arm,0,strp*.75);col=col*(1-k[...,None])+(a*.55+c*.45)*k[...,None]
    e=.125+.03*np.sin(y*3);side=np.clip((ax-e)*220,0,1)*(y<.72)*(~arm);col=col*(1-side[...,None])+c*side[...,None];pipe=np.clip((.0032-np.abs(ax-e+.004))*900,0,1)*(y<.72)*(~arm);col=col*(1-pipe[...,None])+b*pipe[...,None]
    for o,t,q in((0,.016,b),(.028,.0055,np.ones(3))):
      d=Y-(hem+(top-hem)*.63)-X*.35+o;s=np.clip((t-np.abs(d))*1100,0,1)*(ax<.2)*(nn[...,2]>-.05);col=col*(1-s[...,None])+q*s[...,None]
    orig=((CL[...,0]>.7)&(CL[...,2]<.4)|(lum<.27))&(yy<.4)&~((ax<.1)&(nn[...,2]>.3)&(Y<hem+(top-hem)*.86)&(Y>hem+.02));o2=np.clip(cv2.GaussianBlur(orig.astype(np.float32),(0,0),2.4)*3-1,0,1);col=col*(1-o2[...,None])+b*o2[...,None]
    rib=cv2.GaussianBlur(((np.sin(np.arctan2(X,Z-.03)*170)>0)*1.).astype(np.float32),(0,0),1);col*=(1-.13*rib*o2)[...,None]          # कॉलर की धारी
    col*=(.95+.16*(wr-.45)+.10*fine)[...,None];stamp(col,kit['num'],420,0,hem+(top-hem)*.55,.105*(.62 if len(kit['num'])<2 else 1)*1.75,True,np.ones(3),c*.7);
    pc=np.zeros((G,G,3))+pt;sd=np.clip((.018-np.abs(nn[...,2]+.05)*.09)*400,0,1)*(nn[...,0]*sgn>.6);pc=pc*(1-sd[...,None])+hx(kit['stripe'])*sd[...,None];pc*=(1+.14*(wr-.45)+.1*fine)[...,None]
    seam=np.clip((.0011-np.abs(X-sgn*.0))*0,0,1);out=np.where(shirt[...,None],col,pc)
  out=out*np.where(shirt&(kit.get('civil') or 0)>0,1+np.clip(cav,-.3,.3)*.7,shade)[...,None]
  # घुटने और पायँचे पर धूल
  du=np.clip((dirt-.42)*3,0,1)*(.10+.32*sm(an+.3,an,Y)+.2*np.exp(-((Y-kn)/.07)**2)*(nn[...,2]>.2))*(~shirt)+np.clip((dirt-.52)*3,0,1)*.07*shirt;out=out*(1-du[...,None])+np.array([.62,.46,.32])*du[...,None];save(fill(out,ok),'c_'+name,84,512 if kit.get('civil') else OUTC)
def umpire(): # सफ़ेद कमीज़, काली पैंट
  global X,Y,Z
  p,n,k=cset('ump');C=big(rd('textures/clothes-male_casualsuit01.webp'));Nm=rd('textures/clothes-male_casualsuit01_n.webp');l=C.mean(2);u=np.mgrid[0:G,0:G]/G;tr=(u[1]>.355)&(u[1]<.72)&((u[0]<.49)|(u[0]>.49))&~((u[1]>.7)&(u[0]>.2));f=lambda q,s:q/np.maximum(cv2.GaussianBlur(q,(0,0),s),.02)
  d=np.clip(f(l,40),.55,1.35);belt=(l<.13)&tr;sh=np.array([.93,.93,.915])*(.42+.58*np.clip(d,.6,1.12))[...,None]/.99;tp=np.array([.085,.088,.105])*(.55+.45*d)[...,None];tp[belt]*=.45;col=np.where(tr[...,None],tp,sh);col*=(1+.07*(fbm(p,200,5)-.45))[...,None];save(fill(col,k),'c_ump',88);save(big(Nm)*1.,'folds_u',88)
SKM=None
def face(m): # सिर के हर पिक्सेल की जगह, सिर के जोड़ से
  h=B[m]['parts'][0];q=dict(p=h['p']-B[m]['J']['Head'],n=h['n'],f=h['f'][h['ex'][h['f']].all(1)],ex=((h['u']-np.array(TILE['head'][:2]))/np.array(TILE['head'][2:])));R_=raster(q,1024);return np.nan_to_num(R_),~np.isnan(R_[...,0])
def skin(name,mix,gain,hair,hcol,beard=0,mous=0,stub=0,shoe=None,shoes='shoes05',hat=None,grey=0,bcol=(.045,.032,.028),size=1024):
  global SKM;sk=sum(SKN[k]*v for k,v in mix.items())/sum(mix.values());sk=np.clip(sk*np.array(gain),0,1);A=np.zeros((S,S,4),np.float32);A[...,3]=1
  def put(t,im,al=None):
    x,y,w,h=[int(round(v*S)) for v in TILE[t]];A[y:y+h,x:x+w,:3]=cv2.resize(im.astype(np.float32),(w,h),interpolation=cv2.INTER_AREA)[...,:3]
    if al is not None:A[y:y+h,x:x+w,3]=cv2.resize(al.astype(np.float32),(w,h),interpolation=cv2.INTER_AREA)
  x,y,w,h=[int(v*2048) for v in HB];hd=cv2.resize(sk[y:y+h,x:x+w],(1024,1024),interpolation=cv2.INTER_CUBIC);R_,k=face(name);x,y,z=np.abs(R_[...,0]),R_[...,1],R_[...,2];p=R_[...,:3];n=fbm(p,620,3);n2=fbm(p,60,8)
  hd=np.clip(hd+(hd-cv2.GaussianBlur(hd,(0,0),2.2))*.9,0,1);hd*=(1+.10*(n-.45)+.10*(n2-.45))[...,None]                       # रोमछिद्र, रंगत
  oil=np.exp(-((x/.02)**2+((y-.14)/.03)**2))*.0
  lip=sm(.029,.022,x)*sm(.006,.012,y)*sm(.036,.030,y)*sm(.105,.115,z);hd=hd*(1-lip[...,None]*.75)+hd*np.array([.62,.50,.50])*lip[...,None]*.75
  jaw=sm(.004,-.006,y-(.012+(.125-z)*.38))*sm(-.06,-.035,y)*sm(-.005,.02,z);burn=sm(.058,.066,x)*sm(.012,.022,z)*sm(.045,.032,z)*sm(.1,.08,y)*sm(-.01,.0,y);mu=sm(.034,.026,x)*sm(.031,.035,y+x*.18)*sm(.047,.042,y+x*.12)*sm(.1,.112,z);chin=sm(.03,.02,x)*sm(.01,.003,y)*sm(-.035,-.02,y)*sm(.09,.105,z);gap=sm(.02,.034,x)*sm(.05,.03,x)*sm(.0,.01,y)
  ha=np.clip((fbm(p*np.array([1,.35,1]),900,11)-.28)*3.2,0,1);full=np.clip(np.maximum(jaw,np.maximum(burn,chin))*(1-lip)*(1-gap*.0),0,1);m=np.clip(full*beard*(.55+.45*ha)+full*stub*np.clip((n-.36)*3.2,0,1)+mu*np.maximum(mous*(.65+.35*ha),stub*np.clip((n-.36)*3.2,0,1)),0,.96)*k;m=cv2.GaussianBlur(m.astype(np.float32),(0,0),1.3);bc=np.array(bcol)*(1-grey)+np.array([.55,.53,.5])*grey*np.clip(fbm(p,500,17)[...,None]*2,0,1.6);hd=hd*(1-m[...,None])+bc*m[...,None]
  if SKM is None:
    q=B['bat']['parts'][0];mm=np.zeros((1024,1024),np.uint8);uv=((q['u']-np.array(TILE['skin'][:2]))/np.array(TILE['skin'][2:])*1024);f=q['f'][~q['ex'][q['f']].any(1)];cv2.fillPoly(mm,list(uv[f].round().astype(np.int32)),1);SKM=cv2.resize(cv2.dilate(mm,np.ones((41,41))),(2048,2048))
  put('head',hd);sb=np.clip(sk+(sk-cv2.GaussianBlur(sk,(0,0),3))*.8,0,1);put('skin',np.where(SKM[...,None]>0,sb,sk[300:700,500:900].mean((0,1))));sh=rd(f'textures/clothes-{shoes}.webp')
  if shoes=='shoes03':sh=np.clip(sh*2.2+.035,0,1)
  else:
    l=sh.mean(2,keepdims=True);sh=np.where(l>.35,l*hx(shoe or '#f2efe8')*1.2,sh*.8);d=np.clip((cv2.resize(fbm(np.dstack([np.mgrid[0:256,0:256].transpose(1,2,0)/256.,np.zeros((256,256))]),9,4).astype(np.float32),sh.shape[1::-1])-.4)*2,0,.5)[...,None];sh=sh*(1-d)+np.array([.6,.45,.32])*d
  put('shoe',sh);put('eye',rd('eyes/brown.webp')*np.array([.93,.92,.9]))
  if hair:
    hh=rd(f'textures/hair-{hair[0]}.webp','RGBA');hc=hx(hcol);l=hh[...,:3].mean(2);l=l/max(l[hh[...,3]>.4].mean(),.05);l=np.clip(.5+.5*l,.3,1.7);c=hc*l[...,None]
    if grey:g_=np.clip((cv2.resize(np.random.RandomState(2).rand(1024,64).astype(np.float32),l.shape[::-1],interpolation=cv2.INTER_LINEAR)-.35)*2,0,1)[...,None]*grey;c=c*(1-g_)+np.array([.5,.49,.47])*l[...,None]*g_
    put('hair',c,np.clip(hh[...,3]*1.35,0,1))
  if hat:ht=rd('textures/clothes-fedora01.webp').mean(2);ht=ht/cv2.GaussianBlur(ht,(0,0),60);put('hat',hx(hat)*np.clip(.55+.45*ht,.6,1.15)[...,None])
  for t,f_,g_ in(('brow',f'textures/eyebrows-{hair[1]}.webp',2.4),('lash','textures/eyelashes-eyelashes01.webp',1.7)):
    bb=rd(f_,'RGBA');put(t,np.zeros_like(bb[...,:3])+(np.array([.05,.04,.035])+grey*.12*(t=='brow')),np.clip(cv2.GaussianBlur(bb[...,3],(0,0),1.5)*g_,0,1))
  put('white',np.ones((8,8,3)));im=Image.fromarray((np.clip(A,0,1)*255).astype(np.uint8));im=im if size==S else im.resize((size,size),Image.LANCZOS);im.save(f'{OUT}/s_{name}.webp',quality=88,method=6,exact=True);print('s_'+name,os.path.getsize(f'{OUT}/s_{name}.webp')//1000,'KB')
def spots(): # नाम की जगह: कपड़े की तस्वीर में (x, y) = A * (दाएँ, नीचे) + केंद्र, मीटर से पिक्सेल
  o={}
  for k,back,cy in(('back',True,hem+(top-hem)*.80),('front',False,hem+(top-hem)*.485)):
    m=shirt&ok&((nn[...,2]<-.12) if back else (nn[...,2]>.12))&(np.abs(X)<.125)&(np.abs(Y-cy)<.045);iy,ix=np.nonzero(m);a=np.stack([X[m]*(-1 if back else 1),cy-Y[m],np.ones(m.sum())],1);sol=[np.linalg.lstsq(a,q/G*OUTC,rcond=None)[0] for q in(ix,iy)];err=np.sqrt(sum((a@c-q/G*OUTC)**2 for c,q in zip(sol,(ix,iy))).mean());print(k,m.sum(),'err px',err.round(2),np.round(sol,1).tolist());o[k]=np.round(sol,2).tolist()
  json.dump(o,open(f'{OUT}/spots.json','w'))
if __name__=='__main__':
  
  RED=dict(main='#c8261d',trim='#ffd23f',dark='#1b2238',pants='#1f2740',stripe='#c8261d',name='टायगर्स');HOME=dict(main='#0e7c86',trim='#ffc52e',dark='#0a3f52',pants='#0b4a5e',stripe='#ffc52e',name='शहादा')
  spots()
  if len(sys.argv)>4:CLOTHS=1
  else:
   skin('bat',{'ya':.5,'yc':.3,'mc':.12,'ma':.08},(1.05,1.0,.93),('short02','eyebrow001'),'#15100e',stub=.75,mous=.0)
   skin('f1',{'ya':.44,'yc':.44,'mc':.12},(1.06,1.0,.92),('short01','eyebrow010'),'#1c1512',stub=.28)
   skin('f2',{'ya':.68,'yc':.18,'ma':.14},(1.16,1.06,.97),('short02','eyebrow001'),'#14100e',beard=.85,mous=.9,shoe='#e8e8e8')
   skin('f3',{'ya':.42,'yc':.46,'mc':.12},(1.05,1.0,.9),('culturalibre_hair_02','eyebrow006'),'#1e1611',stub=.45,mous=.8,shoe='#e9bd62')
   skin('ump',{'ma':.4,'mc':.4,'oc':.2},(1.08,1.0,.92),('short02','eyebrow001'),'#1b1613',mous=.95,stub=.35,shoes='shoes03',hat='#efe6d0',grey=.55)
   umpire()
  for n,k in dict(home={**HOME,'num':'7'},home1={**HOME,'num':'10'},home2={**HOME,'num':'3'},home3={**HOME,'num':'22'},redbat={**RED,'num':'9'},red1={**RED,'num':'11'},red2={**RED,'num':'45'},red3={**RED,'num':'18'},civil=dict(civil=1)).items():cloth(k,n)
