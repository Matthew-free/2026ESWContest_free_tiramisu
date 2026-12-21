import numpy as np,collections,sys
from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import StandardScaler
D=sys.argv[1]; H=int(sys.argv[2]); A=float(sys.argv[3]) if len(sys.argv)>3 else 1e-3
d=np.load(D); X,y,g,src,aug=d['X'],d['y'],d['g'],d['src'],d['aug']
V=np.load('video_test.npz')
mk=lambda: MLPClassifier((H,),activation='relu',alpha=A,max_iter=500,random_state=0,early_stopping=True)
P=np.full(len(y),np.nan); vfa=[]
for f in range(5):
    tr=(g!=f); te=(g==f)&(aug==0)
    sc=StandardScaler().fit(X[tr]); m=mk().fit(sc.transform(X[tr]),y[tr])
    P[te]=m.predict_proba(sc.transform(X[te]))[:,1]
ev=aug==0; yy=y[ev]; pp=P[ev]>=0.5; s=src[ev]
sc=StandardScaler().fit(X); m=mk().fit(sc.transform(X),y)
vt={k:(m.predict_proba(sc.transform(V[k]))[:,1]>=0.5).mean() for k in V.files}
spf=pp[s=='speech'].mean() if (s=='speech').any() else float('nan')
print(f'{D} H={H} a={A} cry_rec {pp[yy==1].mean():.3f} FA {pp[yy==0].mean():.3f} ESCcry {pp[s=="crying_baby"].mean():.3f} speechFA {spf:.3f} video-tail FA',{k:round(v,3) for k,v in vt.items()})
c=collections.Counter(); t=collections.Counter()
for a,b,l in zip(s,pp,yy):
    if l==0: t[a]+=1; c[a]+=b
print(' worst', [(k,round(c[k]/t[k],3)) for k in sorted(t,key=lambda k:-c[k]/t[k])[:6]])
np.savez(f'model3_H{H}.npz',mu=sc.mean_,sd=sc.scale_,W1=m.coefs_[0],b1=m.intercepts_[0],W2=m.coefs_[1],b2=m.intercepts_[1])
