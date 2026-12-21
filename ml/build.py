import glob,os,zlib,numpy as np,csv,sys
from scipy.io import wavfile
from scipy.signal import resample_poly
from feat import *
def load(f):
    sr,x=wavfile.read(f); x=x.astype(np.float64)
    if x.ndim>1:x=x.mean(1)
    if x.dtype!=np.int16 and np.abs(x).max()<=1.5: x*=32767
    if sr!=SR: x=resample_poly(x,SR,sr)
    return x
def windows(x):
    L=NF*N; out=[]
    if len(x)<L: x=np.pad(x,(0,L-len(x)))
    rms=[np.sqrt(np.mean(x[s:s+L]**2)) for s in range(0,len(x)-L+1,SR)]
    mx=max(rms) if rms else 0
    for i,s in enumerate(range(0,len(x)-L+1,SR)):
        if mx>0 and rms[i]>=0.1*mx: out.append(window_feats(x[s:s+L]))
    return out
if __name__=="__main__":
    X=[];y=[];g=[];clip=[];src=[]
    rows=list(csv.DictReader(open('data/esc50/meta/esc50.csv')))
    ci=0
    for r in rows:
        for w in windows(load('data/esc50/audio/'+r['filename'])):
            X.append(w); y.append(int(r['category']=='crying_baby')); g.append(int(r['fold'])-1); clip.append(ci); src.append(r['category'])
        ci+=1
    for f in sorted(glob.glob('data/donateacry/donateacry_corpus_cleaned_and_updated_data/*/*.wav')):
        fold=zlib.crc32(os.path.basename(f)[:36].encode())%5
        for w in windows(load(f)):
            X.append(w); y.append(1); g.append(fold); clip.append(ci); src.append('donateacry_'+f.split('/')[-2])
        ci+=1
    np.savez('data.npz',X=np.array(X),y=np.array(y),g=np.array(g),clip=np.array(clip),src=np.array(src))
    print(len(X),sum(y),ci)
