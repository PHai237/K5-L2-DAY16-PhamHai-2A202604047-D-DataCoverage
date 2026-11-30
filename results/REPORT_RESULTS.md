# Kết quả thực nghiệm (sinh tự động)

Pool: 90 ảnh; 6 cảnh đã xác minh; 15 ảnh chưa rõ ô.

| Ô | Quota | Ảnh | Cảnh | Thiếu trước | Thiếu sau |
|---|---:|---:|---:|---:|---:|
| ngay_do_thi | 3 | 30 | 2 | 0 | 1 |
| ngay_cao_toc | 3 | 0 | 0 | 3 | 3 |
| dem_do_thi | 3 | 30 | 2 | 0 | 1 |
| dem_cao_toc | 3 | 15 | 1 | 0 | 2 |

| Phương pháp | TP | FP | FN | TN | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| pHash | 5 | 2 | 0 | 10 | 0.7143 | 1.0 | 0.8333 |
| DINOv3 | 4 | 8 | 1 | 4 | 0.3333 | 0.8 | 0.4706 |
| Scene metadata | 5 | 8 | 0 | 4 | 0.3846 | 1.0 | 0.5556 |

Đánh giá được 17/24 cặp; loại 7 cặp không thể đánh giá khỏi toàn bộ chỉ số. Cặp được chọn theo nhóm dự đoán; không suy rộng các tỷ lệ này ra toàn bộ pool. Precision=TP/(TP+FP), recall=TP/(TP+FN). Cùng cảnh không nhất thiết gần trùng.

## Ca sai / bất đồng
- P03 (S03-F000024, S03-F000042): pHash=true, DINOv3=false, metadata=true, kiểm mắt=true. Ghi chú: 
- P04 (S05-F000024, S05-F000042): pHash=false, DINOv3=true, metadata=true, kiểm mắt=false. Ghi chú: 
- P10 (S04-F000009, S04-F000039): pHash=false, DINOv3=true, metadata=true, kiểm mắt=false. Ghi chú: 
- P12 (S04-F000021, S04-F000042): pHash=false, DINOv3=true, metadata=true, kiểm mắt=false. Ghi chú: lỗi ảnh
- P14 (S05-F000039, S05-F000042): pHash=true, DINOv3=true, metadata=true, kiểm mắt=false. Ghi chú: 
- P17 (S05-F000021, S05-F000033): pHash=false, DINOv3=true, metadata=true, kiểm mắt=false. Ghi chú: lỗi ảnh
- P20 (S04-F000006, S04-F000042): pHash=false, DINOv3=true, metadata=true, kiểm mắt=false. Ghi chú: lỗi ảnh
- P21 (S05-F000015, S05-F000036): pHash=false, DINOv3=true, metadata=true, kiểm mắt=false. Ghi chú: 

## Cặp không thể đánh giá
- P01 (S03-F000021, S03-F000042): không nhìn rõ để chọn nên chọn bừa; một trong hai ảnh đen, không đủ thông tin
- P02 (S03-F000021, S03-F000030): không nhìn rõ để chọn nên chọn bừa; một trong hai ảnh đen, không đủ thông tin
- P07 (S03-F000021, S03-F000033): không nhìn rõ để chọn nên chọn bừa; một trong hai ảnh đen, không đủ thông tin
- P08 (S03-F000021, S03-F000036): không nhìn rõ để chọn nên chọn bừa; một trong hai ảnh đen, không đủ thông tin
- P11 (S03-F000018, S04-F000027): lỗi ảnh
- P18 (S03-F000021, S03-F000039): không nhìn rõ để chọn nên chọn bừa
- P22 (S03-F000003, S06-F000039): không nhìn rõ để chọn nên chọn bừa

## Thu bù
- ngay_do_thi: thu thêm tối thiểu 1 cảnh độc lập, không chỉ thêm frame từ clip cũ.
- ngay_cao_toc: thu thêm tối thiểu 3 cảnh độc lập, không chỉ thêm frame từ clip cũ.
- dem_do_thi: thu thêm tối thiểu 1 cảnh độc lập, không chỉ thêm frame từ clip cũ.
- dem_cao_toc: thu thêm tối thiểu 2 cảnh độc lập, không chỉ thêm frame từ clip cũ.
