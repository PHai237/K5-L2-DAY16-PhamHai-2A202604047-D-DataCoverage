"""Đếm theo 4 mức cho từng ô độ phủ (so sánh trước/sau khi gộp).

  raw       : mỗi frame = 1 (baseline)
  sha       : số file khác nhau theo SHA-256 (loại file giống hệt byte)
  clusters  : số cụm pHash, gom greedy có representative cố định, CHỈ trong cùng
              nguồn/clip (group_id của manifest), ngưỡng Hamming <= PHASH_MAX.
              Đây là ước lượng số trạng thái hình ảnh khác nhau, không phải số cảnh độc lập.
  scenes    : số cảnh đã được người kiểm xác minh (scene_id trong observations)

Đầu ra: results/count_levels.csv, results/clusters.csv
Chạy: python levels.py
"""
import hashlib
from collections import defaultdict

import cv2

from analyze import R, read, write
from compare import PHASH_MAX
from prepare import phash


def build_clusters():
    """Gom cụm pHash trong từng nguồn, theo thứ tự frame; trả về list dòng clusters.csv."""
    paths = {r['sample_id']: R / r['path'] for r in read('image_paths.csv')}
    manifest = {r['sample_id']: r for r in read('data_manifest.csv')}
    obs = {r['sample_id']: r for r in read('evidence/observations.csv')}
    by_source = defaultdict(list)
    for sid, row in manifest.items():
        by_source[row['group_id']].append(sid)

    rows, n = [], 0
    for source in sorted(by_source):
        rep_hash, rep_id = None, None
        for sid in sorted(by_source[source]):  # S01-F000000 < S01-F000003 ...
            data = paths[sid].read_bytes()
            h = phash(cv2.imread(str(paths[sid])))
            dist = 0 if rep_hash is None else int((h != rep_hash).sum())
            if rep_hash is None or dist > PHASH_MAX:
                n += 1
                rep_hash, rep_id, dist = h, sid, 0
            rows.append(dict(
                sample_id=sid, source=source,
                cell_id=obs.get(sid, {}).get('cell_id', 'unknown'),
                scene_id=obs.get(sid, {}).get('scene_id', 'unknown'),
                sha256=hashlib.sha256(data).hexdigest(),
                cluster_id=f'C{n:03d}', representative=rep_id, distance_to_rep=dist,
            ))
    return rows


def threshold_sweep(min_precision=0.95):
    """Dò ngưỡng pHash/DINOv3 trên các cặp đã kiểm bằng mắt (review/pairs.csv, bỏ 'unknown').

    Chọn ngưỡng 'lỏng' nhất vẫn đạt precision >= min_precision (ưu tiên không gộp sai).
    Mẫu cặp nhỏ và phân tầng theo dự đoán, nên đây là hiệu chỉnh nội bộ PoC, không suy rộng.
    """
    pairs = [p for p in read('review/pairs.csv') if p['near_duplicate'] in ('true', 'false')]
    if not pairs:
        return []
    rows = []
    specs = [('pHash', 'phash_distance', [float(t) for t in range(0, 33)], lambda v, t: v <= t, '<='),
             ('DINOv3', 'dino_cosine', [round(0.80 + 0.01 * i, 2) for i in range(20)], lambda v, t: v >= t, '>=')]
    for method, col, grid, pred, op in specs:
        for t in grid:
            tp = sum(1 for p in pairs if pred(float(p[col]), t) and p['near_duplicate'] == 'true')
            fp = sum(1 for p in pairs if pred(float(p[col]), t) and p['near_duplicate'] == 'false')
            fn = sum(1 for p in pairs if not pred(float(p[col]), t) and p['near_duplicate'] == 'true')
            tn = len(pairs) - tp - fp - fn
            prec = tp / (tp + fp) if tp + fp else None
            rows.append(dict(method=method, rule=f'{col} {op} {t:g}', threshold=t, n=len(pairs),
                             tp=tp, fp=fp, fn=fn, tn=tn,
                             precision='' if prec is None else round(prec, 4),
                             recall=round(tp / (tp + fn), 4) if tp + fn else '', recommended=''))
    for method in ('pHash', 'DINOv3'):
        ok = [r for r in rows if r['method'] == method and r['precision'] != '' and r['precision'] >= min_precision]
        if ok:  # lỏng nhất: pHash ngưỡng lớn nhất, DINOv3 ngưỡng nhỏ nhất
            best = max(ok, key=lambda r: r['threshold']) if method == 'pHash' else min(ok, key=lambda r: r['threshold'])
            best['recommended'] = 'yes'
    write('results/threshold_sweep.csv', list(rows[0]), rows)
    for r in rows:
        if r['recommended']:
            print(f"Ngưỡng đề xuất {r['method']}: {r['rule']} -> P={r['tp']}/{r['tp'] + r['fp']}, R={r['tp']}/{r['tp'] + r['fn']} trên {r['n']} cặp")
    return rows


def main():
    threshold_sweep()
    rows = build_clusters()
    quota = {q['cell_id']: int(q['target']) for q in read('evidence/quota.csv')}
    cells = list(quota) + sorted({r['cell_id'] for r in rows} - set(quota))
    out = []
    for c in cells + ['TOTAL']:
        sub = rows if c == 'TOTAL' else [r for r in rows if r['cell_id'] == c]
        t = sum(quota.values()) if c == 'TOTAL' else quota.get(c)
        raw = len(sub)
        sha = len({r['sha256'] for r in sub})
        clu = len({r['cluster_id'] for r in sub})
        sce = len({r['scene_id'] for r in sub} - {'unknown'})
        gap = (lambda n: '' if t is None else max(0, t - n)) if c != 'TOTAL' else (
            lambda n: '')
        out.append(dict(
            cell_id=c, target='' if t is None else t,
            raw_images=raw, unique_sha256=sha, phash_clusters=clu, verified_scenes=sce,
            redundancy_raw_to_clusters='' if not raw else round(1 - clu / raw, 3),
            gap_by_raw=gap(raw), gap_by_clusters=gap(clu), gap_by_scenes=gap(sce),
        ))
    if out and out[-1]['cell_id'] == 'TOTAL':  # tổng thiếu = cộng các ô có quota
        for k in ('gap_by_raw', 'gap_by_clusters', 'gap_by_scenes'):
            out[-1][k] = sum(r[k] for r in out[:-1] if r['cell_id'] in quota)
    write('results/clusters.csv', list(rows[0]), rows)
    write('results/count_levels.csv', list(out[0]), out)
    print(f"pHash threshold <= {PHASH_MAX}; clusters only within same source clip")
    for r in out:
        print(r)
    return out


if __name__ == '__main__':
    main()
