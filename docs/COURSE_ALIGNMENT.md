# Đối chiếu đồ án với Web Mining IT4868E

Ngày 12/12/2026, đã đối chiếu SHA-256 và số trang của 14 PDF trong thư mục học phần với [danh mục](COURSE_SLIDE_INDEX.md) và [manifest](evidence/course-slides-manifest.json). Cả 733 trang khớp bộ cũ. Đã trích lại văn bản, đọc các phần liên quan và kiểm tra trực quan những trang có sơ đồ hoặc thuật toán. Số trang tính cả bìa. Thư mục không kèm rubric chấm điểm riêng.

[Chương 4–6 trong PDF](../reports/final_report_original_template/Wikipedia_Navigation_Original_Template.pdf) · [Thiết kế](VIWIKI_COURSE_V2.md) · [Kết quả và tái lập](../reports/viwiki-2026/course-v2/README.md)

| Bài và trang PDF | Ứng dụng vào đồ án | Vị trí kiểm tra |
|---|---|---|
| L01, 13–14 và 39–46 | Thu thập, làm sạch, độ phủ và chi phí xử lý dữ liệu Web | Chương 3, mục 4.8 và 5.2 |
| L02 phần 1, 10–11 | Dữ liệu theo thời gian, chọn tham số trên tập riêng | [Lưới tháng 6](../reports/viwiki-2026/course-v2/validation.csv), mục 5.1–5.2 |
| L03, 13–27 | Phân vị, trung vị, phân bố lệch, so sánh có trọng số | [EDA](../reports/viwiki-2026/research/README.md), mục 3.2–3.4, 5.6 và 6.3 |
| L04, 24–30 và 53–54 | Trích wikilink, đối chiếu HTML, thứ tự xuất hiện, ranh giới của bộ thu thập | [Corpus](VIWIKI_CORPUS.md), chương 3–5 |
| L04, 20–23 và 55–58 | Precision, recall, F1, AP, CombSUM, Borda, nghịch đảo hạng | [Mã kết hợp](../src/wikinav/course_predict.py), [mã chấm](../src/wikinav/course_evaluate.py), mục 4.7, 5.5 và 6.12 |
| L05 phần 1, 6–8 và 24–44 | Ma trận kề, bậc vào, PageRank, HITS toàn cục và HITS theo truy vấn | [Mã đồ thị](../src/wikinav/course_graph.py), mục 4.1, 4.3–4.4, 6.12 và 6.15.2 |
| L05 phần 2, 32–49 | Skip-gram, lấy mẫu âm, bước đi bậc hai, p và q, kiểm tra ba seed | [Mã Node2Vec](../src/wikinav/course_walks.py), mục 4.6, 6.12, 6.14 và 6.15.4 |
| L08, 15 và 19, 50–52 | Lịch sử thưa, đánh giá thứ hạng và giới hạn của tín hiệu ngầm | Mục 4.2, 5.5, 6.5, 6.13, 6.15.6, 6.16 và phụ lục A.3 |

**Đọc ví dụ xuyên suốt.** Hình 4.3–4.4 biểu diễn tám bài bằng đồ thị và ma trận kề. Hình 4.13 cho thấy vì sao từ bài p₀, Count chọn p₃, PageRank chọn p₅ và PPR chọn p₂. Mục 4.8 thay đổi tập bài đã tải. Mục 5.5 thêm nhãn tương lai giả lập để tính điểm. [Mã kiểm chứng](../scripts/verify_method_example.py) chạy các hàm của dự án và kiểm tra riêng nghiệm dừng, vector authority và các chu trình. Kết quả trên Wikipedia nằm ở chương 6.

**Phân biệt khi bảo vệ.** BFS chọn bài để tải. Bước đi Node2Vec tạo ngữ cảnh huấn luyện. PageRank phân bổ đều khi khởi động lại, PPR cục bộ quay về bài nguồn. HITS dùng bài đang đọc làm tập gốc một phần tử, thích nghi từ bước truy hồi theo truy vấn của bài 05. Clickstream tổng hợp cặp bài theo tháng nên chỉ hỗ trợ gợi ý theo bài hiện tại. CycleRank và NDCG là phần mở rộng từ tài liệu nghiên cứu. Các bài về ý kiến, trích thực thể và quảng cáo nằm ngoài câu hỏi này.

## Ghi chú lịch sử về benchmark tiếng Tây Ban Nha

Ngày 05/11/2026. Đã review 14 PDF / 733 trang từ bộ slide người dùng cung cấp; [inventory và trang nguồn](COURSE_SLIDE_INDEX.md), [manifest](evidence/course-slides-manifest.json). Không có rubric assignment riêng trong ZIP.

**Scope/backlog duy nhất:** [PROJECT_PLAN](PROJECT_PLAN.md). Mapping dưới đây giải thích những kiến thức phục vụ câu hỏi “topology bổ sung gì ngoài click history?”, không tạo thêm yêu cầu chạy algorithms để đủ chương. Đề xuất trước đây về Global PR/TF-IDF hoặc scale corpus đã được bỏ khỏi backlog bản nộp.

| Kiến thức | Trang PDF | Áp dụng thực chất | Không nhận quá mức |
|---|---|---|---|
| KDD/data quality | L01 tr.13–14,39–46 | Raw acquisition → preprocessing → graph → ranking → evaluation | Không dùng volume/model count thay insight |
| Web preprocessing/crawling | L04 tr.24–30,53 | API + HTML, anchor/context/main body, cache/hash, extraction audit | Current crawl không thay historical benchmark hoặc chứng minh ranking gain |
| Graph ranking | L05a tr.6–8,24–44 | Directed H/C, row normalization, PPR residual, HITS authority | PPR source-seeded khác global PR; fixed-H HITS khác query-root HITS |
| Graph representation | L05b tr.32–48 | Directed Node2Vec, p/q, SGNS, cosine, seeds | Walks không là human sessions; cosine không là directed click probability |
| Score fusion | L04 tr.55–58; L02c tr.25–26 | Normalize behavior/PPR trên candidates rồi weighted sum | Không chạy mọi rank-fusion variant trong slide |
| Validation/evaluation | L02a tr.10–11,27; L04 tr.20–23; L08 tr.19 | Temporal splits, validation knobs, Recall/MRR/NDCG, macro/weighted | Rating MAE/RMSE không bắt buộc cho ranking; không random split monthly counts |
| Recommendation | L08 tr.6,10,15,50–58 | Context = current article, sparsity/drift, next-item ranking | Không có users/sessions để chạy CF/RNN; source article không phải user |
| Visualization | L03 tr.13–27,31–34 | Traffic concentration, degree–traffic, paired/subgroup deltas | Không thêm SOM/community hairball không trả lời RQ |
| Missing observations/PU | L02c tr.47,66–67 | Unlabeled ≠ negative; kiểm tra suppression bias | Count-threshold selection không mặc định thỏa SCAR; không claim PU learner |
| IE/opinion/query mining | L07 tr.5–8,13–27; L06; L09 tr.21–35 | Dùng để giải thích ranh giới input/labels | HTML parsing không là NER/semantic RE; không thêm sentiment/ads/session task |

BFS của crawler quyết định sample và coverage; biased walks của Node2Vec tạo training contexts. Hai thứ cùng dùng graph nhưng khác mục đích, không nhầm frontier sampling với model hyperparameters.

Chi tiết Node2Vec: `p` điều khiển return, `q` điều khiển outward bias; giải thích bằng các trọng số 1/p, 1, 1/q và normalization, không học thuộc một khẩu hiệu BFS/DFS. Jaccard trong slide L02c tr.24 là distance; report crawl dùng similarity intersection/union. Text normalization nếu có khác stable article-ID mapping.

**Trọng tâm bảo vệ:** Link Analysis + Web preprocessing + ranking evaluation; ML/Visualization hỗ trợ tính đúng và diễn giải. Thể hiện các kiến thức này trong một chuỗi lập luận; không cần phủ toàn bộ syllabus bằng model mới.
