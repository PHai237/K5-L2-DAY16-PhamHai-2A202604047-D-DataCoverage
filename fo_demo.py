"""Optional FiftyOne inspection. Does not modify the graded pool or review labels."""
import argparse, json, math, hashlib
from pathlib import Path
from collections import defaultdict
import numpy as np
from analyze import R, read, write, require


def candidate_clusters(ids, pairs, threshold):
    """Connected components of cosine links; NOT verified scene IDs."""
    parent = {i: i for i in ids}
    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    best = {i: (-2., '') for i in ids}
    neighbors = defaultdict(int)
    seen=set()
    for r in pairs:
        a,b=r['left_id'],r['right_id']; score=float(r['dino_cosine'])
        require(a in parent and b in parent and a!=b and math.isfinite(score) and -1.00001<=score<=1.00001,'Invalid score row')
        key=tuple(sorted((a,b))); require(key not in seen,'Duplicate score pair'); seen.add(key)
        for x,y in [(a,b),(b,a)]:
            if score>best[x][0]:best[x]=(score,y)
        if score>=threshold:
            parent[root(b)]=root(a);neighbors[a]+=1;neighbors[b]+=1
    require(len(seen)==len(ids)*(len(ids)-1)//2,'Pair table incomplete')
    groups=defaultdict(list)
    for i in ids:groups[root(i)].append(i)
    out={}
    for j,members in enumerate(sorted(groups.values(),key=lambda x:min(x)),1):
        for i in members:
            score,other=best[i]
            out[i]={'candidate_cluster':f'C{j:03d}','cluster_size':len(members),'similar_neighbors':neighbors[i],'nearest_id':other,'nearest_cosine':score}
    return out


def load_inputs(data_root=None):
    local = Path(data_root).resolve() if data_root else R
    require((R/'results/model_run.json').is_file(),'Run run.ps1 first')
    require((local/'results/dino_embeddings.npz').is_file(),'Missing local embeddings; provide --data-root pointing to the existing experiment. Do not rerun comparison over saved judgments.')
    with np.load(local/'results/dino_embeddings.npz',allow_pickle=False) as f:
        ids=f['sample_ids'].tolist();vec=f['embeddings'].copy()
    require(len(ids)>1 and len(set(ids))==len(ids) and vec.shape==(len(ids),384) and np.isfinite(vec).all(),'Invalid embeddings')
    require(np.allclose(np.linalg.norm(vec,axis=1),1,atol=1e-4),'Embeddings must be normalized')
    paths={r['sample_id']:r['path'] for r in read('image_paths.csv')};manifest={r['sample_id']:r for r in read('data_manifest.csv')}
    require(set(ids)==set(paths)==set(manifest),'Dataset changed; IDs mismatch')
    for i in ids:
        p=local/paths[i];require(p.is_file() and 'sha256:'+hashlib.sha256(p.read_bytes()).hexdigest()==manifest[i]['checksum'],'Missing/changed image: '+i)
    meta=json.loads((R/'results/model_run.json').read_text(encoding='utf-8'))
    scores=candidate_clusters(ids,read('results/all_pair_scores.csv'),float(meta['dino_min']))
    scenes={r['scene_id']:r for r in read('review/scenes.csv')}
    checked=defaultdict(set)
    for p in read('review/pairs.csv'):
        truth=p['near_duplicate']
        if truth in ('true','false'):
            for method in ('phash','dino'):
                if p[method+'_pred']!=truth:
                    for i in (p['left_id'],p['right_id']):checked[i].add(method+'_review_error')
    rows=[]
    for i in ids:
        m=manifest[i];scene=scenes[m['group_id']]; verified=scene['scene_confirmed']=='true'
        rows.append(dict(sample_id=i,path=paths[i],source_url=m['source_url'],license_ref=m['license_ref'],rights_status=m['rights_status'],source_group=m['group_id'],verified_scene_id=m['group_id'] if verified else 'unknown',coverage_cell=scene['verified_cell'] if verified else 'unknown',**scores[i],review_error_tags=';'.join(sorted(checked[i]))))
    return rows,vec


def demo(port, data_root=None):
    import fiftyone as fo
    import fiftyone.brain as fob
    rows,vec=load_inputs(data_root)
    local = Path(data_root).resolve() if data_root else R
    write('results/fo_candidates.csv',list(rows[0]),rows)
    ds=fo.Dataset() # temporary; do not delete any existing user datasets
    samples=[]
    for row in rows:
        s=fo.Sample(filepath=str((local/row['path']).resolve()))
        for k,v in row.items():
            if k not in ('path','review_error_tags'):s[k]=v
        s.tags=['cluster_candidate' if row['cluster_size']>1 else 'singleton'] + (["scene_verified"] if row['verified_scene_id']!='unknown' else ['scene_unverified']) + [t for t in row['review_error_tags'].split(';') if t]
        samples.append(s)
    ds.add_samples(samples)
    # Align vectors to actual dataset iteration order, never assume database ordering.
    by_id={r['sample_id']:v for r,v in zip(rows,vec)}
    aligned=np.stack([by_id[s['sample_id']] for s in ds])
    fob.compute_similarity(ds,embeddings=aligned,brain_key='dino_similarity',backend='sklearn',metric='cosine')
    fob.compute_visualization(ds,embeddings=aligned,brain_key='dino_pca',method='pca',num_dims=2)
    from fiftyone import ViewField as F
    ds.save_view('near_duplicate_candidates',ds.match(F('cluster_size')>1).sort_by('candidate_cluster'))
    ds.save_view('review_errors',ds.match_tags(['phash_review_error','dino_review_error']))
    ds.save_view('verified_scenes',ds.match(F('verified_scene_id')!='unknown'))
    ds.save_view('unknown_coverage',ds.match(F('coverage_cell')=='unknown'))
    print('FiftyOne: candidate views, similarity index dino_similarity, embeddings dino_pca. Clusters are NOT scene IDs.',flush=True)
    print('Candidate evidence: results/fo_candidates.csv',flush=True)
    session=fo.launch_app(ds,port=port,address='127.0.0.1');session.wait()


def zoo(port):
    import fiftyone as fo
    import fiftyone.zoo as foz
    ds=foz.load_zoo_dataset('coco-2017',split='validation',label_types=['detections'],classes=['car','bus','truck','motorcycle'],max_samples=60,shuffle=True,seed=16,include_id=True,include_license='url',dataset_name='day16-coco-traffic-reference')
    rows=[]
    for s in ds:
        d=s.to_dict();rows.append(dict(coco_id=d.get('coco_id',''),license_url=d.get('license',''),rights_status='review',role='reference_only',scene_id='unknown'))
    if rows:write('results/zoo_inventory.csv',list(rows[0]),rows)
    print('Reference only. Verify each image ID/license before use. Not included in main pool, quota, or metrics.',flush=True)
    print('Inventory: results/zoo_inventory.csv',flush=True)
    session=fo.launch_app(ds,port=port,address='127.0.0.1');session.wait()

if __name__=='__main__':
    import multiprocessing
    multiprocessing.freeze_support()
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['demo','zoo','export']);p.add_argument('--port',type=int,default=5151);p.add_argument('--data-root',type=Path);args=p.parse_args()
    if args.mode=='export':
        rows,_=load_inputs(args.data_root);write('results/fo_candidates.csv',list(rows[0]),rows)
    elif args.mode=='demo':demo(args.port,args.data_root)
    else:zoo(args.port)
