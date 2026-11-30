# Bổ sung vòng 2: thu bù cảnh độc lập (Phạm Văn Dương, 2A202603332)

Thư mục này là **phần bổ sung** của thành viên nhóm, không thay thế bản nộp chính. Báo cáo chính thức, số liệu 6 clip và trạng thái `completed` nằm ở [README.md](../../README.md) gốc của nhánh `main`. Thư mục này không sửa file nào của `main`, và cũng không chứa ảnh, video, ZIP hay embedding, đúng theo `.gitignore` của nhóm.

**Câu hỏi:** sau khi bản chính chỉ ra mức thiếu **7 lượt cảnh** trong các ô, liệu thu bù có chủ đích bằng cảnh độc lập có lấp được lỗ hổng không, và đơn vị đếm ảnh có còn che thiếu hụt không?

**Kết quả:** sau khi thêm 6 clip, tổng lượt cảnh thiếu giảm từ **7 xuống 2**. Đếm theo ảnh vẫn báo **thiếu 0** ở cả 4 ô, nghĩa là cách đếm ảnh tiếp tục che mất 2 lượt cảnh còn thiếu ở hai ô ban đêm.

## Dữ liệu thêm

Sáu video Wikimedia Commons; tác giả, giấy phép và link nằm trong [SOURCES_vong2.md](SOURCES_vong2.md). Cách trích frame giống hệt bản chính: 15 frame, chỉ số 0, 3, …, 42, cạnh dài tối đa 960 px, JPEG Q92. Pool vòng 2 gồm **12 cảnh, 180 ảnh**.

| ID | Clip | Giấy phép | Ô sau review |
|---|---|---|---|
| S07 | Ayalon Freeway (Tel Aviv) | CC BY-SA 3.0 | ngay_cao_toc |
| S08 | Kiirtee Autobahn | CC0 1.0 | ngay_cao_toc |
| S09 | E18 nord for Ramsum (Na Uy) | CC BY-SA 4.0 | ngay_cao_toc |
| S10 | Link road, Cuttack (Ấn Độ), giao thông hỗn hợp nhiều xe máy | CC BY-SA 3.0 | ngay_do_thi |
| S11 | Praha, ulice Legerova | CC BY-SA 3.0 | ngay_do_thi |
| S12 | Cars driving at night | CC BY 3.0 | dem_cao_toc |

**Cách chọn.** Duyệt danh mục Commons `Videos of road traffic` và tìm theo từ khóa, sau đó xem trước frame 0 và frame 42 của từng ứng viên (đúng đoạn sẽ được trích). Các ứng viên bị loại:
- *Alaskan Way Viaduct timelapse*: camera đặt trên xe, cảnh đổi trong vòng 42 frame.
- *City at night*: mất nét hoàn toàn.
- *Berbera-cityscape-evening*: quay lúc chạng vạng, không rõ ngày hay đêm.
- *E18-Lysaker (02)*: ghi Public domain nhưng không có URL giấy phép.

Không tìm được clip đêm đô thị hay đêm cao tốc nào khác đạt yêu cầu.

**Quyền sử dụng.** Mục đích: phân tích giáo dục, chạy local, `share_allowed=no`. Người kiểm quyền vòng 2 là Phạm Văn Dương (2026-11-30), xem [data_manifest_vong2.csv](data_manifest_vong2.csv). Mô hình DINOv3 dùng theo DINOv3 License, giống bản chính.

## Độ phủ

Phần chênh lệch nhãn S04:
- Trong review vòng 2, S04 được gán `ngay_do_thi`.
- Bản chính, theo audit của nhóm trưởng, chốt S04 là `ngay_cao_toc` ("không có nhà phố; xe chạy chậm không làm thành đô thị").
- Bảng dưới **dùng nhãn của bản chính** để thống nhất với nhóm ([results/coverage_theo_main.csv](results/coverage_theo_main.csv)). Bảng theo nhãn review gốc nằm ở [results/coverage.csv](results/coverage.csv).
- Tổng lượt thiếu bằng **2 trong cả hai cách gán**, nên kết luận không phụ thuộc vào S04.

| Ô | Mục tiêu cảnh | Ảnh | Cảnh đã xác minh | Thiếu nếu đếm ảnh | Thiếu nếu đếm cảnh |
|---|---:|---:|---:|---:|---:|
| ngay_do_thi | 3 | 45 | 3 (S02, S10, S11) | 0 | 0 |
| ngay_cao_toc | 3 | 60 | 4 (S04, S07, S08, S09) | 0 | 0 |
| dem_do_thi | 3 | 30 | 2 (S01, S03) | 0 | **1** |
| dem_cao_toc | 3 | 30 | 2 (S05, S12) | 0 | **1** |

Ngoài ma trận còn 15 ảnh / 1 cảnh S06 ở ô `unknown`, giống bản chính.

| | Thiếu nếu đếm ảnh | Thiếu nếu đếm cảnh |
|---|---:|---:|
| Bản chính (6 clip) | 0 | 7 |
| Vòng 2 (12 clip) | 0 | 2 |

## Thử nghiệm phụ: 24 cặp mới

Phương pháp giữ nguyên như bản chính: pHash Hamming ≤ 8, DINOv3 cosine ≥ 0,95, tối đa 6 cặp mỗi tầng, seed 16. Lần này chọn trên **16.110 cặp** của pool 180 ảnh, nên đây là **mẫu 24 cặp khác** với mẫu của bản chính; không so sánh trực tiếp các tỷ lệ giữa hai mẫu. Kết quả: 24/24 cặp có nhãn ([review/pairs.csv](review/pairs.csv)).

| Phương pháp | TP | FP | FN | TN | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---|---|---:|
| pHash | 5 | 7 | 6 | 6 | 5/12 = 0,4167 | 5/11 = 0,4545 | 0,4348 |
| DINOv3 | 11 | 1 | 0 | 12 | 11/12 = 0,9167 | 11/11 = 1,0000 | 0,9565 |
| Scene metadata | 11 | 7 | 0 | 6 | 11/18 = 0,6111 | 11/11 = 1,0000 | 0,7586 |

Không suy rộng các tỷ lệ này ra toàn bộ pool, vì mẫu được chọn phân tầng theo dự đoán.

## Ca sai

- **Frame tối đánh lừa pHash** (P11, P12, P16, P21, P23 đều chứa `S03-F000021`; thêm P18). Chín frame đầu của S03 có độ sáng trung bình 0–4,6/255 ([results/image_quality.csv](results/image_quality.csv)). Ảnh gần như đồng màu cho ra mã băm gần giống nhau (Hamming 2–6), nên pHash báo trùng. Người kiểm thấy một bên đen, bên kia là phố đêm, nên kết luận không gần trùng. DINOv3 xử lý đúng (cosine 0,92–0,94). Người kiểm chủ động chọn "không gần trùng" thay vì "không thể đánh giá". Nếu loại 5 cặp chứa frame đen, pHash đạt 5/2/6/6 trên 19 cặp (precision 5/7). Hướng sửa: lọc các frame bị gắn cờ `inspect_dark` trước khi trích.
- **DINOv3 và pHash cùng bỏ qua một xe mới (P15, S08).** Cosine 0,996, Hamming 4, nhưng người kiểm ghi "có xe mới xuất hiện ở S08-F000030". Đặc trưng toàn ảnh không nhạy với một vật thể nhỏ xuất hiện trên nền cố định. Hướng sửa: so sánh ở mức patch, hoặc dựa trên số lượng và vị trí xe từ detector.
- **pHash bỏ sót khi xe di chuyển** (P01, P03–P06, P24): Hamming 10–22 dù cùng góc máy; DINOv3 bắt được cả 6 cặp.

## Kế hoạch thu bù tiếp

| Ô | Thiếu | Đề xuất |
|---|---:|---|
| dem_do_thi | 1 cảnh | Thêm 1 clip phố đêm ở địa điểm khác S01 và S03, ưu tiên đô thị Việt Nam. Nếu tự quay: xin phép, làm mờ biển số và mặt người. |
| dem_cao_toc | 1 cảnh | Thêm 1 clip cao tốc đêm khác S05 và S12. |
| unknown (S06) | – | Xác minh lại bằng đoạn sáng hơn của clip, hoặc thay bằng clip đêm rõ hơn. |

## Chạy lại

Làm trong **một thư mục local riêng**, không làm trong workspace của bản chính, vì `prepare.py prepare` sẽ chặn khi đã có review:

```powershell
git apply contrib/PhamVanDuong_vong2/prepare_vong2.patch   # thêm S07–S12 và hỗ trợ CC0
.\.venv\Scripts\python.exe prepare.py prepare
.\.venv\Scripts\python.exe compare.py compare
.\.venv\Scripts\python.exe review.py
```

Môi trường: Python 3.12.10, torch 2.15.0+cpu, timm 1.0.31 ([results/model_run.json](results/model_run.json)).
- Kiểm chứng tái lập: 90/90 frame của S01–S06 có checksum SHA-256 trùng với manifest bản chính.
- Wikimedia có thể trả lỗi HTTP 429; khi đó chờ theo `Retry-After` rồi chạy lại.

## Đóng góp

| Thành viên (MSSV) | Việc đã làm trong phần bổ sung |
|---|---|
| Phạm Văn Dương (2A202603332) | Tìm, xem trước và chọn/loại clip Commons để thu bù; chạy pipeline vòng 2; kiểm bằng mắt 12 cảnh và 24 cặp; xác nhận quyền nguồn và mô hình; phân tích ca sai và đề xuất thu bù tiếp |
