# Mở rộng đích giúp dự đoán điều hướng Wikipedia tiếng Việt đến đâu?

**Kết quả vi-full-v1 · 12/12/2026**

Khi BFS đã tải 100.000 bài, cho phép xếp hạng cả đích liên kết trực tiếp chưa tải nội dung làm NDCG@10 tháng 7 tăng từ **0,3343 lên 0,4079**. Cách này cần một danh mục giải mã tiêu đề và chuyển hướng. Khi mọi đích đã sẵn có, thêm PageRank cục bộ vào lịch sử click chưa cho thấy lợi ích. Phần lớn khoảng cách tới chuẩn toàn phần ở mốc 100.000 bài xuất phát từ **bài nguồn chưa được tải**.

[Giao thức](../../../docs/VIWIKI_FULL_PROTOCOL.md) · [Nguồn đã khóa](../research/frozen-v1/manifest.json) · [Lưới validation](validation.csv) · [Dấu dự đoán](freeze.json) · [Kết quả ghép cặp](contrasts.csv) · [Kiểm tra chéo](verification.json)

## 1. Ba phép so sánh chính

Đồ thị ngày 01/05/2026 gồm 1.300.130 bài và 9.632.559 cạnh. Lịch sử tháng 3–5 xác định số lượt chuyển đi từ bài hiện tại đến từng đích (Count). Tháng 6 có 977 trong 5.250 bài dev có nhãn. Lưới chọn khối lượng giả đếm τ bằng 1 cho PPR và 10 cho độ phổ biến và vị trí. Tháng 7 có 3.904 trong 21.000 nguồn đánh giá có nhãn, gồm 27.120 cặp và 1.274.112 lượt. Trong đó, 528 cặp có đích chưa giải được ID vẫn tính vào mẫu số.

Mỗi dòng đo chênh lệch NDCG@10 trên cùng bài nguồn, tính trọng số nghịch đảo xác suất lấy mẫu. Khoảng 98,33% hiệu chỉnh Bonferroni cho ba câu hỏi chính ở tháng 7, dùng 5.000 lần bootstrap theo tầng nguồn và lấy lại seed cho RQ3.

| Câu hỏi | Chênh lệch tháng 7 | Khoảng 98,33% | Kết luận |
|---|---:|---:|---|
| RQ1 · Count+PPR trừ Count | −0,0024 | [−0,0093, +0,0042] | Chưa xác nhận cải thiện |
| RQ2 · Chênh lệch RQ1 ở nhóm 0–99 lượt trừ nhóm từ 100 lượt | −0,0049 | [−0,0193, +0,0088] | Chưa xác nhận lợi ích lớn hơn khi ít lịch sử |
| RQ3 · BFS mở trừ đóng ở 100.000 bài | **+0,0736** | **[+0,0665, +0,0810]** | Mở đích giúp tăng điểm |

![Ba chênh lệch theo tháng cùng khoảng bootstrap](effects.png)

**Tháng 8** lặp lại mức tăng của RQ3 với +0,0733, khoảng 95% từ +0,0675 đến +0,0794. Count+PPR kém Count 0,0097 điểm trong tháng này, khoảng 95% từ −0,0161 đến −0,0036. Không suy rộng kết luận đó cho PPR toàn mạng. PPR ở đây chỉ dùng đồ thị cảm sinh của nguồn và các đích trực tiếp, tối đa 501 nút.

## 2. Tìm nguồn, mở đích và tính điểm

**Đóng** chỉ cho phép hai đầu cạnh đều đã tải. **Mở** cần tải bài nguồn và có thể tra mọi đích trực tiếp bằng danh mục chung. Cả hai giữ nguyên điểm Count và phá hòa. Nguồn có nhãn nhưng chưa tải nhận 0. Nguồn không có nhãn nằm ngoài trung bình điểm. Bản chuẩn dùng toàn bộ nguồn và đích.

Ở mốc BFS 100.000, trung bình qua 10 seed tháng 7, Count toàn phần đạt 0,7012. Có thể phân rã chênh lệch giữa toàn phần và đóng như sau.

| Thành phần | Điểm | Diễn giải |
|---|---:|---|
| Toàn phần trừ mở | 0,2933 | Mất điểm do chưa tải nguồn |
| Mở trừ đóng | 0,0736 | Phần lấy lại khi cho phép đích chưa tải |
| Toàn phần trừ đóng | 0,3669 | Khoảng cách ban đầu |

Khoảng **80%** phần điểm còn thiếu so với chuẩn toàn phần đến từ việc chưa tìm được nguồn. Mở đích có cả trường hợp thất bại. Trung bình mỗi seed có khoảng 940 nguồn tăng điểm và 79 nguồn giảm điểm, do các đích được thêm có thể đẩy một đích đúng xuống hạng thấp hơn. [Phân rã từng seed](mechanism.csv)

Nếu chỉ xét nguồn đã tải có nhãn và **giữ nguyên đích mở**, bổ sung hàng liên kết của các đích chưa tải làm điểm Count+PPR tăng từ 0,7301 lên 0,7316. Đây là so sánh phụ trên mẫu số hẹp hơn. Để có đủ lân cận cho tất cả nguồn đánh giá đã tải cần đọc thêm trung bình 27.757 bài khác nhau, khoảng 326 MB wikitext mỗi seed. [Chi phí lân cận](neighborhood_cost.csv)

## 3. Chiến lược nào tận dụng ngân sách tốt?

Mỗi chiến lược được mô phỏng từ cùng 10 bộ khởi tạo. Cột tìm thấy nguồn tính theo trọng số thiết kế trên nhóm có nhãn tháng 7. Cột tỷ lệ chuẩn chia điểm đóng cho Count toàn phần.

| Chiến lược tại 100.000 bài | Tìm thấy nguồn có nhãn | Đóng | Mở | Tỷ lệ chuẩn | Dung lượng văn bản tương ứng |
|---|---:|---:|---:|---:|---:|
| Ngẫu nhiên từ hàng chờ | 47,40% | 0,2045 | 0,3356 | 29,16% | 1,19 GB |
| BFS | 55,82% | 0,3343 | 0,4079 | 47,67% | 1,35 GB |
| Ưu tiên số liên kết vào đã quan sát | 79,03% | 0,5171 | 0,5680 | 73,75% | 1,66 GB |
| Ưu tiên theo lượt đến trong train | 89,88% | 0,6401 | 0,6419 | **91,29%** | 1,55 GB |

![Tỷ lệ điểm so với chuẩn và so sánh tại ngân sách 100.000](budget.png)

**Khi chỉ biết các liên kết đã đọc**, ưu tiên bài được nhiều nguồn đã tải trỏ tới đạt điểm đóng cao nhất trong ba chiến lược ở mốc 100.000. **Khi có thêm thống kê lượt đến trong train**, ưu tiên theo lượt đến đạt trên 90% chuẩn ở mốc 100.000, tương đương 7,69% số bài. Kết quả đó lặp lại trong cả năm tháng. Đây là một chính sách dùng thêm thông tin. Không coi số bài như một thước đo đầy đủ cho chi phí tải.

Với ba chính sách còn lại, 500.000 là mốc đầu tiên được thử đạt 90% trong từng tháng. Không có phép đo giữa 100.000 và 500.000. Tại 500.000, điểm tháng 7 hội tụ quanh 0,6925 ở cả bốn chính sách. Không có lần khởi động lại nào tới mốc 100.000, còn tại 500.000 đã có 18.122–21.607 lần lấy thêm một ID từ danh mục khi hàng chờ rỗng. Vì vậy độ phủ ở mốc lớn phụ thuộc khả năng khởi động lại. [Đường cong và biên theo seed](curves.csv) · [Dữ liệu từng lần chạy](crawl.csv) · [Chi phí và số lần khởi động lại](traversal.csv)

## 4. Xếp hạng khi mọi nguồn và đích đều sẵn có

Tất cả mô hình dùng cùng tập đích. Trong tháng 7, tập này bao phủ 81,12% cặp và 79,89% lượt theo trọng số thiết kế. Trần NDCG@10 trên các đích hợp lệ là 0,8466. Cột cuối tính Recall@10 trên đích chưa có số đếm train từ nguồn đang xét, chỉ cho nhóm có ít nhất một đích loại này (1.500 nguồn).

| Mô hình | NDCG@10 | Recall@10 | MRR@10 | Recall đích chưa thấy |
|---|---:|---:|---:|---:|
| Uniform, phá hòa cố định | 0,2073 | 0,3420 | 0,2264 | 0,2681 |
| Độ phổ biến | 0,2074 | 0,3601 | 0,1975 | 0,2572 |
| PPR cục bộ | 0,1763 | 0,3044 | 0,1828 | 0,2467 |
| Count | 0,7012 | 0,6961 | 0,7769 | 0,2311 |
| Count + độ phổ biến | 0,6966 | 0,6890 | 0,7717 | 0,2138 |
| Count + PPR | 0,6988 | 0,6921 | 0,7732 | 0,2184 |
| Count + vị trí tráo | 0,6989 | 0,6952 | 0,7728 | 0,2313 |
| Count + vị trí thật | **0,7142** | **0,7248** | **0,7796** | **0,3289** |

**Phát hiện bổ sung.** Thứ tự wikilink đầu tiên trong wikitext giúp Count tăng 0,0130 điểm tháng 7, khoảng 95% [0,0065, 0,0194]. So với tráo thứ tự trong từng bài, mức tăng là 0,0153 [0,0092, 0,0217]. So với Count+Pop, mức tăng là 0,0175 [0,0118, 0,0235]. Đây là đối chứng bổ sung trước khi xem kết quả với khoảng riêng từng phép. Vị trí không nằm trong ba kiểm định chính và không cho biết hiệu quả nhân quả của thay đổi giao diện.

| Lịch sử nguồn | Có nhãn / đã chọn | Count | Count+PPR | Count+vị trí |
|---|---:|---:|---:|---:|
| 0 | 139 / 16.000 | 0,2135 | 0,1937 | 0,2775 |
| 1–99 | 940 / 2.000 | 0,6838 | 0,6832 | 0,6960 |
| 100–999 | 1.836 / 2.000 | 0,8071 | 0,8071 | 0,8104 |
| ≥ 1.000 | 989 / 1.000 | 0,8712 | 0,8710 | 0,8713 |

Việc lấy nhiều bài ở tầng 0 chỉ mang lại 139 nguồn có nhãn. Tại tầng này mọi điểm Count đều bằng 0, thứ tự do hash quyết định. Số 0 phản ánh thiếu số đếm quan sát được. Với Count, trung bình đều trên 3.904 nguồn có nhãn là 0,7726, trung bình theo thiết kế là 0,7012 và trung bình theo thiết kế nhân lưu lượng là 0,8376. Câu trả lời phụ thuộc cách cân các nguồn. [Tất cả mô hình, tầng và tháng](ranking.csv)

## 5. Khi giữ nguyên dự đoán qua năm tháng

| Tháng | Có nhãn | Count | Count+PPR | Count+vị trí | BFS mở trừ đóng tại 100K |
|---|---:|---:|---:|---:|---:|
| 7 | 3.904 | 0,7012 | 0,6988 | 0,7142 | +0,0736 |
| 8 | 3.922 | 0,7096 | 0,6999 | 0,7165 | +0,0733 |
| 9 | 3.793 | 0,7033 | 0,6985 | 0,7156 | +0,0757 |
| 10 | 3.684 | 0,7119 | 0,7091 | 0,7300 | +0,0764 |
| 11 | 3.628 | 0,6916 | 0,6918 | 0,7102 | +0,0759 |

Có 2.916 nguồn có nhãn đủ năm tháng. Các tháng dùng chung dự đoán và nhiều bài nguồn nên không phải năm lần thử độc lập. Nhóm 21.000 nguồn không trùng 9.947 bài lõi cũ, nhưng các tháng này từng được dùng trên mẫu khác. Đồ thị tĩnh bỏ qua một số liên kết sinh ra khi render. Mẫu chính giới hạn 5–500 đích trực tiếp và loại nhóm lõi chọn hồi cứu. Không suy rộng kết quả cho toàn bộ độc giả hoặc mọi bài trên Wikipedia. [Giao giữa các tháng](overlap.csv) · [Kiểm tra nhãn và checksum kết quả](evaluation.json)

## 6. Chi phí, kiểm tra và tái lập

Các mốc dưới đây đo một lần chạy trên máy cục bộ, dùng bảng Parquet có sẵn. Không bao gồm thời gian thu bản lưu hoặc chi phí phục vụ mạng. Bốn bảng đồ thị dùng chung chiếm khoảng 64,34 MiB. Các mảng chỉ mục và cạnh CSR dùng khoảng 46,7 MiB, thứ tự danh mục 10 seed khoảng 49,6 MiB. Dung lượng văn bản ở mục 3 cộng số byte UTF-8 tương ứng các trang được chọn, không phải byte truyền qua mạng.

| Bước | Thời gian thực | CPU | Bộ nhớ đỉnh ghi nhận |
|---|---:|---:|---:|
| Xác minh và chuẩn bị CSR, danh mục và pilot | 7,01 s | 11,51 s | 905 MiB |
| 40 lượt mô phỏng với 4 tiến trình, tính cả chuẩn bị | 24,46 s | 52,97 s riêng các vòng duyệt | Tối đa 414 MiB trên từng worker |
| Chọn τ, tính trên nguồn dev có nhãn | 3,67 s | 3,95 s | 562 MiB |
| Tạo hạng, mặt nạ crawl và đối chứng PPR | 34,12 s | 34,11 s | 650 MiB |
| Chấm 5 tháng và bootstrap | 24,98 s | 26,15 s | 775 MiB |

Thời gian tạo dự đoán bình quân khoảng 1,62 ms trên một nguồn, gồm nhiều mô hình và ghi dữ liệu. Số đo bộ nhớ là đỉnh tích lũy của từng tiến trình, không cộng được thành đỉnh đồng thời của máy. [Chuẩn bị](setup.csv) · [Thử chi phí](pilot.csv) · [Danh mục](catalog_cost.csv) · [Toàn bộ thời gian mô phỏng](crawl_time.json) · [Chọn tham số](selection.json)

**Xác minh.** 21.000 lần giải PPR chính và 26.777 lần giải bổ sung sau khi dùng lại các mặt nạ giống nhau đều đạt ngưỡng 10⁻¹⁰. Dữ liệu dự đoán đã khóa trước khi chấm tháng 7. Bộ kiểm tra dựng lại 280 tiền tố tải và đối chiếu NDCG bằng hàm gốc cho 151.448 trường hợp mô hình–nguồn–tháng và 189.310 trường hợp BFS–nguồn–seed–tháng. Sai số lớn nhất 5,55 × 10⁻¹⁶. Đây là kiểm tra chéo cách chấm trên thứ hạng đã lưu. [Biên bản](verification.json)

### Chạy lại từ thư mục gốc

Làm theo [hướng dẫn tái lập v1.0.0](../../../docs/REPRODUCE_V1.md) để cài môi trường và khôi phục các đầu vào cần thiết. Gói tái lập chứa dự đoán và thứ tự crawl trong `results/vi-full-v1/`. Tệp NPZ lưu thứ tự đầy đủ và mốc đầu tiên mà mỗi nguồn, đích xuất hiện, nhờ đó dựng lại chính xác tập đóng ở từng ngân sách trước khi cắt top 20.

Kiểm tra bản hiện tại bằng các lệnh sau.

```sh
export PYTHONPATH=src
.venv/bin/python scripts/freeze_vi_full.py verify
.venv/bin/python -m unittest discover -s tests -p 'test_vi*.py'
.venv/bin/python scripts/verify_vi_full_results.py
```

Để dựng lại từ đầu, dùng bản sao nghiên cứu có đủ đầu vào và chưa có thư mục kết quả `results/vi-full-v1/` hoặc báo cáo `reports/viwiki-2026/full-v1/`. Bước dự đoán không ghi đè bản đã khóa. Dấu thời gian, tài nguyên và checksum tệp chứa chúng thay đổi giữa các lần chạy.

```sh
export PYTHONPATH=src
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
.venv/bin/python -m wikinav.full_crawl
.venv/bin/python -m wikinav.full_predict
.venv/bin/python -m wikinav.full_evaluate
.venv/bin/python scripts/verify_vi_full_results.py
.venv/bin/python scripts/plot_vi_full_results.py
```
