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
TILE=dict(head=(0,0,.5,.5),cloth=(.5,0,.5,.5),skin=(0,.5,.5,.5),shoe=(.5,.5,.25,.25),hair=(.75,.5,.25,.25),eye=(.5,.75,.125,.125),brow=(.625,.75,.125,.125),white=(.75,.75,.25,.25))
HB=(.632,.165,.368,.7)
def toTile(uv,t,box=(0,0,1,1)):
  x,y,w,h=TILE[t];q=(uv-np.array(box[:2]))/np.array(box[2:]);return np.clip(q,.002,.998)*np.array([w,h])+np.array([x,y])
def build(cfg):
  P=shape(cfg['w']);J={n:P[b['head']].mean(0) for n,b in zip(BN,man['bones'])};TL={n:P[b['tail']].mean(0) for n,b in zip(BN,man['bones'])}
  parts=[];hid=np.zeros(N,bool);ids=['clothes-male_casualsuit04','clothes-shoes05']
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
  prox('clothes-male_casualsuit04','cloth','cloth');prox('clothes-shoes05','shoe','shoe');prox('eyes-high-poly','eye','eye');prox('eyebrows-'+cfg.get('brow','eyebrow010'),'brow','brow')
  if cfg.get('hair'):prox('hair-'+cfg['hair'],'hair','hair')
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
    if k in('eye','brow','hair'):jt=np.full_like(jt,BN.index('Head'));w=np.tile([1.,0,0,0],(len(p),1))
    j2=MAP[jt];W=np.zeros((len(p),len(KEEP)));[np.add.at(W,(np.arange(len(p)),j2[:,c]),w[:,c]) for c in range(4)];o=np.argsort(-W,1)[:,:4];wt=np.take_along_axis(W,o,1);wt/=wt.sum(1,keepdims=True)
    out.append(dict(k=k,p=p,n=nr,u=U,j=o,w=wt,f=f,ex=ex))
  return dict(parts=out,J={n:J[n] for n in KEEP},T=dict(LeftHand=TL['LeftHand'],Head=TL['Head'],LeftFoot=TL['LeftToeBase'],RightFoot=TL['RightToeBase']),grip=G,P=P)
ind=dict(zip(['macro/sexM','macro/caucasianM','macro/africanM','macro/asianM'],[1,.56,.26,.18]))
V=dict(
 bat=dict(w={**ind,'macro/muscleUpM':.3,'macro/heightUpM':.05,'macro/ageYoungM':.35,'chin/chin-width-decr':.2},curl=(62,72,38),hair=None),
 f1=dict(w={**ind,'macro/muscleUpM':.1,'macro/ageYoungM':.6,'nose/nose-scale-horiz-incr':.2},curl=(24,32,20),hair='short02',brow='eyebrow010'),
 f2=dict(w={**ind,'macro/africanM':.4,'macro/caucasianM':.42,'macro/muscleUpM':.15,'macro/weightUpM':.3,'macro/ageYoungM':.1,'head/head-square':.4,'chin/chin-prominent-incr':.3},curl=(24,32,20),hair='short04',brow='eyebrow001'),
 f3=dict(w={**ind,'macro/caucasianM':.7,'macro/africanM':.12,'macro/weightDownM':.35,'macro/ageYoungM':.8,'head/head-oval':.6,'nose/nose-hump-incr':.4},curl=(24,32,20),hair='culturalibre_hair_02',brow='eyebrow006'))
B={k:build(c) for k,c in V.items()}
for k,b in B.items():
  o=0;pp=[];ff=[]
  P,Nn,U,Jt,W,K=[],[],[],[],[],[]
  for q in b['parts']:
    P.append(q['p']);Nn.append(q['n']);U.append(q['u']);Jt.append(q['j']);W.append(q['w']);ff.append(q['f']+o);K.append(np.full(len(q['p']),['body','cloth','shoe','eye','brow','hair'].index(q['k'])));o+=len(q['p'])
  P,Nn,U,Jt,W,K,F=[np.concatenate(x) for x in(P,Nn,U,Jt,W,K,ff)];used,inv=np.unique(F,return_inverse=True);F=inv.reshape(-1,3)
  np.savez(f'{OUT}/{k}.npz',P=P[used].astype('f4'),N=Nn[used].astype('f4'),U=U[used].astype('f4'),J=Jt[used].astype('u1'),W=W[used].astype('f4'),K=K[used].astype('u1'),F=F.astype('u4'))
  json.dump(dict(J={n:v.tolist() for n,v in b['J'].items()},T={n:v.tolist() for n,v in b['T'].items()},grip=b['grip'],bones=KEEP),open(f'{OUT}/{k}.json','w'));print(k,len(used),len(F),{q['k']:len(q['f']) for q in b['parts']},'height',P[:,1].max().round(3))
# ---------- रंग-रूप
S=2048
def rd(p,m='RGB'):return np.asarray(Image.open(f'{SRC}/{p}').convert(m)).astype(np.float32)/255
af,ca,as_=[rd(f'skins/young_{x}_male_2k.webp') for x in('african','caucasian','asian')]
CL=rd('textures/clothes-male_casualsuit04.webp');CN=rd('textures/clothes-male_casualsuit04_n.webp');SH=rd('textures/clothes-shoes05.webp');EY=rd('eyes/brown.webp')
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
G=1024;cl=next(q for q in B['f1']['parts'] if q['k']=='cloth');PM=raster(cl,G);ok=~np.isnan(PM[...,0]);PM=np.nan_to_num(PM);wp=PM[...,:3];nn=PM[...,3:]
yy=np.mgrid[0:G,0:G][0]/G;shirt=yy<.41;hem=wp[...,1][shirt&ok].min();top=wp[...,1][shirt&ok].max();print('shirt y',hem,top)
def mask(size,draw):
  im=Image.new('L',size,0);draw(ImageDraw.Draw(im));return np.asarray(im)/255
FONT=lambda z,t='':ImageFont.truetype('fonts/baloo_l.ttf' if t.isdigit() else 'fonts/baloo.ttf',z)
def stamp(col,txt,z,cx,cy,w,back,color):  # पीठ या छाती पर छापना (मीटर में)
  f=FONT(z,txt);bb=f.getbbox(txt);W_,H_=bb[2]-bb[0]+20,bb[3]-bb[1]+20;im=mask((W_,H_),lambda d:d.text((10-bb[0],10-bb[1]),txt,font=f,fill=255));h=w*H_/W_;sx=(1 if not back else -1)
  u=(wp[...,0]*sx-cx)/w+.5;v=(cy-wp[...,1])/h+.5;s=cv2.remap(im.astype(np.float32),(u*W_-.5).astype(np.float32),(v*H_-.5).astype(np.float32),cv2.INTER_LINEAR);s=s*shirt*ok*((nn[...,2]<-.15) if back else (nn[...,2]>.15));col[:]=col*(1-s[...,None])+np.array(color)*s[...,None]
hx=lambda s:np.array([int(s[i:i+2],16)/255 for i in(1,3,5)])
def cloth(kit):
  lum=CL.mean(2);wr=fbm(wp*np.array([1,.45,1]),16,2);out=CL.copy()
  if kit.get('civil'):
    sh=np.repeat((.86+.2*(wr-.45))[...,None],3,2);out=np.where((shirt&ok)[...,None],sh,CL)
  else:
    a,b,c,pt=[hx(kit[k]) for k in('main','trim','dark','pants')];y=(wp[...,1]-hem)/(top-hem);col=np.zeros((G,G,3))+a
    ax=np.abs(wp[...,0]);side=np.clip((ax-(.125+.03*np.sin(y*3)))*60,0,1)*(y<.72)*(ax<.21);col=col*(1-side[...,None])+c*side[...,None]
    pipe=np.exp(-((ax-(.12+.03*np.sin(y*3)))/.0035)**2)*(y<.72);col=col*(1-pipe[...,None])+b*pipe[...,None]
    # छाती पर तिरछी पट्टियाँ
    for i,(o,t) in enumerate(((0,.018),(.032,.007))):
      d=wp[...,1]-(hem+(top-hem)*.63)-wp[...,0]*.35+o;s=np.clip((t-np.abs(d))*700,0,1)*(ax<.2)*(nn[...,2]>-.1);col=col*(1-s[...,None])+(b if i==0 else np.ones(3))*s[...,None]
    sl=(ax>.205);d=np.linalg.norm(wp[...,:2]-np.array([0,0]),axis=-1)
    orig=((CL[...,0]>.7)&(CL[...,2]<.4)|(lum<.27))&(yy<.4)&~((ax<.1)&(nn[...,2]>.3)&(wp[...,1]<hem+(top-hem)*.86)&(wp[...,1]>hem+.02));o2=cv2.GaussianBlur(orig.astype(np.float32),(0,0),1.2);col=col*(1-o2[...,None])+b*o2[...,None]
    col*=(.9+.24*(wr-.45)+.05*(fbm(wp,240,5)-.45))[...,None];stamp(col,kit['name'],150,0,hem+(top-hem)*.80,.24,True,b);stamp(col,kit['num'],420,0,hem+(top-hem)*.55,.17,True,np.ones(3));stamp(col,kit['name'],150,0,hem+(top-hem)*.49,.2,False,np.ones(3))
    # पैंट: जींस की सिलवटें हटाकर सादा ट्रैक पैंट
    pc=np.zeros((G,G,3))+pt;sd=np.clip((.018-np.abs(nn[...,2]+.05)*.09)*200,0,1)*(nn[...,0]*np.sign(wp[...,0])>.6);pc=pc*(1-sd[...,None])+hx(kit['stripe'])*sd[...,None];hp=lum-cv2.GaussianBlur(lum,(0,0),18);pc*=(1+.35*np.clip(hp,-.2,.2)+.1*(wr-.45))[...,None];out=np.where(shirt[...,None],col,pc)
  bad=(~ok).astype(np.uint8);im=(np.clip(out,0,1)*255).astype(np.uint8);return cv2.inpaint(im,cv2.dilate(bad,np.ones((3,3)))*0+bad*(cv2.distanceTransform(bad,cv2.DIST_L2,3)<9),3,cv2.INPAINT_TELEA)/255. if bad.any() else out
def beard(sk,amt,kind): # ठोड़ी और मूँछ
  hdp=next(q for q in B['f1']['parts'] if q['k']=='body');q=dict(p=hdp['p'],n=hdp['n'],f=hdp['f'][hdp['ex'][hdp['f']].all(1)],ex=((hdp['u']-np.array(TILE['head'][:2]))/np.array(TILE['head'][2:])));R_=raster(q,1024);k=~np.isnan(R_[...,0]);p=np.nan_to_num(R_);J=B['f1']['J']['Head'];ch=p[...,:3]-J
  return k,ch
def atlas(name,mix,gain,kit,hair,hcol,size,stub=0,shoe=None):
  sk=np.clip((af*mix[0]+ca*mix[1]+as_*mix[2])*np.array(gain),0,1);A=np.zeros((S,S,4),np.float32);A[...,3]=1
  def put(t,im,al=None):
    x,y,w,h=[int(round(v*S)) for v in TILE[t]];A[y:y+h,x:x+w,:3]=cv2.resize(im.astype(np.float32),(w,h),interpolation=cv2.INTER_AREA)[...,:3]
    if al is not None:A[y:y+h,x:x+w,3]=cv2.resize(al.astype(np.float32),(w,h),interpolation=cv2.INTER_AREA)
  x,y,w,h=[int(v*2048) for v in HB];hd=sk[y:y+h,x:x+w];hd=cv2.resize(hd,(1024,1024),interpolation=cv2.INTER_CUBIC)
  if stub:
    k,ch=beard(sk,stub,0);Y,Z,X=ch[...,1],ch[...,2],np.abs(ch[...,0]);n=fbm(ch,900,3)
    global FACE;m=FACE(X,Y,Z)*np.clip((n-.3)*3,0,1);m=cv2.GaussianBlur(m.astype(np.float32),(0,0),1.6)*stub*k;hd=hd*(1-m[...,None])+np.array([.05,.035,.03])*m[...,None]
  
  global SKM
  if SKM is None:
    q=next(q for q in B['bat']['parts'] if q['k']=='body');m=np.zeros((1024,1024),np.uint8);uv=((q['u']-np.array(TILE['skin'][:2]))/np.array(TILE['skin'][2:])*1024);f=q['f'][~q['ex'][q['f']].any(1)];cv2.fillPoly(m,list(uv[f].round().astype(np.int32)),1);SKM=cv2.resize(cv2.dilate(m,np.ones((41,41))),(2048,2048))
  put('head',hd);put('skin',np.where(SKM[...,None]>0,sk,sk[300:700,500:900].mean((0,1))));put('cloth',cloth(kit));sh=SH.copy();
  if shoe is not None:l=sh.mean(2,keepdims=True);sh=np.where(l>.35,l*hx(shoe)*1.25,sh)
  put('shoe',sh);put('eye',EY)
  if hair:
    hh=rd(f'textures/hair-{hair[0]}.webp','RGBA');put('hair',(.35+.65*hh[...,:3])*hx(hcol),np.clip(hh[...,3]*1.35,0,1));
  bb=rd(f'textures/eyebrows-{hair[1] if hair else "eyebrow010"}.webp','RGBA');put('brow',np.zeros_like(bb[...,:3])+.03,np.clip(cv2.GaussianBlur(bb[...,3],(0,0),1.5)*2.4,0,1));put('white',np.ones((8,8,3)))
  im=Image.fromarray((np.clip(A,0,1)*255).astype(np.uint8));im=im if size==S else im.resize((size,size),Image.LANCZOS);im.save(f'{OUT}/{name}.webp',quality=86,method=6,exact=True);print(name,os.path.getsize(f'{OUT}/{name}.webp')//1000,'KB')
SKM=None
def FACE(X,Y,Z): # सिर के जोड़ से मीटर में: होंठ के नीचे और जबड़े पर
  return np.clip((.045-Y)*40,0,1)*np.clip((Y+.045)*50,0,1)*np.clip((Z-.01)*40,0,1)
if __name__=='__main__':
  import urllib
  hb=next(q for q in B['f1']['parts'] if q['k']=='body');J=B['f1']['J']['Head'];h=hb['p'][hb['ex']>0]-J;print('head box',h.min(0).round(3),h.max(0).round(3))
  RED=dict(main='#c8261d',trim='#ffd23f',dark='#1b2238',pants='#1f2740',stripe='#c8261d',name='टायगर्स')
  atlas('home',(.52,.38,.1),(1.06,1.0,.93),dict(main='#0e7c86',trim='#ffc52e',dark='#0a3f52',pants='#0b4a5e',stripe='#ffc52e',name='शहादा',num='7'),None,'#15100e',2048,.0)
  HOME=dict(main='#0e7c86',trim='#ffc52e',dark='#0a3f52',pants='#0b4a5e',stripe='#ffc52e',name='शहादा')
  atlas('home1',(.5,.4,.1),(1.07,1.0,.92),{**HOME,'num':'10'},('short02','eyebrow010'),'#2a1d17',1024)
  atlas('home2',(.7,.22,.08),(1.14,1.05,.97),{**HOME,'num':'3'},('short04','eyebrow001'),'#1a1412',1024,.6,'#e8e8e8')
  atlas('home3',(.42,.48,.1),(1.05,1.0,.91),{**HOME,'num':'22'},('culturalibre_hair_02','eyebrow006'),'#33241b',1024,.0,'#f2b134')
  atlas('redbat',(.56,.34,.1),(1.07,1.0,.93),{**RED,'num':'9'},None,'#15100e',1024)
  atlas('red1',(.5,.4,.1),(1.07,1.0,.92),{**RED,'num':'11'},('short02','eyebrow010'),'#2a1d17',1024)
  atlas('red2',(.7,.22,.08),(1.14,1.05,.97),{**RED,'num':'45'},('short04','eyebrow001'),'#1a1412',1024,.6,'#e8e8e8')
  atlas('red3',(.42,.48,.1),(1.05,1.0,.91),{**RED,'num':'18'},('culturalibre_hair_02','eyebrow006'),'#33241b',1024,.0,'#f2b134')
  atlas('civil',(.55,.35,.1),(1.07,1.0,.92),dict(civil=1),('short02','eyebrow010'),'#221814',1024)
  # कपड़ों की सिलवटें (normal map)
  hgt=fbm(wp@rot(np.array([0,0,1.]),.5)*np.array([1,.32,1]),20,7)*.5+fbm(wp*np.array([.5,1.3,.5]),26,9)*.25*np.clip(1.2-(wp[...,1]-hem)/(top-hem)*1.6,0,1);hgt=cv2.GaussianBlur((hgt*ok).astype(np.float32),(0,0),2.2);gx=cv2.Sobel(hgt,cv2.CV_32F,1,0,ksize=3)*4.6;gy=cv2.Sobel(hgt,cv2.CV_32F,0,1,ksize=3)*4.6;er=cv2.erode((ok&shirt).astype(np.uint8),np.ones((9,9)));nm=np.stack([-gx,gy,np.ones_like(gx)],2);nm/=np.linalg.norm(nm,axis=2,keepdims=True);nm=np.where((er>0)[...,None],nm*.5+.5,CN if True else 0);nm=np.where((shirt&(er==0))[...,None],np.array([.5,.5,1.]),nm)
  A=np.zeros((1024,1024,3),np.float32)+np.array([.5,.5,1.]);A[0:512,512:1024]=cv2.resize(nm.astype(np.float32),(512,512),interpolation=cv2.INTER_AREA);sn=rd('textures/clothes-shoes01_n.webp')*0+np.array([.5,.5,1.]);A=Image.fromarray((np.clip(A,0,1)*255).astype(np.uint8));A.save(f'{OUT}/folds.webp',quality=88)
