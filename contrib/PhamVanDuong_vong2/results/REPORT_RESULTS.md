# Kết quả thực nghiệm (sinh tự động)

Pool: 180 ảnh; 12 cảnh đã xác minh; 15 ảnh chưa rõ ô.

| Ô | Quota | Ảnh | Cảnh | Thiếu trước | Thiếu sau |
|---|---:|---:|---:|---:|---:|
| ngay_do_thi | 3 | 60 | 4 | 0 | 0 |
| ngay_cao_toc | 3 | 45 | 3 | 0 | 0 |
| dem_do_thi | 3 | 30 | 2 | 0 | 1 |
| dem_cao_toc | 3 | 30 | 2 | 0 | 1 |

| Phương pháp | TP | FP | FN | TN | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| pHash | 5 | 7 | 6 | 6 | 0.4167 | 0.4545 | 0.4348 |
| DINOv3 | 11 | 1 | 0 | 12 | 0.9167 | 1.0 | 0.9565 |
| Scene metadata | 11 | 7 | 0 | 6 | 0.6111 | 1.0 | 0.7586 |

Đánh giá được 24/24 cặp; loại 0 cặp không thể đánh giá khỏi toàn bộ chỉ số. Cặp được chọn theo nhóm dự đoán; không suy rộng các tỷ lệ này ra toàn bộ pool. Precision=TP/(TP+FP), recall=TP/(TP+FN). Cùng cảnh không nhất thiết gần trùng.

## Ca sai / bất đồng
- P01 (S01-F000006, S01-F000036): pHash=false, DINOv3=true, metadata=true, kiểm mắt=true. Ghi chú: 
- P03 (S12-F000015, S12-F000030): pHash=false, DINOv3=true, metadata=true, kiểm mắt=true. Ghi chú: 
- P04 (S11-F000006, S11-F000030): pHash=false, DINOv3=true, metadata=true, kiểm mắt=true. Ghi chú: 
- P05 (S11-F000015, S11-F000033): pHash=false, DINOv3=true, metadata=true, kiểm mắt=true. Ghi chú: 
- P06 (S11-F000006, S11-F000012): pHash=false, DINOv3=true, metadata=true, kiểm mắt=true. Ghi chú: 
- P11 (S03-F000021, S03-F000042): pHash=true, DINOv3=false, metadata=true, kiểm mắt=false. Ghi chú: S03-F000021 không nhìn thấy gì, còn S03-F000042 có thể thấy được cảnh đêm đô thị
- P12 (S03-F000021, S03-F000036): pHash=true, DINOv3=false, metadata=true, kiểm mắt=false. Ghi chú: S03-F000021 không nhìn thấy gì, còn S03-F000036 có thể thấy được cảnh đêm đô thị
- P15 (S08-F000024, S08-F000030): pHash=true, DINOv3=true, metadata=true, kiểm mắt=false. Ghi chú: có xe mới xuất hiện ở S08-F000030

## Cặp không thể đánh giá

## Thu bù
- dem_do_thi: thu thêm tối thiểu 1 cảnh độc lập, không chỉ thêm frame từ clip cũ.
- dem_cao_toc: thu thêm tối thiểu 1 cảnh độc lập, không chỉ thêm frame từ clip cũ.
