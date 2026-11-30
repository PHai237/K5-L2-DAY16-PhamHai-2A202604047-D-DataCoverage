"""Read-only submission audit. Optional local media checks; no model inference."""
import argparse
import csv
import itertools
import json
import subprocess
from collections import Counter
from pathlib import Path

R = Path(__file__).resolve().parent


def check(ok, message):
    if not ok:
        raise ValueError(message)


def rows(name):
    name = str(name)
    with (R / name).open(encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f)
        result = list(reader)
        check(all(None not in r and all(v is not None for v in r.values()) for r in result), name + ': malformed CSV')
        return result


def main(data_root=None):
    for p in R.rglob('*.py'):
        if '.git' not in p.parts and '__pycache__' not in p.parts:
            compile(p.read_text(encoding='utf-8-sig'), str(p), 'exec')
    for p in [R/'submission.json', *sorted((R/'results').glob('*.json'))]:
        json.loads(p.read_text(encoding='utf-8-sig'))
    for p in [R/'data_manifest.csv', R/'image_paths.csv', *sorted((R/'evidence').glob('*.csv')), *sorted((R/'review').glob('*.csv')), *sorted((R/'results').glob('*.csv'))]:
        rows(p.relative_to(R))
    cfg = json.loads((R/'submission.json').read_text(encoding='utf-8-sig'))
    check(cfg['schema']=='day16-codex-v1' and cfg['track']=='D', 'Changed schema/track')
    check(cfg['status'] in ('partial', 'completed'), 'Invalid status')
    check(cfg['status']!='completed' or bool(cfg['group_id'].strip()), 'Completed without group_id')
    headers = {
        'data_manifest.csv': 'sample_id,source_name,source_url,source_version,source_item_id,access_date,license_ref,rights_status,approved_use,rights_checked_on,rights_checked_by,share_allowed,transformations,checksum,role,group_id',
        'evidence/observations.csv': 'sample_id,cell_id,scene_id',
        'evidence/pairs.csv': 'left_id,right_id,grouped,near_duplicate,reference',
        'evidence/quota.csv': 'cell_id,target',
    }
    for name, header in headers.items():
        check(list(rows(name)[0])==header.split(','), name+': changed header')
    manifest = {r['sample_id']: r for r in rows('data_manifest.csv')}
    check(len(manifest)==len(rows('data_manifest.csv')), 'Duplicate sample ID')
    scenes = {r['scene_id']: r for r in rows('review/scenes.csv')}
    observations = rows('evidence/observations.csv')
    check({r['sample_id'] for r in observations}==set(manifest), 'Observation IDs')
    for r in observations:
        m = manifest[r['sample_id']]
        check(m['rights_status']=='allowed' and m['role']=='pool' and m['share_allowed']=='no', 'Rights/role')
        check(r['scene_id']==m['group_id'], 'Scene/manifest mismatch')
        s = scenes[r['scene_id']]
        check(s['scene_confirmed']=='true' and r['cell_id']==s['verified_cell'], 'Scene review mismatch')
    coverage = rows('results/coverage.csv')
    quotas = rows('evidence/quota.csv')
    check([r['cell_id'] for r in coverage]==[r['cell_id'] for r in quotas], 'Coverage cells')
    for q, c in zip(quotas, coverage):
        selected = [r for r in observations if r['cell_id']==q['cell_id']]
        ni = len({r['sample_id'] for r in selected})
        ns = len({r['scene_id'] for r in selected}-{'unknown'})
        t = int(q['target'])
        check(t>0 and [int(c[k]) for k in ('target','images','scenes','gap_before','gap_after')]==[t,ni,ns,max(0,t-ni),max(0,t-ns)], 'Coverage arithmetic')
    pairs = rows('review/pairs.csv')
    check(len({r['pair_id'] for r in pairs})==len(pairs), 'Duplicate pair ID')
    check(all(r['near_duplicate'] in ('true','false','unknown') for r in pairs), 'Pair label')
    assessed = [r for r in pairs if r['near_duplicate']!='unknown']
    check(rows('results/unassessable_pairs.csv')==[r for r in pairs if r['near_duplicate']=='unknown'], 'Excluded pairs mismatch')
    evidence = [dict(left_id=r['left_id'],right_id=r['right_id'],grouped=r['grouped'],near_duplicate=r['near_duplicate'],reference='review/pairs.csv#'+r['pair_id']) for r in assessed]
    check(rows('evidence/pairs.csv')==evidence, 'Evidence includes unknown/stale labels')
    scores = rows('results/all_pair_scores.csv')
    score_by = {(r['left_id'],r['right_id']): r for r in scores}
    check(len(score_by)==len(scores)==len(manifest)*(len(manifest)-1)//2, 'Incomplete pair scores')
    check({frozenset(k) for k in score_by}=={frozenset(k) for k in itertools.combinations(manifest,2)}, 'Pair universe mismatch')
    protocol = cfg['protocol']['pair_comparison']
    for r in pairs:
        s = score_by[r['left_id'],r['right_id']]
        check(int(r['phash_distance'])==int(s['phash_distance']) and abs(float(r['dino_cosine'])-float(s['dino_cosine']))<1e-7, 'Review scores changed')
        check((r['phash_pred']=='true')==(int(s['phash_distance'])<=protocol['phash_hamming_max']), 'pHash threshold')
        check((r['dino_pred']=='true')==(float(s['dino_cosine'])>=protocol['dino_cosine_min']), 'DINO threshold')
        check((r['grouped']=='true')==(manifest[r['left_id']]['group_id']==manifest[r['right_id']]['group_id']), 'Scene prediction')
    for m, key in zip(rows('results/method_comparison.csv'), ['phash_pred','dino_pred','grouped']):
        c = Counter((r[key],r['near_duplicate']) for r in assessed)
        tp,fp,fn,tn = [c[k] for k in [('true','true'),('true','false'),('false','true'),('false','false')]]
        check([int(m[k]) for k in ('n','tp','fp','fn','tn')]==[len(assessed),tp,fp,fn,tn], 'Confusion matrix')
        for key2, num, den in [('precision',tp,tp+fp),('recall',tp,tp+fn),('f1',2*tp,2*tp+fp+fn)]:
            check((float(m[key2])==round(num/den,4)) if den else m[key2]=='', 'Metric arithmetic')
    errors = [r for r in assessed if any(r[k]!=r['near_duplicate'] for k in ('phash_pred','dino_pred','grouped'))]
    check(rows('results/error_cases.csv')==errors, 'Stale errors')
    summary = json.loads((R/'results/summary.json').read_text(encoding='utf-8'))
    check(summary['pairs_reviewed']==len(assessed) and summary['pool_images']==len(manifest), 'Summary counts')
    check(summary['known_scene_ids']==len({r['scene_id'] for r in observations}-{'unknown'}), 'Summary scenes')
    check(summary['unknown_cell_images']==len({r['sample_id'] for r in observations if r['cell_id']=='unknown'}), 'Unknown cells')
    for suffix in ('before','after'):
        check(summary['gap_'+suffix+'_cell_occurrences']==sum(int(r['gap_'+suffix]) for r in coverage), 'Summary gap')
    candidates = rows('results/fo_candidates.csv')
    check({r['sample_id'] for r in candidates}==set(manifest) and len(candidates)==len(manifest), 'Candidate IDs')
    for r in candidates:
        check(r['coverage_cell']==scenes[manifest[r['sample_id']]['group_id']]['verified_cell'], 'Stale candidate coverage')
        expected = {method+'_review_error' for p in assessed if r['sample_id'] in (p['left_id'],p['right_id']) for method in ('phash','dino') if p[method+'_pred']!=p['near_duplicate']}
        check(set(filter(None,r['review_error_tags'].split(';')))==expected, 'Stale candidate error tags')
    allowed = {'.py','.ps1','.md','.csv','.json','.txt'}
    tracked = subprocess.check_output(['git','ls-files'],cwd=R,text=True).splitlines()
    new = subprocess.check_output(['git','ls-files','--others','--exclude-standard'],cwd=R,text=True).splitlines()
    history = subprocess.check_output(['git','rev-list','--objects','--all'],cwd=R,text=True).splitlines()
    objects = [line.split(' ',1) for line in history if ' ' in line]
    types = subprocess.check_output(['git','cat-file','--batch-check=%(objecttype)'],cwd=R,input=''.join(oid+'\n' for oid,_ in objects).encode('ascii')).decode('ascii').splitlines()
    check(len(types)==len(objects) and all(t in ('blob','tree','commit','tag') for t in types), 'Cannot inspect Git objects')
    names = tracked + new + [name for (_,name), kind in zip(objects,types) if kind=='blob']
    check(all(Path(n).suffix.lower() in allowed or n=='.gitignore' for n in names), 'Forbidden file type tracked, untracked or in history')
    print(f'PASS: syntax, CSV/JSON, required headers, coverage, {len(assessed)}/{len(pairs)} pairs, metrics, candidate CSV, tracked files/history')
    if data_root:
        import cv2
        import numpy as np
        from PIL import Image, ImageStat
        from prepare import phash
        from fo_demo import load_inputs
        exported, vectors = load_inputs(data_root)
        check(exported==[dict(r, cluster_size=int(r['cluster_size']),similar_neighbors=int(r['similar_neighbors']),nearest_cosine=float(r['nearest_cosine'])) for r in candidates], 'Candidate export mismatch')
        paths = rows('image_paths.csv')
        quality = {r['sample_id']: r for r in rows('results/image_quality.csv')}
        hashes = {}
        for r in paths:
            p = data_root/r['path']
            im = cv2.imread(str(p)); check(im is not None,'Unreadable image')
            hashes[r['sample_id']] = phash(im)
            with Image.open(p) as im:
                gray = im.convert('L'); hist = gray.histogram()
                mean = round(ImageStat.Stat(gray).mean[0],2); dark = round(sum(hist[:16])/sum(hist),4)
            q = quality[r['sample_id']]
            check(float(q['mean_luma'])==mean and float(q['fraction_luma_0_15'])==dark, 'Stale image quality')
            check(q['flag']==('inspect_dark' if dark>=0.95 else 'ok_by_darkness_heuristic'), 'Quality flag')
        ids = [r['sample_id'] for r in exported]; ix = {s:i for i,s in enumerate(ids)}
        similarities = np.clip(vectors@vectors.T,-1,1)
        for r in scores:
            a,b = r['left_id'],r['right_id']
            check(int(r['phash_distance'])==int(np.count_nonzero(hashes[a]!=hashes[b])), 'pHash score mismatch')
            check(abs(float(r['dino_cosine'])-float(similarities[ix[a],ix[b]]))<1e-6, 'Cosine score mismatch')
        print(f'PASS: {len(paths)} local hashes/images/quality rows; embeddings {vectors.shape}; {len(scores)} pHash/cosine scores; no inference')


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--data-root', type=Path)
    main(parser.parse_args().data_root)
