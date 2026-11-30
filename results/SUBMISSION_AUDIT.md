# Audit bài nộp Day16-D — 2026-11-30

## Kết luận hiện tại

Hồ sơ local `completed`, mã nhóm `2A202604047`, giữ schema `day16-codex-v1` và track D. Đủ năm thành viên và đóng góp chung tương đương theo xác nhận của Phạm Hải; log commit nhóm ghi tên Trần Anh Tùng kiểm lại 16 mục. Công bố qua Git và nộp LMS là hai bước riêng; chưa xác nhận nộp LMS.

Phạm Hải yêu cầu theo commit của thành viên nhóm `a8ed4a96cf489be279a093fe895b8af5e1973fab`. Bản review/scenes và toàn bộ nhãn/ghi chú pairs hiện giữ nguyên theo commit đó; sáu nhãn trao đổi riêng trước yêu cầu này không được áp dụng. Không dùng model để tạo ground truth mới.

## Đối chiếu mẫu Vin tại repo

| Mục bắt buộc | Bằng chứng / trạng thái |
|---|---|
| Vấn đề và nghiên cứu | README: giả thuyết độ phủ, paper/model card DINOv3 và lựa chọn phương pháp |
| Dữ liệu và quyền | 90 dòng manifest, 6 nguồn có ghi công; quyền theo xác nhận đã lưu; không phân phối media/weights |
| Cài đặt và chạy lại | Phiên bản thực, lệnh tính lại CSV và audit local; imageio-ffmpeg đã có trong commit nhóm |
| Đối chứng và kết quả | Tách đếm ảnh, đếm cảnh và thử nghiệm cặp; quota bốn ô, có tử số/mẫu số |
| Phân tích lỗi và bước tiếp theo | P03/P12 bỏ sót; giới hạn ảnh tối/mất nét; kế hoạch thu bù 7 lượt cảnh |
| Demo và đóng góp | Lệnh demo analyze; FiftyOne theo thông tin nhóm trưởng; đủ tên/MSSV và đóng góp xác nhận |
| Tên/schema/cột CSV | README_template.md và các cột bắt buộc giữ nguyên |
| Kiểm chứng người | Dùng 24 nhãn của bản nhóm theo quyết định nhóm trưởng; chất lượng nhãn vẫn có giới hạn |

Đã đọc index.md của bộ slide và xem ảnh toàn trang 45, 53, 54 trong file local `C:\My Future\Tool\Slides\vinuni-A-I-2-0-K-L-2-L-3-DAY-1-6-u-6b0cddda8651-1-63.zip`, tải 30/11/2026. Manifest ghi đủ 63 trang, không có trang thiếu; ZIP SHA-256 `4bddf69ce6a777588f379a82f1f587fd839108d4b88dcb7ab690883aa848b2a9`. Không copy slide/ZIP/ảnh vào repo.

Đối chiếu trang 40–41: 90 ảnh từ 6 video nằm trong phạm vi PoC gợi ý, nhóm 5 người phù hợp; nguồn khác KITTI/BDD100K được phép nếu có lý do và quyền. Không bắt buộc train hoặc GPU. Trang 45 cho chọn pHash/hash/embedding/metadata; không yêu cầu dùng mọi phương pháp. Trang 53 yêu cầu code/cách chạy, thông tin dữ liệu, kết quả/ảnh minh họa và báo cáo ngắn. Trang 54 chấm theo bằng chứng, không bắt phương pháp mới thắng baseline; trang 55 yêu cầu chuẩn bị chạy lại một bước và giải thích lỗi khi demo.

| Rubric trang 54 | Điểm tối đa theo slide | Bằng chứng trong hồ sơ |
|---|---:|---|
| Hiểu vấn đề và nghiên cứu | 20 | README: giả thuyết, tài liệu DINOv3, lựa chọn kỹ thuật |
| Dữ liệu và quyền sử dụng | 20 | Manifest, SOURCES, quyền mô hình, pool không có test độc lập |
| PoC và đối chứng | 25 | Code, seed/ngưỡng cố định, analyze/audit chạy từ CSV; audit local từ dữ liệu thật |
| Kiểm chứng và phân tích lỗi | 25 | Ma trận, tử số/mẫu số, 24 nhãn, ca bỏ sót P03/P12, giới hạn chất lượng và mẫu phân tầng |
| Demo và đóng góp | 10 | Danh sách/MSSV/đóng góp đã xác nhận; ảnh và lệnh chuẩn bị demo local |
| Thử thách bổ sung | +15 | Có thêm phương pháp/bốn mức đếm; không tự nhận điểm cộng, không coi threshold sweep là test độc lập |

Đây là đối chiếu yêu cầu, không tự chấm điểm. Trang 45 đòi minh họa cặp trùng và gộp sai; mẫu hiện tại không có FP, đã ghi rõ 0/12, 0/12, 0/18 cặp dự đoán gộp cho ba phương pháp và chỉ 6 cặp âm. Theo README_template, khi chưa gặp gộp sai phải báo số cặp đã kiểm và giới hạn, không tạo nhãn mới. README chỉ rõ ảnh local P24/P05 và ca bỏ sót P03/P12 để trình bày. Theo giới hạn người dùng, không đưa ảnh/contact sheet/slide vào repo; ảnh được xem trong buổi demo local. Demo chấm bài và LMS chưa được xác nhận.

Trạng thái completed mô tả phần hồ sơ local đã hoàn thiện, không thay thế quyền truy cập repo, minh họa trực tiếp và kênh nộp.

## Kết quả hiện hành

90 ảnh/6 cảnh đã xác nhận; 15 ảnh/1 cảnh S06 chưa rõ ô. S04 là ngay_cao_toc theo bản nhóm và xác nhận của Phạm Hải. Tốc độ xe không quyết định loại đường.

| Ô | Ảnh | Cảnh | Thiếu trước | Thiếu sau |
|---|---:|---:|---:|---:|
| ngay_do_thi | 15 | 1 | 0 | 2 |
| ngay_cao_toc | 15 | 1 | 0 | 2 |
| dem_do_thi | 30 | 2 | 0 | 1 |
| dem_cao_toc | 15 | 1 | 0 | 2 |

Quota 3 cảnh/ô: đếm ảnh thiếu 0, đếm cảnh thiếu 7 lượt cảnh trong ô. Code levels.py của nhóm tính thêm 90 ảnh thô → 84 SHA-256 khác nhau → 12 cụm pHash theo nguồn → 6 cảnh đã xác minh; thiếu nếu đếm cụm là 2. Các cụm không phải cảnh độc lập.

| Phương pháp | n | TP | FP | FN | TN | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| pHash | 24 | 12 | 0 | 6 | 6 | 1,0000 | 0,6667 | 0,8000 |
| DINOv3 | 24 | 12 | 0 | 6 | 6 | 1,0000 | 0,6667 | 0,8000 |
| Scene metadata | 24 | 18 | 0 | 0 | 6 | 1,0000 | 1,0000 | 1,0000 |

18 cặp dương, 6 cặp âm, 0 unknown theo bản nhóm. pHash bỏ sót P04/P10/P12/P17/P20/P21; DINOv3 bỏ sót P01/P02/P03/P07/P08/P18. Không suy rộng tỷ lệ của mẫu phân tầng ra 4.005 cặp. Metadata khớp nhãn trên mẫu này, không chứng minh cùng cảnh luôn gần trùng.

So với bản audit tạm 11 cặp và bản ban đầu 17 cặp, số liệu thay đổi do người dùng chọn bộ nhãn nhóm mới, không phải do đổi ngưỡng hoặc chạy lại model. threshold_sweep.csv là dò ngưỡng nội bộ của commit nhóm, không có test độc lập; không áp dụng ngưỡng được gợi ý vào bảng so sánh chính (pHash ≤8, DINOv3 ≥0,95).

## Chất lượng và tái lập

- Điểm 4.005 cặp và embedding cũ hợp lệ: 90 ID, shape 90×384, chuẩn L2; ảnh khớp SHA-256; tính lại pHash/cosine khớp, không inference lại.
- Trích FFmpeg từ video local tái tạo đủ 90 checksum JPEG, chỉ số 0,3,…,42 mỗi nguồn. Không tải lại media/model.
- image_quality.csv có 9/90 cờ tối, tất cả S03; không lỗi giải mã. Cờ sáng/tối không phát hiện đầy đủ mất nét S06.
- Giữ nhãn nhóm cho P13/P15/P16 dù còn ghi chú chất lượng cũ; các cặp tối được kiểm lại trong log. Đây vẫn là giới hạn về độ tin cậy nhãn, cần kiểm chéo độc lập nếu mở rộng nghiên cứu.
- Đã tính lại levels.py bằng cách trỏ riêng đường dẫn ảnh sang workspace cũ, còn analyze.read/write dùng workspace hiện tại; ba CSV clusters/count_levels/threshold_sweep khớp nội dung commit nhóm.
- Cú pháp, CSV/JSON, thống kê, export 90 dòng fo_candidates.csv và audit local PASS; chi tiết ở TEST_STATUS.md. Chưa mở lại GUI FiftyOne hoặc chạy Zoo.

## Đồng bộ và an toàn Git

Ban đầu main ở 6a93aba. Khi nhận nhãn mới, kiểm remote phát hiện a8ed4a9 của nhóm. Theo yêu cầu Phạm Hải, đã lưu bản nháp local vào Git stash, cập nhật fast-forward main lên origin/main (không tạo merge commit), rồi áp lại phần hoàn thiện. Xung đột đã giải quyết theo bản nhóm cho requirements, review và dữ liệu kết quả; giữ lại các sửa tài liệu và hỗ trợ đọc ảnh/embedding local. Không rebase hoặc lấy lịch sử từ workspace cũ. Giai đoạn audit chưa tạo commit bài nộp; sau đó Phạm Hải yêu cầu commit/push phần hoàn thiện. Không force push. Giữ stash dự phòng, không xóa công việc cũ.

Giữ nguyên code/tệp mới của nhóm: levels.py, rereview.py, review/rereview_log.csv và kết quả bốn mức. Không ghi đè nhãn của thành viên. Phần hoàn thiện được xây dựng trên nền a8ed4a9; các thay đổi đã được trình bày cho người dùng trước khi nhận yêu cầu commit/push.

.gitignore chặn media/dẫn xuất, archive, arrays/weights, môi trường, cache, backup và secrets thông dụng; kiểm 27 đường dẫn mẫu PASS. Tệp tracked, tệp mới và blob reachable chỉ thuộc loại code/tài liệu/metadata/thống kê được phép. Quét mẫu secrets không thấy khớp; không coi đó là bảo đảm tuyệt đối cho mọi định dạng bí mật. Dữ liệu cũ chỉ được đọc, không copy vào repo.

## Phần hoàn thiện local để xem diff

Code/cấu hình: .gitignore, compare.py, review.py, fo_demo.py, submission.json; thêm audit_submission.py. Tài liệu: README.md, SOURCES.md, TEST_STATUS.md; thêm fiftyone_versions.txt và báo cáo này. Kết quả: REPORT_RESULTS.md loại khoảng trắng cuối dòng; thêm fo_candidates.csv theo nhãn nhóm. Những CSV được tái sinh khác giữ nguyên nội dung theo commit nhóm.

## Việc nhóm còn làm

1. Xem diff phần hoàn thiện, kiểm quyền xem repo và nộp đúng kênh Lab Coach; chưa có bằng chứng đã nộp LMS.
2. Nếu thay nhãn: tính lại analyze → evaluate → export → audit và cập nhật README. Không đổi ngưỡng chỉ để một model thắng.
3. Kiểm chéo nhãn chất lượng thấp và thu thêm cảnh theo ma trận thiếu là kế hoạch nghiên cứu tiếp theo, chưa phải dữ liệu đã thu.

## Phát hiện mới ngay trước phát hành main

Fetch cuối phát hiện `origin/PhamVanDuong` tại `3bcb3c7` có data.zip, ảnh frame và contact sheet trong lịch sử. Vì vậy kiểm `git rev-list --objects --all` hiện FAIL theo đúng chặn an toàn; kết luận PASS toàn bộ refs ở các lần trước không còn áp dụng sau fetch này. Audit mặc định được giữ nguyên, không bỏ qua dữ liệu cấm.

Đã kiểm riêng toàn bộ lịch sử HEAD/main và các tệp staged, đồng thời chạy lại audit dữ liệu với phạm vi lịch sử HEAD trong một tiến trình kiểm tạm: PASS. Phát hành chỉ main trên nền a8ed4a9, không nhập nhánh PhamVanDuong. Không xóa, viết lại hoặc đẩy lịch sử nhánh người khác. Nhóm cần xử lý media đã xuất hiện trên remote ở một công việc riêng; chưa thể gọi toàn bộ repository remote là sạch. Hồ sơ completed nói về bài làm, không phải xác nhận mọi nhánh remote đều an toàn.
