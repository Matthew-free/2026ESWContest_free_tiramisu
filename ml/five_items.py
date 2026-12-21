# 5종 원인 분류 v3 데이터 목록: 정제본(폴더 라벨) + 원본 업로드(파일명 끝 hu/ti/dc/bp/bu), 같은 녹음은 하나만
import glob,os,json
M={'hu':'hungry','ti':'tired','dc':'discomfort','bp':'belly_pain','bu':'burping'}
clean={os.path.basename(f)[:-4]:f for f in glob.glob('data/donateacry/donateacry_corpus_cleaned_and_updated_data/*/*.wav')}
raw={os.path.basename(f)[:-4]:f for f in glob.glob('data/donateacry_raw16/*.wav')}
items=[];seen=set()
for k,f in list(clean.items())+list(raw.items()):
    if k in clean: lab=clean[k].split('/')[-2]
    elif k[-2:] in M: lab=M[k[-2:]]
    else: continue
    uid=k[:36].lower(); key=(uid,k[37:].split('-')[0])
    if key in seen: continue
    seen.add(key); items.append(dict(f=f,lab=lab,uid=uid,clean=k in clean))
json.dump(items,open('five_items.json','w')); print(len(items))
