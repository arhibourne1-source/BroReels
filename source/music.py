import numpy as np
from scipy.signal import butter,sosfilt,fftconvolve
import wave
R=48000
rng=np.random.default_rng(7309)
def time(s): return np.arange(round(s*R))/R
def freq(n): return 440*np.exp2((n-69)/12)
def lp(x,f): return sosfilt(butter(2,f,fs=R,btype='low',output='sos'),x,axis=0)
def hp(x,f): return sosfilt(butter(2,f,fs=R,btype='high',output='sos'),x,axis=0)
t=time(16.8)
a=np.zeros((len(t),2))
def put(start,arr,volume,pan):
 idx=round(start*R); ln=min(len(a)-idx,len(arr))
 if ln>0:
  a[idx:idx+ln]+=arr[:ln,None]*np.array([np.cos(pan*np.pi/2),np.sin(pan*np.pi/2)])*volume
tw=2*np.pi
def softkey(n,start,level=1):
 f=freq(n); v=time(5); pan=.49+.2*np.sin(n*9+.4*start)
 out=np.zeros_like(v)
 env=1-np.exp(-v/.009)
 for d in [-.88,.91]:
  for k,g,rel in [(1.,1.,1.9),(2.,.29,1.19),(3.,.136,.88),(4.,.088,.47),(5,.031,.22),(6,.016,.07)]:
   w=f*k*(1+d*.00093+(.000094*k*k))
   out+=g*np.sin(tw*w*v+.13*k+.048*np.sin(3*v))*np.exp(-v*(f/360)**.46/rel)
 out+=.072*lp(rng.normal(size=len(v)),2200)*np.exp(-29*v)
 put(start,out*env*.5,.22*level,pan)
def am(n,start,duration,level=1):
 v=time(duration+2.7); f=freq(n);z=np.minimum(1,(v/.93)**1.6)*np.exp(-np.maximum(v-duration+.75,0)/1.26)*np.clip((v[-1]-v)*1.23,0,1)
 for h in [-1,1]:
  w=v*f*tw*(1+h*.00191)+.131*np.sin(v*2.2+.11*n)
  put(start,(np.sin(w)+.13*np.sin(2*w)+.08*np.sin(3*w+.1))*z,.054*level,.50+h*.36)
chords=[[38,50,54,57,61,64],[35,47,50,54,57,62],[31,43,50,54,57,59],[38,45,50,54,57,64]]
for k,ch in enumerate(chords):
 for j,n in enumerate(ch):
  am(n,k*4+.047*j,4,[1.36,.93,.6,.58,.48,.28][j])
for start,n,v in [(.185,62,1),(.66,69,.72),(1.12,76,.81),(2.11,73,.62),(3.13,69,.51),(4.08,59,.91),(4.61,66,.59),(5.14,74,.82),(6.62,73,.55),(7.12,69,.65),(8.12,55,.91),(8.55,62,.65),(9.06,69,.81),(9.61,71,.65),(10.18,66,.62),(11.15,62,.54),(12.135,57,.75),(12.67,66,.6),(13.06,69,.72),(13.65,76,.63),(14.82,73,.61)]:
 softkey(n,start,v)
for chan in range(2):
 b=time(4)
 ir=lp(rng.normal(size=len(b)),4500)*np.exp(-1.7*b)*(1-np.exp(-50*b))
 ir/=np.linalg.norm(ir)
 wet=fftconvolve(a[:,chan],ir)[:len(t)]
 a[:,chan]+=.44*wet
 wind=hp(lp(rng.normal(size=len(t)),940),140)
 a[:,chan]+=.036*wind*(.72+.28*np.sin(1.56*t+chan*.28))
 for cut in [4,8,12]:
  noise=hp(lp(rng.normal(size=len(t)),2300),340)
  a[:,chan]+=noise*.062*np.exp(-np.abs(t-cut+.08)*2.75)
a=hp(a,33); a*=np.clip((16.78-t)*1.15,0,1)[:,None]
a=.88*a/np.max(abs(a))
with wave.open('score.wav','w') as f:
 f.setparams((2,2,R,0,'NONE','not compressed'))
 f.writeframes((a*32767).astype('<i2').tobytes())
