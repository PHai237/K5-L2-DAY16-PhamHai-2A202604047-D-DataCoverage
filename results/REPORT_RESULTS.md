# Kết quả thực nghiệm (sinh tự động)

Pool: 90 ảnh; 6 cảnh đã xác minh; 15 ảnh chưa rõ ô.

| Ô | Quota | Ảnh | Cảnh | Thiếu trước | Thiếu sau |
|---|---:|---:|---:|---:|---:|
| ngay_do_thi | 3 | 15 | 1 | 0 | 2 |
| ngay_cao_toc | 3 | 15 | 1 | 0 | 2 |
| dem_do_thi | 3 | 30 | 2 | 0 | 1 |
| dem_cao_toc | 3 | 15 | 1 | 0 | 2 |

| Phương pháp | TP | FP | FN | TN | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| pHash | 12 | 0 | 6 | 6 | 1.0 | 0.6667 | 0.8 |
| DINOv3 | 12 | 0 | 6 | 6 | 1.0 | 0.6667 | 0.8 |
| Scene metadata | 18 | 0 | 0 | 6 | 1.0 | 1.0 | 1.0 |

Đánh giá được 24/24 cặp; loại 0 cặp không thể đánh giá khỏi toàn bộ chỉ số. Cặp được chọn theo nhóm dự đoán; không suy rộng các tỷ lệ này ra toàn bộ pool. Precision=TP/(TP+FP), recall=TP/(TP+FN). Cùng cảnh không nhất thiết gần trùng.

## Ca sai / bất đồng
- P01 (S03-F000021, S03-F000042): pHash=true, DINOv3=false, metadata=true, kiểm mắt=true. Ghi chú: Cùng khung phố, cùng góc máy; ảnh A tối hơn do phơi sáng, vẫn nhận ra nội dung. Nhất quán với P03.
- P02 (S03-F000021, S03-F000030): pHash=true, DINOv3=false, metadata=true, kiểm mắt=true. Ghi chú: Cùng khung phố, cùng góc máy; ảnh A tối hơn do phơi sáng, vẫn nhận ra nội dung. Nhất quán với P03.
- P03 (S03-F000024, S03-F000042): pHash=true, DINOv3=false, metadata=true, kiểm mắt=true. Ghi chú: 
- P04 (S05-F000024, S05-F000042): pHash=false, DINOv3=true, metadata=true, kiểm mắt=true. Ghi chú: Camera cố định, cùng bố cục; chỉ khác vị trí xe và đèn trên cao tốc.
- P07 (S03-F000021, S03-F000033): pHash=true, DINOv3=false, metadata=true, kiểm mắt=true. Ghi chú: Cùng khung phố, cùng góc máy; ảnh A tối hơn do phơi sáng, vẫn nhận ra nội dung. Nhất quán với P03.
- P08 (S03-F000021, S03-F000036): pHash=true, DINOv3=false, metadata=true, kiểm mắt=true. Ghi chú: Cùng khung phố, cùng góc máy; ảnh A tối hơn do phơi sáng, vẫn nhận ra nội dung. Nhất quán với P03.
- P10 (S04-F000009, S04-F000039): pHash=false, DINOv3=true, metadata=true, kiểm mắt=true. Ghi chú: Camera cố định, cùng bố cục cánh đồng và cao tốc; chỉ xe tải dịch chuyển. Ảnh bình thường, không lỗi.
- P12 (S04-F000021, S04-F000042): pHash=false, DINOv3=true, metadata=true, kiểm mắt=true. Ghi chú: Camera cố định, cùng bố cục cánh đồng và cao tốc; chỉ xe tải dịch chuyển. Ảnh bình thường, không lỗi.

## Cặp không thể đánh giá

## Thu bù
- ngay_do_thi: thu thêm tối thiểu 2 cảnh độc lập, không chỉ thêm frame từ clip cũ.
- ngay_cao_toc: thu thêm tối thiểu 2 cảnh độc lập, không chỉ thêm frame từ clip cũ.
- dem_do_thi: thu thêm tối thiểu 1 cảnh độc lập, không chỉ thêm frame từ clip cũ.
- dem_cao_toc: thu thêm tối thiểu 2 cảnh độc lập, không chỉ thêm frame từ clip cũ.
