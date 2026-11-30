"""Tool duyệt lại nhãn (chạy local, không upload ảnh).

    python rereview.py            # mở trình duyệt tại http://127.0.0.1:<port>/

- Duyệt lại ô của từng cảnh (xem đủ 15 frame) và nhãn gần trùng của từng cặp.
- Mặc định duyệt mù: không hiện nhãn cũ, không hiện điểm pHash/DINOv3.
- Hỗ trợ: nháy A/B, ảnh hiệu |A-B|, phím tắt.
- Khi lưu: sao lưu review/*.csv vào archive/review_backup_<thời gian>/, ghi log thay đổi
  review/rereview_log.csv, rồi tính lại evidence/, results/ (analyze, evaluate, levels).
  Không sửa data_manifest.csv (quyền dữ liệu giữ nguyên).
"""
import csv
import html
import json
import secrets
import shutil
import urllib.parse
import webbrowser
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from analyze import R, read, write, require, main as analyze_main
from prepare import CELLS
from compare import evaluate
import levels

LABELS = {'ngay_do_thi': 'Ngày / đô thị', 'ngay_cao_toc': 'Ngày / cao tốc',
          'dem_do_thi': 'Đêm / đô thị', 'dem_cao_toc': 'Đêm / cao tốc', 'unknown': 'Không rõ'}
PAIR_VALUES = ('true', 'false', 'unknown')


def load_state():
    scenes = read('review/scenes.csv')
    pairs = read('review/pairs.csv')
    paths = {r['sample_id']: r['path'] for r in read('image_paths.csv')}
    manifest = read('data_manifest.csv')
    quality = {}
    if (R / 'results/image_quality.csv').exists():
        quality = {r['sample_id']: r['flag'] for r in read('results/image_quality.csv')}
    frames = {}
    for r in manifest:
        frames.setdefault(r['group_id'], []).append(r['sample_id'])
    return scenes, pairs, paths, {k: sorted(v) for k, v in frames.items()}, quality


def client_payload(scenes, pairs, paths, frames, quality):
    """Chỉ gửi những gì người kiểm cần thấy; không gửi điểm/dự đoán của thuật toán."""
    return {
        'cells': [[c, LABELS[c]] for c in CELLS + ['unknown']],
        'scenes': [dict(id=s['scene_id'], proposed=s['proposed_cell'],
                        old_cell=s['verified_cell'], old_notes=s['notes'],
                        frames=[[f, paths[f], quality.get(f, '')] for f in frames.get(s['scene_id'], [])])
                   for s in scenes],
        'pairs': [dict(id=p['pair_id'], a=p['left_id'], b=p['right_id'],
                       pa=paths[p['left_id']], pb=paths[p['right_id']],
                       qa=quality.get(p['left_id'], ''), qb=quality.get(p['right_id'], ''),
                       old=p['near_duplicate'], old_notes=p['notes'])
                  for p in pairs],
    }


def recompute(scenes, pairs):
    """Tương đương phần tính toán của prepare.finalize + compare.evaluate, nhưng không đụng manifest."""
    by_scene = {s['scene_id']: s for s in scenes}
    manifest = read('data_manifest.csv')
    write('evidence/observations.csv', ['sample_id', 'cell_id', 'scene_id'],
          [dict(sample_id=m['sample_id'], cell_id=by_scene[m['group_id']]['verified_cell'],
                scene_id=m['group_id']) for m in manifest])
    write('evidence/pairs.csv', ['left_id', 'right_id', 'grouped', 'near_duplicate', 'reference'],
          [dict(left_id=p['left_id'], right_id=p['right_id'], grouped=p['grouped'],
                near_duplicate=p['near_duplicate'], reference=f"review/pairs.csv#{p['pair_id']}")
           for p in pairs if p['near_duplicate'] in ('true', 'false')])
    analyze_main()
    evaluate()
    levels.main()
    return {
        'coverage': read('results/count_levels.csv'),
        'methods': read('results/method_comparison.csv'),
        'errors': read('results/error_cases.csv'),
    }


def save(body, token):
    require(body.get('token') == token, 'Token không hợp lệ, tải lại trang.')
    reviewer = str(body.get('reviewer', '')).strip()
    require(reviewer, 'Nhập tên người duyệt.')
    scenes = read('review/scenes.csv')
    pairs = read('review/pairs.csv')
    sc_in, pr_in = body.get('scenes', {}), body.get('pairs', {})
    log, now = [], datetime.now().isoformat(timespec='seconds')

    for s in scenes:
        v = sc_in.get(s['scene_id']) or {}
        cell, ok = v.get('cell', ''), v.get('confirmed') is True
        require(cell in CELLS + ['unknown'], f"Chưa chọn ô cho cảnh {s['scene_id']}")
        require(ok, f"Chưa xác nhận cảnh {s['scene_id']} không có chuyển cảnh")
        notes = str(v.get('notes', '')).strip()
        if cell != s['verified_cell'] or notes != s['notes']:
            log.append(dict(time=now, reviewer=reviewer, kind='scene', item_id=s['scene_id'],
                            old_value=s['verified_cell'], new_value=cell, old_notes=s['notes'], new_notes=notes))
        s.update(verified_cell=cell, scene_confirmed='true', notes=notes)

    for p in pairs:
        v = pr_in.get(p['pair_id']) or {}
        lab = v.get('label', '')
        require(lab in PAIR_VALUES, f"Chưa gán nhãn cặp {p['pair_id']}")
        notes = str(v.get('notes', '')).strip()
        if lab != p['near_duplicate'] or notes != p['notes']:
            log.append(dict(time=now, reviewer=reviewer, kind='pair', item_id=p['pair_id'],
                            old_value=p['near_duplicate'], new_value=lab, old_notes=p['notes'], new_notes=notes))
        p.update(near_duplicate=lab, notes=notes)

    backup = R / 'archive' / f"review_backup_{datetime.now():%Y%m%d_%H%M%S}"
    backup.mkdir(parents=True, exist_ok=True)
    for name in ('scenes.csv', 'pairs.csv'):
        shutil.copy2(R / 'review' / name, backup / name)
    write('review/scenes.csv', list(scenes[0]), scenes)
    write('review/pairs.csv', list(pairs[0]), pairs)

    log_path = R / 'review/rereview_log.csv'
    fields = ['time', 'reviewer', 'kind', 'item_id', 'old_value', 'new_value', 'old_notes', 'new_notes']
    new_file = not log_path.exists()
    with log_path.open('a', encoding='utf-8-sig' if new_file else 'utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator='\n')
        if new_file:
            w.writeheader()
        w.writerows(log)

    result = recompute(scenes, pairs)
    result.update(changes=log, backup=str(backup.relative_to(R)))
    return result


PAGE = r"""<!doctype html>
<html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Duyệt lại nhãn</title>
<style>
:root{--bg:#f3f5f7;--card:#fff;--ink:#17212b;--mut:#5d6b78;--line:#d9dee3;--acc:#176353;--acc2:#e7f2ef;--warn:#9a5b00;--warnbg:#fff4e0;--bad:#a12a2a}
*{box-sizing:border-box}body{margin:0;font:15px/1.45 system-ui,-apple-system,Segoe UI,sans-serif;background:var(--bg);color:var(--ink)}
header{position:sticky;top:0;z-index:5;background:var(--card);border-bottom:1px solid var(--line);padding:10px 16px;display:flex;gap:12px;align-items:center;flex-wrap:wrap}
header h1{font-size:17px;margin:0 8px 0 0}
.tabs button,.btn{border:1px solid var(--line);background:var(--card);padding:7px 12px;border-radius:7px;font:inherit;cursor:pointer;color:var(--ink)}
.tabs button.on{background:var(--acc);border-color:var(--acc);color:#fff}
.btn.pri{background:var(--acc);border-color:var(--acc);color:#fff}
.prog{color:var(--mut);font-variant-numeric:tabular-nums}
.sp{flex:1}
main{max-width:1180px;margin:0 auto;padding:16px}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px 16px;margin:0 0 14px}
.help{color:var(--mut);font-size:14px}
.grid15{display:grid;grid-template-columns:repeat(5,1fr);gap:6px}
.grid15 figure{margin:0}.grid15 img{width:100%;display:block;border-radius:4px;cursor:zoom-in}
.grid15 figcaption{font-size:11px;color:var(--mut)}
.flag{color:var(--warn);background:var(--warnbg);border-radius:4px;padding:0 4px;font-size:11px}
.row{display:flex;gap:10px;flex-wrap:wrap;align-items:center;margin-top:10px}
select,input[type=text]{font:inherit;padding:7px 9px;border:1px solid var(--line);border-radius:7px;background:#fff;color:var(--ink)}
input.note{flex:1;min-width:220px}
.chip{display:inline-block;font-size:12px;padding:1px 7px;border-radius:99px;background:var(--acc2);color:var(--acc)}
.chip.chg{background:var(--warnbg);color:var(--warn)}
.pairnav{display:flex;gap:6px;flex-wrap:wrap;margin-bottom:12px}
.pairnav button{min-width:46px;border:1px solid var(--line);background:var(--card);border-radius:6px;padding:4px 6px;font:12px system-ui;cursor:pointer}
.pairnav button.done{background:var(--acc2);border-color:#b9d8d0}
.pairnav button.cur{outline:2px solid var(--acc)}
.view{display:grid;grid-template-columns:1fr 1fr;gap:8px}
.view img,.view canvas{width:100%;display:block;border-radius:6px;background:#000}
.view.single{grid-template-columns:1fr}
.lbl{font-size:13px;color:var(--mut);margin:2px 0}
.choice label{display:inline-flex;gap:6px;align-items:center;border:1px solid var(--line);border-radius:8px;padding:8px 12px;cursor:pointer;margin-right:6px}
.choice input:checked+span{font-weight:600}
.choice label:has(input:checked){border-color:var(--acc);background:var(--acc2)}
kbd{font:12px ui-monospace,monospace;border:1px solid var(--line);border-bottom-width:2px;border-radius:4px;padding:0 4px;background:#fafafa}
table{border-collapse:collapse;width:100%;font-size:14px}th,td{border-bottom:1px solid var(--line);padding:6px 8px;text-align:right}th:first-child,td:first-child{text-align:left}
.err{color:var(--bad)}
#zoom{position:fixed;inset:0;background:rgba(0,0,0,.85);display:none;align-items:center;justify-content:center;z-index:10;cursor:zoom-out}
#zoom img{max-width:96vw;max-height:94vh}
@media (max-width:720px){.grid15{grid-template-columns:repeat(3,1fr)}.view{grid-template-columns:1fr}}
</style></head><body>
<header>
  <h1>Duyệt lại nhãn · Đề D</h1>
  <div class="tabs"><button id="tS" class="on">1. Cảnh</button> <button id="tP">2. Cặp ảnh</button> <button id="tR">3. Lưu &amp; kết quả</button></div>
  <span class="prog" id="prog"></span><span class="sp"></span>
  <label class="help"><input type="checkbox" id="showOld"> Hiện nhãn cũ (tắt = duyệt mù)</label>
</header>
<main>
<section id="vS"></section>
<section id="vP" hidden></section>
<section id="vR" hidden></section>
</main>
<div id="zoom"><img alt=""></div>
<script>
const S = __STATE__; const TOKEN = "__TOKEN__";
const KEY = 'rereview-draft-v1';
let draft = {scenes:{}, pairs:{}, reviewer:''};
try { const d = JSON.parse(localStorage.getItem(KEY)||'null'); if (d) draft = d; } catch(e) {}
const persist = () => { try { localStorage.setItem(KEY, JSON.stringify(draft)); } catch(e) {} updateProg(); };
const $ = s => document.querySelector(s);
const esc = s => String(s??'').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const cellName = c => (S.cells.find(x=>x[0]===c)||[c,c])[1];
const pairName = v => ({true:'Gần trùng', false:'Không gần trùng', unknown:'Không thể đánh giá'})[v] || '—';
const flagTxt = f => f && !f.startsWith('ok') ? '<span class="flag">ảnh tối</span>' : '';
let pi = 0, mode = 'side', flickT = null;

function updateProg(){
  const ds = S.scenes.filter(s => (draft.scenes[s.id]||{}).cell && (draft.scenes[s.id]||{}).confirmed).length;
  const dp = S.pairs.filter(p => (draft.pairs[p.id]||{}).label).length;
  $('#prog').textContent = `Cảnh ${ds}/${S.scenes.length} · Cặp ${dp}/${S.pairs.length}`;
}
function tab(t){
  for (const k of ['S','P','R']) { $('#v'+k).hidden = k!==t; $('#t'+k).classList.toggle('on', k===t); }
  if (t==='P') renderPair(); if (t==='R') renderSave(); stopFlick();
}
$('#tS').onclick=()=>tab('S'); $('#tP').onclick=()=>tab('P'); $('#tR').onclick=()=>tab('R');
$('#showOld').onchange=()=>{ renderScenes(); renderPair(); };

function renderScenes(){
  const old = $('#showOld').checked;
  $('#vS').innerHTML = `<div class="card help">Xem đủ 15 frame của mỗi cảnh rồi chọn ô <b>ánh sáng × loại đường</b>. Đô thị = phố, nhà cửa, giao lộ, người đi bộ. Cao tốc = đường nhiều làn tách biệt, không có nhà sát đường. Tốc độ xe <b>không</b> quyết định loại đường. Chọn “Không rõ” nếu không đủ thông tin. Bấm ảnh để phóng to.</div>` +
  S.scenes.map(s => {
    const d = draft.scenes[s.id] || {};
    const opts = S.cells.map(([c,n]) => `<option value="${c}" ${d.cell===c?'selected':''}>${esc(n)}</option>`).join('');
    const chg = old && d.cell && d.cell!==s.old_cell ? ' <span class="chip chg">khác nhãn cũ</span>' : '';
    return `<div class="card"><div class="row" style="margin:0 0 8px"><b>${esc(s.id)}</b>
      <span class="help">Gợi ý theo tên nguồn: ${esc(cellName(s.proposed))}</span>
      ${old?`<span class="chip">Nhãn cũ: ${esc(cellName(s.old_cell))}${s.old_notes?' · '+esc(s.old_notes):''}</span>`:''}${chg}</div>
      <div class="grid15">${s.frames.map(([f,p,q])=>`<figure><img loading="lazy" src="/${esc(p)}" alt="${esc(f)}"><figcaption>${esc(f.split('-')[1])} ${flagTxt(q)}</figcaption></figure>`).join('')}</div>
      <div class="row"><select data-s="${esc(s.id)}" data-k="cell"><option value="">— Chọn ô —</option>${opts}</select>
      <label><input type="checkbox" data-s="${esc(s.id)}" data-k="confirmed" ${d.confirmed?'checked':''}> Cả 15 frame cùng một cảnh, không chuyển cảnh</label>
      <input type="text" class="note" data-s="${esc(s.id)}" data-k="notes" placeholder="Ghi chú: lý do chọn ô" value="${esc(d.notes??'')}"></div></div>`;
  }).join('');
  $('#vS').querySelectorAll('[data-s]').forEach(el => el.addEventListener(el.type==='text'?'input':'change', () => {
    const s = el.dataset.s, k = el.dataset.k; draft.scenes[s] = draft.scenes[s] || {};
    draft.scenes[s][k] = el.type==='checkbox' ? el.checked : el.value; persist();
    if (k==='cell') renderScenes();
  }));
}

function stopFlick(){ if (flickT) { clearInterval(flickT); flickT = null; } }
function renderPair(){
  stopFlick();
  const p = S.pairs[pi], d = draft.pairs[p.id] || {}, old = $('#showOld').checked;
  const nav = S.pairs.map((q,i)=>`<button data-i="${i}" class="${(draft.pairs[q.id]||{}).label?'done':''} ${i===pi?'cur':''}">${esc(q.id)}</button>`).join('');
  const choice = ['true','false','unknown'].map((v,i)=>`<label><input type="radio" name="lab" value="${v}" ${d.label===v?'checked':''}><span>${i+1}. ${pairName(v)}</span></label>`).join('');
  const chg = old && d.label && d.label!==p.old ? ' <span class="chip chg">khác nhãn cũ</span>' : '';
  $('#vP').innerHTML = `<div class="card help"><b>Gần trùng</b> = cùng bố cục, cùng góc máy, nội dung gần như giống hệt, chỉ khác chi tiết nhỏ (xe dịch vài mét, đèn nhấp nháy). Hai ảnh khác clip vẫn có thể gần trùng nếu nhìn gần như giống nhau. Chọn <b>Không thể đánh giá</b> khi ảnh đen, hỏng hoặc không đủ thông tin; không đoán bừa.
   Phím tắt: <kbd>1</kbd><kbd>2</kbd><kbd>3</kbd> gán nhãn · <kbd>←</kbd><kbd>→</kbd> chuyển cặp · <kbd>F</kbd> nháy A/B · <kbd>D</kbd> ảnh hiệu · <kbd>S</kbd> cạnh nhau.</div>
   <div class="pairnav">${nav}</div>
   <div class="card"><div class="row" style="margin:0 0 8px"><b>${esc(p.id)}</b><span class="help">A = ${esc(p.a)} ${flagTxt(p.qa)} · B = ${esc(p.b)} ${flagTxt(p.qb)}</span>
     ${old?`<span class="chip">Nhãn cũ: ${pairName(p.old)}${p.old_notes?' · '+esc(p.old_notes):''}</span>`:''}${chg}
     <span class="sp"></span><button class="btn ${mode==='side'?'pri':''}" data-m="side">Cạnh nhau</button><button class="btn ${mode==='flick'?'pri':''}" data-m="flick">Nháy A/B</button><button class="btn ${mode==='diff'?'pri':''}" data-m="diff">Ảnh hiệu</button></div>
     <div id="pv"></div>
     <div class="row choice">${choice}</div>
     <div class="row"><input type="text" class="note" id="pnote" placeholder="Ghi chú: thay đổi gì giữa A và B, lý do" value="${esc(d.notes??'')}">
     <button class="btn" id="prev">← Trước</button><button class="btn pri" id="next">Sau →</button></div></div>`;
  const pv = $('#pv');
  if (mode==='side') {
    pv.className='view'; pv.innerHTML = `<div><div class="lbl">A · ${esc(p.a)}</div><img src="/${esc(p.pa)}" alt="A"></div><div><div class="lbl">B · ${esc(p.b)}</div><img src="/${esc(p.pb)}" alt="B"></div>`;
  } else if (mode==='flick') {
    pv.className='view single'; pv.innerHTML = `<div class="lbl" id="fl">A · ${esc(p.a)}</div><img id="fi" src="/${esc(p.pa)}" alt="">`;
    let on = false; new Image().src = '/'+p.pb;
    flickT = setInterval(() => { on = !on; $('#fi').src = '/'+(on?p.pb:p.pa); $('#fl').textContent = (on?'B · '+p.b:'A · '+p.a); }, 600);
  } else {
    pv.className='view single'; pv.innerHTML = `<div class="lbl">|A − B| (khuếch đại ×3; vùng sáng = khác nhau). Kích thước khác nhau sẽ được co về cùng cỡ.</div><canvas id="cv"></canvas>`;
    diff(p.pa, p.pb, $('#cv'));
  }
  pv.querySelectorAll('img').forEach(im => im.addEventListener('click', () => zoom(im.src)));
  $('#vP').querySelectorAll('.pairnav button').forEach(b => b.onclick = () => { pi = +b.dataset.i; renderPair(); });
  $('#vP').querySelectorAll('[data-m]').forEach(b => b.onclick = () => { mode = b.dataset.m; renderPair(); });
  $('#vP').querySelectorAll('input[name=lab]').forEach(r => r.onchange = () => setLabel(r.value));
  $('#pnote').oninput = e => { draft.pairs[p.id] = {...(draft.pairs[p.id]||{}), notes: e.target.value}; persist(); };
  $('#prev').onclick = () => go(-1); $('#next').onclick = () => go(1);
}
function setLabel(v){ const p = S.pairs[pi]; draft.pairs[p.id] = {...(draft.pairs[p.id]||{}), label: v}; persist(); renderPair(); }
function go(k){ pi = Math.max(0, Math.min(S.pairs.length-1, pi+k)); renderPair(); }
function load(src){ return new Promise((ok,no)=>{ const i=new Image(); i.onload=()=>ok(i); i.onerror=no; i.src='/'+src; }); }
async function diff(a, b, cv){
  const [A,B] = await Promise.all([load(a), load(b)]);
  const w = Math.min(A.naturalWidth, B.naturalWidth), h = Math.min(A.naturalHeight, B.naturalHeight);
  cv.width = w; cv.height = h; const x = cv.getContext('2d');
  x.drawImage(A,0,0,w,h); const da = x.getImageData(0,0,w,h);
  x.drawImage(B,0,0,w,h); const db = x.getImageData(0,0,w,h);
  for (let i=0;i<da.data.length;i+=4) for (let c=0;c<3;c++) da.data[i+c] = Math.min(255, 3*Math.abs(da.data[i+c]-db.data[i+c]));
  x.putImageData(da,0,0);
}
function zoom(src){ const z=$('#zoom'); z.querySelector('img').src=src; z.style.display='flex'; }
$('#zoom').onclick = () => $('#zoom').style.display='none';
document.addEventListener('keydown', e => {
  if ($('#vP').hidden || e.target.tagName==='INPUT' && e.target.type==='text') return;
  if (e.key==='1') setLabel('true'); else if (e.key==='2') setLabel('false'); else if (e.key==='3') setLabel('unknown');
  else if (e.key==='ArrowRight') go(1); else if (e.key==='ArrowLeft') go(-1);
  else if (e.key==='f'||e.key==='F') { mode='flick'; renderPair(); } else if (e.key==='d'||e.key==='D') { mode='diff'; renderPair(); } else if (e.key==='s'||e.key==='S') { mode='side'; renderPair(); }
});

function renderSave(res, err){
  const miss = [...S.scenes.filter(s=>!((draft.scenes[s.id]||{}).cell && (draft.scenes[s.id]||{}).confirmed)).map(s=>s.id),
                ...S.pairs.filter(p=>!(draft.pairs[p.id]||{}).label).map(p=>p.id)];
  const changes = [...S.scenes.filter(s=>(draft.scenes[s.id]||{}).cell && draft.scenes[s.id].cell!==s.old_cell).map(s=>`${s.id}: ${cellName(s.old_cell)} → ${cellName(draft.scenes[s.id].cell)}`),
                   ...S.pairs.filter(p=>(draft.pairs[p.id]||{}).label && draft.pairs[p.id].label!==p.old).map(p=>`${p.id}: ${pairName(p.old)} → ${pairName(draft.pairs[p.id].label)}`)];
  let h = `<div class="card"><h3 style="margin-top:0">Lưu nhãn và tính lại kết quả</h3>
    <p class="help">Khi lưu, nhãn cũ được sao lưu vào <code>archive/</code>, thay đổi được ghi vào <code>review/rereview_log.csv</code>, sau đó tính lại <code>evidence/</code> và <code>results/</code>. Bản nháp được giữ trong trình duyệt nếu bạn đóng trang.</p>
    ${miss.length?`<p class="err">Còn thiếu ${miss.length} mục: ${esc(miss.join(', '))}</p>`:'<p>Đã duyệt đủ tất cả mục.</p>'}
    <p><b>So với nhãn cũ: ${changes.length} thay đổi</b>${changes.length?'<br>'+changes.map(esc).join('<br>'):''}</p>
    <div class="row"><input type="text" id="who" placeholder="Tên người duyệt" value="${esc(draft.reviewer)}"><button class="btn pri" id="save" ${miss.length?'disabled':''}>Lưu và tính lại</button>
    <button class="btn" id="clr">Xoá bản nháp</button></div>${err?`<p class="err">${esc(err)}</p>`:''}</div>`;
  if (res) {
    const tbl = (rows, cols, head) => `<table><tr>${head.map(x=>`<th>${x}</th>`).join('')}</tr>${rows.map(r=>`<tr>${cols.map(c=>`<td>${esc(r[c]??'')}</td>`).join('')}</tr>`).join('')}</table>`;
    h += `<div class="card"><h3 style="margin-top:0">Độ phủ theo 4 mức đếm</h3>${tbl(res.coverage,['cell_id','target','raw_images','unique_sha256','phash_clusters','verified_scenes','gap_by_raw','gap_by_clusters','gap_by_scenes'],['Ô','Quota','Ảnh thô','SHA-256','Cụm pHash','Cảnh xác minh','Thiếu (ảnh)','Thiếu (cụm)','Thiếu (cảnh)'])}</div>
      <div class="card"><h3 style="margin-top:0">So sánh phương pháp trên cặp đã duyệt</h3>${tbl(res.methods,['method','n','tp','fp','fn','tn','precision','recall','f1'],['Phương pháp','n','TP','FP','FN','TN','Precision','Recall','F1'])}</div>
      <div class="card"><h3 style="margin-top:0">Ca sai / bất đồng (${res.errors.length})</h3>${tbl(res.errors,['pair_id','left_id','right_id','phash_distance','dino_cosine','phash_pred','dino_pred','grouped','near_duplicate','notes'],['Cặp','A','B','pHash dist','DINO cos','pHash','DINOv3','Cùng cảnh','Người duyệt','Ghi chú'])}
      <p class="help">Sao lưu: ${esc(res.backup)} · ${res.changes.length} thay đổi đã ghi log.</p></div>`;
  }
  $('#vR').innerHTML = h;
  $('#who').oninput = e => { draft.reviewer = e.target.value; persist(); };
  $('#clr').onclick = () => { if (confirm('Xoá toàn bộ bản nháp trong trình duyệt?')) { draft = {scenes:{},pairs:{},reviewer:''}; persist(); renderScenes(); renderSave(); } };
  const sb = $('#save'); if (sb) sb.onclick = async () => {
    sb.disabled = true; sb.textContent = 'Đang tính…';
    try {
      const r = await fetch('/api/save', {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({token:TOKEN, ...draft})});
      const j = await r.json(); if (!r.ok) throw new Error(j.error||r.statusText);
      S.scenes.forEach(s => { s.old_cell = draft.scenes[s.id].cell; s.old_notes = draft.scenes[s.id].notes||''; });
      S.pairs.forEach(p => { p.old = draft.pairs[p.id].label; p.old_notes = draft.pairs[p.id].notes||''; });
      renderSave(j);
    } catch(e) { renderSave(null, 'Lỗi: '+e.message); }
  };
}
renderScenes(); updateProg();
</script></body></html>"""


def main():
    require((R / 'review/scenes.csv').exists() and (R / 'review/pairs.csv').exists(), 'Thiếu review/scenes.csv hoặc review/pairs.csv')
    scenes, pairs, paths, frames, quality = load_state()
    missing = [p for p in paths.values() if not (R / p).is_file()]
    require(not missing, f'Thiếu {len(missing)} ảnh trong data/frames (giải nén data.zip hoặc chạy prepare.py). Ví dụ: {missing[:2]}')
    token = secrets.token_urlsafe(24)
    allowed = set(paths.values())
    page = PAGE.replace('__STATE__', json.dumps(client_payload(scenes, pairs, paths, frames, quality), ensure_ascii=False).replace('</', '<\\/')).replace('__TOKEN__', token)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def send(self, body, kind='text/html; charset=utf-8', status=200):
            if isinstance(body, str):
                body = body.encode('utf-8')
            self.send_response(status)
            self.send_header('Content-Type', kind)
            self.send_header('Content-Length', str(len(body)))
            self.send_header('Cache-Control', 'no-store')
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            p = urllib.parse.unquote(urllib.parse.urlsplit(self.path).path).lstrip('/')
            if p == '':
                self.send(page)
            elif p in allowed:
                self.send((R / p).read_bytes(), 'image/jpeg')
            else:
                self.send('Not found', status=404)

        def do_POST(self):
            try:
                require(self.path == '/api/save', 'Sai đường dẫn')
                n = int(self.headers.get('Content-Length', '0'))
                require(0 < n < 500_000, 'Dữ liệu gửi lên không hợp lệ')
                result = save(json.loads(self.rfile.read(n).decode('utf-8')), token)
                print(f"Đã lưu: {len(result['changes'])} thay đổi; sao lưu ở {result['backup']}", flush=True)
                self.send(json.dumps(result, ensure_ascii=False), 'application/json; charset=utf-8')
            except Exception as e:
                self.send(json.dumps({'error': str(e)}, ensure_ascii=False), 'application/json; charset=utf-8', 400)

    server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    url = f'http://127.0.0.1:{server.server_port}/'
    print('Mở tool duyệt lại:', url, '(Ctrl+C để dừng)', flush=True)
    webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == '__main__':
    main()
