# Wikipedia Navigation Mining

**How Much of Vietnamese Wikipedia Must We Crawl?**

Đồ án Web Mining · IT4868E · Trường Công nghệ Thông tin và Truyền thông, Đại học Bách khoa Hà Nội

[**Đọc báo cáo PDF**](reports/final_report_original_template/Wikipedia_Navigation_Original_Template.pdf) · [Tải v1.0.0](https://github.com/kongwoang/wikipedia-navigation-mining/releases/tag/v1.0.0) · [Mã LaTeX](reports/final_report_original_template/Wikipedia_Navigation_Original_Template_Source.zip) · [Tái lập kết quả](docs/REPRODUCE_V1.md) · [Mẫu LaTeX HUST SoICT có logo](templates/HUST_SoICT_Report_Template.zip)

Khi người đọc đang ở một bài Wikipedia, ta nên xếp những liên kết nào lên đầu? Nhóm nghiên cứu câu hỏi này khi chỉ có thể tải một phần Wikipedia tiếng Việt. Cùng ngân sách **100.000 bài**, trên đồ thị tĩnh, cách chọn bài khiến điểm xếp hạng ở chế độ đóng tháng 7 chênh lệch từ **0,2045 đến 0,6401**.

## Bổ sung theo chương trình IT4868E

[Đối chiếu slide với code](docs/COURSE_ALIGNMENT.md) · [Thực nghiệm và cách chạy lại](reports/viwiki-2026/course-v2/README.md) · [Bảng điểm năm tháng](reports/viwiki-2026/course-v2/ranking.csv)

Chương 4 dùng một đồ thị minh họa gồm tám bài để giải thích công thức, mã giả, chi phí và cách cài đặt từng thuật toán. [Script kiểm chứng](scripts/verify_method_example.py) tạo các hàng số liệu cho ví dụ. Hình 4.13 tổng hợp thứ hạng của năm đích theo 15 quy tắc. Chương 5 trình bày cách chọn tham số, đánh giá và ước lượng độ bất định.

Chương 6 so sánh PageRank, HITS, PPR, Node2Vec, CycleRank, Markov và các cách kết hợp thứ hạng trên cùng tập đích. Tháng 7, HITS theo bài nguồn đạt 0,2661 so với 0,0954 của HITS toàn cục. Count + vị trí đạt 0,7142 trên toàn mẫu. Trong 139 nguồn có nhãn nhưng thiếu lịch sử, CycleRank đạt 0,4221 so với 0,2775 của Count + vị trí. Phần bổ sung dùng lại những tháng đã phân tích nên có tính khám phá. Bản phát hành v1.0.0 vẫn giữ báo cáo ban đầu.

## 100.000 bài có đủ không?

Trong mô phỏng, nếu biết trước số lượt chuyển đến từng bài trong ba tháng huấn luyện, ưu tiên bài có nhiều lượt đến đạt **91,29% điểm của Count trên toàn đồ thị** nhưng chỉ tới được **21,95% toàn bộ nguồn trong mẫu sau khi áp trọng số**. Count xếp đích theo số lần chuyển từ chính bài đang đọc. Tỷ lệ 91,29% so sánh hai điểm NDCG@10, không biểu thị tỷ lệ dự đoán đúng.

[Đồ thị ngân sách mở rộng](reports/final_report_original_template/report_assets/budget.pdf) · [Đối chứng tải trực tiếp](reports/final_report_original_template/report_assets/catalog.pdf) · [Bảng 24 mức ngân sách](reports/final_report_original_template/tables/followup/budget_means.csv)

| Chiến lược chọn bài tiếp theo để tải | Nguồn có nhãn đã tải | NDCG@10 đóng | NDCG@10 mở |
|---|---:|---:|---:|
| Chọn ngẫu nhiên trong hàng chờ | 47,40% | 0,2045 | 0,3356 |
| Duyệt theo chiều rộng (BFS) | 55,82% | 0,3343 | 0,4079 |
| Ưu tiên bài có nhiều liên kết trỏ tới từ các bài đã tải | 79,03% | 0,5171 | 0,5680 |
| Ưu tiên bài có nhiều lượt chuyển đến trong lịch sử | 89,88% | **0,6401** | 0,6419 |
| Tải trực tiếp từ danh mục theo lượt chuyển đi | 89,57% | 0,5747 | **0,6789** |

*Trung bình 10 lần khởi tạo, tháng 7/2026, ngân sách 100.000 bài. Điểm Count trên toàn đồ thị là 0,7012. Chế độ đóng yêu cầu đã tải cả nguồn lẫn đích. Chế độ mở cho phép xếp hạng mọi đích trực tiếp tra được mã bài từ danh mục chung, kể cả khi chưa tải nội dung đích.*

- **Khi chỉ biết các liên kết đã đọc**, ưu tiên bài có nhiều liên kết trỏ tới cho kết quả tốt nhất trong ba chiến lược không dùng lịch sử lưu lượng. Trên 24 mốc đo bổ sung và gốc, ngưỡng tháng 7 để điểm đóng trung bình giữ được 90% từ đó trở đi là 175.000 bài với liên kết vào, 275.000 với BFS và 375.000 khi chọn ngẫu nhiên từ hàng chờ. Cả ba mốc đều đạt trước khi cần khởi động lại.
- **Khi có lịch sử**, ưu tiên lượt đến trong hàng chờ đạt ngưỡng ở 75.000 bài. Tải thẳng 42.238 nguồn có lịch sử chuyển đi giữ 96,68% điểm khi mở đích, nhưng chỉ giữ 81,14% khi đóng. Đây là các mốc đã đo trong phân tích khám phá.
- **Với BFS**, mở đích tăng 0,0736 điểm, với khoảng tin cậy hiệu chỉnh 98,33% từ 0,0665 đến 0,0810. Khoảng 80% phần điểm thiếu ban đầu so với toàn đồ thị đến từ những bài nguồn chưa tải.
- **Trên toàn đồ thị**, thêm Personalized PageRank cục bộ vào Count đạt 0,6988. PPR chỉ thay đổi thứ tự các đích bằng điểm. Mức chênh tháng 7 chưa rõ, tháng 8 giảm 0,0097 điểm với khoảng 95% riêng lẻ từ −0,0161 đến −0,0036.

[Phân tích kết quả và giới hạn](reports/viwiki-2026/full-v1/RESULTS.md) · [Bảng xếp hạng](reports/viwiki-2026/full-v1/ranking.csv) · [Đường cong ngân sách](reports/viwiki-2026/full-v1/curves.csv) · [Khoảng tin cậy](reports/viwiki-2026/full-v1/contrasts.csv)

## Mở rộng sau khi xem kết quả

Từ [điểm tháng 6](reports/final_report_original_template/tables/followup/june.csv), nhóm chọn quy tắc giữ nguyên mọi thứ tự có Count khác nhau, rồi phân xử hòa bằng 75% tín hiệu chu trình ngắn và 25% vị trí. [Tháng 8–11](reports/final_report_original_template/tables/followup/rankings.csv), điểm tăng 0,0287–0,0374 so với Count trên đồ thị đầy đủ. Các tháng này đã được phân tích trước đó. Khi so riêng với chu trình, [khoảng tin cậy ghép cặp 95%](reports/final_report_original_template/tables/followup/paired_extra.csv) còn chứa 0 trong tháng 8 và 9.

[Khi thêm cạnh từ bảng SQL tháng 5](reports/final_report_original_template/tables/followup/sql_ceiling.csv), Count tháng 7 tăng từ 0,7012 lên 0,7867. Trên 139 nguồn có nhãn nhưng không có lịch sử, điểm lại giảm từ 0,2135 xuống 0,1207. Phần này giữ nguyên các nguồn và thay đổi tập đích ở mức phủ toàn đồ thị. Các ngưỡng crawl phía trên vẫn dùng đồ thị tĩnh.

[Chạy lại crawler ưu tiên lượt đến](reports/final_report_original_template/tables/followup/traffic_july.csv) ở 100.000 bài trên đồ thị gộp cho điểm đóng 0,7277. [Hình 7.1](reports/final_report_original_template/report_assets/gaps.pdf) cho thấy lỗi xếp hạng chiếm 0,1929 trong 0,2723 điểm còn thiếu. Riêng phần thiếu liên kết giảm từ 0,1534 xuống 0,0204.

Trên [21.000 nguồn khác](reports/viwiki-2026/course-v2/holdout/seal.json), nhóm khóa bảy bộ dự đoán trước khi chấm. [Trong 3.604 nguồn có nhãn tháng 11](reports/final_report_original_template/tables/followup/heldout_november.csv), ưu tiên liên kết tĩnh khi hòa rồi dùng chu trình và vị trí giúp điểm tăng từ **0,7827 lên 0,8147** trên cùng tập đích gộp. Chênh lệch có khoảng 95% từ 0,0234 đến 0,0406. Phép thử tách nguồn, còn tháng đánh giá đã được quan sát trước đó.

[Phân công và câu hỏi bảo vệ](docs/DEFENSE.md) · [Cách tái lập phần bổ sung](reports/final_report_original_template/BUILD.md#follow-up-analysis)

## Nghiên cứu được thực hiện thế nào?

| Bước | Dữ liệu và phương pháp | Đọc thêm |
|---|---|---|
| Tổng quan | 25 công trình trong Chương 2. Danh sách khảo sát ban đầu có thêm một bài chỉ đọc được tóm tắt | [So sánh tài liệu](reports/viwiki-2026/research/LITERATURE.md) |
| Dựng đồ thị | Bản lưu viwiki ngày 01/05/2026, 1.300.130 bài và 9.632.559 cạnh có hướng | [Cách trích liên kết](docs/VIWIKI_FULL.md) |
| Phân tích dữ liệu | 16.577.924 lượt chuyển nội bộ đã ánh xạ trong tháng 3–5, PageRank, độ thưa, thiên lệch mẫu | [Biểu đồ và bảng EDA](reports/viwiki-2026/research/README.md) |
| Thiết kế | 5.250 nguồn chọn tham số tháng 6 và 21.000 nguồn đánh giá riêng biệt | [Giao thức](docs/VIWIKI_FULL_PROTOCOL.md) · [Cấu hình](configs/vi-full-v1.toml) |
| Thực nghiệm | 8 mô hình, 4 chiến lược × 10 lần khởi tạo × 7 mức ngân sách. Kiểm định chính tháng 7, đối chiếu đến tháng 11 | [Mô phỏng](src/wikinav/full_crawl.py) · [Dự đoán](src/wikinav/full_predict.py) · [Chấm điểm](src/wikinav/full_evaluate.py) |

**Phạm vi diễn giải.** Clickstream là số lượt chuyển tổng hợp theo tháng. Các cặp ít lượt có thể vắng mặt. Nghiên cứu lấy mẫu nguồn có 5–500 đích trực tiếp và loại 9.947 bài lõi đã dùng trước đó. Tháng 7 có 3.904/21.000 nguồn có nhãn. Điểm trung bình dùng trọng số lấy mẫu và cho điểm 0 với nguồn có nhãn chưa được tải. Đây là mô phỏng ngoại tuyến trên đồ thị tĩnh. Số bài đã tải chỉ phản ánh một phần chi phí thu thập thực tế.

## Kiểm tra nhanh

Dùng Python 3.11 trở lên tại thư mục gốc. Hai lệnh dưới đây chỉ cần thư viện chuẩn và các tệp trong Git.

```sh
python3 scripts/verify_release.py
PYTHONPATH=src python3 -m unittest discover -s tests -p 'test_core.py'
```

Để kiểm tra dữ liệu và chạy lại mô phỏng, xem [hướng dẫn từng bước](docs/REPRODUCE_V1.md) và [gói tái lập 316 MiB](https://github.com/kongwoang/wikipedia-navigation-mining/releases/download/v1.0.0/vi-full-v1-replay.tar.gz). Mẫu ZIP để dùng cho đồ án khác có sẵn logo và hướng dẫn tiếng Việt. Sửa thông tin bìa trong `metadata.tex`. Để biên dịch báo cáo trên Overleaf hoặc TeX Live, xem [hướng dẫn LaTeX](reports/final_report_original_template/BUILD.md).

## Dữ liệu và tác giả

`vi-full-v1` là mã nghiên cứu trong phiên bản phần mềm `v1.0.0`. Mẫu [10.000 bài tự thu qua API](docs/VIWIKI_CORPUS.md) và [100.000 bài chọn từ bản lưu](docs/VIWIKI_100K.md) phục vụ đối chiếu dữ liệu. Các tập bài trong bảng kết quả được chọn riêng bằng mô phỏng.

Nguồn dữ liệu gồm Wikipedia tiếng Việt do cộng đồng biên soạn và Wikimedia Clickstream. [Ghi công](docs/ATTRIBUTIONS.md) · [Bản lưu XML và dữ liệu giai đoạn trước](data/versions/viwiki-v1.0.0/README.md) · [Chỉ mục báo cáo và thí nghiệm cũ](reports/README.md) · [Lịch sử phiên bản](CHANGELOG.md)

**Nhóm thực hiện** · Pham Cong Hoang (trưởng nhóm), Nguyen Hoang Quan, Doan Hai Dang, Nguyen Ba Dat
