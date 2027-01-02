# स्टेडियम की अपनी धुन: असली ट्रम्पेट, ट्रॉम्बोन, ट्यूबा, ढोल, तालियाँ (VSCO-2 CE और VCSL, CC0)
import numpy as np, soundfile as sf, glob, re, json, base64, subprocess, sys
from scipy.signal import fftconvolve, butter, sosfilt, resample_poly
import os
HERE=os.path.dirname(os.path.abspath(__file__))+'/'
SR=44100;S=HERE+'src/'  # यहाँ VSCO-2-CE और VCSL के क्लोन रखें (github.com/sgossner);rng=np.random.default_rng(7)
def rd(f):
    x,r=sf.read(f,always_2d=True);x=x.astype(np.float64)
    if r!=SR:x=resample_poly(x,SR,r,axis=0)
    if x.shape[1]==1:x=np.repeat(x,2,1)
    x=x[:,:2];e=np.abs(x).max(1);p=e.max();i=np.argmax(e>p*.06);return x[max(0,i-60):]/p
NN={n:i for i,n in enumerate(['C','C#','D','D#','E','F','F#','G','G#','A','A#','B'])}
def midi(s):m=re.match(r'([A-G][#b]?)(-?\d)',s);n=m[1];k=NN[n[0]]+(1 if n[1:]=='#' else -1 if n[1:]=='b' else 0);return k+12*(int(m[2])+1)
def f0(x):
    y=x[int(.05*SR):int(.05*SR)+16384].mean(1);y=y-y.mean();n=len(y);F=np.abs(np.fft.rfft(y*np.hanning(n),65536));a=np.fft.irfft(np.abs(np.fft.rfft(y*np.hanning(n),2*n))**2);lo,hi=int(SR/1300),int(SR/50);k=lo+np.argmax(a[lo:hi]);return SR/k
LAT=[]
def bank(pat,rx,vel):
    B={}
    for f in sorted(glob.glob(S+pat)):
        m=re.search(rx,f)
        if not m or m[2]!=vel:continue
        x=rd(f);n=midi(m[1]);fr=f0(x);mm=69+12*np.log2(fr/440)
        o=12;B.setdefault(n+o,[]).append(x);B.setdefault('o',[]).append((m[1],o,round(mm-(n+o),2)))
    B.pop('o')
    for k in B:  # फूँक और आवाज़ के बीच की देरी: आधी ऊँचाई तक पहुँचने का समय काटना, ताकि सुर ढोल के साथ पड़े
        for i,x in enumerate(B[k]):
            e=np.sqrt(np.convolve((x[:int(.4*SR)]**2).mean(1),np.ones(441)/441,'same'));p=np.percentile(e,80);j=int(np.argmax(e>p*.5));c=max(0,j-int(.016*SR));y=x[c:].copy();f=int(.006*SR);y[:f]*=np.linspace(0,1,f)[:,None];B[k][i]=y;LAT.append(round(j/SR*1000))
    return B
TS=bank('VSCO-2-CE/Brass/Trumpet/stac/*.wav',r'stac_([A-G]#?\d)_(v\d)','v3');TL=bank('VSCO-2-CE/Brass/Trumpet/susvib/*.wav',r'susvib_([A-G]#?\d)_(v\d)','v2');TU=bank('VSCO-2-CE/Brass/Trumpet/sus/*.wav',r'sus_([A-G]#?\d)_(v\d)','v3')
BS=bank('VSCO-2-CE/Brass/Tenor Trombone/stac/*.wav',r'stac_([A-G]#?\d)_(v\d)','v4');BL=bank('VSCO-2-CE/Brass/Tenor Trombone/sus/*.wav',r'sus_([A-G]#?\d)_(v\d)','v3');UB=bank('VSCO-2-CE/Brass/Tuba/stac/*.wav',r'stac_([A-G]#?\d)_(v\d)','v2')
def pitch(x,semi):
    r=2**(semi/12);n=int(len(x)/r);t=np.arange(n)*r;i=t.astype(int);i=np.minimum(i,len(x)-2);f=(t-i)[:,None];return x[i]*(1-f)+x[i+1]*f
def tone(B,n,d,cents=0,rel=.07):
    k=min(B,key=lambda b:abs(b-n));x=B[k][rng.integers(len(B[k]))];y=pitch(x,n-k+cents/100);m=int((d+rel)*SR);y=y[:m].copy();r=min(len(y),int(rel*SR));y[-r:]*=np.linspace(1,0,r)[:,None]**1.5;return y
G=lambda p:[rd(f) for f in sorted(glob.glob(S+'VCSL/'+p))]
M='Membranophones/Struck Membranophones/';I='Idiophones/Struck Idiophones/'
KICK=G(M+'Bass Drum 1/*v5*');TOM=G(M+'Tom 2/Mallet/TomL_HitM_v4*');TUM=G(M+'Conga/Tumba_HitN_v4*');ROPE=G(M+'Snare Drum, Rope Tension/Low/*low_ns*vl3*');RS=G(M+'Snare Drum, Rope Tension/Low/*low_sn*vl3*');QUI=G(M+'Conga/Quinto_HitN_v3*');CLAP=G(I+'Claps/Clap_rr*');CR=G(I+'Clash Cymbals 1/*ff*');HH=G(I+'Shaker, Small/*HighFaster_Down*');DAR=G(M+'Darbuka/Darbuka_4_hit_vl2*')
C=json.loads((lambda t:t[t.index(' = {')+3:t.rindex('}')+1])(open(HERE+'../../crowd.js').read()))
def crowd(k):
    p=subprocess.run(['ffmpeg','-v','quiet','-i','pipe:0','-f','f32le','-ac','2','-ar',str(SR),'-'],input=base64.b64decode(C[k]),capture_output=True).stdout;x=np.frombuffer(p,np.float32).reshape(-1,2).astype(float);return x/np.abs(x).max()
CW={k:crowd(k) for k in C};print({k:round(len(v)/SR,1) for k,v in CW.items()})
print('देरी ms',LAT);BPM=126;BT=60/BPM;ST=BT/4
class Mix:
    def __init__(s,sec):s.n=int(sec*SR);s.b={k:np.zeros((s.n+SR*6,2)) for k in('brass','solo','low','drum','clap','crowd')}
    def add(s,bus,t,x,g=1,pan=0):
        i=int(t*SR);
        if i<0:x=x[-i:];i=0
        e=min(len(x),len(s.b[bus])-i);l,r=np.cos((pan+1)*np.pi/4)*1.414,np.sin((pan+1)*np.pi/4)*1.414;s.b[bus][i:i+e]+=x[:e]*g*np.array([l,r])
def sw(st):  # भांगड़े जैसी लचक: हर दूसरा सोलहवाँ थोड़ा देर से
    b=int(np.floor(st));return (st+(.28 if b%2 else 0))*ST
def horn(m,t0,notes,g=1,players=3,tr=0,bus='brass',harm=None,pan=0):
    """notes: (कदम, लंबाई, सुर)"""
    for st,ln,n in notes:
        for v in ([0]+list(harm or [])):
            nn=midi(n)+tr;nn=nn+v if v in(0,-12,12) else scale(nn,v)
            for p in range(players):
                d=ln*ST*.92;t=t0+sw(st)+rng.normal(0,.007)*(p>0)
                B=TS if ln<=1.5 else TU if ln<=3 else TL
                x=tone(B,nn,d,rng.normal(0,7)*(p>0)+(p-1)*3);
                if ln>1.5:  # शुरुआत में चोट
                    a=tone(TS,nn,.14,0);m.add(bus,t,a,g*.35/players**.5,pan)
                m.add(bus,t,x,g*(1 if st%4 else 1.12)/players**.5,pan+(p-(players-1)/2)*.45)
SC=[0,2,4,5,7,9,11];KEY=10  # सी-फ़्लैट मेजर
def scale(n,deg):  # सुर में ही ऊपर-नीचे
    o=(n-KEY)//12;r=(n-KEY)%12;i=min(range(7),key=lambda i:abs(SC[i]-r))+deg;return KEY+12*(o+i//7)+SC[i%7]
def bones(m,t0,sts,ch,g=.5,ln=1.4,B=None):
    for st in sts:
        for i,n in enumerate(ch):
            x=tone(B or BS,midi(n),ln*ST);m.add('low',t0+sw(st),x,g,(-.5,0,.5,.2)[i%4])
def tuba(m,t0,seq,g=.7):
    for st,n in seq:m.add('low',t0+sw(st),tone(UB,midi(n),.24),g)
def pick(L):return L[rng.integers(len(L))]
def dhol(m,t0,bars,lvl=1,fill=False):
    LOW=[1,0,0,.6, 0,0,.9,0, 0,0,.95,0, 1,0,.55,0];HI=[.9,.35,.6,.35,.95,.35,.5,.6,.9,.35,.6,.35,.95,.4,.7,.6]
    for b in range(bars):
        for s in range(16):
            t=t0+b*4*BT+sw(s);h=rng.normal(0,.003)
            if LOW[s]:m.add('drum',t+h,pitch(pick(TUM),-5),.85*LOW[s]*lvl,-.12);m.add('drum',t+h,pitch(pick(TOM),-2),.55*LOW[s]*lvl,.1)
            m.add('drum',t+h,pitch(pick(ROPE),3),.3*HI[s]*lvl,.3);m.add('drum',t,pitch(pick(QUI),4),.22*HI[s]*lvl,-.3)
            if s%8==0:m.add('drum',t,pick(KICK),.9*lvl)
            if s%2==0:m.add('drum',t,pick(HH),.10*lvl,.5)
    if fill:
        for s in range(8):m.add('drum',t0+bars*4*BT-(8-s)*ST,pitch(pick(RS),0),.25+.06*s,.1);m.add('drum',t0+bars*4*BT-(8-s)*ST,pitch(pick(TUM),-5+s%2*3),.5+.05*s)
def claps(m,t0,sts,g=.6):
    for s in sts:
        for k in range(5):m.add('clap',t0+sw(s)+abs(rng.normal(0,.011)),pitch(pick(CLAP),rng.uniform(-2,2)),g*.5,rng.uniform(-.9,.9))
        m.add('drum',t0+sw(s),pick(KICK),.5)
def shout(m,t,g=.5):m.add('crowd',t,CW['hey'] if 'hey' in CW else CW['roar'],g)
def ir(sec,bright):
    n=int(sec*SR);e=np.exp(-np.arange(n)/SR*6.9/sec)[:,None];x=rng.normal(size=(n,2))*e;x=sosfilt(butter(1,[180,bright],'band',fs=SR,output='sos'),x,axis=0);x[:int(.018*SR)]*=.1;return x/np.sqrt((x**2).sum())
HALL=ir(2.1,5200);ROOM=ir(.5,7000)
def rev(x,h,w):return np.stack([fftconvolve(x[:,i],h[:,i])[:len(x)] for i in(0,1)],1)*w
def eq(x,lo=None,hi=None):
    if lo:x=sosfilt(butter(2,lo,'high',fs=SR,output='sos'),x,axis=0)
    if hi:x=sosfilt(butter(1,hi,'low',fs=SR,output='sos'),x,axis=0)
    return x
def final(m,loop=True,gain=1.0):
    b=m.b;solo=eq(b['solo'],200);d=int(BT*.75*SR);ec=np.zeros_like(solo);ec[d:]=solo[:-d]*.22;ec[2*d:]+=solo[:-2*d]*.1
    y=eq(b['brass'],160)*.62+solo*.62+rev(solo+ec+b['brass']*.55,HALL,.5)+ec*.6+b['low']*.5+rev(b['low'],ROOM,.12)+b['drum']*.9+rev(eq(b['drum'],150),ROOM,.22)+b['clap']*1.25+rev(b['clap'],HALL,.6)+eq(b['crowd'],150)*.95
    if loop:y[:len(y)-m.n]+=y[m.n:];y=y[:m.n]
    env=np.sqrt(fftconvolve((y**2).mean(1),np.ones(2205)/2205,'same').clip(1e-9));th=np.percentile(env,70);g=np.minimum(1,(th/env)**.35);y*=g[:,None];y/=np.percentile(np.abs(y),99.7);y=np.tanh(y*.95*gain)*.89;return y
# ---------- धुन (अपनी रचना) ----------
CALL=[(0,1,'F4'),(1,1,'F4'),(2,2,'Bb4'),(4,1,'Bb4'),(5,1,'C5'),(6,2,'D5'),(8,1,'C5'),(9,1,'D5'),(10,6,'F5')]
CALL2=[(0,1,'F4'),(1,1,'F4'),(2,2,'Bb4'),(4,1,'Bb4'),(5,1,'C5'),(6,2,'D5'),(8,2,'G5'),(10,2,'F5'),(12,4,'D5')]
THEME=[(0,2,'D5'),(2,1,'D5'),(3,1,'C5'),(4,2,'Bb4'),(6,2,'D5'),(8,3,'F5'),(11,1,'D5'),(12,4,'F5'),
 (16,2,'Eb5'),(18,1,'Eb5'),(19,1,'D5'),(20,2,'C5'),(22,2,'Eb5'),(24,3,'G5'),(27,1,'Eb5'),(28,4,'G5'),
 (32,2,'F5'),(34,1,'G5'),(35,1,'F5'),(36,2,'D5'),(38,2,'Bb4'),(40,2,'Eb5'),(42,1,'F5'),(43,1,'Eb5'),(44,2,'C5'),(46,2,'A4'),
 (48,1,'Bb4'),(49,1,'C5'),(50,2,'D5'),(52,1,'C5'),(53,1,'D5'),(54,2,'F5'),(56,6,'Bb5')]
CH={'Bb':(['Bb2','F3','Bb3','D4'],'Bb1','F1'),'Eb':(['Bb2','Eb3','G3','Bb3'],'Eb2','Bb1'),'Gm':(['G2','D3','G3','Bb3'],'G1','D2'),'F':(['A2','F3','A3','C4'],'F1','C2'),'Cm':(['G2','Eb3','G3','C4'],'C2','G1')}
PROG=['Bb','Cm','Gm','Bb'],['Bb','F','F','Bb']
def backing(m,t0,chs,g=1):
    for b,c in enumerate(chs):
        t=t0+b*4*BT;a,z=(c if isinstance(c,tuple) else (c,c));(v,r,f),(v2,r2,f2)=CH[a],CH[z];bones(m,t,[2,6,7],v,.34*g,1.1);bones(m,t,[10,14],v2,.34*g,1.1);tuba(m,t,[(0,r),(4,f),(8,r2),(11,r2),(12,f2)],.8*g)
def song():
    m=Mix(32*4*BT);B=4*BT
    # 1-4: अकेला हॉर्न पुकारता है, मैदान ताली से जवाब देता है
    horn(m,0,CALL,1.05,2,0,'solo');claps(m,B,[0,4,8,10,12]);shout(m,B+3*BT,.45)
    horn(m,2*B,CALL2,1.05,2,0,'solo');claps(m,3*B,[0,4,8,10,12]);shout(m,3*B+3*BT,.55)
    # 5-8: पूरा बैंड
    for k,c in((4,CALL),(6,CALL2)):horn(m,k*B,c,.95,3,0,'brass',[-2]);bones(m,k*B,[2,6,10,14],CH['Bb'][0],.4);claps(m,(k+1)*B,[0,4,8,10,12],.7);shout(m,(k+1)*B+3*BT,.5);bones(m,(k+1)*B,[0,4,8,10,12],CH['F' if k==6 else 'Bb'][0],.42)
    dhol(m,6*B,2,.7,True);m.add('drum',8*B,CR[0],.4)
    # 9-16: मुख्य धुन
    for r in(0,1):horn(m,(8+4*r)*B,THEME,.95,3,0,'brass',[-2] if r else None);backing(m,(8+4*r)*B,['Bb','Eb',('Gm','F'),'Bb'])
    dhol(m,8*B,8,1,True);[claps(m,b*B,[4,12],.5) for b in range(12,16)];m.add('drum',16*B,CR[1%len(CR)],.4)
    # 17-20: ढोल और ताली, बीच में छोटी पुकार
    dhol(m,16*B,4,1.1,True)
    RIFF=[(0,1,'Bb4'),(1,1,'Bb4'),(2,1,'D5'),(3,1,'F5'),(4,3,'D5')]
    for b in(16,18):horn(m,b*B,RIFF,1,2,0,'solo');horn(m,b*B+2*BT,RIFF,.8,2,0,'solo',pan=.5)
    for b in(17,19):claps(m,b*B,[0,4,8,10,12],.75);shout(m,b*B+3*BT,.55)
    # 21-28: धुन फिर, ऊपर का सुर साथ
    m.add('drum',20*B,CR[0],.45)
    for r in(0,1):horn(m,(20+4*r)*B,THEME,1,3,0,'brass',[-2,-12]);backing(m,(20+4*r)*B,['Bb','Cm','Gm','Bb'],1.1)
    dhol(m,20*B,8,1.1,True);[claps(m,b*B,[4,12],.6) for b in range(20,28)]
    # 29-32: आख़िरी पुकार, फिर शुरू में लौटना
    for k,c in((28,CALL),(30,CALL2)):horn(m,k*B,c,1,3,0,'brass',[-2,-4]);claps(m,(k+1)*B,[0,4,8,10,12],.75);bones(m,(k+1)*B,[0,4,8,10,12],CH['Bb'][0],.45);shout(m,(k+1)*B+3*BT,.6)
    dhol(m,28*B,3,.9);m.add('drum',28*B,CR[1%len(CR)],.4);return final(m),32*4*BT
def sting(k):
    m=Mix(4.6 if k<2 else 5.2)
    if k==0:horn(m,0,CALL,1,2,0,'solo');claps(m,4*BT,[0,4],.7);shout(m,4*BT+BT*.5,.5)
    if k==1:horn(m,0,CALL2,1,3,0,'solo',[-2]);claps(m,4*BT,[0,4],.7);shout(m,4*BT+BT*.5,.5)
    if k==2:horn(m,0,[(0,1,'F4'),(1,1,'Bb4'),(2,1,'D5'),(3,3,'F5'),(6,1,'D5'),(7,1,'F5'),(8,7,'Bb5')],1,3,0,'brass',[-2,-4]);dhol(m,0,1,1);bones(m,0,[0,3,8],CH['Bb'][0],.5);m.add('drum',8*ST,CR[0],.5)
    y=final(m,False);e=int(.6*SR);y=y[:m.n];y[-e:]*=np.linspace(1,0,e)[:,None];return y
if __name__=='__main__':
    y,L=song();pre=.3;z=np.concatenate([y[-int(pre*SR):],y,y[:int(.4*SR)]]);sf.write(HERE+'song.wav',z,SR);h=[sting(k) for k in range(3)]
    for k,x in enumerate(h):sf.write(f'{HERE}h{k}.wav',x,SR)
    def mp3(f,br):subprocess.run(['ffmpeg','-v','error','-y','-i',f,'-b:a',br,'-ar','44100',f[:-3]+'mp3']);return base64.b64encode(open(f[:-3]+'mp3','rb').read()).decode()
    o={'len':round(L,6),'pre':pre,'mp3':mp3(HERE+'song.wav','128k'),'horn':[mp3(f'{HERE}h{k}.wav','112k') for k in range(3)]};t='/* मेनू का संगीत और मैच के हॉर्न (अपनी धुन) */\nwindow.MUSIC = '+json.dumps(o)+';\n';open(HERE+'../../music.js','w').write(t);print(L,len(t))
