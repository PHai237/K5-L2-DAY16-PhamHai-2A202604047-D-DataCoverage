# Kiểm thử kỹ thuật — audit ngày 2026-11-30

Các kiểm tra dưới đây dùng dữ liệu thật có sẵn tại `C:\My Future\Day16-D`, chạy code trong `C:\My Future\Day16-Working`. Không tải video, weights hoặc chạy lại inference DINOv3. Không ghi vào workspace cũ.

| Kiểm tra thực tế | Kết quả |
|---|---|
| Cú pháp Python, CSV UTF-8, JSON và tiêu đề bắt buộc của mẫu Vin | PASS qua `audit_submission.py` |
| ID, quyền, scene/manifest/observations, quota, số cảnh thiếu | PASS; 90 ảnh, 6 mã cảnh; 15 ảnh unknown về ô; thiếu 7 lượt cảnh |
| Nhãn cặp, loại unknown, confusion matrix, precision/recall/F1, lỗi và summary | PASS; 24 cặp tính điểm, 0 unknown theo commit nhóm a8ed4a9 |
| SHA-256 và khả năng mở ảnh | PASS 90/90 |
| Tính lại mean luma, tỷ lệ pixel [0,15], cờ chất lượng | PASS 90/90; 9 cờ tối, không có lỗi giải mã |
| Tính lại 4 mức đếm từ ảnh local bằng code levels.py của nhóm | PASS; 90 ảnh, 84 SHA khác nhau, 12 cụm pHash, 6 cảnh; cả 3 CSV clusters/count_levels/threshold_sweep khớp nội dung remote |
| NPZ có sẵn, ID, shape, giá trị hữu hạn và chuẩn L2 | PASS 90×384 |
| Tính lại pHash và cosine từ ảnh/embedding cũ | PASS 4.005/4.005 mỗi phương pháp; sai lệch cosine đo được 0 |
| Tái trích frame từ 6 video local bằng `prepare.extract_frames` | PASS 6/6 clip; 15 frame/clip, chỉ số 0,3,…,42; JPEG Q92 khớp 90/90 checksum manifest |
| `fo_demo.py export --data-root ...` | PASS; xuất 90 dòng CSV, ô độ phủ và cờ lỗi khớp review mới |
| Review form không hợp lệ | PASS; từ chối nhãn ngoài schema và giữ nguyên nhãn trong bộ nhớ/CSV; không gọi finalize |
| Khôi phục nhãn review trên HTML | PASS; khôi phục đúng 24 nhãn true/false của bản nhóm, không chọn unknown |
| Quy tắc `.gitignore` | PASS 27/27 đường dẫn mẫu bị chặn, dùng NUL phân tách đường dẫn trên Windows |
| Cú pháp PowerShell | PASS `run.ps1`, `fiftyone.ps1`; chỉ parse, không chạy launcher |
| Git diff, tệp và lịch sử | PASS `git diff --check`, loại tệp được phép, kiểm blob reachable; quét mẫu token/khóa riêng không thấy khớp |

Đối chiếu bổ sung ngày 30/11: đã đọc bộ slide Day 16 trong Tool/Slides và xem ảnh trang 45, 53, 54; kiểm yêu cầu trang 40–41, 45, 53–55 với hồ sơ. Chi tiết bảng rubric và provenance ở results/SUBMISSION_AUDIT.md. Không sao chép slide hoặc media vào repo.

Lệnh chạy lại (PowerShell tại workspace sạch):

```powershell
$env:PYTHONUTF8 = '1'
$Python = 'C:\My Future\Day16-D\.venv\Scripts\python.exe'
& $Python analyze.py
& $Python compare.py evaluate
& $Python fo_demo.py export --data-root 'C:\My Future\Day16-D'
& $Python audit_submission.py --data-root 'C:\My Future\Day16-D'
git diff --check
```

Môi trường chính đo được Python 3.14.7; môi trường FiftyOne Python 3.11.9, metadata phiên bản `fiftyone==1.22.1`. Nhóm trưởng xác nhận đã mở App tại localhost:5151 trong phiên trước. Audit hiện không kết nối được port 5151; chưa mở lại GUI, chưa kiểm tương tác browser và không chạy Dataset Zoo. Việc xuất CSV thành công không chứng minh App đang hoạt động.

Lỗi gặp và đã xử lý trong audit: stdout Python trên pipe dùng cp1252 gây UnicodeEncodeError khi in tiếng Việt; chạy lại bằng `PYTHONUTF8=1` thành công. Đã sửa lỗi chuyển Path thành chuỗi trong script audit trước khi kiểm lại. Không dùng các lần lỗi này làm bằng chứng PASS.

Đã theo bản review commit nhóm a8ed4a9 theo yêu cầu Phạm Hải; các nhãn chất lượng thấp vẫn cần được hiểu trong giới hạn nêu ở README. Kiểm kỹ thuật không thay thế đánh giá độc lập về độ tin cậy nhãn. Xem `results/SUBMISSION_AUDIT.md`.

## Kiểm tra ngay trước push theo yêu cầu Phạm Hải

Sau lần fetch cuối, remote có thêm nhánh `PhamVanDuong` tại `3bcb3c7`, chứa media/contact sheet và data.zip trong lịch sử. Audit mặc định quét `--all` hiện FAIL ở kiểm loại tệp lịch sử; các lần PASS trước đó là trước khi fetch nhánh này. Không bỏ kiểm tra này khỏi code.

Kiểm riêng lịch sử HEAD/main và 13 tệp staged: PASS, chỉ code/tài liệu/metadata/thống kê. Chạy lại toàn bộ audit dữ liệu với phạm vi lịch sử HEAD (chỉ đổi đối số trong tiến trình kiểm tạm, không sửa audit_submission.py): PASS 24 cặp, 90 ảnh, 4.005 điểm. Chỉ push main; không merge, push, xóa hoặc sửa nhánh PhamVanDuong. Nhóm cần xử lý dữ liệu công khai trên nhánh đó riêng; không thể kết luận toàn bộ remote đã sạch.
