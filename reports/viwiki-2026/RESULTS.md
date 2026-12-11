# Xếp hạng bài Wikipedia tiếng Việt mà người đọc sẽ mở tiếp theo

**Lịch sử chuyển trang là tín hiệu mạnh nhất trong phép so sánh chính.** Khi dùng dữ liệu tháng 6 để chọn tỷ trọng giữa Markov và Personalized PageRank (PPR), mô hình chọn 100% điểm Markov. Vì vậy hai cách xếp hạng cho cùng kết quả trên tháng 7 và tháng 8. Dù vậy, cấu trúc liên kết vẫn giúp tìm một số đích chưa có lượt chuyển tiếp được công bố trong giai đoạn huấn luyện. [Bảng điểm](main/tables/metrics.csv) · [Tham số đã chốt](main/tables/selected_parameters.csv) · [Demo theo bài](main/demo.html)

**Thí nghiệm mở rộng.** Một nghiên cứu tiếp nối đo phần điểm tăng nhờ đưa các đích ngoài tập ban đầu vào danh sách ứng viên và kiểm tra giá trị của thứ tự liên kết trong wikitext. Nghiên cứu dùng thêm 200 bài nguồn tách khỏi các nhóm đã đánh giá ở benchmark này. [Đóng góp và kết quả mở rộng](expansion/RESULTS.md)

## Từ 10.000 bài crawl đến 200 bài nguồn để đánh giá

| Dữ liệu | Cách dùng |
|---|---|
| Crawl ngày 8–9/12/2026 | 10.000 mã bài khác nhau, 500 bài có thêm HTML cùng phiên bản. Lấy danh sách mã bài làm phạm vi nghiên cứu. |
| Bản lưu Wikimedia ngày 01/05/2026 | Trong 10.000 mã, tìm thấy 9.947 bài có wikitext dùng được. Có 48 mã vắng mặt và 5 mã là trang chuyển hướng. Dựng lại tiêu đề, chuyển hướng và 294.767 cạnh có hướng giữa các bài ở thời điểm này. |
| Clickstream tiếng Việt tháng 3–11/2026 | Dùng số lượt chuyển tiếp giữa các bài mà Wikimedia công bố. Huấn luyện chính bằng tháng 3–5, chọn tham số trên tháng 6, chốt thứ hạng rồi đánh giá tháng 7 và tháng 8. |
| Mẫu đánh giá chính | Chọn 200 bài nguồn, 50 bài ở mỗi tầng lưu lượng huấn luyện, từ các bài có 5–500 liên kết đi ra trong tập. Giữ các nguồn và mọi đích nội bộ đi trực tiếp từ chúng. Đồ thị tính điểm có 3.772 bài và 152.184 cạnh. |

Đích ứng viên của mỗi nguồn là các bài mà nguồn liên kết tới trong tập lịch sử. Điểm **full macro NDCG@10** lấy trung bình theo bài nguồn có nhãn, ưu tiên những đích được mở nhiều và xếp gần đầu. Mẫu số dùng mọi đích quan sát được, kể cả đích nằm ngoài tập ứng viên. Tháng 7 có 131/200 nguồn có nhãn, trong đó 93 nguồn có ít nhất một đích ứng viên nhận lượt chuyển tiếp. Các ứng viên bao phủ 29.722/81.350 lượt (36,54%). Tháng 8 có 127/200 nguồn có nhãn và độ phủ là 39,35%. [Bảng độ phủ](main/tables/coverage.csv) · [Thiết kế và cách lấy mẫu](../../docs/VIWIKI_BENCHMARK_PROTOCOL.md) · [Bản lưu Wikimedia tháng 5](https://dumps.wikimedia.org/viwiki/20260501/) · [Wikimedia Clickstream](https://meta.wikimedia.org/wiki/Research:Wikipedia_clickstream)

## Các phương pháp trên cùng tập ứng viên

| Phương pháp | Tháng 7 | Tháng 8 |
|---|---:|---:|
| Thứ tự ngẫu nhiên cố định khi các điểm bằng nhau (Uniform) | 0,0875 | 0,1181 |
| Độ phổ biến toàn cục theo lượt truy cập | 0,1356 | 0,1480 |
| HITS | 0,0547 | 0,0604 |
| Personalized PageRank trên liên kết | 0,1522 | 0,1615 |
| Node2Vec trên liên kết, seed 17 | 0,2249 | 0,2491 |
| Node2Vec trên liên kết gắn trọng số click, seed 17 | 0,3647 | 0,4142 |
| Markov backoff theo lịch sử chuyển tiếp | **0,4594** | **0,5092** |
| Kết hợp điểm Markov và PPR | **0,4594** | **0,5092** |
| PPR trên liên kết gắn trọng số click và làm trơn | 0,4627 | 0,5115 |

Trong so sánh chính, chênh lệch giữa kết hợp điểm và Markov bằng 0 ở cả hai tháng. Tháng 7, PPR chỉ dùng liên kết thấp hơn Markov 0,3072 điểm, với khoảng tin cậy bootstrap 95% từ −0,3602 đến −0,2572. Khi cố định hệ số damping và chỉ thêm trọng số click cho các cạnh, PPR tăng 0,3171 điểm (khoảng 95% từ 0,2678 đến 0,3675). Trong phép đối chứng Node2Vec cùng siêu tham số, trọng số click mang lại mức tăng 0,1285 điểm (0,0966 đến 0,1614). Điều này cho thấy cần phân biệt phần đóng góp của cấu trúc và phần đến từ hành vi ghi trên cạnh. [Chênh lệch ghép cặp theo nguồn](main/tables/paired_bootstrap.csv)

Đã chạy 14 cấu hình chính và 14 cấu hình bổ sung để kiểm tra độ nhạy với lịch sử 1/2/3 tháng, trọng số cạnh, tham số và seed. Bảng đầy đủ có Recall@5/10/20, MRR@10, NDCG@10, các thước đo theo khối lượng click và hai cách tính trung bình. Có 11 hình về lưu lượng, bậc, sai số hội tụ, độ nhạy, chi phí và độ phủ. [Bảng đầy đủ](main/tables/metrics.csv) · [So sánh mô hình](main/figures/04_main_comparison.png) · [Danh sách hình](main/figure_inventory.json) · [Độ ổn định Node2Vec](main/tables/embedding_seed_stability.csv)

## Khi nào liên kết giúp ích?

Trong tháng 7, với các đích ứng viên có lượt chuyển tiếp kiểm tra nhưng chưa có lượt nào được công bố trong giai đoạn huấn luyện, PPR đạt macro Recall@10 là **11,07%**, Markov đạt **4,47%**. Nhóm này có 240 cặp nguồn–đích thuộc 66 nguồn. Trên toàn bộ nhãn, kể cả khi biết trước đích nào nhận click và xếp ứng viên tốt nhất có thể, trần full macro NDCG@10 tháng 7 là **0,4906**. Giới hạn của tập ứng viên giải thích một phần khoảng cách tới điểm tuyệt đối. [Phân tích theo lịch sử cạnh](main/tables/transition_sparsity.csv) · [Trần điểm theo tập ứng viên](mechanism/mechanism_diagnostics.json)

- **Đông Phi.** Tháng 7 ghi nhận 17 lượt đến *Châu Phi*. PPR xếp *Châu Phi* đầu tiên, đạt NDCG@10 bằng 0,5070. Mười gợi ý đầu của Markov không có đích nhận lượt chuyển tiếp được công bố trong tháng đó.
- **Long Xuyên (tỉnh).** Cả 10 lượt chuyển tiếp được công bố đều tới *Long Xuyên (thành phố)*. Markov xếp đúng đích này đầu tiên, đạt 1,0000. PPR xếp *An Giang* đầu tiên và đạt 0,0000. [Tra hai bài trong demo](main/demo.html) · [Quy tắc và danh sách chọn ví dụ](main/case_selection.json)

## Kết quả khi đổi tháng hoặc đổi đồ thị

Mỗi hàng dùng ba tháng gần nhất để huấn luyện, một tháng tiếp theo để chọn tham số, rồi mới đọc nhãn của tháng kiểm tra. Mỗi cửa sổ có 19 cấu hình, gồm cả CycleRank, kết hợp với tỷ trọng thay đổi theo lượng lịch sử, phá hòa bằng PPR và sáu lần huấn luyện Node2Vec. Có 107 nguồn có nhãn ở cả ba cửa sổ. [Điểm từng tháng và điểm trên cùng 107 nguồn](robustness/rolling.csv) · [Demo tháng 9–11](robustness/demo.html)

| Tháng kiểm tra | Nguồn có nhãn | Markov backoff | PPR liên kết | Kết hợp điểm | Chênh kết hợp − Markov, khoảng 95% |
|---|---:|---:|---:|---:|---|
| 09/2026 | 127 | 0,4666 | 0,1487 | 0,4666 | 0,0000 [0,0000 đến 0,0000] |
| 10/2026 | 120 | 0,4842 | 0,1803 | 0,4874 | +0,0032 [−0,0049 đến +0,0127] |
| 11/2026 | 123 | 0,4715 | 0,1508 | 0,4723 | +0,0007 [−0,0047 đến +0,0071] |

- **Mở rộng đồ thị.** Giữ nguyên ứng viên của 200 nguồn, mở rộng từ 3.772 lên 9.947 bài. PPR tháng 7 tăng từ 0,1522 lên 0,1547, chênh +0,0025 với khoảng 95% từ −0,0011 đến +0,0069. Trên hai nhóm bổ sung, mỗi nhóm 200 nguồn riêng biệt, Markov tháng 7 đạt 0,4695 và 0,4518. [So sánh ghép cặp](extensions/boundary_contrasts.json) · [Điểm các nhóm](robustness/controls.csv)
- **Tráo cạnh.** Trong năm đồ thị tráo cạnh, bậc vào, bậc ra và toàn bộ cạnh đi ra từ các nguồn được giữ nguyên. PPR tháng 7 còn 0,0629–0,0680 so với 0,1522 trên đồ thị quan sát. Các đường đi cụ thể giữa bài viết có đóng góp ngoài thông tin về bậc. Năm lần tráo là phép đối chứng mô tả. [Kết quả và cấu hình tráo cạnh](extensions/degree-null/freeze.json) · [Biểu đồ theo thời gian](robustness/rolling.png)

## Đối chiếu với bộ tiếng Tây Ban Nha

Cả hai benchmark đều cho thấy Markov là mốc so sánh mạnh, còn lợi ích trung bình của việc trộn thêm điểm cấu trúc chưa rõ. Cần đọc điểm số cùng với độ phủ. Trên kỳ kiểm tra chính, ứng viên của benchmark Tây Ban Nha bao phủ 95,54% số lượt chuyển tiếp được công bố, trong khi mẫu tiếng Việt bao phủ 36,54%. Hai thí nghiệm khác nhau về năm, cách chọn bài và phạm vi đích. Chênh lệch điểm tuyệt đối không đủ để suy ra khác biệt hành vi giữa hai cộng đồng. [Kết quả eswiki](../REPORT.md) · [Độ phủ eswiki](../generated/tables/coverage.csv) · [Độ phủ viwiki](main/tables/coverage.csv)

Phạm vi kết luận là tập bài quanh 20 chủ đề hạt giống và còn nhận diện được qua mã bài ở bản lưu tháng 5. Danh sách mã bài được chọn hồi cứu trong tháng 12, nên việc chọn mẫu có thể thiên về các bài còn tồn tại vào lúc crawl. Đồ thị mô tả các wikilink tĩnh trích được trong tập này. Wikimedia chỉ công bố số tổng hợp vượt ngưỡng của họ, vì vậy vắng một cặp trong dữ liệu có thể chỉ có nghĩa là cặp đó có ít lượt chuyển tiếp. [Nguồn và cách lấy corpus](../../docs/VIWIKI_CORPUS.md) · [Phương pháp Clickstream](https://meta.wikimedia.org/wiki/Research:Wikipedia_clickstream)

## Kiểm tra và tái lập

Cả hai demo chạy trực tiếp từ tệp HTML. Đã kiểm tra tìm bài, đổi tháng và đổi mô hình trong trình duyệt ngoại tuyến. Một lần chuẩn bị độc lập từ bản lưu và Clickstream tạo lại đúng checksum của cả bốn bảng Parquet, danh sách phiên bản lịch sử và danh sách liên kết đã trích. Phần kiểm tra chính tính lại 5.600 kết quả theo nguồn, mô hình và tháng từ điểm đã lưu. Phần mở rộng tính lại 29.000 kết quả và các khoảng tin cậy. Demo theo cửa sổ cho phép tra 4.200 tổ hợp bài nguồn, mô hình và tháng. [Biên bản kiểm tra chính](main/bundle_manifest.json) · [Kiểm tra mở rộng](extensions/verification.json) · [Dữ liệu nguồn và checksum](../../docs/evidence/acquisition-viwiki-2026.json)

Từ thư mục gốc repo, lệnh đầu kiểm tra gói kết quả chính bằng thư viện chuẩn của Python. Lệnh sau dùng Python 3.13, chuẩn bị môi trường, tải dữ liệu theo checksum và tái lập toàn bộ thí nghiệm. Script lấy danh sách chính xác 10.000 mã bài từ chỉ mục corpus trong repo và xuất lần chạy mới vào `reports/reproduced/viwiki-2026/`.

```sh
PYTHONPATH=src python3 -m wikinav.verify_bundle --folder reports/viwiki-2026/main
sh scripts/reproduce_vi_study.sh
```
