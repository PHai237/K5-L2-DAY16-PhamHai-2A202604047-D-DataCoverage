"""Local browser review (no upload); save actual human judgments and finalize."""
import argparse, html, json, secrets, webbrowser, urllib.parse, mimetypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from analyze import R, read, write, require
from prepare import CELLS, finalize
from compare import evaluate

def h(s): return html.escape(str(s),quote=True)
LABELS={'ngay_do_thi':'Ngày / đô thị','ngay_cao_toc':'Ngày / cao tốc','dem_do_thi':'Đêm / đô thị','dem_cao_toc':'Đêm / cao tốc','unknown':'Không rõ'}
def page(scenes,pairs,paths,token):
    blocks=[]
    for r in scenes:
        sid=r['scene_id']; opts=''.join(f'<option value="{c}"'+(' selected' if r['verified_cell']==c else '')+f'>{h(LABELS[c])}</option>' for c in CELLS+['unknown'])
        blocks.append(f'<section><h3>{h(sid)}</h3><img loading="lazy" src="/data/review/{h(sid)}.jpg"><p>Gợi ý: {h(LABELS.get(r["proposed_cell"],r["proposed_cell"]))}. Kiểm tra lại, không mặc định đúng.</p><select required name="cell_{h(sid)}"><option value="">Chọn ô độ phủ</option>{opts}</select> <label><input required type="checkbox" name="scene_{h(sid)}" value="true"'+(' checked' if r['scene_confirmed']=='true' else '')+f'> Cả 15 frame cùng cảnh, không có chuyển cảnh</label><input name="sn_{h(sid)}" placeholder="Ghi chú cảnh" value="{h(r["notes"])}"></section>')
    scene_html=''.join(blocks); blocks=[]
    for r in pairs:
        pid=r['pair_id'];a,b=r['left_id'],r['right_id']; opts=''.join(f'<label><input required type="radio" name="pair_{h(pid)}" value="{v}"'+(' checked' if r['near_duplicate']==v else '')+f'> {label}</label>' for v,label in [('true','Gần trùng'),('false','Không gần trùng'),('unknown','Không thể đánh giá')])
        blocks.append(f'<section><h3>{h(pid)} · {h(a)} / {h(b)}</h3><div class="two"><a target="_blank" href="/{h(paths[a])}"><img loading="lazy" src="/{h(paths[a])}"></a><a target="_blank" href="/{h(paths[b])}"><img loading="lazy" src="/{h(paths[b])}"></a></div>{opts}<input name="pn_{h(pid)}" placeholder="Ghi chú: phương tiện, góc nhìn, thay đổi..." value="{h(r["notes"])}"></section>')
    return f'''<!doctype html><html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Day16 D - Kiểm chứng</title><style>body{{font:16px system-ui;max-width:1050px;margin:24px auto;padding:0 18px;background:#f4f6f8;color:#18232c}}section{{background:white;border:1px solid #ddd;border-radius:10px;padding:16px;margin:12px 0}}img{{max-width:100%;height:auto}}.two{{display:grid;grid-template-columns:1fr 1fr;gap:10px}}label{{display:inline-block;margin:10px}}input:not([type]),select{{padding:8px;margin:8px;max-width:90%}}input[name^=pn_]{{width:85%}}button{{background:#176353;color:white;padding:12px 22px;border:0;border-radius:6px;font:inherit}}a{{color:#176353}}</style><h1>Day 16 · Đề D</h1><p>Kiểm bằng mắt, không dùng điểm AI để quyết định. Gần trùng = bố cục và nội dung rất giống, chỉ thay đổi nhỏ. Cùng cảnh chưa chắc gần trùng. Nếu ảnh đen, lỗi hoặc không đủ thông tin, chọn Không thể đánh giá; không đoán. Nhấn vào ảnh để xem kích thước đầy đủ.</p><p><a target="_blank" href="/sources">Nguồn video và giấy phép</a> · <a target="_blank" href="https://huggingface.co/timm/vit_small_patch16_dinov3.lvd1689m/blob/main/LICENSE.md">Giấy phép DINOv3</a></p><form method="post"><input type="hidden" name="token" value="{token}"><h2>1. Xác minh {len(scenes)} cảnh</h2><p>Nếu có chuyển cảnh hoặc nguồn chưa rõ quyền, dừng và sửa dữ liệu trước; không tick cho qua.</p>{scene_html}<h2>2. Kiểm {len(pairs)} cặp</h2>{''.join(blocks)}<section><h2>3. Lưu kết quả</h2><input required name="reviewer" placeholder="Tên người thực sự kiểm quyền"><label><input required type="checkbox" name="rights" value="yes"> Tôi đã kiểm quyền sử dụng tất cả nguồn và điều khoản mô hình, xác nhận sử dụng phù hợp.</label><button type="submit">Lưu và tính kết quả</button></section></form></html>'''

def apply(data,scenes,pairs,token):
    require(data.get('token')==token,'Invalid form token');reviewer=data.get('reviewer','').strip();require(reviewer and data.get('rights')=='yes','Missing rights confirmation or reviewer')
    # Invalid forms must not change existing judgments in memory.
    scene_updates=[dict(r) for r in scenes];pair_updates=[dict(r) for r in pairs]
    for r in scene_updates:
        sid=r['scene_id'];cell=data.get('cell_'+sid,'');require(cell in CELLS+['unknown'] and data.get('scene_'+sid)=='true','Missing scene verification: '+sid);r.update(verified_cell=cell,scene_confirmed='true',notes=data.get('sn_'+sid,''))
    for r in pair_updates:
        pid=r['pair_id'];v=data.get('pair_'+pid,'');require(v in ('true','false','unknown'),'Missing pair: '+pid);r.update(near_duplicate=v,notes=data.get('pn_'+pid,''))
    write('review/scenes.csv',list(scene_updates[0]),scene_updates);write('review/pairs.csv',list(pair_updates[0]),pair_updates)
    scenes[:]=scene_updates;pairs[:]=pair_updates
    finalize(reviewer);evaluate()

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--data-root',type=Path);args=parser.parse_args()
    local=args.data_root.resolve() if args.data_root else R
    require((R/'results/model_run.json').exists(),'Run compare.py compare first')
    scenes=read('review/scenes.csv');pairs=read('review/pairs.csv');paths={r['sample_id']:r['path'] for r in read('image_paths.csv')};token=secrets.token_urlsafe(24)
    allowed=set(paths.values())|{f'data/review/{r["scene_id"]}.jpg' for r in scenes}
    class Handler(BaseHTTPRequestHandler):
        def send(self,body,kind='text/html; charset=utf-8',status=200):
            if isinstance(body,str):body=body.encode('utf-8')
            self.send_response(status);self.send_header('Content-Type',kind);self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
        def do_GET(self):
            p=urllib.parse.unquote(urllib.parse.urlsplit(self.path).path)
            if p=='/':self.send(page(scenes,pairs,paths,token))
            elif p=='/sources':self.send((R/'SOURCES.md').read_bytes(),'text/plain; charset=utf-8')
            elif p=='/report' and (R/'results/REPORT_RESULTS.md').exists():self.send((R/'results/REPORT_RESULTS.md').read_bytes(),'text/plain; charset=utf-8')
            elif p.lstrip('/') in allowed and (local/p.lstrip('/')).is_file():self.send((local/p.lstrip('/')).read_bytes(),'image/jpeg')
            else:self.send('Not found',status=404)
        def do_POST(self):
            try:
                require(self.path=='/','Invalid path');n=int(self.headers.get('Content-Length','0'));require(0<n<200000,'Invalid form size');data={k:v[0] for k,v in urllib.parse.parse_qs(self.rfile.read(n).decode('utf-8'),keep_blank_values=True).items()};apply(data,scenes,pairs,token)
                self.send('<meta charset="utf-8"><h1>Đã lưu kết quả thật</h1><p><a href="/report">Xem kết quả</a>. Mở results/REPORT_RESULTS.md. Điền mã nhóm, đóng góp và hoàn thiện README trước khi nộp. Có thể đóng cửa sổ PowerShell bằng Ctrl+C.</p>')
            except Exception as e:self.send('<meta charset="utf-8"><h1>Chưa hoàn thành</h1><p>'+h(e)+'</p><p>Quay lại trang trước để sửa.</p>',status=400)
    server=ThreadingHTTPServer(('127.0.0.1',0),Handler);url=f'http://127.0.0.1:{server.server_port}/';print('Review:',url,flush=True);webbrowser.open(url)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()
if __name__=='__main__':main()
