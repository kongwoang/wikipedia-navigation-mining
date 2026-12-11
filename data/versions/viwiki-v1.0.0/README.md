# Dữ liệu Wikipedia tiếng Việt v1.0.0

Tag `data-viwiki-v1.0.0` gắn bộ dữ liệu với đúng commit chứa mã nguồn, báo cáo và dự đoán đã chốt. Có thể tải riêng từng gói trong [GitHub Release](https://github.com/kongwoang/wikipedia-navigation-mining/releases/tag/data-viwiki-v1.0.0). [SHA256SUMS](SHA256SUMS) ghi SHA-256 của từng tệp.

| Tệp trong Release | Nội dung | Vị trí sau khi khôi phục |
|---|---|---|
| `viwiki-10000.zip` | Corpus 10.000 bài, gồm toàn văn, mẫu HTML của 500 bài, chỉ mục, hai bảng cạnh và manifest | `data/corpora/viwiki-10000/` |
| `viwiki-crawl-raw.tar.gz` | Phản hồi gốc API/HTML, metadata và trạng thái thu thập ngày 8–9/12/2026 | `data/raw/crawl/` |
| `viwiki-clickstream-2026-03_11.tar.gz` | Chín tệp Clickstream tháng 3–11/2026 và thông tin tải | `data/raw/viwiki-benchmark-2026/` |
| `viwiki-20260501-pages-articles-multistream.xml.bz2` | Bản lưu XML tiếng Việt ngày 01/05/2026 của Wikimedia | `data/raw/viwiki-benchmark-2026/` |
| `viwiki-benchmark-2026.tar.gz` | Đồ thị lịch sử, bảng huấn luyện, mẫu nguồn, cơ sở dữ liệu DuckDB và manifest của benchmark | `data/processed/viwiki-benchmark-2026/` |
| `viwiki-expanded-2026.tar.gz` | Wikitext của 400 bài nguồn và 14.103 bài đích bổ sung, chỉ mục phiên bản, vị trí liên kết và đồ thị | `data/processed/viwiki-expanded-2026/` |
| `viwiki-run-results.tar.gz` | Đầu ra các lần chạy tiếng Việt, gồm dự đoán, nhãn, cơ sở dữ liệu theo tháng, bản tái lập và nhật ký | `results/viwiki-2026/` |

## Tải và kiểm tra

Từ thư mục gốc của bản clone ở tag này, có thể tải riêng corpus 10.000 bài bằng các lệnh sau. Khi muốn khôi phục toàn bộ, bỏ tùy chọn `--pattern` và chạy `shasum -a 256 -c SHA256SUMS` trong thư mục tải.

```sh
release_dir=.cache/releases/data-viwiki-v1.0.0
mkdir -p "$release_dir"
gh release download data-viwiki-v1.0.0 --pattern viwiki-10000.zip --dir "$release_dir"
cp data/versions/viwiki-v1.0.0/SHA256SUMS "$release_dir/"
(cd "$release_dir" && awk '$2 == "viwiki-10000.zip"' SHA256SUMS | shasum -a 256 -c -)
unzip -n "$release_dir/viwiki-10000.zip" -d data/corpora/
python3 scripts/verify_vi_corpus.py --require-text
```

Các tệp `.tar.gz` chứa đường dẫn tính từ thư mục gốc của repo. Ví dụ, để khôi phục bộ mở rộng sau khi kiểm tra checksum, chạy `tar -xzf "$release_dir/viwiki-expanded-2026.tar.gz"` từ thư mục gốc của một bản clone mới. Với bản lưu XML, đặt tệp `.xml.bz2` nguyên trạng vào thư mục tương ứng ở bảng trên. [Cách tái lập benchmark](../../../reports/viwiki-2026/RESULTS.md) · [Kết quả mở rộng](../../../reports/viwiki-2026/expansion/RESULTS.md)

## Nguồn và ghi công

Nội dung bài và HTML do cộng đồng Wikipedia tiếng Việt biên soạn. Chỉ mục đi kèm ghi mã bài, mã phiên bản hoặc URL phiên bản để tra lịch sử tác giả. Các gói xử lý chứa liên kết và đặc trưng trích từ dữ liệu gốc. Clickstream được Wikimedia công bố theo CC0. Khi sử dụng lại văn bản và nội dung nhúng, áp dụng giấy phép của nội dung tại trang nguồn. [Ghi công](../../../docs/ATTRIBUTIONS.md) · [Nguồn và checksum Wikimedia](../../../docs/evidence/acquisition-viwiki-2026.json) · [Cách thu thập corpus](../../../docs/VIWIKI_CORPUS.md)
