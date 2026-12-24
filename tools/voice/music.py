# मेनू का संगीत: ढोल-ताशा, ब्रास, तुंबी, बाँसुरी और स्टेडियम की तालियाँ। पूरी धुन अपनी बनाई हुई।
import numpy as np,soundfile as sf,base64,subprocess
from scipy.signal import butter,sosfilt,fftconvolve
SR=44100;BPM=126;B=60/BPM;BAR=4*B;NB=40;N=int(NB*BAR*SR);R=np.random.default_rng(11)
T2=N+SR*4
bus={k:np.zeros((T2,2)) for k in('drum','bass','pad','lead','pluck','fx')}
def put(b,t,x,g=1.,pan=0.):
  i=int(t*SR);x=np.asarray(x);l=np.cos((pan+1)*np.pi/4)*1.414;r=np.sin((pan+1)*np.pi/4)*1.414
  if x.ndim==1:x=np.stack([x*l,x*r],1)
  n=min(len(x),T2-i);bus[b][i:i+n]+=x[:n]*g
def bp(x,a,b,o=2):return sosfilt(butter(o,[a,b],'band',fs=SR,output='sos'),x)
def lp(x,a,o=2):return sosfilt(butter(o,a,'low',fs=SR,output='sos'),x)
def hp(x,a,o=2):return sosfilt(butter(o,a,'high',fs=SR,output='sos'),x)
tt=lambda d:np.arange(int(d*SR))/SR
nz=lambda d:R.normal(size=int(d*SR))
# --- ताल वाद्य ---
def dha(v=1):t=tt(.5);f=62+70*np.exp(-t*26);x=np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t*7.5)+.35*np.sin(2*np.pi*np.cumsum(f*2.02)/SR)*np.exp(-t*15);x+=bp(nz(.5),200,1200)*np.exp(-t*55)*.5;return np.tanh(x*1.9*v)*.8
def tin(v=1):t=tt(.16);f=440*(1+R.normal()*.006);x=np.sin(2*np.pi*f*t)*np.exp(-t*38)*.6+np.sin(2*np.pi*f*1.5*t)*np.exp(-t*55)*.4+bp(nz(.16),1800,7000)*np.exp(-t*85)*.55;return np.tanh(x*1.6)*v*.6
def tasha(v=1):t=tt(.12);x=bp(nz(.12),1500,9500)*np.exp(-t*48)*.55+np.sin(2*np.pi*930*(1+R.normal()*.01)*t)*np.exp(-t*70)*.35;return x*v
def kick():t=tt(.42);f=46+110*np.exp(-t*34);return np.tanh((np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t*8)+bp(nz(.42),1500,5000)*np.exp(-t*220)*.35)*1.7)*.85
def clap():
  t=tt(.32);x=np.zeros(len(t));
  for k in range(9):
    d=int(abs(R.normal(0,.009))*SR);y=bp(nz(.32),850+R.uniform(0,300),3300)*np.exp(-t*(34+R.uniform(0,16)));x[d:]+=y[:len(x)-d]*R.uniform(.5,1)
  return x*.33
def shaker(v):t=tt(.07);return hp(nz(.07),6500)*np.sin(np.pi*np.clip(t/.07,0,1))**2*v*.16
def crash():t=tt(2.6);x=hp(nz(2.6),3800)*np.exp(-t*1.7)*.24;y=hp(nz(2.6),3800)*np.exp(-t*1.7)*.24;return np.stack([x,y],1)
# --- सुर वाद्य: हार्मोनिक जोड़कर ---
NOTE={n:i for i,n in enumerate(['C','C#','D','D#','E','F','F#','G','G#','A','A#','B'])}
def hz(s):return 440*2**((NOTE[s[:-1]]+12*(int(s[-1])+1)-69)/12)
def add(f,d,bright,a,dec,rel,vib=.0,scoop=0.,H=22,det=0.,sus=.75,form=None):
  t=tt(d+rel);n=len(t);p=1+vib*np.sin(2*np.pi*5.4*t+R.uniform(0,6))*np.clip((t-.18)*4,0,1)-scoop*np.exp(-t*32);ph=2*np.pi*np.cumsum(f*2**(det/1200)*p)/SR+R.uniform(0,6);env=np.minimum(t/a,1)*(sus+(1-sus)*np.exp(-t*dec));env*=np.where(t<d,1,np.exp(-(t-d)/(rel/4.5)));br=bright(t,env);x=np.zeros(n)
  for h in range(1,H+1):
    if f*h>15000:break
    g=1/h**.85*np.exp(-h/br)
    if form:g=g*(.12+sum(w*np.exp(-((f*h-c)/bw)**2) for c,bw,w in form))
    x+=np.sin(ph*h+h*h*.7)*g
  return x*env
def brass(f,d,v=1):
  o=np.zeros((int((d+.16)*SR),2))
  for det,pan in((-9,-.55),(0,0),(8,.5)):
    x=add(f,d,lambda t,e:4.5+13*np.exp(-t*5)*v+7*e,.022,5,.16,.0035,.035,22,det);o+=np.stack([x*(1-pan)*.5,x*(1+pan)*.5],1)
  return o*.36*v
def strings(f,d):
  o=np.zeros((int((d+.6)*SR),2))
  for det,pan in((-12,-.8),(-4,-.2),(5,.3),(13,.8)):
    x=add(f,d,lambda t,e:7.,.32,1,.6,.0045,0,14,det,.95);o+=np.stack([x*(1-pan)*.5,x*(1+pan)*.5],1)
  return o*.13
def bassn(f,d):x=add(f,d,lambda t,e:1.4+3.4*np.exp(-t*9),.006,6,.06,0,0,12,0,.6);return np.tanh(x*1.5)*.5
def tumbi(f,v=1):
  n=int(.42*SR);P=int(SR/f);b=R.uniform(-1,1,P);b=np.concatenate([b[1:]-b[:-1]*.35,[0]]);x=np.zeros(n);x[:P]=b
  for i in range(P,n,P):
    m=min(P,n-i);s=x[i-P:i];s=.5*(s+np.roll(s,1))*.991;x[i:i+m]=s[:m]
  t=tt(.42)[:n];return bp(x,300,7500)*np.exp(-t*4)*v*.8
def bansuri(notes):
  d=sum(b for _,b in notes)*B;t=tt(d);f=np.zeros(len(t));a=np.zeros(len(t));p=0;last=None
  for n,b in notes:
    i=int(p*B*SR);j=int((p+b)*B*SR);j=min(j,len(t))
    if n:
      f[i:j]=hz(n);u=np.arange(j-i)/SR;a[i:j]=np.minimum(u/.05,1)*np.minimum((j-i-np.arange(j-i))/(.045*SR),1)*.9
    else:f[i:j]=last or 440
    last=f[j-1];p+=b
  k=int(.035*SR);lf=np.convolve(np.pad(np.log2(f),(k,k),'edge'),np.hanning(2*k+1)/np.hanning(2*k+1).sum(),'valid')[:len(t)];lf+=.006*np.sin(2*np.pi*5.2*t)*np.clip(a*1.3-.3,0,1);ph=2*np.pi*np.cumsum(2**lf)/SR;x=np.sin(ph)+.28*np.sin(2*ph)+.14*np.sin(3*ph)+.04*np.sin(4*ph)+bp(nz(len(t)/SR+.01)[:len(t)],1500,6000)*.13;return x*lp(a,30)*.42
hey,_=sf.read('crowd_hey.wav');roar,_=sf.read('crowd_roar.wav')
rs=lambda x:np.interp(np.arange(0,len(x)-1,32000/SR),np.arange(len(x)),x)
hey=rs(hey);roar=rs(roar);h0=int(.05*SR);HEY=hey[h0:h0+int(.55*SR)]*np.exp(-np.clip(tt(.55)-.22,0,1)*12);HEY/=np.abs(HEY).max()
# --- रचना ---
CH={'D':('D2',['D4','F#4','A4']),'C':('C2',['C4','E4','G4']),'G':('G1',['B3','D4','G4']),'A':('A1',['C#4','E4','A4']),'Bm':('B1',['B3','D4','F#4']),'Em':('E2',['B3','E4','G4'])}
PA=['D','C','G','D','D','C','G','D'];PB=['Bm','G','D','A','Bm','G','Em','A']
A1=[('A4',1.5),('B4',.5),('D5',1),('A4',1),('G4',1.5),('A4',.5),('C5',1),('G4',.5),('E4',.5),('B4',1),('A4',.5),('G4',.5),('B4',1),('D5',1),('A4',2.5),(None,1.5),
    ('A4',1.5),('B4',.5),('D5',1),('E5',1),('G5',1.5),('E5',.5),('C5',1),('D5',1),('E5',.5),('D5',.5),('B4',1),('G4',1),('A4',1),('D5',2.5),(None,1.5)]
BB=[('F#5',1.5),('E5',.25),('D5',.25),('B4',1),('D5',1),('B4',1.5),('A4',.5),('G4',1),('B4',1),('A4',.75),('B4',.25),('D5',1),('F#5',1),('E5',1),('E5',2.5),('C#5',.5),('E5',1),
    ('F#5',1),('G5',.5),('F#5',.5),('E5',1),('D5',1),('B4',.5),('D5',.5),('G5',2),('F#5',1),('E5',1),('G5',.5),('F#5',.5),('E5',1),('D5',1),('E5',3),(None,1)]
def harm(n,c):  # उसी कॉर्ड का नीचे वाला सुर, कम से कम तीन अर्धस्वर दूर
  m=NOTE[n[:-1]]+12*int(n[-1]);t={NOTE[q[:-1]] for q in CH[c][1]};names=list(NOTE)
  for k in range(3,10):
    if (m-k)%12 in t:return names[(m-k)%12]+str((m-k)//12)
def dhol(bar,k=1.,fill=False):
  t=bar*BAR
  for s,v in((0,1),(3,.75),(6,.85),(8,.95),(11,.7),(14,.6)):put('drum',t+s*B/4+R.normal(0,.0025),dha(v),.62*k,-.12)
  for s in range(16):
    if s in(2,4,5,7,10,12,13,15):put('drum',t+s*B/4+(.012 if s%2 else 0),tin(R.uniform(.6,1) if s%4==0 else R.uniform(.35,.7)),.62*k,.28)
  if fill:
    for s in range(16):put('drum',t+2*B+s*B/8,tasha(.35+.65*s/16),.75*k,.35-.05*s);
    for s in range(4):put('drum',t+3*B+s*B/4,dha(.8+.07*s),.6*k,-.2)
def ta(bar,k=1.):
  for s in range(16):put('drum',bar*BAR+s*B/4+(.01 if s%2 else 0),tasha([1,.3,.45,.8,.35,.3,.9,.4][s%8]*R.uniform(.85,1.1)),.4*k,.42)
def beat(bar,cl=True,four=True):
  t=bar*BAR
  for q in range(4):
    if four:put('drum',t+q*B,kick(),.62)
    if cl and q%2:put('drum',t+q*B,clap(),.72,-.1);put('drum',t+q*B+.004,clap(),.5,.35)
    for e in range(4):put('drum',t+(q+e/4)*B,shaker(1 if e==2 else .5),1,.5)
def stomp(bar):   # पाँव-पाँव-ताली
  t=bar*BAR
  for h in(0,2):
    put('drum',t+h*B,kick(),.8);put('drum',t+(h+.5)*B,kick(),.7);
    for p in(-.5,0,.5):put('drum',t+(h+1)*B+R.uniform(0,.008),clap(),.62,p)
def chords(bar,c,pad=True,bs='run',stab=False):
  t=bar*BAR;r,ns=CH[c]
  if pad:
    for n in ns:put('pad',t,strings(hz(n),BAR*.97),1)
  if bs:
    for s,l,o in((0,.7,1),(1.5,.4,1),(2,.4,2),(2.75,.2,1),(3,.4,1),(3.5,.4,2)) if bs=='run' else((0,3.6,1),):put('bass',t+s*B,bassn(hz(r)*o,l*B),.9)
  if stab:
    for s in(0,.75,1.5,2.5,3.25):
      for n in ns:put('lead',t+s*B,brass(hz(n),.13,.8),.3)
def mel(bar,notes,fn,g,b='lead',tr=1.,pan=0):
  p=0
  for n,l in notes:
    if n:put(b,bar*BAR+p*B,fn(hz(n)*tr,l*B*.92),g,pan)
    p+=l
def tum(bar,c,g=.5):
  r=CH[c][1];pt=[0,2,1,2,0,2,1,2,0,2,1,2,2,1,0,1]
  for s,i in enumerate(pt):
    if s in(1,9):continue
    put('pluck',bar*BAR+s*B/4+(.012 if s%2 else 0),tumbi(hz(r[i])*2,1 if s%4==0 else .7),g,-.35)
heyat=lambda bar,beat,g=.5:(put('fx',bar*BAR+beat*B-.02,HEY,g,-.3),put('fx',bar*BAR+beat*B-.008,HEY,g*.9,.3))
HA=[];_p=0
for n,l in A1:HA.append((harm(n,PA[int(_p//4)%8]) if n else None,l));_p+=l
b=0
# शुरुआत: पाँव-ताली और भीड़ (4)
for i in range(4):
  stomp(b+i);heyat(b+i,3.0,.34)
  if i>=2:dhol(b+i,.7,i==3);chords(b+i,['D','C'][i-2],True,'hold')
  if i<2:tum(b+i,'D',.32)
put('fx',(b+4)*BAR-1.5,roar[:int(3.6*SR)],.42);b+=4
# मुख्य धुन (8)
put('drum',b*BAR,crash(),1)
for i,c in enumerate(PA):dhol(b+i,.95,i==7);beat(b+i);chords(b+i,c);tum(b+i,c,.3)
mel(b,A1,brass,.95);[heyat(b+q,3.,.42) for q in(3,7)];b+=8
# बाँसुरी वाला हिस्सा: हल्का, ढोलक और तुंबी (8)
for i,c in enumerate(PB):
  dhol(b+i,.62,i==7);chords(b+i,c,True,'hold' if i<4 else 'run');tum(b+i,c,.42)
  if i>=4:beat(b+i,True,False);ta(b+i,.5)
put('lead',b*BAR,bansuri(BB),1.0,.12);b+=8
# चढ़ाव (4): ताशा तेज़ होता जाए, भीड़ उठे
for i,c in enumerate(['G','G','A','A']):
  stomp(b+i) if i<2 else None;chords(b+i,c,True,'hold',True)
  n=[8,8,16,32][i]
  for s in range(n):k=(i+s/n)/4;put('drum',(b+i)*BAR+s*BAR/n,tasha(.3+.7*k),.85,.3*np.sin(s));put('drum',(b+i)*BAR+s*BAR/n,dha(.4+.5*k),.32) if s%2==0 else None
  heyat(b+i,1,.3);heyat(b+i,3,.36)
put('fx',(b+4)*BAR-2.6,roar,.62);b+=4
# पूरी ताक़त: दो आवाज़ों में धुन, ताशा, नारे (16)
put('drum',b*BAR,crash(),1.2)
for rep in range(2):
  for i,c in enumerate(PA):dhol(b+i,1.,i in(3,7));beat(b+i);ta(b+i,.8);chords(b+i,c,True,'run',True);tum(b+i,c,.34);heyat(b+i,3. if i%2 else 1.,.36)
  mel(b,A1,brass,.9);mel(b,HA,brass,.55,pan=-.3)
  if rep:mel(b,A1,lambda f,d:brass(f,d,.9),.3,tr=2.,pan=.35);put('drum',b*BAR,crash(),1)
  b+=8
assert b==NB,b
# --- मिक्स ---
t=np.arange(T2)/SR;duck=1-.38*np.exp(-((t%B))*9)
def verb(x,d,lo,hi):
  n=int(d*SR);e=np.exp(-np.arange(n)/n*6.5);o=np.zeros_like(x)
  for c in(0,1):h=bp(R.normal(size=n)*e,lo,hi);h/=np.sqrt((h**2).sum());o[:,c]=fftconvolve(x[:,c],h)[:len(x)]
  return o
bus['pad']*=duck[:,None];bus['bass']*=(1-.45*np.exp(-((t%B))*10))[:,None]
dry=bus['drum']*.95+bus['bass']*.62+bus['pad']*1.0+bus['lead']*.92+bus['pluck']*.8+bus['fx']*.75
wet=verb(bus['lead']*.8+bus['pad']*.5+bus['pluck']*.55+bus['fx']*.5+bus['drum']*.2,1.7,250,6500)*.42
m=dry+wet;m[:T2-N]+=m[N:];m=m[:N]          # आख़िर की गूँज शुरुआत में: जोड़ सुनाई न दे
m=np.stack([(lambda x:hp(x,34)-.36*lp(x,130)+1.5*hp(x,2300,1)+.7*bp(x,1200,4200,1))(np.tile(m[:,c],2))[N:] for c in(0,1)],1);p=np.percentile(np.abs(m),99.7);m=np.tanh(m/p*.95)*.86
E_=int(.3*SR);y=np.concatenate([m[-E_:],m,m[:E_]]);sf.write('menu.wav',y,SR)
subprocess.run(['ffmpeg','-v','error','-y','-i','menu.wav','-b:a','112k','menu.mp3']);d=open('menu.mp3','rb').read()
open('../../music.js','w').write('/* मेनू का संगीत (अपनी धुन) */\nwindow.MUSIC = {"len": %.6f, "pre": %.3f, "mp3": "%s"};\n'%(N/SR,E_/SR,base64.b64encode(d).decode()))
print('लंबाई',round(N/SR,1),'KB',len(d)//1000);w=int(BAR*SR)
print('हर 2 बार की आवाज़',[round(float(20*np.log10(np.sqrt((m[i*w:(i+2)*w]**2).mean()))),1) for i in range(0,NB,2)]);F=np.abs(np.fft.rfft(m[:,0]))**2;f=np.fft.rfftfreq(len(m),1/SR);print([(a,round(float(F[(f>=a)&(f<c)].sum()/F.sum()),3)) for a,c in((0,120),(120,400),(400,1500),(1500,5000),(5000,16000))])
