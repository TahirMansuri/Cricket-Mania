# Supertonic 3 से आवाज़ (sup) और नमूना दर बदलना (rs)
import sherpa_onnx as S,numpy as np,time,sys,pyworld as pw,soundfile as sf,os
from kokoro import say
d='st/sherpa-onnx-supertonic-3-tts-int8-2026-05-11/'
C=S.OfflineTtsConfig(model=S.OfflineTtsModelConfig(supertonic=S.OfflineTtsSupertonicModelConfig(duration_predictor=d+'duration_predictor.int8.onnx',text_encoder=d+'text_encoder.int8.onnx',vector_estimator=d+'vector_estimator.int8.onnx',vocoder=d+'vocoder.int8.onnx',tts_json=d+'tts.json',unicode_indexer=d+'unicode_indexer.bin',voice_style=d+'voice.bin'),num_threads=2))
TT=S.OfflineTts(C)
def sup(t,lang,sid,speed=1.05,steps=8):
  g=S.GenerationConfig();g.sid=sid;g.speed=speed;g.num_steps=steps;g.extra['lang']=lang;a=TT.generate(t,g);return np.array(a.samples,np.float32),a.sample_rate
def st(x,sr):
  f,_=pw.harvest(x.astype(float),sr,f0_floor=60,f0_ceil=600);v=f[f>0];l=12*np.log2(v);return round(float(np.median(v))),round(float(l.std()),1),round(float(np.percentile(l,95)-np.percentile(l,5)),1)
from scipy.signal import resample_poly
def rs(x,sr):
  from math import gcd;g=gcd(sr,24000);return resample_poly(x,24000//g,sr//g).astype(np.float32)
