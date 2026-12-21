# 펌웨어 baby_cry_firmware.ino (v1 규칙) 의 classifyCry/estimateDecibel/updateNoiseFloor 를 그대로 옮긴 시뮬레이터
import sys, glob, os, json, numpy as np
from scipy.io import wavfile
from scipy.signal import resample_poly
SR=16000; N=512
ROOT=sys.argv[1] if len(sys.argv)>1 else 'data/donateacry/donateacry_corpus_cleaned_and_updated_data'; SNR=sys.argv[2] if len(sys.argv)>2 else None
MAP={'hungry':'Neh','tired':'Owh','discomfort':'Heh','belly_pain':'Eair','burping':'Eh'}
rng=np.random.default_rng(0)
def db_of(b):
    rms=max(np.sqrt(np.mean(b.astype(np.float64)**2)),1)
    return int(np.clip(int(20*np.log10(rms/32768)+94),30,110))
win=np.hamming(N)
def centroid(b):
    m=np.abs(np.fft.rfft(b*win))[:N//2]
    f=np.arange(N//2)*SR/N; k=(f>=150)&(f<=4000)&(np.arange(N//2)>=1)
    d=m[k].sum(); return float((f[k]*m[k]).sum()/d) if d>0 else 0
def run(x):
    nf=58.0; state='Q'; rec=False; ww=wl=0; wps=0; wmx=0
    ew=el=eb=0; prev=False; ps=0; pn=0; emx=0; trig_t=None
    for i in range(len(x)//N):
        b=x[i*N:(i+1)*N]; d=db_of(b)
        if d<nf: nf+=0.30*(d-nf)
        elif state!='C': nf+=0.02*(d-nf)
        nf=max(nf,40); th=max(int(nf)+4,66)
        loud=d>=th
        if not rec:
            ww+=1
            if loud:
                wl+=1; p=centroid(b)
                if 200<p<4000: wps+=p
                wmx=max(wmx,d)
                if trig_t is None: trig_t=i
            if wl>=2:
                rec=True; state='C'; ew=0; el=wl; eb=1; prev=True; ps=wps; pn=wl; emx=wmx
                ww=wl=0; wps=0; wmx=0
            elif ww>=30: ww=wl=0; wps=0; wmx=0; trig_t=None
            continue
        ew+=1
        if loud:
            el+=1
            if not prev: eb+=1
            emx=max(emx,d); p=centroid(b)
            if 200<p<4000: ps+=p; pn+=1
        prev=loud
        if ew<60: continue
        rec=False; ratio=el/60
        if el<2: state='Q'; trig_t=None; continue
        if emx>=78: tag='Heh'
        elif eb>=6: tag='Neh'
        elif ratio>=0.55: tag='Eair'
        elif ratio<0.25: tag='Eh'
        else: tag='Owh'
        return tag,(i-trig_t+1)*N/SR, emx
    return None,None,None
res=[]
for f in sorted(glob.glob(ROOT+'/*/*.wav')):
    lab=MAP[os.path.basename(os.path.dirname(f))]
    sr,x=wavfile.read(f); x=x.astype(np.float64)
    if x.ndim>1: x=x.mean(1)
    if sr!=SR: x=resample_poly(x,SR,sr)
    if SNR is not None:
        ps_=np.mean(x**2); n=rng.standard_normal(len(x))
        # 생활소음 근사: 저역 강조 갈색/분홍 계열 (1차 적분 후 정규화)
        n=np.cumsum(n); n-=np.convolve(n,np.ones(400)/400,'same'); 
        n*=np.sqrt(ps_/10**(float(SNR)/10)/np.mean(n**2)); x=x+n
    x=np.clip(x,-32768,32767)
    t,lat,mx=run(x)
    res.append(dict(file=os.path.basename(f),label=lab,pred=t,lat=lat,maxdb=mx))
json.dump(res,open(f'res_{SNR or "clean"}.json','w'))
print(len(res))
