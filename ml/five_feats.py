# 5종 원인 분류용 특징 198개 (멜·MFCC·델타·스펙트럼·음높이·리듬). 입력 five_items.json → five_rich.npz
import json,numpy as np,librosa,sys,soundfile as sf
from joblib import Parallel,delayed
SR=16000
def load(f):
    x,sr=sf.read(f,dtype='float32',always_2d=True); x=x.mean(1)
    if sr!=SR: x=librosa.resample(x,orig_sr=sr,target_sr=SR)
    return x
def st(a): 
    a=np.asarray(a); 
    if a.ndim==1: a=a[None]
    return np.concatenate([a.mean(1),a.std(1)])
def feat(f):
    x=load(f)
    if len(x)<SR: x=np.pad(x,(0,SR-len(x)))
    x=x/ (np.abs(x).max()+1e-9)
    hop=256; n_fft=1024
    S=np.abs(librosa.stft(x,n_fft=n_fft,hop_length=hop))**2
    rms=np.sqrt(S.mean(0)); thr=0.1*np.percentile(rms,95)
    act=rms>thr
    if act.sum()<5: act[:]=True
    mel=librosa.power_to_db(librosa.feature.melspectrogram(S=S,sr=SR,n_mels=40,fmin=50,fmax=8000))
    mf=librosa.feature.mfcc(S=mel,n_mfcc=20); d=librosa.feature.delta(mf)
    cen=librosa.feature.spectral_centroid(S=np.sqrt(S),sr=SR); bw=librosa.feature.spectral_bandwidth(S=np.sqrt(S),sr=SR)
    ro=librosa.feature.spectral_rolloff(S=np.sqrt(S),sr=SR); fl=librosa.feature.spectral_flatness(S=np.sqrt(S))
    con=librosa.feature.spectral_contrast(S=np.sqrt(S),sr=SR)
    zcr=librosa.feature.zero_crossing_rate(x,frame_length=n_fft,hop_length=hop)[:, :S.shape[1]]
    A=lambda m:m[:,act[:m.shape[1]]]
    v=[st(A(mel)),st(A(mf)),st(A(d)),st(A(cen)),st(A(bw)),st(A(ro)),st(A(fl)),st(A(con)),st(A(zcr))]
    f0=librosa.yin(x,fmin=150,fmax=1200,sr=SR,frame_length=2048,hop_length=hop)[:S.shape[1]]
    fa=f0[act[:len(f0)]]
    fa=fa[(fa>160)&(fa<1150)]
    if len(fa)<3: fa=np.array([0,0,0.])
    v.append([np.median(fa),np.percentile(fa,75)-np.percentile(fa,25),len(fa)/max(act.sum(),1),np.std(np.diff(fa))])
    # rhythm
    a=act.astype(int); edges=np.diff(np.r_[0,a,0]); s=np.where(edges==1)[0]; e=np.where(edges==-1)[0]
    dur=(e-s)*hop/SR; T=len(a)*hop/SR
    gaps=(s[1:]-e[:-1])*hop/SR if len(s)>1 else np.array([0.])
    v.append([len(s)/T,dur.mean(),dur.std(),gaps.mean(),act.mean(),T])
    # envelope shape
    r=rms[act]; v.append([np.log(r.std()/r.mean()+1e-6),*np.percentile(20*np.log10(r+1e-9),[10,50,90])])
    return np.concatenate([np.ravel(q) for q in v]).astype(np.float32)
if __name__=='__main__':
    items=json.load(open('five_items.json'))
    F=Parallel(n_jobs=2)(delayed(feat)(i['f']) for i in items)
    np.savez('five_rich.npz',X=np.array(F),lab=np.array([i['lab'] for i in items]),uid=np.array([i['uid'] for i in items]),clean=np.array([i['clean'] for i in items]))
    print(np.array(F).shape)
