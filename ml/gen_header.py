import numpy as np
from feat import BINS,NB,NF,N
m=np.load('model3_H32.npz')
def arr(name,a,typ='float'):
    a=np.asarray(a).ravel()
    body=',\n  '.join(', '.join(f'{v:.8g}f' if typ=='float' else str(int(v)) for v in a[i:i+8]) for i in range(0,len(a),8))
    return f'static const {typ} {name}[{len(a)}] = {{\n  {body}\n}};\n'
H=m['W1'].shape[1]; D=m['W1'].shape[0]
s='''// 자동 생성 파일 (ml/gen_header.py) — 아기 울음 판별 신경망 가중치
// 학습 데이터: ESC-50 (환경음 2,000개, 그중 아기 울음 40개) + donateacry-corpus (아기 울음 457개)\n// + free-spoken-digit-dataset 말소리 + 생활 소음(대화·게임) 녹음 — v2.1
// 구조: 특징 50개 -> 은닉 %d (ReLU) -> 출력 1 (울음 확률, 시그모이드)
#pragma once
#define CM_NB %d
#define CM_NF %d
#define CM_N %d
#define CM_D %d
#define CM_H %d
''' % (H,NB,NF,N,D,H)
s+=arr('CM_MEL_BINS',BINS,'int')+arr('CM_MU',m['mu'])+arr('CM_SD',m['sd'])+arr('CM_W1',m['W1'])+arr('CM_B1',m['b1'])+arr('CM_W2',m['W2'][:,0])+arr('CM_B2',m['b2'])
open('../firmware/baby_cry_firmware/cry_model_weights.h','w').write(s)
print(D,H)
