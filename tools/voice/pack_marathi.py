# ElevenLabs की लंबी रिकॉर्डिंग से एक-एक लाइन काटकर voice-*-mr.js बनाना
import json,subprocess,base64,sys,os
import numpy as np,soundfile as sf
from collections import defaultdict
OUT=sys.argv[1] if len(sys.argv)>1 else '../../'
L=json.load(open('../../voices/lines.json'))['mr'];SR=32000
CUT=json.load(open('../../voices/cuts_mr.json'));V=defaultdict(dict)
for n in '1234':
  a,sr=sf.read(f'../../voices/mr_main_{n}.mp3')
  for (key,tag,tx),(x,y) in zip(L[int(n)-1],CUT[n],strict=True):
    w=a[int(max(0,x-.05)*sr):int((y+.13)*sr)].copy();f=int(.012*sr);w[:f]*=np.linspace(0,1,f);f=int(.07*sr);w[-f:]*=np.linspace(1,0,f)
    e=np.sqrt(np.convolve(w**2,np.ones(1600)/1600,'same'));r=np.sqrt((w[e>.25*e.max()]**2).mean());w=w*(10**(-9.5/20)/r)
    sf.write('/tmp/x.wav',np.clip(w/4,-1,1),sr,subtype='FLOAT')
    b=subprocess.run(['ffmpeg','-v','error','-y','-i','/tmp/x.wav','-af','volume=4,highpass=f=90,acompressor=threshold=-13dB:ratio=2.5:attack=5:release=90,alimiter=limit=0.89:level=false',*'-ac 1 -ar 32000 -b:a 48k -f mp3 -'.split()],capture_output=True).stdout
    k,_,t=key.partition('~');V[t].setdefault(k,[]).append([tx,base64.b64encode(b).decode()])
for t,ns,f in(('','VOICE','voice-mr.js'),('turf','VOICE_T','voice-turf-mr.js'),('maidan','VOICE_M','voice-maidan-mr.js')):
  s=f'/* कमेंट्री की आवाज़ें: elevenlabs.io से बनी हुई */\nwindow.{ns} = window.{ns} || {{}}; window.{ns}.mr = '+json.dumps(V[t],ensure_ascii=False)+';\n';open(OUT+f,'w').write(s);print(f,sum(map(len,V[t].values())),len(s.encode()),list(V[t]))
