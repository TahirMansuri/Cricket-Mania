# नई कमेंट्री: दो आवाज़ें, ज़ोर वाले हिस्से खिंचे हुए और ऊँचे
import sys;LG=sys.argv[1]
from cmpv import sup,rs,say,pw
import numpy as np,subprocess,base64,json,soundfile as sf
from lines_names import L
from scipy.signal import resample_poly
SR=32000
A,B={'hi':(5,9),'mr':('k33',9),'en':(5,9)}[LG]
def tts(t,v,sp):
  if v=='k33':x=say(t,'mr',33,sp)[0];return resample_poly(x,4,3)
  if LG=='mr':t=t.replace('चेंडू','चेण्डू').replace('ॅ','े').replace('ऱ','र')
  x,sr=sup(t,'en' if LG=='en' else 'hi',v,sp,12);return resample_poly(x,320,441)
def trim(x):
  e=np.convolve(np.abs(x),np.ones(640)/640,'same');q=np.where(e>.007*max(1,np.abs(x).max()*1.5))[0];return x[max(0,q[0]-500):q[-1]+1000]
def drama(x,shift,rng,stretch=1.,arc=0.,tilt=0.):
  # सुर ऊपर, उतार-चढ़ाव ज़्यादा, आख़िरी स्वर लंबा
  x=x.astype(float);f,t=pw.harvest(x,SR,f0_floor=65,f0_ceil=520);f=pw.stonemask(x,f,t,SR);sp=pw.cheaptrick(x,f,t,SR);ap=pw.d4c(x,f,t,SR);v=f>0
  if not v.any():return x
  m=np.median(np.log2(f[v]));n=len(f);u=np.linspace(0,1,n);g=np.zeros(n);g[v]=2**(m+(np.log2(f[v])-m)*rng+shift/12+arc/12*np.sin(np.pi*np.clip((u[v]-.05)/.9,0,1)));g=np.clip(g,0,480)
  if tilt:
    h=np.linspace(0,SR/2,sp.shape[1]);w=10**(np.clip(np.log2(np.maximum(h,300)/900),-1,2.2)*tilt/10);sp=sp*w
  if stretch>1:
    # जहाँ आवाज़ सबसे ज़्यादा खुली है (आख़िरी स्वर) वही हिस्सा खींचना
    e=np.convolve(np.sqrt(sp.sum(1))*v,np.ones(9)/9,'same');r=np.ones(n);iv=np.where(e>.45*e.max())[0];z=iv[iv>iv[-1]-34];r[z]=1+np.clip(stretch-n*.005,.22,.6)/.005/max(1,len(z));r=np.convolve(r,np.ones(7)/7,'same');c=np.cumsum(r);src=np.interp(np.arange(0,c[-1]),c,np.arange(n));i=np.clip(np.round(src).astype(int),0,n-1);g,sp,ap=g[i],sp[i],ap[i]
    k=np.arange(len(g))*.005;g=g*2**(.35/12*np.sin(2*np.pi*5.6*k))
  return pw.synthesize(g,sp.copy(order='C'),ap.copy(order='C'),SR)
BIG={'runout','lbw','four','six','glass','bowled','caught','roof','drop','win','yorker'};HOT={'noball','free','safe','top','air','last','over','tight','two','brk','startbat','startbowl'}|{k for k in L[LG] if k[:2]=='s_'}
nz=lambda x,p=.85:x/np.abs(x).max()*p
out={};dur=0
for key0,tx in L[LG].items():
  key=key0.split('~')[0]
  out[key0]=[]
  for t in tx:
    v=B if key[:2]=='q_' else A
    if '|' in t:
      a,b=t.split('|');x=nz(drama(trim(tts(a,v,.92)),3.4,1.3,1.08,2.4,2.2),.95);y=nz(drama(trim(tts(b,v,1.02)),2.3,1.35,1,0,1.4));w=np.concatenate([x,np.zeros(int(.07*SR)),y])
    else:
      x=trim(tts(t,v,1.04 if key in HOT else 1.0));w=nz(drama(x,1.7,1.3,1,0,1.)) if key in HOT else nz(drama(x,1.5,1.45,1,0,.6)) if v==B else nz(drama(x,.6,1.2,1,0,.4))
    sf.write(f'_x{LG}.wav',w,SR)
    # प्रसारण जैसा असर: हल्की गूँज, दबाव, माइक की चमक
    r=subprocess.run(['ffmpeg','-v','error','-y','-i',f'_x{LG}.wav','-af','highpass=f=120,equalizer=f=250:t=q:w=1:g=-2,equalizer=f=3200:t=q:w=1:g=3,acompressor=threshold=-22dB:ratio=5:attack=3:release=80:makeup=4,aecho=0.9:0.5:38|71:0.13|0.07,loudnorm=I=-14.5:TP=-1.2,aresample=32000','-ac','1','-b:a','40k','-f','mp3','-'],capture_output=True);dur+=len(w)/SR
    out[key0].append([t.replace('|',' '),base64.b64encode(r.stdout).decode()])
  print(LG,key,round(dur),flush=True)
open(f'voice-x-{LG}.js','w').write(f'/* कमेंट्री की आवाज़ें: Supertonic 3 और Kokoro से बनी हुई */\nwindow.VOICE_X = window.VOICE_X || {{}}; window.VOICE_X.{LG} = '+json.dumps(out,ensure_ascii=False)+';\n')
print(LG,'done',round(dur),'s',sum(len(b) for q in out.values() for _,b in q)//1000,'KB',flush=True)
