import numpy as np,glob,os,soundfile as sf
from build import load,windows
from feat import *
rng=np.random.default_rng(3)
d=np.load('data2.npz'); X=list(d['X']);y=list(d['y']);g=list(d['g']);src=list(d['src']);aug=list(d['aug'])
def add(ws,lab,fold,s,a):
    for w in ws: X.append(w);y.append(lab);g.append(fold);src.append(s);aug.append(a)
# 1) 말소리: FSDD 숫자 읽기 녹음을 이어 붙여 2초 넘는 '대화'로
spk={}
for f in glob.glob('data/fsdd/recordings/*.wav'): spk.setdefault(os.path.basename(f).split('_')[1],[]).append(f)
for i,(s,fs) in enumerate(sorted(spk.items())):
    fold=i%5
    for k in range(120):
        parts=[]
        for f in rng.choice(fs,7,replace=False):
            parts.append(load(f)); parts.append(np.zeros(int(SR*rng.uniform(0.03,0.3))))
        x=np.concatenate(parts)*rng.uniform(0.2,1.5)
        add(windows(x)[:2],0,fold,'speech',0)
# 2) 사용자 영상(학교·게임) 앞 60%만 학습용
TEST={}
for name in ['1110','무제']:
    x,_=sf.read(f'data/home_noise/{name}.wav'); x=x*32767; cut=int(len(x)*0.6)
    L=NF*N; ws=[window_feats(x[s:s+L]) for s in range(0,cut-L,8000)]
    for w in ws: add([w],0,int(rng.integers(5)),'video_'+name,0)
    TEST[name]=np.array([window_feats(x[s:s+L]) for s in range(cut,len(x)-L,16000)])
np.savez('data3.npz',X=np.array(X),y=np.array(y),g=np.array(g),src=np.array(src),aug=np.array(aug))
np.savez('video_test.npz',**TEST)
print(len(X),sum(y),{k:len(v) for k,v in TEST.items()}, sum(1 for s in src if s=='speech'))
