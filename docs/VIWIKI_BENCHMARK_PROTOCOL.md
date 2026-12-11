# Thiết kế đánh giá điều hướng tiếng Việt

Chốt trước khi đọc nhãn validation và test. Mục tiêu là lặp lại phép so sánh giữa lịch sử click và cấu trúc hyperlink trên tập mã bài đã crawl. Đây là nghiên cứu hồi cứu có điều kiện theo mẫu chọn tháng 12.

| Thành phần | Quyết định |
|---|---|
| Quần thể quan sát | 10.000 page ID của corpus viwiki. Giữ bài thường ở namespace 0 đã tồn tại trong dump ngày 01/05/2026. Các bài hình thành sau đó hoặc là redirect tại snapshot được ghi riêng. |
| Đồ thị H | Trích wikilink tĩnh trong wikitext tháng 5 bằng cùng bộ trích của corpus. Tra tiêu đề và giải chuỗi redirect bằng danh mục namespace 0 trong cùng dump. Chỉ giữ cạnh giữa hai bài của corpus ở snapshot. |
| Dữ liệu hành vi | Wikimedia Clickstream viwiki theo tháng, giữ chuyển tiếp `type=link`. Áp dụng ngưỡng công bố và chính sách cách ly khóa trùng của benchmark gốc. Nhãn của query đến bài ngoài ứng viên vẫn tính trong mẫu số full. |
| Lần chạy chính | Train tháng 3–5/2026, validation tháng 6, primary test tháng 7, kiểm tra cùng ranking vào tháng 8. |
| Chọn nguồn và so sánh | Bộ lọc bậc ra 5–500 trên H nội bộ, lấy tối đa 50 nguồn mỗi tầng traffic train bằng hash seed 2026. Context chính là đồ thị cảm sinh gồm các nguồn và toàn bộ đích nội bộ đi ra từ chúng. |
| Mô hình và chỉ số | Dùng lưới tham số, thứ tự phá hòa, Markov, HITS, PPR, Node2Vec, fusion, các baseline và ablation như benchmark gốc. Chọn theo full macro NDCG@10 trên validation. Ghi predictions trước khi mở từng test. |
| So sánh chính | Chênh full macro NDCG@10 giữa score fusion và Markov backoff. Báo khoảng 95% bootstrap theo nguồn, 2.000 lần, seed 2026. Kèm Recall@5/10/20, MRR@10, kết quả có trọng số, độ phủ và số nguồn có nhãn. |
| Độ ổn định | Ba cửa sổ tiếp theo dùng ba tháng train, một tháng validation, một tháng test. Test tháng 9/10/11; cùng H và query. Kiểm tra tie-break, adaptive fusion, CycleRank, Node2Vec nhiều seed. Kiểm tra boundary trên toàn cohort lịch sử so với context thu nhỏ, panel bổ sung và năm lần tráo cạnh giữ bậc. |

Việc chọn corpus tháng 12 có thể ưu tiên những bài còn tồn tại hoặc quanh 20 chủ đề hạt giống. Chỉ ID thành viên của corpus được mang ngược về tháng 5. Tiêu đề, nội dung, redirects, bậc, ứng viên và điểm đồ thị đều lấy từ dữ liệu lịch sử. Mẫu số full còn chịu ngưỡng công bố của Wikimedia. Chênh số điểm giữa hai ngôn ngữ chịu ảnh hưởng của độ phủ và cách chọn corpus.

[Corpus tiếng Việt](VIWIKI_CORPUS.md) · [Lưới tham số](../configs/study-vi.toml) · [Kho lịch sử viwiki tháng 5](https://dumps.wikimedia.org/viwiki/20260501/) · [Kho Clickstream của Wikimedia](https://dumps.wikimedia.org/other/clickstream/)
