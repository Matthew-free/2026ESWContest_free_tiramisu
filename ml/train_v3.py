# v3 학습: 확장 특징 84개, 은닉 64, 3개 앙상블. 원본 업로드 울음 창은 v2.1 모델 확률 0.6 이상만 사용
# 사용법: python3 train_v3.py 64 1e-3 3
import numpy as np,sys
from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import StandardScaler
from joblib import Parallel,delayed
H=int(sys.argv[1]);A=float(sys.argv[2]);NS=int(sys.argv[3]);cols=sys.argv[4] if len(sys.argv)>4 else 'all'
d=np.load('data4.npz'); X,y,g,src,aug=d['X'],d['y'],d['g'],d['src'],d['aug']
if cols=='50': X=X[:,:50]
raw=np.char.startswith(src.astype(str),'rawcry')
o=np.load('model_v21.npz'); relu=lambda z:np.maximum(z,0)
po=1/(1+np.exp(-(relu(((d['X'][:,:50]-o['mu'])/o['sd'])@o['W1']+o['b1'])@o['W2']+o['b2']).ravel()))
sel=~raw|(po>=0.6); X,y,g,src,aug,raw=X[sel],y[sel],g[sel],src[sel],aug[sel],raw[sel]
V=np.load('video_test.npz'); V={k:(V[k][:,:50] if cols=='50' else V[k]) for k in V.files}
def fit(tr,s):
    sc=StandardScaler().fit(X[tr]); m=MLPClassifier((H,),alpha=A,max_iter=500,random_state=s,early_stopping=True).fit(sc.transform(X[tr]),y[tr]); return sc,m
def fold(f):
    tr=g!=f; te=(g==f)&(aug==0)&~raw
    ms=[fit(tr,s) for s in range(NS)]
    return te,np.mean([m.predict_proba(sc.transform(X[te]))[:,1] for sc,m in ms],0)
P=np.full(len(y),np.nan)
for te,p in Parallel(n_jobs=2)(delayed(fold)(f) for f in range(5)): P[te]=p
ms=Parallel(n_jobs=2)(delayed(fit)(np.ones(len(y),bool),s) for s in range(NS))
pv={k:np.mean([m.predict_proba(sc.transform(V[k]))[:,1] for sc,m in ms],0) for k in V}
ev=(aug==0)&~raw; yy=y[ev]; s=src[ev]; pp=P[ev]
for t in [0.4,0.5,0.6,0.7,0.8]:
    b=pp>=t
    print(f'H{H} a{A} ens{NS} {cols} t={t} rec {b[yy==1].mean():.3f} FA {b[yy==0].mean():.3f} ESCcry {b[s=="crying_baby"].mean():.3f} speech {b[s=="speech"].mean():.3f} vid1110 {(pv["1110"]>=t).mean():.3f} vid무제 {(pv["무제"]>=t).mean():.3f}')
import pickle; 
np.savez('model_v3.npz',K=NS,thresh=0.6,**{f'{k}{i}':v for i,(sc,m) in enumerate(ms) for k,v in [('mu',sc.mean_),('sd',sc.scale_),('W1',m.coefs_[0]),('b1',m.intercepts_[0]),('W2',m.coefs_[1]),('b2',m.intercepts_[1])]})
