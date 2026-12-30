# The music of the app, made from scratch: python make.py out.wav (needs numpy), then
#   ffmpeg -i out.wav -c:a libvorbis -q:a 5 music.ogg
# It grows during the first bars, then the part from LOOP to the end repeats.
import sys, wave
import numpy as np
R=48000; rng=np.random.default_rng(7)
INTRO, BODY = 4, 12   # bars; the body is written twice, so the second one starts with the echoes of the first
hz=lambda n:440*2**((n-69)/12)
def filt(x,g):   # circular; odd lengths get some zeros
    n=-(-len(x)//960)*960; return np.fft.irfft(np.fft.rfft(x,n)*g(np.fft.rfftfreq(n,1/R)),n)[:len(x)]
def lp(x,fc): return filt(x,lambda f:1/np.sqrt(1+(f/fc)**4))
def hp(x,fc): return filt(x,lambda f:(f/fc)**2/np.sqrt(1+(f/fc)**4))
class Mix:
    def __init__(s,bpm,bars): u=round(60/bpm*R/960)*960; s.b=u/R; s.n=bars*4*u; s.t={}
    def add(s,name,beat,x,g=1,pan=0):
        L=s.t.setdefault(name,np.zeros((2,s.n))); i=int(beat*s.b*R)%s.n; l,r=x*g*np.cos((pan+1)*np.pi/4),x*g*np.sin((pan+1)*np.pi/4); k=min(len(x),s.n-i)
        L[0,i:i+k]+=l[:k]; L[1,i:i+k]+=r[:k]; L[0,:len(x)-k]+=l[k:]; L[1,:len(x)-k]+=r[k:]
def env(n,a,d,s=0,r=.05):
    t=np.arange(n)/R; e=np.minimum(t/a,1)*(s+(1-s)*np.exp(-np.maximum(t-a,0)/d)); k=min(int(r*R),n); e[-k:]*=np.linspace(1,0,k)**1.5; return e
def saw(f,n,det=0):
    p=(np.arange(n)/R*f*(1+det)+rng.random())%1; dt=f/R; y=1-2*p     # sawtooth with rounded corners
    k=p<dt; t=p[k]/dt; y[k]+=t+t-t*t-1; k=p>1-dt; t=(p[k]-1)/dt; y[k]+=t*t+t+t+1
    return y*.85
def ep(f,d,v=1):                # FM electric piano
    n=int(d*R); t=np.arange(n)/R; m=np.sin(2*np.pi*f*t)*1.6*v*np.exp(-t*2.2)+np.sin(2*np.pi*f*14*t)*.12*v*np.exp(-t*18)
    return np.sin(2*np.pi*f*t+m)*env(n,.004,1.6,.05,.25)*v
def pluck(f,d,v=1,br=.35):
    n=int(d*R); t=np.arange(n)/R; y=sum(np.sin(2*np.pi*f*h*t)*np.exp(-t*(2.5+h*br*9))/h for h in range(1,9)); return y*env(n,.002,.5,0,.05)*v
def bass(f,d,v=1,grit=1.):
    n=int(d*R); t=np.arange(n)/R; y=np.sin(2*np.pi*f*t)+.35*grit*np.sin(4*np.pi*f*t)*np.exp(-t*5)+.18*grit*np.sin(6*np.pi*f*t)*np.exp(-t*8)
    return np.tanh(y*1.2)*env(n,.006,.9,.45,.04)*v
def pad(ns,d,fc,v=1):
    n=int(d*R); o=[]
    for s in (0,1): o.append(lp(sum(saw(hz(k),n,x) for k in ns for x in ((-.0035,.0021) if s else (.0033,-.0018))),fc)*env(n,.5,9,1,.9)*v)
    return o
def kick(v=1,f0=150,f1=47,d=.32):
    n=int(d*R); t=np.arange(n)/R; f=f1+(f0-f1)*np.exp(-t*38); return np.tanh(np.sin(2*np.pi*np.cumsum(f)/R)*1.5)*env(n,.001,.13,0,.05)*v
_N={}
def noise(d,lo,hi,dec,v=1):
    k=(d,lo,hi,dec,int(rng.integers(6)))
    if k not in _N: _N[k]=noise1(d,lo,hi,dec)
    return _N[k]*v
def noise1(d,lo,hi,dec,v=1):
    n=int(d*R); x=rng.standard_normal(n+4000); return lp(hp(x,lo),hi)[:n]*env(n,.001,dec,0,.02)*v
def clap(v=1): 
    y=noise(.25,900,6500,.06); 
    for k in (.010,.021): i=int(k*R); y[i:]+=noise(.25,900,6500,.05)[:len(y)-i]*.7
    return y*v
def rim(v=1):
    n=int(.09*R); t=np.arange(n)/R; return (np.sin(2*np.pi*430*t)+.6*np.sin(2*np.pi*1720*t))*np.exp(-t*55)*v
def delay(L,time,fb,g):
    o=L.copy(); k=int(time*R); w=L
    for i in range(1,7): w=np.roll(w[::-1],k,1); o=o+w*g*fb**(i-1)
    return o
def verb(L,d,g,fc=4500):
    n=L.shape[1]; m=min(int(d*3*R),n); o=[]
    for c in (0,1):
        ir=np.zeros(n); ir[:m]=rng.standard_normal(m)*np.exp(-np.arange(m)/R/d*2.3); ir[:int(.012*R)]=0; ir/=np.sqrt((ir**2).sum())
        o.append(lp(np.fft.irfft(np.fft.rfft(L[c])*np.fft.rfft(ir),n),fc))
    return L+np.array(o)*g
END=INTRO+2*BODY   # and two empty bars for the last echoes
m=Mix(92,END+2); ch=[[62,65,69,72,76],[58,62,65,69,72],[65,69,72,76,79],[60,64,67,71,74]]; ro=[38,34,41,36]
sw=lambda q:q+(.055 if round(q*4)%2 else 0)
for d in ((7500,15000),): [noise(.07,*d,.02) for _ in range(40)]
for _ in range(40): clap()
for bar in range(END):
    b=bar if bar<INTRO else INTRO+(bar-INTRO)%BODY
    rng=np.random.default_rng(b)   # the two bodies must be identical
    c=ch[b%4]; r=ro[b%4]; o=bar*4
    p=pad(c[:4],4*m.b+.9,750,.09); m.add("pad",o,p[0],1,-.8); m.add("pad",o,p[1],1,.8)
    ar=[0,2,4,1,3,2,4,3, 0,2,4,3,1,4,2,3]
    for q in range(16):
        if b<2 and q%2: continue
        m.add("arp",o+sw(q*.25),pluck(hz(c[ar[q]]+12),.45,[1,.55,.8,.6][q%4],.3),.13,.55*np.sin(q*1.9+b))
    for q,l,u in ((0,1.2,0),(1.5,.4,0),(2.25,.6,12),(3,.8,7 if b%4!=3 else 2)): m.add("bass",o+sw(q),bass(hz(r+u-(12 if u==12 else 0)+(12 if u==12 else 0)),l*m.b,.9),.40)
    if b>=2:
        for q in ((0,1.75,2.5) if b%2==0 else (0,.75,2.5)): m.add("kick",o+sw(q),kick(1,130,50,.26),.6)
        for q in (1,3): m.add("sn",o+q,clap(.55),.17); m.add("sn",o+q,rim(.5),.12,-.1)
        for q in range(8): m.add("hat",o+sw(q*.5),noise(.07,7500,15000,.02,[1,.55][q%2]),.06,.25)
    if b>=3:
        mel=[[(0,81),(1.5,79),(2,76),(3,77)],[(.5,74),(1.5,77),(3,76)],[(0,81),(1,84),(2.5,83),(3.25,79)],[(.5,79),(2,74),(3,76)]][b%4]
        for i,(q,k) in enumerate(mel):
            if b>=12: m.add("lead",o+q+.02,ep(hz(k-12),1.2,.6),.09,-.2)
            m.add("lead",o+q,ep(hz(k),1.3,.75),.15,.1)
m.t["pad"]=verb(m.t["pad"],1.8,.4); m.t["arp"]=verb(delay(m.t["arp"],.75*m.b,.45,.35),1.3,.25); m.t["lead"]=verb(delay(m.t["lead"],1.5*m.b,.4,.3),1.7,.4); m.t["sn"]=verb(m.t["sn"],.6,.3)
x=sum(m.t.values()); x=np.array([hp(c,28) for c in x]); bar=int(4*m.b*R); n=END*bar
x/=np.sqrt((x[:,INTRO*bar:n]**2).mean())/.13; x=np.tanh(x*1.05)/np.tanh(1.05); x*=.84/np.abs(x).max()
up=np.clip(np.arange(m.n)/(3.2*bar),0,1); up=up*up*(3-2*up)
x=(np.array([lp(c,900) for c in x])*(1-up)+x*up)*(.38+.62*up)
loop=(INTRO+BODY)*bar; x=x[:,:n]
print(f"LOOP {loop} of {n} samples, {n/R:.1f} s, jump {np.abs(x[:,loop]-x[:,-1]).max():.4f}, difference {np.abs(x[:,loop:loop+R]-x[:,INTRO*bar:INTRO*bar+R]).max():.4f}")
w=wave.open(sys.argv[1],"wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(R); w.writeframes((x.T*32767).astype("<i2").tobytes()); w.close()
