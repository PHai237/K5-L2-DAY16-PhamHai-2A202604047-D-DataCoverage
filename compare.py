"""DINOv3 vs pHash on the same image pairs. No training; CPU by default."""
import argparse, itertools, json, random, time
from collections import Counter
import cv2
import numpy as np
from PIL import Image
from analyze import R, read, write, require
from prepare import phash, sheet
MODEL='hf_hub:timm/vit_small_patch16_dinov3.lvd1689m'
PHASH_MAX=8
DINO_MIN=0.95
SEED=16

def embeddings(paths, device):
    import torch, timm
    torch.set_num_threads(min(4,torch.get_num_threads()))
    if device=='cuda': require(torch.cuda.is_available(),'CUDA unavailable; use --device cpu')
    model=timm.create_model(MODEL,pretrained=True,num_classes=0).eval().to(device)
    transform=timm.data.create_transform(**timm.data.resolve_model_data_config(model),is_training=False)
    out=[]
    with torch.inference_mode():
        for i in range(0,len(paths),8):
            batch=[]
            for p in paths[i:i+8]:
                with Image.open(p) as im: batch.append(transform(im.convert('RGB')))
            v=model(torch.stack(batch).to(device)).float()
            require(v.ndim==2 and v.shape[1]==384,'Unexpected DINOv3 output shape')
            out.append(torch.nn.functional.normalize(v,dim=1).cpu().numpy())
            print(f'DINOv3: {min(i+8,len(paths))}/{len(paths)}',flush=True)
    return np.concatenate(out),{'torch':torch.__version__,'timm':timm.__version__,'device':device,'model':MODEL,'input_config':timm.data.resolve_model_data_config(model)}

def all_pairs(ids, hashes, vectors, groups):
    sims=np.clip(vectors@vectors.T,-1,1)
    return [dict(left_id=a,right_id=b,phash_distance=int(np.count_nonzero(hashes[i]!=hashes[j])),dino_cosine=float(sims[i,j]),same_source=groups[a]==groups[b]) for (i,a),(j,b) in itertools.combinations(enumerate(ids),2)]

def sample_pairs(rows):
    # Fixed deterministic sample across both predictions, with up to 6 in each stratum.
    rng=random.Random(SEED); strata={}
    for r in rows:
        k=(r['phash_distance']<=PHASH_MAX,r['dino_cosine']>=DINO_MIN)
        strata.setdefault(k,[]).append(r)
    picked=[]
    for k in sorted(strata):
        b=strata[k]; rng.shuffle(b); picked.extend(b[:6])
    seen={(r['left_id'],r['right_id']) for r in picked}
    remaining=[r for r in rows if (r['left_id'],r['right_id']) not in seen];rng.shuffle(remaining)
    picked.extend(remaining[:max(0,24-len(picked))]);rng.shuffle(picked)
    return picked

def compare(device):
    require(not any(x['near_duplicate'] for x in read('review/pairs.csv')),'Existing judgments; will not overwrite')
    paths=read('image_paths.csv'); m=read('data_manifest.csv'); groups={x['sample_id']:x['group_id'] for x in m}
    ids=[x['sample_id'] for x in paths]; bypath={x['sample_id']:R/x['path'] for x in paths};files=[bypath[a] for a in ids]
    require(len(ids)==len(set(ids)) and set(ids)==set(groups),'Manifest/path mismatch')
    t=time.perf_counter(); hashes=np.stack([phash(cv2.imread(str(p))) for p in files]); phash_seconds=time.perf_counter()-t
    t=time.perf_counter(); vec,meta=embeddings(files,device); dino_seconds=time.perf_counter()-t
    require(np.isfinite(vec).all(),'Invalid embeddings')
    (R/'results').mkdir(exist_ok=True)
    np.savez_compressed(R/'results/dino_embeddings.npz', sample_ids=np.asarray(ids,dtype=str), embeddings=vec)
    rows=all_pairs(ids,hashes,vec,groups)
    picked=sample_pairs(rows); result=[]
    for i,r in enumerate(picked,1):
        a,b=r['left_id'],r['right_id']; ref=f'P{i:02d}'
        sheet([('A '+a,bypath[a]),('B '+b,bypath[b])],R/'data/review'/f'{ref}.jpg',2)
        result.append(dict(pair_id=ref,left_id=a,right_id=b,phash_distance=r['phash_distance'],dino_cosine=f"{r['dino_cosine']:.8f}",phash_pred=str(r['phash_distance']<=PHASH_MAX).lower(),dino_pred=str(r['dino_cosine']>=DINO_MIN).lower(),grouped=str(r['same_source']).lower(),near_duplicate='',notes=''))
    write('review/pairs.csv',list(result[0]),result)
    write('results/all_pair_scores.csv',list(rows[0]),rows)
    meta.update(phash_max=PHASH_MAX,dino_min=DINO_MIN,seed=SEED,phash_seconds=phash_seconds,dino_seconds_including_load=dino_seconds,total_pairs=len(rows),review_pairs=len(result))
    (R/'results/model_run.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf-8')
    cfg=json.loads((R/'submission.json').read_text(encoding='utf-8'));cfg['protocol']['proposed']['name']='Đếm cảnh đã xác minh, hỗ trợ rà soát bằng pHash và DINOv3';cfg['protocol']['verification_rule']='Xác minh metadata và xem cặp ảnh; đối chiếu pHash và DINOv3 với nhãn người kiểm.';cfg['protocol']['grouping_rule']='Gộp theo mã cảnh đã xác minh; điểm tương đồng chỉ hỗ trợ phát hiện gần trùng.';cfg['protocol']['pair_comparison']={'model':MODEL,'phash_hamming_max':PHASH_MAX,'dino_cosine_min':DINO_MIN,'seed':SEED,'sampling':'up to 6 per joint prediction stratum; random fill to 24'}
    (R/'submission.json').write_text(json.dumps(cfg,indent=2,ensure_ascii=False),encoding='utf-8')
    print(f'Compared {len(rows)} pairs; review {len(result)} pairs.')

def metrics(rows):
    result=[]
    for name,key in [('pHash','phash_pred'),('DINOv3','dino_pred'),('Scene metadata','grouped')]:
        c=Counter((r[key],r['near_duplicate']) for r in rows)
        tp,fp,fn,tn=(c['true','true'],c['true','false'],c['false','true'],c['false','false'])
        def ratio(a,b): return round(a/b,4) if b else None
        result.append(dict(method=name,n=len(rows),tp=tp,fp=fp,fn=fn,tn=tn,precision=ratio(tp,tp+fp),recall=ratio(tp,tp+fn),f1=ratio(2*tp,2*tp+fp+fn)))
    return result

def evaluate():
    all_rows=read('review/pairs.csv');require(all_rows and all(r['near_duplicate'] in ('true','false','unknown') for r in all_rows),'Complete pair review first')
    rows=[r for r in all_rows if r['near_duplicate'] in ('true','false')]
    excluded=[r for r in all_rows if r['near_duplicate']=='unknown']
    write('results/unassessable_pairs.csv',list(all_rows[0]),excluded)
    require(rows,'No assessable pairs')
    result=metrics(rows);write('results/method_comparison.csv',list(result[0]),result)
    errors=[r for r in rows if any(r[k]!=r['near_duplicate'] for k in ('phash_pred','dino_pred','grouped'))]
    write('results/error_cases.csv',list(rows[0]),errors)
    print(json.dumps(result,indent=2,ensure_ascii=False))
    cov=read('results/coverage.csv');summary=json.loads((R/'results/summary.json').read_text(encoding='utf-8'))
    text=['# Kết quả thực nghiệm (sinh tự động)','',f"Pool: {summary['pool_images']} ảnh; {summary['known_scene_ids']} cảnh đã xác minh; {summary['unknown_cell_images']} ảnh chưa rõ ô.",'','| Ô | Quota | Ảnh | Cảnh | Thiếu trước | Thiếu sau |','|---|---:|---:|---:|---:|---:|']
    for r in cov: text.append('| '+' | '.join(r[k] for k in ('cell_id','target','images','scenes','gap_before','gap_after'))+' |')
    text += ['', '| Phương pháp | TP | FP | FN | TN | Precision | Recall | F1 |','|---|---:|---:|---:|---:|---:|---:|---:|']
    for r in result: text.append('| '+' | '.join(str(r[k]) if r[k] is not None else 'N/A' for k in ('method','tp','fp','fn','tn','precision','recall','f1'))+' |')
    text += ['',f"Đánh giá được {len(rows)}/{len(all_rows)} cặp; loại {len(excluded)} cặp không thể đánh giá khỏi toàn bộ chỉ số. Cặp được chọn theo nhóm dự đoán; không suy rộng các tỷ lệ này ra toàn bộ pool. Precision=TP/(TP+FP), recall=TP/(TP+FN). Cùng cảnh không nhất thiết gần trùng.",'','## Ca sai / bất đồng']
    for r in errors[:8]: text.append(f"- {r['pair_id']} ({r['left_id']}, {r['right_id']}): pHash={r['phash_pred']}, DINOv3={r['dino_pred']}, metadata={r['grouped']}, kiểm mắt={r['near_duplicate']}. Ghi chú: {r['notes']}")
    if not errors:text.append('- Không gặp ca sai trong các cặp đã kiểm; không chứng minh phương pháp luôn đúng.')
    text+=['','## Cặp không thể đánh giá']
    for r in excluded: text.append(f"- {r['pair_id']} ({r['left_id']}, {r['right_id']}): {r['notes']}")
    text+=['','## Thu bù']
    for r in cov:
        if int(r['gap_after']):text.append(f"- {r['cell_id']}: thu thêm tối thiểu {r['gap_after']} cảnh độc lập, không chỉ thêm frame từ clip cũ.")
    (R/'results/REPORT_RESULTS.md').write_text('\n'.join(line.rstrip() for line in text)+'\n',encoding='utf-8')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['compare','evaluate']);p.add_argument('--device',default='cpu',choices=['cpu','cuda']);a=p.parse_args()
    compare(a.device) if a.mode=='compare' else evaluate()
