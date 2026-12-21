import numpy as np,glob,os,zlib,csv
from scipy.signal import lfilter
from build import load,windows
from feat import *
rng=np.random.default_rng(1)
rows=list(csv.DictReader(open('data/esc50/meta/esc50.csv')))
neg_audio={}
for r in rows:
    if r['category']!='crying_baby': neg_audio.setdefault(int(r['fold'])-1,[]).append(r['filename'])
def aug(x,fold):
    x=x.copy()
    # 음색 변형(1차 필터로 저역/고역 기울기) + 크기 변화
    a=rng.uniform(-0.6,0.6); x=lfilter([1,-a],[1],x)
    # 같은 폴드의 다른 소리를 배경으로 섞기
    nz=load('data/esc50/audio/'+rng.choice(neg_audio[fold]))
    nz=np.resize(nz,len(x)); snr=rng.uniform(3,20)
    px=np.mean(x**2)+1e-9; pn=np.mean(nz**2)+1e-9
    x=x+nz*np.sqrt(px/pn/10**(snr/10))
    return x*rng.uniform(0.1,1.5)
X=[];y=[];g=[];src=[];isaug=[]
def add(ws,lab,fold,s,a):
    for w in ws: X.append(w);y.append(lab);g.append(fold);src.append(s);isaug.append(a)
for r in rows:
    f=int(r['fold'])-1; x=load('data/esc50/audio/'+r['filename']); pos=r['category']=='crying_baby'
    add(windows(x),int(pos),f,r['category'],0)
    if pos:
        for _ in range(6): add(windows(aug(x,f)),1,f,'aug_esccry',1)
    else:
        add(windows(x*rng.uniform(0.1,1.5)),0,f,'aug_neg',1)
for fn in sorted(glob.glob('data/donateacry/donateacry_corpus_cleaned_and_updated_data/*/*.wav')):
    f=zlib.crc32(os.path.basename(fn)[:36].encode())%5; x=load(fn)
    add(windows(x),1,f,'donateacry_'+fn.split('/')[-2],0)
    add(windows(aug(x,f)),1,f,'aug_dac',1)
np.savez('data2.npz',X=np.array(X),y=np.array(y),g=np.array(g),src=np.array(src),aug=np.array(isaug))
print(len(X),sum(y))
