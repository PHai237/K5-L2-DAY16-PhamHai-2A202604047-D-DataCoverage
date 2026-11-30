"""Run inside Day16-D with its existing venv. Preserve data and existing labels."""
from pathlib import Path
import csv, shutil, datetime, re
from PIL import Image, ImageStat
import sys
R=Path.cwd()
assert (R/'review/pairs.csv').is_file() and (R/'results/model_run.json').is_file(), 'Run inside existing Day16-D after model comparison.'
backup=R/('review_backup_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S'))
backup.mkdir()
changes={
'review.py': [
 ('BaseHTTPRequestHandler, HTTPServer','BaseHTTPRequestHandler, ThreadingHTTPServer'),
 ('server=HTTPServer(', 'server=ThreadingHTTPServer('),
 (' loading="lazy"',''),
 ("('false','Không gần trùng')]", "('false','Không gần trùng'),('unknown','Không thể đánh giá')]"),
 ("v in ('true','false')", "v in ('true','false','unknown')"),
 ('Cùng cảnh chưa chắc gần trùng.', 'Cùng cảnh chưa chắc gần trùng. Nếu ảnh đen, lỗi hoặc không đủ thông tin, chọn Không thể đánh giá; không đoán.'),
 ("elif p.lstrip('/') in allowed:self.send((R/p.lstrip('/')).read_bytes(),'image/jpeg')", "elif p.lstrip('/') in allowed and (R/p.lstrip('/')).is_file():self.send((R/p.lstrip('/')).read_bytes(),'image/jpeg')"),
],
'prepare.py': [
 ("x['near_duplicate'] in ('true','false')", "x['near_duplicate'] in ('true','false','unknown')"),
 ("for x in p]);analyze()", "for x in p if x['near_duplicate'] in ('true','false')]);analyze()"),
],
'compare.py': [
 ("rows=read('review/pairs.csv');require(rows and all(r['near_duplicate'] in ('true','false') for r in rows),'Complete pair review first')", "all_rows=read('review/pairs.csv');require(all_rows and all(r['near_duplicate'] in ('true','false','unknown') for r in all_rows),'Complete pair review first')\n    rows=[r for r in all_rows if r['near_duplicate'] in ('true','false')]\n    excluded=[r for r in all_rows if r['near_duplicate']=='unknown']\n    write('results/unassessable_pairs.csv',list(all_rows[0]),excluded)\n    require(rows,'No assessable pairs')"),
 ('Kiểm {len(rows)} cặp được chọn theo nhóm dự đoán;', 'Đánh giá được {len(rows)}/{len(all_rows)} cặp; loại {len(excluded)} cặp không thể đánh giá khỏi toàn bộ chỉ số. Cặp được chọn theo nhóm dự đoán;'),
 ("text+=['','## Thu bù']", "text+=['','## Cặp không thể đánh giá']\n    for r in excluded: text.append(f\"- {r['pair_id']} ({r['left_id']}, {r['right_id']}): {r['notes']}\")\n    text+=['','## Thu bù']"),
]}
# Validate replacements and syntax before modifying any files.
patched={}
for name,replacements in changes.items():
    p=R/name; s=p.read_text(encoding='utf-8-sig')
    for old,new in replacements:
        if new in s: continue
        if old not in s: raise RuntimeError(f'{name}: expected code not found: {old[:70]}')
        s=s.replace(old,new)
    compile(s,name,'exec');patched[name]=s
for name in ['review/pairs.csv','evidence/pairs.csv','results/REPORT_RESULTS.md','results/method_comparison.csv','results/summary.json','results/error_cases.csv','results/coverage.csv',*patched]:
    p=R/name
    if p.exists():
        dest=backup/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dest)
for name,s in patched.items(): (R/name).write_text(s,encoding='utf-8')
sys.path.insert(0,str(R))
from analyze import read,write,main
pairs=read('review/pairs.csv')
marked=[]
for r in pairs:
    note=r['notes'].casefold()
    if r['pair_id'] in {'P01','P02','P07','P08'} and ('chọn bừa' in note or 'không nhìn rõ' in note):
        r['near_duplicate']='unknown';marked.append(r['pair_id'])
        if 'ảnh đen' not in note:r['notes']+='; một trong hai ảnh đen, không đủ thông tin'
    elif r['pair_id']=='P12' and 'lỗi ảnh' in note:
        r['near_duplicate']='unknown';marked.append(r['pair_id'])
write('review/pairs.csv',list(pairs[0]),pairs)
# Keep the submission CSV's required true/false schema. Unknown pairs live in review/ and results/.
valid=[r for r in pairs if r['near_duplicate'] in ('true','false')]
write('evidence/pairs.csv',['left_id','right_id','grouped','near_duplicate','reference'],[dict(left_id=r['left_id'],right_id=r['right_id'],grouped=r['grouped'],near_duplicate=r['near_duplicate'],reference=f"review/pairs.csv#{r['pair_id']}") for r in valid])
quality=[]
for r in read('image_paths.csv'):
    p=R/r['path']; flag='';mean='';dark='';err=''
    try:
        with Image.open(p) as im:
            gray=im.convert('L');hist=gray.histogram();mean=round(ImageStat.Stat(gray).mean[0],2);dark=round(sum(hist[:16])/sum(hist),4)
            flag='inspect_dark' if dark>=0.95 else 'ok_by_darkness_heuristic'
    except Exception as e:flag='unreadable';err=str(e)
    quality.append(dict(sample_id=r['sample_id'],path=r['path'],mean_luma=mean,fraction_luma_0_15=dark,flag=flag,error=err))
write('results/image_quality.csv',list(quality[0]),quality)
main()
from compare import evaluate
evaluate()
print('Marked unassessable:',', '.join(marked) or '(none)')
print('Valid pairs:',len(valid),'/',len(pairs))
for r in quality:
    if r['flag']!='ok_by_darkness_heuristic':print('Inspect:',r['sample_id'],r['flag'],r['mean_luma'],r['fraction_luma_0_15'])
print('Backup:',backup)
print('Updated results/REPORT_RESULTS.md; optional reopen review.py to correct any other uncertain pairs.')
