# Bộ dữ liệu điều hướng Wikipedia tiếng Việt

Bộ dữ liệu gồm các bài viết, phiên bản và liên kết giữa các bài. Thư mục [viwiki-10000](../data/corpora/viwiki-10000/) chứa dữ liệu để làm việc. [Manifest](../data/corpora/viwiki-10000/manifest.json) ghi số lượng thực thu, thời gian, phân bố theo hạt giống, phiên bản parser và SHA-256 của từng tệp.

Đợt thu ngày 8–9/12/2026 có **10.000 mã bài và 10.000 mã phiên bản khác nhau**. Từ wikitext, bộ trích ghi nhận 1.022.296 lần xuất hiện liên kết, gộp thành **771.835 cặp bài nguồn – tiêu đề đích**. Có **290.208 cạnh** xác định được cả hai đầu trong mẫu, đến từ 9.849 bài nguồn. Trong đồ thị đó, 3.186 bài khác nhau liên kết đến *Việt Nam* và 1.351 bài liên kết đến *Hà Nội*.

Với 500 bài có cùng phiên bản HTML và wikitext, parser HTML trích được 59.031 cặp bài nguồn – tiêu đề đích. Hệ số Jaccard trung vị giữa hai tập đích là 0,844, tính trên các bài có ít nhất một đích theo một trong hai cách trích. Chỉ số này đo mức trùng nhau giữa hai cách trích. [Số liệu kiểm tra](../data/corpora/viwiki-10000/manifest.json)

## Mở dữ liệu

| Tệp | Đơn vị quan sát | Trường dùng để phân tích |
|---|---|---|
| `pages.csv` | Một bài Wikipedia tiếng Việt | `page_id`, tiêu đề, phiên bản, URL, bài hạt giống, bài dẫn tới nó, độ sâu, số liên kết, cờ `has_html` |
| `articles.jsonl.gz` | Một phiên bản bài | `wikitext` là nội dung nguồn nguyên văn. Mỗi dòng có `page_id`, `revision` và đường dẫn ghi công |
| `links.csv.gz` | Một cặp bài nguồn – tiêu đề đích | `source_page_id`, `target_title`, `target_page_id`, số lần đích xuất hiện trong wikilink trích được |
| `html_articles.jsonl.gz` | Một bài thuộc mẫu HTML | Văn bản đã trích, phiên bản, thời điểm thu và SHA-256 của HTML gốc |
| `html_links.csv.gz` | Một cạnh trích từ HTML | Cùng cấu trúc với `links.csv.gz`, dùng để đối chiếu hai phương pháp trên 500 phiên bản trùng nhau |

Git lưu chỉ mục, hai bảng cạnh và manifest. Hai tệp toàn văn nằm trong [bản ZIP đầy đủ](https://github.com/kongwoang/wikipedia-navigation-mining/releases/download/data-viwiki-v1.0.0/viwiki-10000.zip) của bản phát hành dữ liệu. [Hướng dẫn tải và kiểm tra checksum](../data/versions/viwiki-v1.0.0/README.md) Với repo này, chạy lệnh kiểm tra với `--require-text` để xác minh cả toàn văn.

Ví dụ đếm số đích trong mẫu, đọc theo dòng bằng Python chuẩn

```python
import csv
import gzip
from collections import Counter
from pathlib import Path

corpus = Path("data/corpora/viwiki-10000")
with gzip.open(corpus / "links.csv.gz", "rt", encoding="utf-8", newline="") as stream:
    incoming = Counter(row["target_title"] for row in csv.DictReader(stream) if row["target_page_id"])
print(incoming.most_common(10))
```

## Cách lấy mẫu và trích liên kết

1. Thu API và HTML trực tiếp của [20 bài hạt giống](../configs/crawl-vi-seeds.toml) về địa lý, văn hóa, ẩm thực và ngôn ngữ. Kiểm tra ID và phiên bản giữa hai nguồn.
2. Mở rộng đến 500 bài HTML. Với mỗi hạt giống, xếp các liên kết thân bài theo hàm băm cố định rồi lần lượt lấy một ứng viên từ mỗi danh sách. API giải quyết chuyển hướng và định danh bài. Chỉ nhận HTML có thân bài, revision và ID đúng với bài đã chọn.
3. Thu mã nguồn wikitext cho đúng phiên bản HTML của cả 500 bài. Từ các đích trong thân bài của mẫu này, tiếp tục lấy luân phiên theo cùng nguyên tắc đến 10.000 ID bài khác nhau. Crawler đọc MediaWiki Action API theo lô, lưu cả phản hồi gốc, URL, thời điểm và checksum. Với bài ngoài mẫu HTML, phiên bản được xác định tại thời điểm gọi API. Đây là một khoảng thu thập, không phải ảnh chụp đồng thời.
4. Tách liên kết tĩnh từ wikitext bằng `mwparserfromhell`. Bỏ liên kết nội trang chỉ có fragment, namespace ngoài bài viết, liên wiki, self-link, template, chú thích trong thẻ `ref` và các khối mã. Với một liên kết sang mục trong bài khác, giữ tiêu đề bài đích. HTML dùng bộ trích của project để phân biệt thân bài với hộp thông tin, navbox và chú thích. Template được mở rộng khi render, nên hai bảng cạnh có thể khác nhau ngay cả khi revision trùng khớp.

Trong hai bảng cạnh, `target_page_id` trống khi chưa nối được tiêu đề đến một bài trong corpus. Crawler xử lý các chuyển hướng gặp trong lúc chọn bài. Tên khác chưa được phân giải và liên kết đỏ trong wikitext có thể nằm trong nhóm đích chưa xác định. Khi tính PageRank hoặc bậc trên đồ thị 10.000 bài, lọc các cạnh có `target_page_id`. Khi phân tích độ mở của mẫu, giữ cả các đích nằm ngoài tập.

Mẫu ưu tiên vùng lân cận của các chủ đề đã chọn. Bậc vào phản ánh số bài nguồn trong mẫu cùng liên kết tới một bài. Cột `occurrences` đếm lượt xuất hiện của liên kết trong một bài. Số lượt chuyển tiếp dùng để đánh giá xếp hạng được lấy riêng từ Wikimedia Clickstream. Để giữ đúng trình tự thời gian, benchmark dựng lại đồ thị tháng 5 theo các mã bài của corpus, chọn tham số trên tháng 6 và bắt đầu đánh giá từ tháng 7. [Kết quả điều hướng](../reports/viwiki-2026/RESULTS.md) · [Thiết kế](VIWIKI_BENCHMARK_PROTOCOL.md)

## Kiểm tra và tái tạo

```sh
python3 scripts/verify_vi_corpus.py --require-text
```

Để thu và xuất bộ dữ liệu trên máy khác, chạy từ gốc repo bằng Python 3.11 trở lên. Chọn thư mục `--raw` mới nếu muốn thu lại theo phiên bản Wikipedia lúc đó. Khi tiếp tục đợt đang dở, giữ nguyên thư mục raw để tái sử dụng các phản hồi đã lưu. Export đọc hoàn toàn từ máy và yêu cầu một thư mục đích mới.

```sh
python3 -m venv .cache/vi-corpus-env
.cache/vi-corpus-env/bin/python -m pip install -r requirements-vi-corpus.lock
export PYTHONPATH=src
vi_raw=data/raw/crawl/vi-new
.cache/vi-corpus-env/bin/python -m wikinav.crawl --config configs/crawl-vi-seeds.toml --output "$vi_raw/seeds"
.cache/vi-corpus-env/bin/python -m wikinav.vi_corpus --raw "$vi_raw" --pages 500
.cache/vi-corpus-env/bin/python -m wikinav.vi_revisions --raw "$vi_raw" --pages 10000
.cache/vi-corpus-env/bin/python -m wikinav.vi_export --raw "$vi_raw" --output data/processed/vi-new
python3 scripts/verify_vi_corpus.py --folder data/processed/vi-new --require-text
```

Nội dung do cộng đồng Wikipedia tiếng Việt biên soạn. Trường `revision_url` dẫn về bản gốc và lịch sử tác giả của từng bài. Wikitext được lưu nguyên văn. Văn bản trong mẫu HTML đã được lọc và chuẩn hóa khoảng trắng. Khi dùng lại nội dung, giữ liên kết ghi công, ghi rõ các thay đổi và xem điều kiện giấy phép tại trang nguồn. [Hướng dẫn sử dụng lại của Wikimedia](https://www.mediawiki.org/wiki/Wikimedia_APIs/Content_reuse) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
