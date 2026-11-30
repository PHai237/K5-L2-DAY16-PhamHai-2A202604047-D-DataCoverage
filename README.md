# Day 16 · D — Tìm lỗ hổng độ phủ bị che bởi ảnh gần trùng

**Trạng thái: chưa chạy dữ liệu thật.** Mẫu gốc của Vin nằm ở `README_template.md`. Điền mã nhóm và đóng góp thật trước khi nộp.

## Chạy nhanh trên Windows

Cần Python 3.10–3.12 (64 bit), mạng Internet, dung lượng trống cho PyTorch và video. Giải nén vào một thư mục, mở PowerShell tại thư mục có `run.ps1`:

```powershell
powershell -ExecutionPolicy Bypass -File .\run.ps1
```

Script cài PyTorch CPU, tải 6 video Commons, lấy 90 frame, tải DINOv3 ViT-S/16 (~86 MB weights; PyTorch lớn hơn), tính điểm và mở trình duyệt để kiểm 6 cảnh + 24 cặp. Đọc giấy phép model trước khi nhập YES. Nếu mạng lỗi, chạy lại cùng lệnh (video đã tải được sẽ dùng lại; không ghi đè review đã lưu). Nếu trang review không tự mở, copy URL localhost từ PowerShell. Không tải ảnh lên dịch vụ AI. Sau khi bấm lưu, xem `results/REPORT_RESULTS.md` và gửi ZIP thư mục (bỏ `.venv`, `data/videos`; giữ `data/frames` nếu gửi riêng cho người được phép kiểm). Không commit `data/` lên GitHub. Không gửi token, thông tin bí mật.

Chạy từng bước nếu cần (sau khi đã cài dependency):

```powershell
.\.venv\Scripts\python.exe prepare.py prepare
.\.venv\Scripts\python.exe compare.py compare
.\.venv\Scripts\python.exe review.py
```

Nếu không dùng trình duyệt, điền `review/scenes.csv` và `review/pairs.csv` thủ công, sau khi thực sự kiểm quyền và hình ảnh chạy:

```powershell
.\.venv\Scripts\python.exe prepare.py finalize --reviewer "Tên người thực sự kiểm quyền" --confirm-rights
```

## Vấn đề và nghiên cứu

Theo slide 18, DINOv3 dùng trích đặc trưng thị giác, tìm ảnh tương tự, phân cụm và phát hiện gần trùng. Slide 45 yêu cầu so sánh độ phủ trước/sau gộp, đặt ngưỡng rồi kiểm bằng mắt, không đồng nhất cụm embedding với cảnh độc lập. Giả thuyết: số ảnh có thể che lấp thiếu cảnh; DINOv3 có thể tìm các cặp tương tự mà pHash bỏ sót, nhưng cũng có thể gộp nhầm ảnh cùng loại nội dung.

- Tài liệu: [DINOv3 paper](https://arxiv.org/abs/2508.10104), [model card và ví dụ embedding](https://huggingface.co/timm/vit_small_patch16_dinov3.lvd1689m), [OpenCV DCT](https://docs.opencv.org/4.x/d2/de8/group__core__array.html).
- pHash: ảnh xám 32×32, DCT, 8×8 hệ số đầu, ngưỡng trung vị, khoảng cách Hamming ≤ 8.
- DINOv3 ViT-S/16: checkpoint timm, embedding 384 chiều, preprocessing theo model config, L2 normalize, cosine ≥ 0.95. Không train. Ngưỡng là lựa chọn thử nghiệm ban đầu, không phải chuẩn ngành; không chỉnh theo nhãn review. [DINOv3 License](https://huggingface.co/timm/vit_small_patch16_dinov3.lvd1689m/blob/main/LICENSE.md).
- So sánh cùng 24 cặp: tối đa 6 cặp ngẫu nhiên mỗi tổ hợp dự đoán của hai phương pháp, bù ngẫu nhiên nếu thiếu (seed 16). Người kiểm không thấy score trong UI. Không suy rộng precision/recall trên mẫu phân tầng này ra toàn bộ pool.
- Độ phủ: đối chứng đếm ảnh, đề xuất đếm cảnh đã xác minh bằng metadata và nhìn ảnh. DINOv3/pHash hỗ trợ kiểm gần trùng, không tự chứng minh cảnh độc lập.

## Dữ liệu và quyền sử dụng

Dự kiến 6 video Wikimedia Commons, 15 frame mỗi clip, bắt đầu khoảng giây 1 và cách khoảng 0,1 giây. Trục ánh sáng × loại đường; quota 3 cảnh mỗi ô, do nhóm chọn để thử nghiệm. Phân loại đề xuất chỉ là gợi ý, phải kiểm lại. `unknown` nếu chưa xác định. Nguồn và tác giả xuất ra `SOURCES.md`. Manifest ban đầu đánh dấu review/excluded, chỉ chuyển thành allowed/pool sau khi người kiểm xác nhận. Nếu có nguồn không được phép hoặc chuyển cảnh, không tick xác nhận; cần loại/chia lại dữ liệu trước khi chạy. Dữ liệu cũ, ít nguồn, không đại diện giao thông Việt Nam; cùng một video chỉ được xem là một cảnh khi xác minh đoạn đã trích. Không chia sẻ ảnh/video gốc hoặc weights mặc định. Nếu chia sẻ ảnh dẫn xuất, tuân thủ giấy phép, ghi công và ShareAlike nếu áp dụng.

## Cài đặt và chạy lại

Xem lệnh trên; `versions.txt` và `results/model_run.json` ghi phiên bản/cấu hình thật sau chạy. Có thể demo `python analyze.py` sau finalize.

## Đối chứng và kết quả

Chưa có số liệu thực nghiệm. Sau khi kiểm bằng mắt, lấy `results/REPORT_RESULTS.md`, `results/coverage.csv`, `results/method_comparison.csv`, `results/error_cases.csv`. `evidence/pairs.csv` giữ schema mẫu và ghi grouped theo mã cảnh, không theo ngưỡng embedding. Các dự đoán pHash/DINOv3 nằm riêng trong `review/pairs.csv` và `results/all_pair_scores.csv`. Nêu tử số/mẫu số cho mọi tỷ lệ.

## Phân tích lỗi và bước tiếp theo

Chưa có ca sai đã kiểm. pHash có thể nhầm khi bố cục tương tự; DINOv3 có thể nhầm hai cảnh khác nhau cùng nội dung hoặc bỏ sót ảnh thay đổi mạnh. Xem ca sai thật, mô tả nguyên nhân từ ảnh; thu bù cảnh độc lập trong ô thiếu thay vì thêm frame cùng clip.

## Demo và đóng góp

[Điền tên/MSSV, việc thực tế của từng người, bước demo và ca sai đã giải thích.] Mở `submission.json` điền group_id và chỉ đổi status=completed sau khi hoàn thiện báo cáo, quyền, số liệu và đóng góp. Giữ nguyên schema và track. Nộp repo có quyền xem theo Lab Coach.

## FiftyOne (tùy chọn, dùng sau khi kiểm mắt)

Slide 21 giới thiệu Dataset Zoo, Brain, Views và xuất kết quả; slide 49 minh họa tải COCO; slide 45 không cho gọi cụm embedding là cảnh độc lập nếu chưa kiểm chứng. Để không ảnh hưởng đánh giá mù, hãy hoàn thành `run.ps1` và lưu review trước khi xem điểm/cụm.

Mở PowerShell thứ hai trong thư mục dự án, với Python 3.11 64-bit đã cài:

```powershell
powershell -ExecutionPolicy Bypass -File .\fiftyone.ps1
```

Môi trường `.fo-venv` tách riêng, không ảnh hưởng PyTorch và quy trình chính. App tại localhost:5151. Trong Views, chọn `near_duplicate_candidates`, `review_errors`, `verified_scenes`, `unknown_coverage`. Mở panel Embeddings và chọn `dino_pca`; dùng similarity search với index `dino_similarity` để xem hàng xóm. Không tính lại DINOv3: dùng đúng embedding đã lưu. `candidate_cluster` là thành phần liên thông của các cạnh cosine ≥ 0.95 (có thể nối bắc cầu), không phải mã cảnh. `results/fo_candidates.csv` chứa ID, đường dẫn, nguồn, quyền, mã nhóm, mã cảnh đã kiểm, cụm đề xuất, hàng xóm gần nhất và cờ lỗi đã kiểm. Không cần FiftyOne để xuất CSV: `.\.venv\Scripts\python.exe fo_demo.py export`.

### Dataset Zoo: nguồn tham khảo riêng

```powershell
powershell -ExecutionPolicy Bypass -File .\fiftyone.ps1 -Mode zoo
```

Tải tối đa 60 ảnh COCO validation có lớp giao thông (car, bus, truck, motorcycle), seed 16; lần đầu có thể tải tệp annotation lớn. Xem `results/zoo_inventory.csv`, kiểm từng ID và URL giấy phép trước khi dùng. Tất cả ảnh Zoo mặc định `reference_only`, `rights_status=review`, `scene_id=unknown`; không đưa vào manifest/pool, quota hay kết quả 90 frame. Không bắt buộc chạy Zoo. Không mở hai phiên cùng port 5151; đóng phiên trước khi chuyển mode.

Tài liệu: [FiftyOne similarity search](https://docs.voxel51.com/user_guide/similarity.html), [Brain API](https://docs.voxel51.com/api/fiftyone.brain.html), [Dataset Zoo](https://docs.voxel51.com/user_guide/dataset_zoo/index.html). Nếu App/MongoDB lỗi, vẫn dùng giao diện review chính và CSV để demo. Không ghi nhận đã chạy FiftyOne/Zoo trong báo cáo nếu chưa chạy thật.
