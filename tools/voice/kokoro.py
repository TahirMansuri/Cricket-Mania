import onnxruntime as ort,numpy as np,soundfile as sf,espeakng_loader,glob,sys
from phonemizer.backend.espeak.wrapper import EspeakWrapper
from phonemizer.backend import EspeakBackend
EspeakWrapper.set_library(espeakng_loader.get_library_path());EspeakWrapper.set_data_path(espeakng_loader.get_data_path())
d='kokoro-multi-lang-v1_0/';o=ort.SessionOptions();o.log_severity_level=3;o.intra_op_num_threads=2;M=ort.InferenceSession(d+'model.onnx',o)
VO=np.fromfile(d+'voices.bin',np.float32).reshape(-1,510,1,256);TK={}
for l in open(d+'tokens.txt',encoding='utf8'):
  a=l.rstrip('\n').rsplit(' ',1);TK[a[0]]=int(a[1])
BE={}
def ph(t,lang):
  if lang not in BE:BE[lang]=EspeakBackend(lang,preserve_punctuation=True,with_stress=True,language_switch='remove-flags')
  s=BE[lang].phonemize([t])[0].strip()
  for a,b in(('ʲ','j'),('r','ɾ') if lang!='en-gb' else ('r','ɹ'),('ɬ','l'),('^',''),('x','k'),('ɚ','əɹ'),('̃','̃')):s=s.replace(a,b)
  s=s.replace('ɭ','l')
  return s
def say(t,lang,sid,speed=1.):
  p=ph(t,lang);ids=[TK[c] for c in p if c in TK];miss={c for c in p if c not in TK};ids=ids[:508]
  a=M.run(None,{M.get_inputs()[0].name:np.array([[0,*ids,0]],np.int64),M.get_inputs()[1].name:VO[sid][len(ids)],M.get_inputs()[2].name:np.array([speed],np.float32)})[0].ravel();return a,p,miss
