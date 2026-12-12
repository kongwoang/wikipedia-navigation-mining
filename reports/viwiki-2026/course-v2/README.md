# Từ liên kết đến gợi ý bài kế tiếp

[Chương 4–6 của báo cáo](../../final_report_original_template/Wikipedia_Navigation_Original_Template.pdf) · [Đối chiếu bài giảng](../../../docs/COURSE_ALIGNMENT.md) · [Thiết kế](../../../docs/VIWIKI_COURSE_V2.md) · [Bảng đầy đủ](ranking.csv) · [So sánh ghép cặp](paired.csv)

Cùng một liên kết có thể dẫn đến bài nổi tiếng trên toàn Wikipedia, bài gần với chủ đề hiện tại hoặc bài mà nhiều người thực sự chọn. Phân tích này tách ba loại tín hiệu trên cùng 21.000 bài nguồn của nghiên cứu gốc. Giữ mọi đích có nhãn trong mẫu số, kể cả đích không xuất hiện trong tập ứng viên. Tháng 7 có 3.904 nguồn có nhãn.

## Từ công thức đến kết quả

Chương 4 giải thích các thuật toán bằng đồ thị giả lập gồm 8 bài và 18 liên kết. Hình 4.13 so sánh thứ hạng của cùng 5 đích. Trong môi trường thực nghiệm của dự án, chạy lệnh sau từ thư mục gốc để đối chiếu [các hàng số liệu minh họa](../../final_report_original_template/tables/example.tex) với code.

    PYTHONPATH=src .venv/bin/python scripts/verify_method_example.py

Chương 5 phân biệt ba kiểm định chính với so sánh bổ sung. Mục 6.12–6.14 so sánh phương pháp trên dữ liệu thật, phân tích trường hợp thiếu lịch sử và kiểm tra độ ổn định qua các tháng. Bảng 6.12 ghi số nguồn tăng, giảm hoặc giữ nguyên NDCG@10 theo từng cặp phương pháp.

## Khi nào cấu trúc hữu ích?

| Cách xếp hạng | NDCG@10 | P@10 | R@10 | MAP |
|---|---:|---:|---:|---:|
| PageRank toàn cục | 0,0889 | 0,0506 | 0,1857 | 0,1014 |
| HITS toàn cục | 0,0954 | 0,0524 | 0,1932 | 0,1061 |
| HITS theo nguồn | 0,2661 | 0,1254 | 0,4081 | 0,2226 |
| PPR cục bộ | 0,1763 | 0,0907 | 0,3044 | 0,1588 |
| Node2Vec | 0,2736 | 0,1260 | 0,4083 | 0,2303 |
| Node2Vec gắn trọng số click | 0,4192 | 0,1707 | 0,5306 | 0,3565 |
| CycleRank giới hạn độ dài 3 | 0,4437 | 0,1879 | 0,6018 | 0,3696 |
| Markov có làm trơn | 0,6966 | 0,2462 | 0,6890 | 0,6456 |
| Count | 0,7012 | 0,2462 | 0,6961 | 0,6487 |
| Count + vị trí | **0,7142** | **0,2527** | **0,7248** | **0,6572** |

**Tập cơ sở của HITS quan trọng.** Tính authority quanh bài nguồn nâng NDCG@10 thêm 0,1707 so với dùng một điểm cố định trên toàn đồ thị. Khoảng bootstrap 95% riêng cho chênh lệch là 0,1624 đến 0,1790. Tập cơ sở trung vị chỉ có 16 bài, lớn nhất lên tới 110.259 bài vì phải tra các liên kết vào.

**Trọng số cạnh thay đổi kết luận về Node2Vec.** Trung bình cosine ba seed trước khi xếp hạng, phiên bản dùng lưu lượng tăng 0,1456 điểm, khoảng 95% từ 0,1351 đến 0,1557. Phần tăng này sử dụng thêm dữ liệu hành vi. Cả hai phiên bản đều dùng một đường đi ngắn trên mỗi bài và hai epoch. Mục 6.15.4 tăng số epoch lên bốn với cùng đường đi và đối chiếu tích vô hướng giữa vector đầu vào và đầu ra. [Kết quả](../../final_report_original_template/tables/followup/embeddings.csv) còn phụ thuộc vào ngân sách huấn luyện.

**Một phương pháp có thể mạnh ở nhóm hẹp.** Trong 139/16.000 nguồn thiếu lịch sử nhưng có nhãn tháng 7, CycleRank đạt 0,4221 so với 0,2775 của Count + vị trí. Trong tầng 1–99 lượt, thứ tự đảo lại với 0,4082 và 0,6960. Hai [ví dụ chọn sau khi chấm](cases.csv) cho thấy liên kết quay lại giúp đích Cynoglossus đứng đầu, nhưng đích Ngôn ngữ học xã hội không thuộc chu trình ngắn nào nên rơi xuống hạng 13. Cần dữ liệu mới để kiểm định một chính sách đổi mô hình theo lịch sử.

**Kết hợp thứ hạng.** Trên hai đầu vào Markov và PPR cục bộ, CombSUM đạt 0,6878, Borda đạt 0,3340 và tổng nghịch đảo hạng đạt 0,5016. Khi chỉ giữ hạng, hai danh sách có thể được coi trọng như nhau dù chênh lệch điểm gốc rất khác. [Tháng 6](validation.csv) chọn 100% Markov trong lưới kết hợp. Markov trùng thứ hạng với Count + độ phổ biến. Có 26 cấu hình được lưu, gồm các seed và đối chứng, tạo 24 bộ thứ hạng phân biệt trên toàn mẫu.

**Ngân sách.** [Bảng tháng 7](budget.csv) kiểm tra lại 280 mốc với Count và Count + vị trí. Tại BFS 100.000 bài, mở đích tăng lần lượt 0,0736 và 0,0731 điểm. Các mô hình cần đồ thị đầy đủ được chấm riêng vì việc dùng trước các hàng liên kết chưa tải sẽ làm sai so sánh.

Các tháng đã được xem ở nghiên cứu gốc. Những kết quả này mang tính khám phá, các khoảng bootstrap chưa hiệu chỉnh nhiều phép thử. [Chi phí](cost.json) · [Dấu dự đoán](seal.json) · [Đánh giá](evaluation.json) · [Kiểm tra độc lập](verification.json)

Mục 6.15.2–6.15.4 mở rộng so sánh với kỳ vọng hoán vị đều, đảo PageRank, dùng chu trình để phân xử khi Count bằng nhau và kiểm tra Node2Vec. [Các bảng bổ sung](../../final_report_original_template/tables/followup/) được lưu riêng để bảo toàn các dự đoán và bảng điểm cũ. Xem thêm [cách chạy phần bổ sung](../../final_report_original_template/BUILD.md#follow-up-analysis).

## Chạy lại

Dùng bản sao mới của nhánh hiện tại. Lấy dữ liệu và môi trường theo bước 2–3 của [hướng dẫn v1](../../../docs/REPRODUCE_V1.md), giữ mã nguồn của nhánh đang xem. Chạy từ thư mục gốc. Chọn một trong hai cách dưới đây cho mỗi bản sao.

### Chấm lại dự đoán đã lưu

```sh
export PYTHONPATH=src OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
mkdir -p results/vi-course-v2
cp -n reports/viwiki-2026/course-v2/orders.npz reports/viwiki-2026/course-v2/seal.json results/vi-course-v2/
python scripts/verify_course.py
python scripts/course_cases.py
```

Bộ kiểm tra xác minh mã và dấu dự đoán, tính độc lập sáu thước đo cho 492.206 danh sách rồi so sánh với các giá trị đã xuất theo từng tầng và tháng. [Kiểm thử nhỏ](../../../tests/test_course_study.py) đối chiếu phân phối bước đi, PageRank, HITS, chu trình, mẫu số AP và quy tắc Markov.

### Huấn luyện lại từ đồ thị

Trong một bản sao khác, giữ thư mục `results/vi-course-v2/` chưa có dự đoán. Các lệnh sau ghi lại bảng ở thư mục báo cáo của bản sao đó. Bước cài Gensim cần mạng và trình biên dịch. Hai tiến trình huấn luyện chạy đồng thời, mỗi tiến trình dùng một luồng Gensim. Dùng `--workers 1` nếu muốn giảm bộ nhớ.

```sh
export PYTHONPATH=src OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
python scripts/install_gensim_fix.py
python -m wikinav.course_graph
python -m wikinav.course_walks --workers 2
python -m wikinav.course_predict prepare
python -m wikinav.course_predict seal
python -m wikinav.course_evaluate
python scripts/verify_course.py
python scripts/course_cases.py
```

Khi huấn luyện lại, thời gian, checksum phụ thuộc thời gian và kết quả số có thể khác. Dùng `git diff -- reports/viwiki-2026/course-v2/ranking.csv` để so với bản lưu. Tệp `orders.npz` trong Git là bản gốc, quá trình huấn luyện chỉ tạo mảng mới trong `results/`.


### Kiểm tra trên nhóm nguồn mới

Mục 6.16 dùng [quy tắc và mã băm](holdout/seal.json) cùng [bảy bộ dự đoán](holdout/predictions.npz) đã lưu trong commit 7acfae9. Nhóm loại toàn bộ nguồn của các mẫu trước khi chọn [21.000 nguồn khác](composition_november.csv). [Kết quả tháng 11](../../final_report_original_template/tables/followup/heldout_november.csv) cho thấy trên cùng tập đích gộp, điểm tăng từ 0,7827 lên 0,8147. Tháng 11 đã được quan sát ở nhóm nguồn khác. Chưa chấm tháng 12.

Chạy hai lệnh sau từ thư mục gốc với gói dữ liệu v1 đã giải nén. Để dựng lại đồ thị gộp và chạy lại crawler, xem [hướng dẫn chi tiết](../../final_report_original_template/BUILD.md#union-and-source-holdout).

    PYTHONPATH=src python scripts/review_lock.py verify
    PYTHONPATH=src python scripts/review_inference.py november
