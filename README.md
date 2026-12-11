# Wikipedia Navigation Mining

**When Do Hyperlinks Help Beyond Click History?**
Đồ án Web Mining — IT4868E. Xếp hạng bài tiếp theo dựa trên article đang đọc, không có user/session personalization.

**Thông điệp chính:** hyperlink mô tả các đường đi có thể có; lịch sử clicks phản ánh những đường đi đã được sử dụng. Trong sample lịch sử này, local frequency là baseline mạnh. Topology giúp tìm một số destinations chưa có published training count, nhưng chưa tạo gain tổng thể đáng tin cậy khi kết hợp với behavior.

## Đọc theo thứ tự

1. [Phạm vi và backlog đã thống nhất](docs/PROJECT_PLAN.md).
2. [Báo cáo chính: câu hỏi → dữ liệu → so sánh → insight](reports/REPORT.md).
3. [Slide thuyết trình (PPTX)](reports/deliverables/Wikipedia_Navigation_IT4868E.pptx), [kịch bản bảo vệ](reports/PRESENTATION.md) và [demo từ predictions thật](reports/generated/demo.html).
4. [Trạng thái thực tế](docs/IMPLEMENTATION_STATUS.md) và [tái lập](reports/REPRODUCIBILITY.md).

[Đối chiếu slide môn học](docs/COURSE_ALIGNMENT.md) · [Danh mục14 PDF/733 trang](docs/COURSE_SLIDE_INDEX.md).

## Benchmark Wikipedia tiếng Việt 2026

Dữ liệu dùng trong các thí nghiệm được phát hành tại [data-viwiki-v1.0.0](https://github.com/kongwoang/wikipedia-navigation-mining/releases/tag/data-viwiki-v1.0.0). [Danh mục, checksum và cách khôi phục](data/versions/viwiki-v1.0.0/README.md)

[Corpus Wikipedia tiếng Việt](docs/VIWIKI_CORPUS.md) có toàn văn của 10.000 bài và 290.208 cạnh nối các bài trong mẫu. Trong đó 500 bài có thêm HTML để đối chiếu cách trích liên kết trên cùng phiên bản. [Bản ZIP đầy đủ](https://github.com/kongwoang/wikipedia-navigation-mining/releases/download/data-viwiki-v1.0.0/viwiki-10000.zip) · [Chỉ mục bài](data/corpora/viwiki-10000/pages.csv) · [Bảng cạnh](data/corpora/viwiki-10000/links.csv.gz).

Đánh giá điều hướng dùng đồ thị ngày 01/05/2026 của 9.947 bài trong corpus, kết hợp với Clickstream tiếng Việt tháng 3–11. Có thể xem điểm của từng mô hình hoặc mở demo để tra bài nguồn và đối chiếu dự đoán với lượt chuyển tiếp thực tế. [Kết quả tiếng Việt](reports/viwiki-2026/RESULTS.md) · [Demo](reports/viwiki-2026/main/demo.html) · [Thiết kế thí nghiệm](docs/VIWIKI_BENCHMARK_PROTOCOL.md) · [Thí nghiệm mở rộng ứng viên và vị trí liên kết](reports/viwiki-2026/expansion/RESULTS.md)

## Phạm vi cô đọng

- **Thu thập và kiểm tra dữ liệu:** MediaWiki API + HTML crawler, raw cache/revisions, main-body links/anchor/context extraction.
- **So sánh chính:** Markov, HITS-global, PPR-H, Node2Vec-H và score fusion; Uniform/Global Popularity là2 reference baselines.
- **Giải thích:** matched weighting ablations, training-unobserved transitions, một gain/một failure, temporal uncertainty và cost.

Benchmark eswiki 2018 đã hoàn tất: Jan–Mar train, April validation, May primary test, June fixed-model horizon; independent H 01/03/2018. Có200 sampled sources,127/122có observable labels ở May/June. May macro full NDCG@10: Markov 0,8991; PPR-H0,3126; fusion 0,9034. Fusion−behavior Δ0,00429,95% CI [−0,00076;0,01035]: chưa xác nhận reliable improvement.

**Đã tự crawl và audit 20 trang bằng API + HTML:** 20/20 revision matches, 1.397 API edges, 1.049 body edges sau sửa extraction. Rà 120 occurrences bằng agent phát hiện 2 lỗi context; raw captures được giữ nguyên, parser correction có provenance riêng. Đây là diagnostic audit, chưa có human gold hoặc held-out extraction accuracy. Current crawl 2026 tách khỏi ranking2018. [Audit và annotations](reports/crawl/audit-v2/AUDIT.md) · [Cách chạy crawler](docs/CRAWLING_EXTENSION.md).

Trong benchmark eswiki 2018, các thí nghiệm CycleRank, adaptive, null và panel được giữ ở phụ lục. Phần tương ứng cho tiếng Việt nằm trong [báo cáo viwiki](reports/viwiki-2026/RESULTS.md).

## Kiểm tra nhanh

Python≥3.11, không tải real datasets hoặc retrain:

```bash
PYTHONPATH=src python3 -m wikinav.verify_bundle
PYTHONPATH=src python3 -m wikinav.verify_extensions
python3 scripts/verify_crawl_audit.py
PYTHONPATH=src python3 -m unittest discover -s tests -p test_core.py
```

Mở `reports/generated/demo.html` trực tiếp để xem frozen rankings. Ngày05/11 browser origin bị saved permission chặn; interaction/visual rehearsal vẫn cần người trình bày thực hiện. Data verification không thay UI QA. [Reproduction guide](reports/REPRODUCIBILITY.md) chứa lệnh raw-to-model, dependencies, CPU/RAM requirements và giới hạn cross-platform.

## Phụ lục và bằng chứng đầy đủ

[Bảng 14 models](reports/RESULT_TABLES.md) · [Cases](reports/CASE_STUDIES.md) · [Báo cáo kỹ thuật đầy đủ](reports/RESEARCH_REPORT.md) · [Robustness extensions](reports/EXTENSION_RESULTS.md) · [Defense](reports/DEFENSE.md) · [Attributions](docs/ATTRIBUTIONS.md).

Bảng chính rút gọn theo vai trò/môn học sau thực nghiệm; toàn bộ kết quả vẫn được giữ. Source code, tests và frozen artifacts không bị xóa khi thu gọn cách trình bày. `docs/PROJECT_PLAN.md` là nguồn scope duy nhất; các protocol cũ tiếp tục ghi đúng lịch sử các lần chạy.
