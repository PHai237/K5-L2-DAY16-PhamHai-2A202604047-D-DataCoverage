"""Download public clips, extract 90 actual frames, create review evidence."""
import argparse, csv, hashlib, json, itertools, urllib.parse, urllib.request, time, sys, subprocess, tempfile
from pathlib import Path
from datetime import date
import cv2
import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw
from analyze import R, read, write, require, main as analyze
SOURCES=[
 ('S01','Hanoi traffic.ogv','Nick Nguyen','by-sa/2.0','dem_do_thi','2010-06-26'),
 ('S02','Street traffic.webm','YouTube Editor (https://www.youtube.com/user/Editor)','by/3.0','ngay_do_thi','2013-02-02'),
 ('S03','Cars Passing by at Night.webm','Maximilian Schönherr','by-sa/4.0','dem_do_thi','2024-01-03'),
 ('S04','Verkehr auf Autobahn A4 bei Bautzen (1).webm','Fiver, der Hellseher','by-sa/4.0','ngay_cao_toc','2022-03-24'),
 ('S05','Avtocesta.webm','idioterna','by/3.0','ngay_cao_toc','2016-02-19'),
 ('S06','Traffic on bridge at night.webm','YouTube Editor (https://www.youtube.com/user/Editor)','by/3.0','dem_cao_toc','2013-02-02'),
]
CELLS=['ngay_do_thi','ngay_cao_toc','dem_do_thi','dem_cao_toc']
MANIFEST='sample_id,source_name,source_url,source_version,source_item_id,access_date,license_ref,rights_status,approved_use,rights_checked_on,rights_checked_by,share_allowed,transformations,checksum,role,group_id'.split(',')
def urls(name):
    n=name.replace(' ','_'); h=hashlib.md5(n.encode()).hexdigest(); q=urllib.parse.quote(n)
    return 'https://commons.wikimedia.org/wiki/File:'+q, f'https://upload.wikimedia.org/wikipedia/commons/{h[0]}/{h[:2]}/{q}'
def download(url,p):
    if p.exists() and p.stat().st_size>1000: return
    p.parent.mkdir(parents=True,exist_ok=True); tmp=p.with_suffix(p.suffix+'.part')
    for attempt in range(3):
        try:
            req=urllib.request.Request(url,headers={'User-Agent':'Day16EducationPoC/1.0 (educational Wikimedia media extraction; Python urllib)'})
            with urllib.request.urlopen(req,timeout=90) as response,tmp.open('wb') as f:
                expected=response.headers.get('Content-Length')
                while (chunk:=response.read(1024*1024)): f.write(chunk)
                if expected and f.tell()!=int(expected):
                    raise IOError(f'Incomplete download: {f.tell()} of {expected} bytes')
            tmp.replace(p);return
        except Exception:
            tmp.unlink(missing_ok=True)
            if attempt==2: raise
            time.sleep(2*(attempt+1))
def phash(im):
    gray=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY); x=cv2.resize(gray,(32,32),interpolation=cv2.INTER_AREA).astype(np.float32)
    coeff=cv2.dct(x)[:8,:8]; return (coeff>np.median(coeff)).flatten()
def sheet(items,path,columns=3):
    w,h=360,235; rows=(len(items)+columns-1)//columns
    canvas=Image.new('RGB',(columns*w,rows*h),'white'); d=ImageDraw.Draw(canvas)
    for i,(label,p) in enumerate(items):
        x,y=(i%columns)*w,(i//columns)*h
        with Image.open(p) as im:
            im=im.convert('RGB');im.thumbnail((w-12,h-28));canvas.paste(im,(x+(w-im.width)//2,y+22))
        d.text((x+6,y+4),label,fill='black')
    path.parent.mkdir(parents=True,exist_ok=True);canvas.save(path,quality=88)
def extract_frames(path):
    """Decode real frames sequentially, independent of inaccurate container FPS.
    Return (zero-based decoded frame index, BGR image); never pad or duplicate.
    """
    exe=imageio_ffmpeg.get_ffmpeg_exe()
    with tempfile.TemporaryDirectory(prefix='day16-frames-') as tmp:
        root=Path(tmp)
        for step in (3,1):
            for old in root.glob('*.png'): old.unlink()
            cmd=[exe,'-hide_banner','-loglevel','error','-nostdin','-xerror','-i',str(path),'-map','0:v:0','-an',
                 '-vf',f'select=not(mod(n\\,{step}))','-fps_mode','passthrough','-frames:v','15','-start_number','0',str(root/'%03d.png')]
            result=subprocess.run(cmd,capture_output=True,text=True,errors='replace',timeout=180)
            files=sorted(root.glob('*.png'))
            if result.returncode==0 and len(files)==15:
                frames=[(i*step,cv2.imread(str(f))) for i,f in enumerate(files)]
                if all(im is not None for _,im in frames): return frames
            reason=f'FFmpeg exit={result.returncode}, decoded={len(files)}; {result.stderr[-1200:]}'
    raise ValueError(f'{path.name}: {reason}')

def prepare():
    if (R/'review/scenes.csv').exists(): raise SystemExit('Review exists. To avoid overwriting, use finalize or move review folder first.')
    manifest=[]; paths=[]; hashes={}; scenes=[]; groups={}; attribution=['# Nguồn dữ liệu và ghi công','', 'Các frame chỉ dùng local cho bài lab. Không đưa ảnh/video/contact sheet lên repo mặc định. Nếu chia sẻ, ghi công, liên kết giấy phép, thay đổi đã thực hiện và tuân thủ ShareAlike khi áp dụng.','', 'Ngày kiểm tra trang giấy phép bởi ChatGPT: 2026-11-30. Học viên cần kiểm tra lại trước khi dùng.', '']
    for sid,name,author,lic,proposed,version in SOURCES:
        page,url=urls(name); p=R/'data/videos'/f'{sid}{Path(name).suffix}'
        print('Download',sid,name,flush=True);download(url,p)
        try:
            decoded=extract_frames(p)
        except (ValueError,subprocess.TimeoutExpired) as exc:
            print(f'{sid}: {exc}; redownloading once',flush=True)
            p.unlink(missing_ok=True);download(url,p);decoded=extract_frames(p)
        # Replace only this source's earlier incomplete extraction.
        folder=R/'data/frames';folder.mkdir(parents=True,exist_ok=True)
        for old in folder.glob(f'{sid}-F*.jpg'):old.unlink()
        items=[]
        for idx,frame in decoded:
            a=f'{sid}-F{idx:06d}'; out=folder/f'{a}.jpg'
            height,width=frame.shape[:2];scale=min(1,960/max(width,height));frame=cv2.resize(frame,(max(1,round(width*scale)),max(1,round(height*scale))),interpolation=cv2.INTER_AREA) if scale<1 else frame
            require(cv2.imwrite(str(out),frame,[cv2.IMWRITE_JPEG_QUALITY,92]),f'Write failed: {out}')
            manifest.append(dict(sample_id=a,source_name='Wikimedia Commons / '+name,source_url=page,source_version=version,source_item_id=f'{name}#decoded_frame={idx}',access_date=date.today().isoformat(),license_ref='https://creativecommons.org/licenses/'+lic+'/',rights_status='review',approved_use='Day16 educational analysis, local',rights_checked_on='2026-11-30',rights_checked_by='ChatGPT (source license page precheck)',share_allowed='no',transformations='FFmpeg sequential frame extraction (stride 3 or 1); max dimension 960 px; JPEG Q92; no audio',checksum='sha256:'+hashlib.sha256(out.read_bytes()).hexdigest(),role='excluded',group_id=sid))
            paths.append(dict(sample_id=a,path=out.relative_to(R).as_posix()));groups[a]=sid;hashes[a]=phash(cv2.imread(str(out)));items.append((a,out))
        print(f'{sid}: extracted {len(items)} real decoded frames',flush=True)
        require(len(items)==15,f'{sid}: only {len(items)} frames, expected 15')
        sheet(items,R/'data/review'/f'{sid}.jpg');scenes.append(dict(scene_id=sid,proposed_cell=proposed,verified_cell='',scene_confirmed='',notes=''))
        attribution += [f'- **{sid}**: [{name}]({page}) — {author}; [CC {lic.upper()}](https://creativecommons.org/licenses/{lic}/); upload/version {version}. Extracted frames, resized, JPEG.']
    write('data_manifest.csv',MANIFEST,manifest);write('image_paths.csv',['sample_id','path'],paths)
    write('evidence/quota.csv',['cell_id','target'],[dict(cell_id=c,target=3) for c in CELLS]);write('review/scenes.csv',['scene_id','proposed_cell','verified_cell','scene_confirmed','notes'],scenes)
    bypath={x['sample_id']:R/x['path'] for x in paths}
    ds=sorted((int(np.count_nonzero(hashes[a]!=hashes[b])),a,b) for a,b in itertools.combinations(sorted(hashes),2))
    same=[x for x in ds if groups[x[1]]==groups[x[2]]]; cross=[x for x in ds if groups[x[1]]!=groups[x[2]]]
    selected=list(dict.fromkeys(same[:8]+same[-4:]+cross[:8]))
    pairs=[]
    for i,(dist,a,b) in enumerate(selected,1):
        ref=f'P{i:02d}';sheet([('A '+a,bypath[a]),('B '+b,bypath[b])],R/'data/review'/f'{ref}.jpg',2)
        pairs.append(dict(pair_id=ref,left_id=a,right_id=b,phash_distance=dist,grouped=str(groups[a]==groups[b]).lower(),near_duplicate='',notes=''))
    write('review/pairs.csv',['pair_id','left_id','right_id','phash_distance','grouped','near_duplicate','notes'],pairs)
    (R/'SOURCES.md').write_text('\n'.join(attribution)+'\n',encoding='utf-8')
    cfg=json.loads((R/'submission.json').read_text(encoding='utf-8'));cfg['status']='partial';cfg['protocol'].update(pool='Wikimedia traffic clips, 6 short segments x 15 frames',coverage_axes=['anh_sang','loai_duong']);(R/'submission.json').write_text(json.dumps(cfg,indent=2,ensure_ascii=False),encoding='utf-8')
    print('Prepared',len(manifest),'frames. Review images in data/review and fill review/*.csv, then finalize.')
def finalize(reviewer):
    require(bool(reviewer.strip()),'Provide name of actual student reviewer')
    m=read('data_manifest.csv'); scenes=read('review/scenes.csv');p=read('review/pairs.csv');by={x['scene_id']:x for x in scenes}
    require(set(by)=={x['group_id'] for x in m},'Scene review IDs do not match manifest')
    for x in scenes:
        require(x['scene_confirmed']=='true','Scene not confirmed: '+x['scene_id']+'; if there is a cut, split/exclude before finalizing')
        require(x['verified_cell'] in CELLS+['unknown'],'Missing/invalid cell: '+x['scene_id'])
    for x in p:require(x['near_duplicate'] in ('true','false','unknown'),'Missing pair judgment '+x['pair_id'])
    # Student confirms the source pages and the scene review before calling finalize.
    for x in m:
        x['rights_checked_by']=reviewer;x['rights_checked_on']=date.today().isoformat();x['rights_status']='allowed';x['role']='pool'
    write('data_manifest.csv',MANIFEST,m)
    write('evidence/observations.csv',['sample_id','cell_id','scene_id'],[dict(sample_id=x['sample_id'],cell_id=by[x['group_id']]['verified_cell'],scene_id=x['group_id']) for x in m])
    write('evidence/pairs.csv',['left_id','right_id','grouped','near_duplicate','reference'],[dict(left_id=x['left_id'],right_id=x['right_id'],grouped=x['grouped'],near_duplicate=x['near_duplicate'],reference=f"review/pairs.csv#{x['pair_id']}") for x in p if x['near_duplicate'] in ('true','false')]);analyze()
    print('Review complete. Fill group_id and report / contributions before status=completed.')
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('mode',choices=['prepare','finalize']);parser.add_argument('--reviewer',default='');parser.add_argument('--confirm-rights',action='store_true');args=parser.parse_args()
    if args.mode=='prepare':prepare()
    else:
        require(args.confirm_rights,'Confirm actual source and model rights review with --confirm-rights')
        finalize(args.reviewer)
        if (R/'results/model_run.json').exists():
            from compare import evaluate
            evaluate()
