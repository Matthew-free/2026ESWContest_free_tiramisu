# 기기(C)와 똑같이 계산하는 특징: 512샘플 창, Hamming, 파워스펙트럼, 24개 멜 밴드, log,
# 프레임마다 밴드 평균을 빼서(음량 무관) 2초(62프레임) 동안 밴드별 평균/표준편차 + 에너지 변화 2개 = 50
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
def frame_feats(fr):  # fr: int16-scale float array len N
    x=fr.astype(np.float32)*WIN
    p=np.abs(np.fft.rfft(x))**2
    e=np.log(FB@p+1e-3)
    return e
def window_feats(seg):  # seg len NF*N
    E=np.stack([frame_feats(seg[i*N:(i+1)*N]) for i in range(NF)])  # NF x NB
    tot=E.mean(1)            # 프레임 전체 크기(log)
    En=E-tot[:,None]
    d=np.diff(tot)
    return np.concatenate([En.mean(0),En.std(0),[tot.std(),np.abs(d).mean()]]).astype(np.float32)
