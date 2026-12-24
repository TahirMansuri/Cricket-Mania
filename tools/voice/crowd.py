# भीड़ की आवाज़: बहुत-सी आवाज़ों को ऊपर-नीचे करके एक साथ मिलाया (गुनगुनाहट, शोर, अफ़सोस)
from supertonic import sup,pw
import numpy as np,json,base64,subprocess,soundfile as sf
from scipy.signal import resample_poly,butter,sosfilt,fftconvolve
SR=32000;R=np.random.default_rng(4)
get=lambda t,l,v:resample_poly(sup(t,l,v,1.05,8)[0],320,441)
T=['अरे भाई, इधर मार इधर!','चल चल चल, दौड़!','क्या बोलता है, आज जीतेंगे!','शाबाश! बहुत अच्छे!','ए चाय इधर ला ना!','मार ना यार ज़ोर से!','देख देख, गेंद देख!','आज तो मज़ा आ गया!']
W=[get(t,'hi',v) for i,t in enumerate(T) for v in((i%5),5+i%5)]
def verb(x,d,wet):
  n=int(d*SR);h=R.normal(size=n)*np.exp(-np.arange(n)/n*6);h=sosfilt(butter(2,[250,3200],'band',fs=SR,output='sos'),h);h/=np.sqrt((h**2).sum());return h
def rm(x):return x/np.sqrt((x**2).mean())
n=9*SR;M=np.zeros(n)
for i in range(110):
  w=W[R.integers(len(W))];k=R.uniform(.8,1.3);x=np.interp(np.arange(0,len(w)-1,k),np.arange(len(w)),w)*R.uniform(.3,1);p=R.integers(n);np.add.at(M,(np.arange(len(x))+p)%n,x)
h=verb(M,.9,1);F=np.fft.irfft(np.fft.rfft(M)*np.fft.rfft(h,n),n);M=rm(M)*.45+rm(F);M=np.fft.irfft(np.fft.rfft(M)*(1/(1+(np.fft.rfftfreq(n,1/SR)/2600)**4)**.5),n);M=M/np.abs(M).max()*.8
def vowels(t,v,dur,arc,k):
  x=get(t,'hi',v).astype(float);f,tt=pw.harvest(x,SR,f0_floor=65,f0_ceil=520);sp=pw.cheaptrick(x,f,tt,SR);ap=pw.d4c(x,f,tt,SR);e=sp.sum(1)*(f>0);c=int(np.argmax(e));o=np.zeros(int(dur*SR)+SR)
  m=int(dur/.005);z=np.clip(c+(np.cumsum(R.normal(0,.35,m))).round().astype(int),max(0,c-5),min(len(f)-1,c+5));f0=max(f[c],100)*k*arc(np.linspace(0,1,m))*2**(np.cumsum(R.normal(0,.03,m))/12*1.2+.3/12*np.sin(np.arange(m)*.17+R.uniform(0,6)));y=pw.synthesize(np.clip(f0,70,620),sp[z].copy(order='C'),np.clip(ap[z]+.15,0,1).copy(order='C'),SR)
  y=y[:len(o)];y*=np.interp(np.arange(len(y)),[0,.12*SR,.55*len(y),len(y)],[0,1,.8,0]);return y/np.sqrt((y**2).mean()+1e-9)
def mass(words,dur,arc,cnt,late,clap):
  o=np.zeros(int((dur+1.8)*SR))
  for i in range(cnt):
    y=vowels(words[i%len(words)],int(R.integers(10)),R.uniform(.55,1)*dur,arc,R.uniform(.85,1.35));p=int(abs(R.normal(0,late))*SR);p=min(p,len(o)-1);y=y[:len(o)-p];o[p:p+len(y)]+=y*R.uniform(.4,1)
  if clap:
    b=butter(2,[900,3800],'band',fs=SR,output='sos')
    for i in range(int(clap*dur)):
      p=int((R.beta(1.4,1.7)*dur*1.1+.15)*SR);l=int(.03*SR);o[p:p+l]+=sosfilt(b,R.normal(size=l)*np.exp(-np.arange(l)/l*5))[:len(o)-p]*R.uniform(1,5)
  w=fftconvolve(o,verb(o,1.1,1))[:len(o)];o=rm(o)*.7+rm(w)*.8;o*=np.interp(np.arange(len(o)),[0,len(o)-1.0*SR,len(o)],[1,.6,0]);return o/np.abs(o).max()*.9
roar=mass(['हाँ!','वाह!','ये आ!','आ!'],2.9,lambda u:.9+.45*np.sin(np.pi*np.clip(u*1.15,0,1))**.7,46,.22,110)
ooh=mass(['ओह!','अरे!','ओ!'],1.7,lambda u:1.15-.38*u,30,.13,0)
hey=mass(['वाह!','हाँ!'],1.2,lambda u:1+.2*np.sin(np.pi*u),16,.15,60)
out={}
for k,x,br in(('hum',M,'32k'),('roar',roar,'40k'),('ooh',ooh,'40k'),('hey',hey,'40k')):
  sf.write('_c.wav',x,SR);sf.write(f'crowd_{k}.wav',x,SR);out[k]=base64.b64encode(subprocess.run(['ffmpeg','-v','error','-y','-i','_c.wav','-ac','1','-b:a',br,'-f','mp3','-'],capture_output=True).stdout).decode();print(k,len(x)/SR,len(out[k])//1000)
open('../../crowd.js','w').write('/* भीड़ की आवाज़ */\nwindow.CROWD = '+json.dumps(out)+';\n')
