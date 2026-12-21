# v3 특징: 기존 50개(그대로) + 시간 변화·음색·음높이 34개 = 84
import numpy as np
SR=16000; N=512; NB=24; NF=62; FMIN=100.0; FMAX=7000.0
def mel(f): return 2595*np.log10(1+f/700)
def imel(m): return 700*(10**(m/2595)-1)
def mel_filters():
    pts=imel(np.linspace(mel(FMIN),mel(FMAX),NB+2)); bins=np.floor((N+1)*pts/SR).astype(int)
    fb=np.zeros((NB,N//2+1),np.float32)
    for b in range(NB):
        l,c,r=bins[b],bins[b+1],bins[b+2]
        for k in range(l,c): fb[b,k]=(k-l)/max(c-l,1)
        for k in range(c,r): fb[b,k]=(r-k)/max(r-c,1)
    return fb,bins
FB,BINS=mel_filters()
WIN=(0.54-0.46*np.cos(2*np.pi*np.arange(N)/(N-1))).astype(np.float32)
def frame_all(fr):
    x=fr.astype(np.float32)*WIN
    p=(np.abs(np.fft.rfft(x))**2).astype(np.float64)
    e=np.log(FB@p+1e-3)
    q=p[3:128]+1e-3
    flat=np.mean(np.log(q))-np.log(np.mean(q))
    r=p[8:48]+1e-3
    dom=float(np.argmax(r)); pk=np.log(r.max()/r.mean())
    hfr=np.log((p[64:224].sum()+1e-3)/(p[3:64].sum()+1e-3))
    return e,np.array([flat,dom,pk,hfr])
def frame_feats(fr): return frame_all(fr)[0]
def window_feats(seg):
    R=[frame_all(seg[i*N:(i+1)*N]) for i in range(NF)]
    E=np.stack([a for a,_ in R]); S=np.stack([b for _,b in R])
    tot=E.mean(1); En=E-tot[:,None]; d=np.diff(tot)
    base=[En.mean(0),En.std(0),[tot.std(),np.abs(d).mean()]]
    dEn=np.abs(np.diff(En,axis=0)).mean(0)
    ext=[dEn,S.mean(0),S.std(0),[(S[:,2]>np.log(8)).mean(),tot.max()-tot.min()]]
    return np.concatenate(base+ext).astype(np.float32)
