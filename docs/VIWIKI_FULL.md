# Đồ thị Wikipedia tiếng Việt ngày 01/05/2026

Bộ này bao gồm mọi trang thuộc không gian tên bài viết (namespace 0) trong [bản lưu XML đa luồng của Wikimedia](https://dumps.wikimedia.org/viwiki/20260501/viwiki-20260501-pages-articles-multistream.xml.bz2). Mỗi bài có một phiên bản trong bản lưu. Trang chuyển hướng nằm ở bảng riêng. Đồ thị được dựng từ wikitext tĩnh bằng cùng bộ trích liên kết với [mẫu 100K](VIWIKI_100K.md).

## Phạm vi dữ liệu

Đồ thị là đầu vào của [nghiên cứu vi-full-v1](../reports/viwiki-2026/full-v1/RESULTS.md). [Gói tái lập v1.0.0](REPRODUCE_V1.md) cung cấp bốn bảng đã xử lý để chạy mô phỏng ngoại tuyến.

| Đại lượng | Kết quả |
|---|---:|
| Bài không chuyển hướng có toàn văn wikitext | 1.300.130 |
| Trang chuyển hướng | 313.885 |
| Trang chuyển hướng chưa xác định được ID đích | 293 |
| Cặp bài nguồn – bài đích phân biệt, có hướng | 9.632.559 |
| Lượt xuất hiện của các liên kết đã giữ | 11.785.220 |
| Bài có ít nhất một cạnh ra | 1.295.915 |
| Bài không có cạnh vào hoặc ra nào | 1.964 |
| Bài nguồn có lượt chuyển đi công bố trong tập huấn luyện | 42.238 |

Bốn bảng và manifest chiếm 64,34 MiB. Chỉ mục trỏ vào bản lưu XML nén 1,09 GiB đã có. Tổng kích thước wikitext UTF-8 khi chưa nén là 4.801.865.387 byte. Đối chiếu bộ 100K cho thấy 100.000 phiên bản và 3.073.355 cạnh đi ra khớp hoàn toàn, kể cả số lần xuất hiện và thứ tự tiêu đề đầu tiên.

Khi trình bày, phân biệt 10.000 bài tự thu qua API, 100.000 bài lấy mẫu từ bản lưu và toàn bộ đồ thị trích từ bản lưu. Có thể dùng danh mục đầy đủ để thiết kế thí nghiệm lấy mẫu độc lập với 20 chủ đề ban đầu. Mở rộng đồ thị vẫn giữ nguyên số quan sát Clickstream trong tập huấn luyện.

## Cách lưu và truy cập

Bốn bảng Parquet và [manifest](../reports/final_report_original_template/tables/graph_manifest.json) ở `data/processed/viwiki-full-20260501/`. Giữ tệp XML nén trong `data/raw/viwiki-benchmark-2026/` để đọc toàn văn. Không cần giải nén toàn bộ tệp lên ổ đĩa.

| Tệp | Ý nghĩa |
|---|---|
| `pages.parquet` | ID, tiêu đề, mã và thời điểm phiên bản UTC, kiểu nội dung, số byte UTF-8, vị trí đầu và cuối khối nén, số tiêu đề đích duy nhất trước khi giải chuyển hướng |
| `links.parquet` | Mỗi dòng là một cạnh có hướng từ `s` đến `t`, tổng số lần xuất hiện và thứ tự tiêu đề đầu tiên trước khi giải chuyển hướng |
| `redirects.parquet` | Trang chuyển hướng, tên đích trực tiếp và ID sau khi giải chuỗi chuyển hướng. ID trống nếu không xác định được |
| `sources.parquet` | Mọi ID bài, bậc ra, bậc vào, số cặp và lượt chuyển đi trong lịch sử huấn luyện, số lượt khớp cạnh tĩnh |

Để đọc toàn văn một bài, dùng mã bài lịch sử, ví dụ 13 (Tiếng Việt). Lệnh trả về một dòng JSON kèm liên kết ghi công và chỉ giải nén khối chứa bài.

```sh
PYTHONPATH=src .venv/bin/python scripts/build_vi_full.py article --id 13
```

Truy vấn ví dụ với DuckDB để lấy các liên kết đầu tiên đi từ bài đó.

```sql
SELECT g.t, p.title, g.occurrences, g.first_title_rank
FROM 'data/processed/viwiki-full-20260501/links.parquet' g
JOIN 'data/processed/viwiki-full-20260501/pages.parquet' p ON p.page_id = g.t
WHERE g.s = 13
ORDER BY g.first_title_rank
LIMIT 10;
```

## Diễn giải

- Bỏ tự liên kết, loại các đích không ánh xạ được và gộp liên kết trùng sau khi giải chuyển hướng. Vị trí tính trên tiêu đề duy nhất theo thứ tự trong wikitext, trước khi lọc đích nên có thể có khoảng trống.
- Đồ thị không bao quát toàn bộ liên kết có thể hiển thị trên giao diện. Bộ trích bỏ qua nội dung như template và chú thích. Bản lưu không bao gồm lịch sử mọi lần sửa.
- ID bài và đồ thị độc lập với lưu lượng. Các cột lịch sử trong `sources.parquet` dùng Clickstream tháng 3–5/2026 như benchmark cũ. Không thấy chuyển tiếp công bố có thể do ngưỡng công bố. Khi mô phỏng crawler chỉ biết liên kết vừa đọc, tránh sử dụng trước bậc hoặc lưu lượng toàn cục.
- Toàn văn thuộc về cộng đồng Wikipedia. Giữ liên kết ghi công phiên bản và tuân thủ [điều kiện sử dụng lại](https://www.mediawiki.org/wiki/Wikimedia_APIs/Content_reuse).

## Tái tạo và kiểm tra

Chuẩn bị [bộ 100K cùng các đầu vào của nó](VIWIKI_100K.md) trước để có cơ sở dữ liệu ánh xạ lịch sử và kiểm tra chéo. Chạy ở thư mục gốc của repo.

```sh
export PYTHONPATH=src
.venv/bin/python scripts/build_vi_full.py build --workers 7
.venv/bin/python scripts/build_vi_full.py verify
```

Lệnh build kiểm tra checksum bản lưu trước khi xử lý. Mỗi lô hoàn thành được lưu tạm để tiếp tục khi gián đoạn. Chương trình kiểm tra danh mục, đối chiếu phiên bản và toàn bộ cạnh đi ra của mẫu 100K, kiểm tra tổng bậc và thử đọc ngẫu nhiên 100 bài. Sau khi xác minh các tệp đầu ra, chương trình dọn các lô tạm của lần dựng này. Khi manifest đã tồn tại, cả hai lệnh đều kiểm tra checksum mà không dựng lại.
