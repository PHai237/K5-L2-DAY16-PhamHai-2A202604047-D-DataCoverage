"""Day16 D: count images and verified scenes per quota; validate evidence."""
import csv, json, sys
from pathlib import Path
from collections import defaultdict, Counter
R = Path(__file__).resolve().parent

def read(name):
    with (R/name).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))

def write(name, fields, rows):
    p=R/name; p.parent.mkdir(parents=True, exist_ok=True)
    with p.open('w', encoding='utf-8-sig', newline='') as f:
        w=csv.DictWriter(f, fieldnames=fields, lineterminator='\n'); w.writeheader(); w.writerows(rows)

def require(ok,msg):
    if not ok: raise ValueError(msg)

def main():
    m=read('data_manifest.csv'); o=read('evidence/observations.csv'); q=read('evidence/quota.csv'); pairs=read('evidence/pairs.csv')
    cfg=json.loads((R/'submission.json').read_text(encoding='utf-8-sig'))
    require(m and o and q, 'Chưa có manifest, observations hoặc quota thực tế.')
    require(all(x['sample_id'] for x in m) and len({x['sample_id'] for x in m})==len(m), 'sample_id trống hoặc trùng trong manifest')
    byid={x['sample_id']:x for x in m}; pool={k for k,x in byid.items() if x['role']=='pool' and x['rights_status']=='allowed'}
    require(pool, 'Không có mẫu pool đã xác minh quyền.')
    targets={}
    for x in q:
        c=x['cell_id']; require(c and c!='unknown' and c not in targets, f'Quota không hợp lệ: {c}')
        n=int(x['target']); require(n>0,'Quota phải dương'); targets[c]=n
    imgs=defaultdict(set); scenes=defaultdict(set); unknown=defaultdict(set); seen=set(); scene_of={}
    for x in o:
        a,c,s=(x[k] for k in ('sample_id','cell_id','scene_id'))
        require(a in pool, f'{a} không thuộc pool đã rõ quyền')
        require(c and s and (a,c) not in seen, f'Observation thiếu hoặc trùng: {a}/{c}')
        seen.add((a,c)); require(c in targets or c=='unknown', f'Ô chưa khai báo quota: {c}')
        require(a not in scene_of or scene_of[a]==s, f'Mã cảnh không nhất quán: {a}'); scene_of[a]=s
        if cfg['protocol']['scene_basis']=='verified':
            require(byid[a]['group_id']==s, f'Mã cảnh manifest và observation khác nhau: {a}')
        imgs[c].add(a)
        if s=='unknown': unknown[c].add(a)
        else: scenes[c].add(s)
    require(set(scene_of)==pool, 'Có mẫu pool chưa được khai báo observation')
    rows=[]
    for c,t in targets.items():
        ni,ns=len(imgs[c]),len(scenes[c]); rows.append(dict(cell_id=c,target=t,images=ni,scenes=ns,unknown_scene_images=len(unknown[c]),gap_before=max(0,t-ni),gap_after=max(0,t-ns)))
    counts=Counter(); checked=set()
    for p in pairs:
        a,b=p['left_id'],p['right_id']; require(a in pool and b in pool and a!=b,'Cặp ảnh không hợp lệ')
        key=tuple(sorted((a,b)));require(key not in checked,'Cặp ảnh bị lặp');checked.add(key)
        g,d=p['grouped'],p['near_duplicate'];require(g in ('true','false') and d in ('true','false'),'Cờ grouped/near_duplicate phải được điền true/false sau kiểm tra')
        expected=scene_of[a]!='unknown' and scene_of[a]==scene_of[b]
        require((g=='true')==expected,'grouped không khớp quy tắc mã cảnh')
        require(bool(p['reference'].strip()),'Thiếu reference của cặp đã kiểm');counts[g,d]+=1
    (R/'results').mkdir(exist_ok=True)
    write('results/coverage.csv',['cell_id','target','images','scenes','unknown_scene_images','gap_before','gap_after'],rows)
    result={'pool_images':len(pool),'known_scene_ids':len(set(scene_of.values())-{'unknown'}),'unknown_scene_images':sum(s=='unknown' for s in scene_of.values()),'unknown_cell_images':len(imgs['unknown']),'gap_before_cell_occurrences':sum(x['gap_before'] for x in rows),'gap_after_cell_occurrences':sum(x['gap_after'] for x in rows),'pairs_reviewed':len(checked),'grouped_and_near_duplicate':counts['true','true'],'grouped_but_not_near_duplicate':counts['true','false'],'not_grouped_but_near_duplicate':counts['false','true'],'not_grouped_and_not_near_duplicate':counts['false','false'],'scene_basis':cfg['protocol']['scene_basis']}
    (R/'results/summary.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False,indent=2));print('Kết quả ở results/. Không tự đổi status thành completed.')

if __name__=='__main__':
    try: main()
    except (ValueError,KeyError) as e: sys.exit(str(e))
