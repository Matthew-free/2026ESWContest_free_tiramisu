import numpy as np,glob,os,zlib
from build import load,windows
from sklearn.linear_model import LogisticRegression
from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import balanced_accuracy_score,confusion_matrix
C=['hungry','tired','discomfort','belly_pain','burping']
X=[];y=[];g=[]
for fn in sorted(glob.glob('data/donateacry/donateacry_corpus_cleaned_and_updated_data/*/*.wav')):
    c=fn.split('/')[-2]
    if c not in C: continue
    ws=windows(load(fn)); 
    if not ws: continue
    X.append(np.mean(ws,0)); y.append(C.index(c)); g.append(zlib.crc32(os.path.basename(fn)[:36].encode())%5)
X=np.array(X);y=np.array(y);g=np.array(g); np.savez('five.npz',X=X,y=y,g=g)
print(np.bincount(y))
def cv(mk):
    P=np.zeros(len(y),int)
    for f in range(5):
        tr=g!=f; te=g==f
        sc=StandardScaler().fit(X[tr]); m=mk().fit(sc.transform(X[tr]),y[tr]); P[te]=m.predict(sc.transform(X[te]))
    return P
for name,mk in [('logreg C=0.1',lambda:LogisticRegression(C=0.1,class_weight='balanced',max_iter=3000)),
                ('logreg C=1',lambda:LogisticRegression(C=1,class_weight='balanced',max_iter=3000)),
                ('logreg C=0.01',lambda:LogisticRegression(C=0.01,class_weight='balanced',max_iter=3000))]:
    P=cv(mk); print(name,'balanced acc %.3f acc %.3f'%(balanced_accuracy_score(y,P),(P==y).mean())); print(confusion_matrix(y,P))
