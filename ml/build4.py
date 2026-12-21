# v3: donateacry 원본 업로드(정제본에 없는 671개 녹음)를 울음 데이터로 추가
# 먼저 ffmpeg로 data/donateacry/donateacry-*-upload-bucket/* 를 16kHz wav로 바꿔 data/donateacry_raw16/ 에 둠
import glob,os,re,zlib,numpy as np
from build import load,windows
from joblib import Parallel,delayed
d=np.load('data3.npz'); X,y,g,src,aug=[d[k] for k in ['X','y','g','src','aug']]
clean={os.path.basename(f)[:-4].lower() for f in glob.glob('data/donateacry/donateacry_corpus_cleaned_and_updated_data/*/*.wav')}
ck={(k[:36],k[37:].split('-')[0]) for k in clean}
fs=[]
for o in glob.glob('data/donateacry_raw16/*.wav'):
    k=os.path.basename(o)[:-4].lower()
    if (k[:36],k[37:].split('-')[0]) in ck: continue   # 정제본과 같은 녹음은 제외
    fs.append((o,k[:36],k[-2:]))
def one(t):
    o,u,lab=t
    try: return windows(load(o)),u,lab
    except Exception: return [],u,lab
R=Parallel(n_jobs=2)(delayed(one)(t) for t in fs)
nx=[];ng=[];ns=[]
for ws,u,lab in R:
    for w in ws: nx.append(w); ng.append(zlib.crc32(u.encode())%5); ns.append('rawcry_'+lab)   # 같은 아기는 같은 폴드
nx=np.array(nx); print('new recordings',len(fs),'windows',len(nx))
np.savez('data4.npz',X=np.vstack([X,nx]),y=np.r_[y,np.ones(len(nx),int)],g=np.r_[g,ng],src=np.r_[src,ns],aug=np.r_[aug,np.zeros(len(nx),int)])
