# v3 신경망 가중치를 펌웨어 헤더로 변환 (ml/train_v3.py 결과 사용)
import numpy as np
from feat import BINS,NB,NF,N
m=np.load('model_v3.npz'); K=int(m['K']); TH=float(m['thresh'])
def arr(name,a,typ='float'):
    a=np.asarray(a).ravel()
    body=',\n  '.join(', '.join(f'{v:.8g}f' if typ=='float' else str(int(v)) for v in a[i:i+8]) for i in range(0,len(a),8))
    return f'static const {typ} {name}[{len(a)}] = {{\n  {body}\n}};\n'
D,H=m['W10'].shape
for k in range(1,K): assert np.allclose(m['mu0'],m[f'mu{k}']) and np.allclose(m['sd0'],m[f'sd{k}'])
s=f'''// 자동 생성 파일 (ml/gen_header.py) — 아기 울음 판별 신경망 가중치 v3
// 학습 데이터: ESC-50 (환경음 2,000개, 그중 아기 울음 40개) + donateacry-corpus (정제본 457개 + 원본 업로드 671개)
// + free-spoken-digit-dataset 말소리 + 생활 소음(대화·게임) 녹음
// 구조: 특징 {D}개 -> 은닉 {H} (ReLU) -> 출력 1, 같은 구조 {K}개 평균(앙상블). 울음 판정 기준 {TH}
#pragma once
#define CM_NB {NB}
#define CM_NF {NF}
#define CM_N {N}
#define CM_D {D}
#define CM_H {H}
#define CM_K {K}
#define CM_THRESH {TH}f
'''
s+=arr('CM_MEL_BINS',BINS,'int')+arr('CM_MU',m['mu0'])+arr('CM_SD',m['sd0'])
s+=arr('CM_W1',np.concatenate([m[f'W1{k}'].ravel() for k in range(K)]))+arr('CM_B1',np.concatenate([m[f'b1{k}'] for k in range(K)]))
s+=arr('CM_W2',np.concatenate([m[f'W2{k}'][:,0] for k in range(K)]))+arr('CM_B2',np.concatenate([m[f'b2{k}'] for k in range(K)]))
open('../firmware/baby_cry_firmware/cry_model_weights.h','w').write(s)
print(D,H,K,TH)
