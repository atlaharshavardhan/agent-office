# Rebuilds the final 40s audio mix: Brian narration + SFX + horns + ducked ambient bed.
# Run from this folder:  python mix.py   (needs numpy, scipy, soundfile, ffmpeg)
# Then:  ffmpeg -y -i mix_raw.wav -af loudnorm=I=-14.5:TP=-1.0:LRA=11 -ar 48000 -ac 2 sfx/mix5_final.wav
import subprocess, numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt
SR=48000; N=40*SR
def load(f):
    subprocess.run(["ffmpeg","-v","error","-y","-i",f,"-ac","1","-ar",str(SR),"_t.wav"],check=True); x,_=sf.read("_t.wav"); return x
v,_=sf.read("voice/narration_brian4_norm.wav"); v=v if v.ndim==1 else v.mean(1)
voice=np.zeros(N); voice[:min(N,len(v))]=v[:N]
rms=lambda x: np.sqrt(np.mean(x[np.abs(x)>1e-3]**2)); vr=rms(voice)
sfx=np.zeros(N)
P=[("hook_boom",0.0,0.55),("lock_beep",0.75,0.25),("whoosh_rise",3.7,0.4),("scan_sweep",16.86,0.2),("lock_beep",17.5,0.3),("shatter",18.55,0.5),("data_pour",19.9,0.35),
   ("neural_zap",21.9,0.42),("pop",24.13,0.5),("pop",24.58,0.5),("pop",25.08,0.5),("map_hum",26.0,0.4),("pull_whoosh",27.3,0.35),("turn_tick",31.6,0.3),
   ("scan_sweep",37.05,0.15),("lock_beep",37.9,0.25),("logo_hit",38.75,0.55)]
for name,t,g in P:
    x=load(f"sfx/{name}.mp3"); x=x/np.max(np.abs(x))*g; fo=int(0.05*SR); x[-fo:]*=np.linspace(1,0,fo)
    i=int(t*SR); n=min(len(x),N-i); sfx[i:i+n]+=x[:n]
sos=butter(4,3500,'low',fs=SR,output='sos'); H={}
for k in "ab":
    x=sosfilt(sos,load(f"sfx/horn_{k}.mp3")); x/=np.max(np.abs(x)); fo=int(0.08*SR); x[-fo:]*=np.linspace(1,0,fo); H[k]=x
for t,k,g in [(2.3,"a",0.22),(8.9,"b",0.18),(14.8,"a",0.2),(28.4,"b",0.15),(34.95,"a",0.16)]:
    x=H[k]*g; i=int(t*SR); n=min(len(x),N-i); sfx[i:i+n]+=x[:n]
a=load("sfx/amb_a.mp3"); b=load("sfx/amb_b.mp3")
amb=np.zeros(N); xf=3*SR
a=a[:22*SR]; amb[:len(a)]+=a*np.concatenate([np.ones(len(a)-xf),np.linspace(1,0,xf)])
s=len(a)-xf; bb=b[:N-s]; bb=bb*np.concatenate([np.linspace(0,1,xf),np.ones(len(bb)-xf)]); amb[s:s+len(bb)]+=bb
amb*=(vr*0.16)/rms(amb)
k=int(0.3*SR); act=(np.abs(voice)>0.02).astype(float); c=np.concatenate([[0],np.cumsum(act)])
idx=np.arange(N); lo=np.clip(idx-k//2,0,N); hi=np.clip(idx+k//2,0,N); env=np.clip((c[hi]-c[lo])/k*3,0,1)
amb*=1-0.35*env
t=np.arange(N)/SR; amb*=np.clip(t/1.0,0,1)*np.where(t>38.9,1+0.5*np.clip((t-38.9)/0.4,0,1),1)*np.clip((40-t)/1.0,0,1)
sf.write("mix_raw.wav",voice+sfx+amb,SR)
