# 아기 단위 5겹 교차검증(3번 반복), 균형 정확도. 결과: LR 0.22, SVM 0.23, RF 0.20, HGB 0.22 (찍기 0.20)
import numpy as np,warnings,sys;warnings.filterwarnings('ignore')
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.svm import SVC
from sklearn.ensemble import ExtraTreesClassifier,RandomForestClassifier,HistGradientBoostingClassifier
from sklearn.metrics import balanced_accuracy_score,confusion_matrix
C=['hungry','tired','discomfort','belly_pain','burping']
d=np.load(sys.argv[1] if len(sys.argv)>1 else 'five_rich.npz')
X=np.nan_to_num(d['X']);y=np.array([C.index(l) for l in d['lab']]);g=d['uid']
def cv(mk,seeds=(0,1,2)):
    r=[]
    for s in seeds:
        P=np.zeros(len(y),int)
        for tr,te in StratifiedGroupKFold(5,shuffle=True,random_state=s).split(X,y,g):
            m=mk().fit(X[tr],y[tr]); P[te]=m.predict(X[te])
        r.append(balanced_accuracy_score(y,P))
    return np.mean(r),np.std(r),P
models={
 'LR C=.01':lambda:make_pipeline(StandardScaler(),LogisticRegression(C=.01,class_weight='balanced',max_iter=5000)),
 'LR C=.1':lambda:make_pipeline(StandardScaler(),LogisticRegression(C=.1,class_weight='balanced',max_iter=5000)),
 'SVM rbf C=1':lambda:make_pipeline(StandardScaler(),SVC(C=1,class_weight='balanced')),
 'SVM rbf C=10':lambda:make_pipeline(StandardScaler(),SVC(C=10,class_weight='balanced')),
 'ET':lambda:ExtraTreesClassifier(500,class_weight='balanced_subsample',min_samples_leaf=2,n_jobs=2,random_state=0),
 'RF':lambda:RandomForestClassifier(500,class_weight='balanced_subsample',min_samples_leaf=2,n_jobs=2,random_state=0),
 'HGB':lambda:HistGradientBoostingClassifier(class_weight='balanced',max_depth=3,learning_rate=.05,max_iter=200),
}
print(np.bincount(y))
for n,mk in models.items():
    m,s,P=cv(mk); print('%-12s bal %.3f ± %.3f'%(n,m,s))
