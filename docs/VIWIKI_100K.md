# Corpus lịch sử Wikipedia tiếng Việt 100.000 bài

Bộ đầy đủ nằm ở `data/processed/viwiki-100000/` sau khi dựng. [Gói tái lập v1.0.0](REPRODUCE_V1.md) chỉ cần chỉ mục bài, bảng lịch sử theo tháng và manifest của mẫu này. Bản này dùng XML Wikimedia ngày 01/05/2026 và các cặp Clickstream nội bộ đã ánh xạ từ tháng 3–5/2026. Corpus [10.000 bài thu bằng API](VIWIKI_CORPUS.md) và các kết quả cũ được giữ riêng.

## Cách chọn mẫu

Các nhóm được gán lần lượt theo thứ tự dưới đây. Mỗi bài chỉ thuộc nhóm đầu tiên phù hợp.

| Nhóm | Số bài | Điều kiện |
|---|---:|---|
| core | 9.947 | Bài hợp lệ tại tháng 5 của corpus gốc |
| expansion | 14.103 | Đích ngoài lõi đã thu trong [thí nghiệm mở rộng](VIWIKI_EXPANSION_PROTOCOL.md) |
| train | 59.387 | Nguồn hoặc đích còn lại của các cặp huấn luyện |
| random | 16.563 | Bài còn lại theo thứ tự tăng dần của SHA-256 trên chuỗi `vi100k-v1:<page_id>` |

Mẫu ưu tiên bài có lưu lượng và giữ vùng lân cận của 20 chủ đề gốc được chọn hồi cứu tháng 12. Vì có chủ đích giữ hai đầu của mọi cặp huấn luyện, độ phủ ID trên train không phải bằng chứng về hiệu quả của một chiến lược crawl. Cần chọn mẫu độc lập từ danh mục lịch sử nếu muốn so sánh các chiến lược thu thập. Nhóm random đã loại các bài thuộc ba nhóm trước. Không suy rộng thống kê của nhóm này cho toàn Wikipedia.

## Dùng dữ liệu

- `pages.csv` và `articles.jsonl.gz` chứa chỉ mục, mã phiên bản, thời điểm, nhóm, liên kết ghi công và toàn văn wikitext trong JSONL.
- `links.parquet` chứa từng cặp nguồn `s` và đích `t` đã giải chuyển hướng, loại tự liên kết. Lọc `in_sample = true` để lấy đồ thị nội bộ. Giữ các dòng còn lại khi nghiên cứu đích bị mất do ranh giới mẫu. Đồ thị chỉ có cạnh đi ra từ 100.000 bài này.
- `occurrences` cộng số lần nhắc tới cùng đích. `first_title_rank` là thứ tự đầu tiên tính trên các tiêu đề duy nhất trước khi giải chuyển hướng và lọc đích, bắt đầu từ 1. Đây là thứ tự trong wikitext tĩnh, có thể có khoảng trống. Khi cần hạng liên tục, đánh số lại trong từng nguồn sau khi lọc.
- `train_monthly.parquet` gồm tháng, nguồn, đích và số lượt `n`. Giữ cả cặp không xuất hiện trên đồ thị tĩnh. Số lượt đã công bố bằng 0 có thể do ngưỡng công bố.
- `sources.csv` chứa một dòng cho mỗi bài, gồm bậc ra đã giải mã, bậc ra nội bộ, số cặp và số lượt huấn luyện từ bài đó, cùng số lượt thuộc liên kết tĩnh. Dùng `train_clicks` để phân tầng theo lịch sử.
- `selection.json` lưu nhóm theo ID. `manifest.json` ghi thống kê và SHA-256. Thư mục `cache` và `parsed` là các lô trung gian có cả 1.000 bài dự phòng, không dùng trực tiếp để phân tích.

## Tái tạo

Dùng môi trường trong `requirements-study.lock` và `requirements-vi-corpus.lock`. Cần bản lưu XML, cơ sở dữ liệu lịch sử và bảng phiên bản mở rộng. Với đầu vào đã có trên máy, chỉ cần lệnh cuối. Chạy lại sau khi hoàn tất sẽ kiểm tra checksum các tệp đầu ra.

```sh
export PYTHONPATH=src
.venv/bin/python -m wikinav.vi_study acquire
.venv/bin/python -m wikinav.vi_study prepare
.venv/bin/python -m wikinav.vi_expansion_data
.venv/bin/python scripts/build_vi_100k.py
```

Nội dung do cộng đồng Wikipedia tiếng Việt biên soạn. Giữ URL phiên bản để ghi công và tuân thủ [điều kiện sử dụng lại](https://www.mediawiki.org/wiki/Wikimedia_APIs/Content_reuse).

## Kiểm tra bản dựng ngày 12/12/2026

- 100.000 ID bài và 100.000 ID phiên bản phân biệt. Cả 100.000 bài có toàn văn.
- 3.073.355 cặp liên kết đã giải được ID, gồm 2.523.019 cạnh nội bộ và 550.336 cạnh đi ra ngoài mẫu. Có 774 bài không có cạnh ra nội bộ.
- Khi giới hạn hai đầu trong 9.947 bài lõi, tập cạnh trùng khớp hoàn toàn với benchmark cũ. Phiên bản của cả 24.050 bài lõi và mở rộng đều được giữ nguyên.
- 42.238 nguồn, 218.318 cặp và 16.577.924 lượt chuyển tiếp trong train. Tổng theo từng cặp khớp khi cộng ba tháng. Có 13.930.406 lượt khớp cạnh tĩnh. Những lượt còn lại vẫn được lưu.
