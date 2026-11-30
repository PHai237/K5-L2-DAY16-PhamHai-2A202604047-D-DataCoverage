# Day 16 · Đề D · Tìm lỗ hổng độ phủ do ảnh gần trùng

Nhóm **2A202604047**, nhóm trưởng Phạm Hải. Đã chạy 90 ảnh từ 6 video Wikimedia Commons, pHash và DINOv3. Trạng thái **completed** cho hồ sơ local. Theo xác nhận của nhóm trưởng, dùng bản review của nhóm trong commit `a8ed4a9`, có log kiểm lại của Trần Anh Tùng; không áp dụng sáu nhãn trao đổi trước đó. Khung và schema gốc ở [README_template.md](README_template.md). Trạng thái hoàn thiện hồ sơ không đồng nghĩa đã nộp LMS.

## Vấn đề và nghiên cứu

Bài làm theo slide Day 16 tải ngày 30/11/2026: trang 40 về phạm vi PoC, trang 45 đề D, trang 53 về sản phẩm nộp và trang 54 về rubric. Điểm trọng tâm là bằng chứng kiểm tra được, không phải DINOv3 phải thắng đối chứng.

Nhiều frame liền nhau có thể làm số ảnh trông đủ trong khi số cảnh độc lập vẫn thiếu. Nhóm kiểm tra giả thuyết này trên cùng kho ảnh và cùng quota. Đối chứng độ phủ là **đếm ảnh**; phương pháp đề xuất là **đếm cảnh đã xác minh**. So sánh pHash, DINOv3 và metadata trên cặp ảnh là thử nghiệm phụ, không thay thế việc xác minh cảnh.

Tài liệu tham khảo: [DINOv3, Siméoni và cộng sự](https://arxiv.org/abs/2508.10104) mô tả đặc trưng thị giác tự giám sát; nhóm dùng embedding có sẵn để tìm ứng viên tương tự, không huấn luyện. Cấu hình theo [model card timm ViT-S/16](https://huggingface.co/timm/vit_small_patch16_dinov3.lvd1689m). Các tài liệu này không đặt ngưỡng gần trùng cho bài lab; ngưỡng dưới đây là lựa chọn thử nghiệm của nhóm.

- pHash: ảnh xám 32×32, DCT, khối 8×8, so với trung vị, Hamming ≤ 8.
- DINOv3: embedding 384 chiều, ảnh đầu vào 256×256 theo model config, chuẩn hóa L2, cosine ≥ 0,95; chạy CPU, không train.
- Metadata: dự đoán gộp nếu hai ảnh thuộc cùng mã cảnh đã xác minh. **Cùng cảnh không nhất thiết gần trùng**: trong cùng đoạn, xe có thể đổi vị trí và nội dung thay đổi đủ nhiều.
- Chọn tối đa 6 cặp mỗi tổ hợp dự đoán pHash/DINOv3, bù ngẫu nhiên đến 24 cặp, seed 16. Giao diện kiểm không hiện điểm. Giữ nguyên ngưỡng sau review, không điều chỉnh để DINOv3 thắng.

## Dữ liệu và quyền sử dụng

Chọn các video giao thông công khai vì có frame liền nhau để kiểm hiện tượng ảnh lặp và có điều kiện ánh sáng/loại đường khác nhau. Kho phân tích (`pool`) gồm **90 ảnh, 6 cảnh**, mỗi video lấy 15 frame. Không train và không có tập test độc lập. Mã cảnh S01–S06 đã được người kiểm xác nhận cho đoạn trích; không coi toàn bộ video dài là một cảnh. Sáu nguồn không đủ đại diện giao thông Việt Nam.

[SOURCES.md](SOURCES.md) ghi nguồn, tác giả và giấy phép CC BY/CC BY-SA theo từng video; [data_manifest.csv](data_manifest.csv) ghi URL, phiên bản, checksum, biến đổi và quyền. Manifest hiện ghi Phạm Hải là người xác nhận quyền ngày 2026-11-30, `allowed/pool`, `share_allowed=no`. Nhãn kiểm của nhóm nằm trong `review/`. Mô hình dùng [DINOv3 License](https://huggingface.co/timm/vit_small_patch16_dinov3.lvd1689m/blob/main/LICENSE.md), không mặc định theo giấy phép CC của video.

Repo chỉ chia sẻ code, tài liệu, metadata và thống kê; không kèm ảnh, video, contact sheet, ZIP, embedding hoặc weights. Dữ liệu thực nghiệm được giữ local riêng. Không dùng Dataset Zoo cho kết quả chính và không bắt buộc chạy Zoo.

Trích frame thực tế: FFmpeg giải mã từ **đầu video, chỉ số 0**; chọn `n % 3 == 0`, lấy tối đa 15 frame và dùng `-fps_mode passthrough`. Nếu không đủ thì thử stride 1; không chèn hoặc lặp frame cho đủ. Cả 6 clip hiện có đều dùng chỉ số **0, 3, …, 42**. Ảnh thu nhỏ cạnh dài tối đa 960 px, JPEG Q92. Không có bước bỏ giây đầu hoặc lấy theo khoảng thời gian 0,1 giây; không suy ra timestamp khi chưa kiểm FPS/PTS nguồn.

## Cài đặt và chạy lại

Môi trường thực nghiệm có sẵn: Python **3.14.7**, torch **2.15.0+cpu**, timm **1.0.31**, numpy **2.5.4**, OpenCV **4.14.0.94**, Pillow **12.3.0**, imageio-ffmpeg **0.8.2**; xem [versions.txt](versions.txt) và [results/model_run.json](results/model_run.json). FiftyOne **1.22.1** dùng Python **3.11.9**, môi trường riêng; phiên bản ghi trong `fiftyone_versions.txt`. `requirements.txt` chứa các khoảng phiên bản, không phải lockfile.

Người chấm có thể kiểm lại ma trận và logic thống kê từ repo không kèm ảnh bằng Python chuẩn, không cần tải dữ liệu/model:

```powershell
$env:PYTHONUTF8 = '1'
python analyze.py
python audit_submission.py
```

Các lệnh này kiểm lại CSV/JSON đã nộp; chúng không chứng minh inference đã được chạy lại. Kiểm ảnh, embedding và tính lại điểm cần kho local bên dưới.

Chạy từ `Day16-Working` trong PowerShell, dùng môi trường đã có. Những lệnh dưới đây tính lại báo cáo và đọc dữ liệu cũ, không tải lại video hoặc chạy inference:

```powershell
$env:PYTHONUTF8 = '1'
$Python = 'C:\My Future\Day16-D\.venv\Scripts\python.exe'
$DataRoot = 'C:\My Future\Day16-D'
& $Python analyze.py
& $Python compare.py evaluate
& $Python fo_demo.py export --data-root $DataRoot
& $Python audit_submission.py --data-root $DataRoot
```

Chỉ cần Python chuẩn để chạy `analyze.py` và `audit_submission.py` không có `--data-root`; phần audit local và `compare.py evaluate` cần các dependency trong requirements. Nếu cài môi trường mới: tạo venv, cài torch/torchvision CPU theo nguồn PyTorch, rồi `python -m pip install -r requirements.txt`. Bản repo công khai không kèm dữ liệu nên không đủ để chạy lại inference chỉ bằng clone.

Để người kiểm sửa nhãn, chạy `& $Python review.py --data-root $DataRoot`. Ảnh được đọc từ kho cũ; kết quả chỉ lưu vào workspace hiện tại. Giao diện giữ nhãn cũ và cho chọn `unknown`. Không chạy `prepare.py finalize` dưới tên một người khác để giả xác nhận quyền. Không chạy `run.ps1` để kiểm lại các kết quả đã có. Muốn tái lập toàn bộ từ nguồn phải dùng một thư mục local riêng, sao lưu review, xác nhận quyền và tải dữ liệu/model; `prepare.py prepare` chặn khi đã có review, `compare.py compare` chặn khi đã có nhãn. Không dùng script vá lịch sử `fix_day16_review.py` cho quy trình audit hiện tại.

## Đối chứng và kết quả

Trục độ phủ là ánh sáng × loại đường. Mỗi ô đặt mục tiêu **3 cảnh độc lập** để minh họa, không phải chỉ tiêu đại diện thống kê. S04 đã được Phạm Hải xác nhận lại là cao tốc ban ngày trong audit; tốc độ di chuyển không quyết định loại đường. S06 giữ `unknown` vì mất nét, không đoán loại đường theo tên nguồn hay độ sáng.

| Ô | Mục tiêu cảnh | Ảnh trước gộp | Cảnh đã xác minh | Thiếu nếu đếm ảnh | Thiếu nếu đếm cảnh |
|---|---:|---:|---:|---:|---:|
| ngay_do_thi | 3 | 15 | 1 | 0 | 2 |
| ngay_cao_toc | 3 | 15 | 1 | 0 | 2 |
| dem_do_thi | 3 | 30 | 2 | 0 | 1 |
| dem_cao_toc | 3 | 15 | 1 | 0 | 2 |

Ngoài ma trận có **15 ảnh/1 cảnh S06 chưa rõ ô**. Cả pool có 90 ảnh/6 mã cảnh; ma trận chỉ có 75 ảnh/5 cảnh được gán điều kiện. Đếm ảnh báo thiếu 0, trong khi đếm cảnh thiếu **7 lượt cảnh trong ô**. Đây là so sánh đơn vị đếm cùng quota để chỉ ra cách đếm ảnh che thiếu hụt, không phải hai phép đo có cùng đơn vị. Không diễn giải 90 → 6 là 84 ảnh đã được chứng minh gần trùng. Cảnh được xác nhận theo review; điều kiện của cảnh vẫn có thể chưa biết.

Thử nghiệm phụ: **24/24 cặp có nhãn theo bản review nhóm được nhóm trưởng chọn**, gồm 18 gần trùng và 6 không gần trùng; không còn unknown trong bản này. Nhãn và ghi chú của commit nhóm được giữ nguyên, xem [review/rereview_log.csv](review/rereview_log.csv). Đây là kết quả trên bộ nhãn hiện hành, không phải kết quả được cải thiện chỉ bằng thay model.

| Phương pháp | TP | FP | FN | TN | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---|---|---:|
| pHash | 12 | 0 | 6 | 6 | 12/12 = 1,0000 | 12/18 = 0,6667 | 0,8000 |
| DINOv3 | 12 | 0 | 6 | 6 | 12/12 = 1,0000 | 12/18 = 0,6667 | 0,8000 |
| Scene metadata | 18 | 0 | 0 | 6 | 18/18 = 1,0000 | 18/18 = 1,0000 | 1,0000 |

F1 = 2TP/(2TP+FP+FN). Mẫu chọn phân tầng theo dự đoán, hiện dùng đủ 24 nhãn của nhóm; **không suy rộng các tỷ lệ này ra 4.005 cặp hoặc toàn bộ dataset**. Hai phương pháp có cùng F1 nhưng bỏ sót các cặp khác nhau. Metadata đạt 1,0000 trên mẫu này vì nhãn hiện tại trùng với cùng/khác cảnh; không chứng minh cùng cảnh luôn gần trùng. Bổ sung của thành viên nhóm: [count_levels.csv](results/count_levels.csv) đếm 90 ảnh thô → **84 SHA-256 khác nhau → 12 cụm pHash trong cùng nguồn → 6 cảnh đã xác minh**. Cụm pHash là trạng thái hình ảnh ước lượng, không phải cảnh độc lập; tổng thiếu nếu đếm cụm là 2, nếu đếm cảnh là 7. [threshold_sweep.csv](results/threshold_sweep.csv) chỉ là dò ngưỡng nội bộ trên cùng 24 nhãn, chưa có test độc lập; không áp dụng các ngưỡng đề xuất đó vào bảng so sánh cố định 8/0,95.

Thời gian lưu từ lần chạy cũ: pHash 2,906 giây; DINOv3 gồm nạp model và inference 127,611 giây trên CPU; không phải benchmark công bằng về thời gian.

Bằng chứng: [coverage.csv](results/coverage.csv), [summary.json](results/summary.json), [method_comparison.csv](results/method_comparison.csv), [REPORT_RESULTS.md](results/REPORT_RESULTS.md), [error_cases.csv](results/error_cases.csv), [unassessable_pairs.csv](results/unassessable_pairs.csv). `evidence/pairs.csv` chỉ chứa cặp có nhãn true/false, giữ schema Vin; `grouped` theo mã cảnh. Điểm model nằm riêng trong `review/pairs.csv` và `results/all_pair_scores.csv`.

## Phân tích lỗi và bước tiếp theo

- pHash bỏ sót P04/P10/P12/P17/P20/P21; DINOv3 bỏ sót P01/P02/P03/P07/P08/P18. Ví dụ P03 có cosine 0,9381 < 0,95 nên DINOv3 không gộp dù người kiểm ghi gần trùng; P12 có pHash 10 > 8 nên pHash không gộp dù bản review nhóm ghi gần trùng. Không gặp FP trên 6 cặp âm, chưa chứng minh không gộp sai ngoài mẫu.
- [image_quality.csv](results/image_quality.csv) có **9/90** ảnh cờ `inspect_dark`, tất cả S03-F000000 đến F000024 (bước 3), và 81/90 ảnh qua kiểm độ tối; không có ảnh lỗi giải mã. Cờ dựa trên ≥95% pixel xám trong [0,15], chỉ là gợi ý. S03-F000024 nằm trong P03 vẫn giữ nhãn nhóm, không tự loại chỉ vì cờ. S06 mất nét nhưng qua cờ độ tối: chất lượng không thể đánh giá chỉ bằng sáng/tối. Ghi chú cũ “10 frame đầu tối” là quan sát người kiểm, khác với 9 frame theo ngưỡng công cụ.
- P12/P17/P20 có ảnh mở được; bản review nhóm xác nhận gần trùng theo bố cục/góc máy, chỉ xe dịch chuyển. P13/P15/P16 vẫn có ghi chú cũ về lỗi/mất nét, và được giữ true theo bản nhóm đã được nhóm trưởng chọn. Các cặp tối P01/P02/P07/P08/P18 được nhóm kiểm lại thành true; P11/P22 thành false. Giữ nguyên ghi chú và log, không coi ảnh qua kiểm độ tối là đủ thông tin. Độ tin cậy nhãn trên ảnh tối/mất nét vẫn là giới hạn cần kiểm chéo độc lập.

- Lấy frame sát đầu video có thể trúng fade-in/đen và tạo mẫu quá giống nhau, chỉ bao phủ một đoạn ngắn. Lần sau cần kiểm PTS/FPS, chọn đoạn rõ thông tin sau phần mở đầu, trải các thời điểm và duyệt chuyển cảnh. Đây là kế hoạch, chưa áp dụng lại cho bộ 90 ảnh hiện tại.
- Thu bù tối thiểu 2 cảnh ngày đô thị, 2 cảnh ngày cao tốc, 1 cảnh đêm đô thị, 2 cảnh đêm cao tốc; ưu tiên nguồn/địa điểm/lần thu khác nhau, không chỉ lấy thêm frame từ 6 clip cũ. Kiểm quyền và xác minh điều kiện trước khi thêm. Rà S06 riêng, không ép vào ô để giảm thiếu hụt. Với mỗi đợt thu, tính lại ma trận và kiểm cặp mù theo tiêu chí thống nhất.

## Demo và đóng góp

Theo xác nhận của nhóm trưởng trong audit ngày 2026-11-30, cả năm tham gia các bước, cùng tìm dữ liệu và tự kiểm ảnh; mức đóng góp tương đương. Không tách thành nhiệm vụ cá nhân đã hoàn thành khi chưa có nhật ký xác nhận riêng.

| Thành viên | MSSV | Đóng góp đã xác nhận |
|---|---|---|
| Phạm Hải | 2A202604047 | Nhóm trưởng; cùng nhóm tìm dữ liệu, kiểm ảnh và thực hiện các bước bài lab; xác nhận mã nhóm, đóng góp chung và S04 trong audit. Manifest ghi người kiểm quyền là Phạm Hải. |
| Lê Trần Phi Hùng | 2A202603353 | Cùng nhóm tìm dữ liệu, kiểm ảnh và thực hiện các bước bài lab; đóng góp tương đương. |
| Phạm Văn Dương | 2A202603332 | Cùng nhóm tìm dữ liệu, kiểm ảnh và thực hiện các bước bài lab; đóng góp tương đương. |
| Nguyễn Nhật Hạ | 2A202603325 | Cùng nhóm tìm dữ liệu, kiểm ảnh và thực hiện các bước bài lab; đóng góp tương đương. |
| Trần Anh Tùng | 2A202603280 | Cùng nhóm tìm dữ liệu, kiểm ảnh và thực hiện các bước bài lab; đóng góp tương đương. Log review của commit nhóm ghi tên Trần Anh Tùng kiểm lại 16 mục. |

Nhóm trưởng báo đã mở FiftyOne v1.22.1 tại localhost:5151 trong phiên thực nghiệm. Audit hiện không kết nối được port này; không ghi nhận đã mở lại App. Đã xuất lại [fo_candidates.csv](results/fo_candidates.csv) từ embedding cũ và nhãn audit; `candidate_cluster` là thành phần liên thông theo cosine, có thể nối bắc cầu, không phải cảnh độc lập. Có thể demo bằng lệnh `analyze.py` ở trên, giải thích ma trận 0 → 7 lượt cảnh thiếu và hai ca bỏ sót P03/P12. Muốn mở App từ repo hiện tại, dùng Python trong `.fo-venv` cũ chạy `fo_demo.py demo --data-root $DataRoot`; không cần Zoo.

Các ảnh minh họa giữ local theo quy tắc không công khai media. Khi demo, mở tệp trong `C:\My Future\Day16-D\data\review\` hoặc mở giao diện `review.py --data-root`:

| Tệp local | Nội dung cần giải thích | Tham chiếu kiểm chứng |
|---|---|---|
| `P24.jpg` | Cặp gần trùng, cả pHash/DINOv3 đều gộp đúng | `review/pairs.csv#P24` |
| `P05.jpg` | Cặp khác cảnh, cả hai phương pháp không gộp | `review/pairs.csv#P05` |
| `P03.jpg` | DINOv3 bỏ sót cặp được nhóm gán gần trùng | `results/error_cases.csv`, P03 |
| `P12.jpg` | pHash bỏ sót cặp được nhóm gán gần trùng | `results/error_cases.csv`, P12 |

Theo bộ nhãn nhóm đã chọn, chưa gặp **gộp sai**: pHash 0/12 cặp được dự đoán gộp, DINOv3 0/12, metadata 0/18; mẫu chỉ có 6 cặp âm. Không bịa cặp gộp sai để đủ ví dụ; nêu giới hạn này và dùng ca bỏ sót thật để phân tích lỗi. Các ảnh trên là tài liệu cho buổi demo local, không phải ảnh đã đính kèm công khai vào repo. Theo trang 55, nhóm chuẩn bị chạy lại `analyze.py`, giải thích một ca sai và lý do chọn phương pháp; chưa ghi nhận nhóm đã thực hiện buổi demo chấm bài.

Trước khi nộp: xem diff phần hoàn thiện trên nền commit nhóm `a8ed4a9`, kiểm quyền xem repo và kênh nộp theo Lab Coach. Nếu nhãn đổi, chạy lại analyze → evaluate → export → audit và cập nhật bảng README. Hồ sơ local đã completed; điều này không đồng nghĩa đã push hoặc nộp LMS. Không công khai media/embedding/weights và không lấy lịch sử từ workspace thực nghiệm cũ.
