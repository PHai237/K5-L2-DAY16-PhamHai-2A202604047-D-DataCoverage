# Kiểm thử kỹ thuật

- Python: kiểm tra cú pháp tất cả script thành công.
- Smoke test cô lập: sáu video giả lập trong thư mục tạm; trích 90 frame, tính 4.005 cặp, chọn 24 cặp, sinh giao diện, giả lập dữ liệu form, tính coverage và confusion matrix, ghi CSV/JSON/Markdown thành công. Embedding trong test là vector giả lập, **không phải inference DINOv3**.
- Không đưa bất cứ dữ liệu, kết quả hoặc nhãn giả lập nào vào bản phát hành.
- Chưa thử tải video thực tế, chạy model thật, chạy PowerShell Windows hoặc thao tác trình duyệt thực tế trong môi trường này. Model API đối chiếu theo model card timm. Nếu lỗi, giữ nguyên log và gửi để sửa.

## Bổ sung FiftyOne
- Đã kiểm cú pháp Python và chạy test fixture độc lập cho thành phần liên thông, đọc embedding NPZ theo ID, xác minh checksum ảnh, mã cảnh đã kiểm/unknown và cờ sai từ review. Test fixture không đóng gói.
- Đối chiếu API Brain similarity/visualization, Windows launch và COCO Zoo với tài liệu FiftyOne. Chưa cài/chạy FiftyOne, MongoDB, COCO Zoo hoặc PowerShell Windows thực tế tại đây.
- `fiftyone.ps1` dùng môi trường riêng `.fo-venv`, không bắt buộc cho bài chính. Zoo chỉ là tập tham khảo; không tính vào kết quả đề D.
