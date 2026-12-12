# Tái lập nghiên cứu vi-full-v1

[GitHub Release v1.0.0](https://github.com/kongwoang/wikipedia-navigation-mining/releases/tag/v1.0.0) · [SHA-256](../data/versions/vi-full-v1/SHA256SUMS) · [Giao thức](VIWIKI_FULL_PROTOCOL.md) · [Kết quả](../reports/viwiki-2026/full-v1/RESULTS.md)

| Mục tiêu | Cần tải | Lệnh chính |
|---|---|---|
| Đọc hoặc biên dịch báo cáo | [PDF](../reports/final_report_original_template/Wikipedia_Navigation_Original_Template.pdf) hoặc [ZIP LaTeX](../reports/final_report_original_template/Wikipedia_Navigation_Original_Template_Source.zip) | [Hướng dẫn biên dịch](../reports/final_report_original_template/BUILD.md) |
| Kiểm tra mã, báo cáo và các tệp đã khóa | Mã nguồn ở tag `v1.0.0` | `python3 scripts/verify_release.py` |
| Chấm lại các dự đoán đã lưu | Thêm [gói tái lập 316 MiB](https://github.com/kongwoang/wikipedia-navigation-mining/releases/download/v1.0.0/vi-full-v1-replay.tar.gz) | `python scripts/verify_vi_full_results.py` |
| Chạy lại mô phỏng, chọn tham số và chấm năm tháng | Cùng gói tái lập | `python scripts/reproduce_vi_full.py` |

## 1. Lấy đúng phiên bản

Dùng thư mục mới để tách dữ liệu và kết quả khỏi các lần chạy khác. Các lệnh bên dưới dùng shell trên macOS hoặc Linux. Có thể thay bước clone bằng cách giải nén [mã nguồn của tag](https://github.com/kongwoang/wikipedia-navigation-mining/archive/refs/tags/v1.0.0.zip) rồi vào thư mục chứa `pyproject.toml`.

```sh
git clone --branch v1.0.0 --depth 1 https://github.com/kongwoang/wikipedia-navigation-mining.git wikinav-v1
cd wikinav-v1
python3 scripts/verify_release.py
```

Bước này chỉ cần Python 3.11 trở lên. Chương trình đối chiếu PDF, 67 tệp trong ZIP, giao thức, mã mô hình, danh sách nguồn, sáu bảng kết quả và năm tệp điểm theo tháng với các dấu kiểm đã lưu. Cần dữ liệu ở bước 2 để tính điểm độc lập.

## 2. Khôi phục dữ liệu

Gói nén chứa 86 tệp, tổng cộng 490.948.712 byte sau giải nén. Chạy từ thư mục gốc của bản sao mới. Lệnh dưới dùng GitHub CLI và kiểm tra SHA-256 theo bản ghi trong Git trước khi giải nén. Nếu tải bằng trình duyệt, đặt tệp vào `.cache/releases/v1.0.0/` và bỏ qua lệnh `gh`.

```sh
set -e
out=.cache/releases/v1.0.0
mkdir -p "$out"
gh release download v1.0.0 --repo kongwoang/wikipedia-navigation-mining \
  --pattern vi-full-v1-replay.tar.gz --dir "$out"
awk '$2 == "vi-full-v1-replay.tar.gz"' data/versions/vi-full-v1/SHA256SUMS | \
  (cd "$out" && shasum -a 256 -c -)
tar -xzf "$out/vi-full-v1-replay.tar.gz"
python3 scripts/verify_release.py --data
```

| Đường dẫn trong gói | Nội dung dùng cho nghiên cứu |
|---|---|
| `data/processed/viwiki-full-20260501/` | Bốn bảng Parquet và manifest của đồ thị, gồm chỉ mục bài, liên kết, chuyển hướng và thống kê nguồn |
| `data/processed/viwiki-100000/` | Chỉ mục mẫu, số lượt theo tháng huấn luyện và manifest gốc. Một số tệp trong manifest chỉ dùng khi trích toàn văn nên được lược khỏi gói |
| `data/processed/viwiki-benchmark-2026/` | DuckDB ánh xạ tiêu đề, danh sách bài lõi bị loại và manifest |
| `data/raw/viwiki-benchmark-2026/` | Chín tệp Clickstream tiếng Việt tháng 3–11/2026 |
| `results/vi-full-v1/` | Mảng đồ thị, thứ tự duyệt, dự đoán đã khóa, dấu SHA-256 và điểm từng tháng |

## 3. Cài môi trường và kiểm chứng

Môi trường tham chiếu dùng Python 3.13 trên macOS arm64. Các phiên bản thư viện được ghim trong hai tệp lock. Lệnh `PYTHONPATH` giúp các mô-đun đọc cấu hình và bằng chứng từ đúng bản mã đang kiểm tra.

```sh
python3.13 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-study.lock -r requirements-vi-corpus.lock
export PYTHONPATH=src OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
python -m unittest discover -s tests -p 'test_vi*.py'
python scripts/freeze_vi_full.py verify
python scripts/check_vi_full_protocol.py
python scripts/verify_vi_full_eda.py
python scripts/verify_vi_full_results.py
```

Các bước lần lượt kiểm tra bộ trích, dựng lại danh sách nguồn, đối chiếu mẫu bằng SQL, kiểm tra các tổng EDA và tính lại NDCG@10 trực tiếp từ nhãn cùng thứ hạng đã lưu. Kết quả tham chiếu gồm **280** mốc ngân sách, **151.448** phép so sánh mô hình theo nguồn và tháng, **189.310** phép so sánh BFS theo nguồn, lần khởi tạo và tháng. Sai số tuyệt đối lớn nhất trên máy tham chiếu là 5,55 × 10⁻¹⁶. Bộ kiểm tra yêu cầu sai số dưới 10⁻¹² và ghi [biên bản](../reports/viwiki-2026/full-v1/verification.json).

Để tạo lại bảng EDA và biểu đồ, chạy thêm `python scripts/vi_full_eda.py` rồi `python scripts/plot_vi_full_eda.py` trong bản sao dành cho tái lập. Hai lệnh này ghi lại các tệp ở `reports/viwiki-2026/research/`.

## 4. Chạy lại từ đồ thị đã xử lý

```sh
python scripts/reproduce_vi_full.py
```

Mỗi lần chạy tạo một thư mục mới trong `.cache/` và cần thêm khoảng 0,5 GiB. Chương trình xác minh gói đã giải nén, chỉ sao chép đầu vào, dựng lại mẫu và chạy lần lượt `full_crawl`, `full_predict`, `full_evaluate` cùng bộ kiểm tra độc lập. Thứ tự duyệt, lựa chọn tháng 6 và dự đoán được tính lại. Mỗi lần chạy khóa dự đoán trước khi đọc nhãn đánh giá.

Cuối cùng chương trình đối chiếu SHA-256 của `ranking.csv`, `contrasts.csv`, `crawl.csv`, `curves.csv`, `mechanism.csv` và `overlap.csv` với [bản ghi gốc](../reports/viwiki-2026/full-v1/evaluation.json). Thời gian chạy và dấu thời gian thay đổi. Nếu các bảng khác nhau ở mức byte trên nền tảng khác, xem các tệp được liệt kê và đối chiếu độ chính xác số trong biên bản kiểm tra. Kết quả gốc được giữ riêng.

## 5. Phạm vi dữ liệu

Mô phỏng bắt đầu từ đồ thị tĩnh. Muốn đọc wikitext hoặc trích lại liên kết từ XML, dùng [bản phát hành dữ liệu](../data/versions/viwiki-v1.0.0/README.md) trong thư mục mới, sau đó dựng [mẫu 100.000 bài](VIWIKI_100K.md) và [đồ thị đầy đủ](VIWIKI_FULL.md). Bản XML và toàn văn corpus nằm ngoài gói tái lập. Xem [nguồn và ghi công](ATTRIBUTIONS.md).

Để đóng gói lại từ các tệp đã xác minh, chạy `python scripts/verify_release.py --package` trong bản sao riêng. Lệnh này ghi PDF, ZIP, gói tái lập và `SHA256SUMS` vào `.cache/releases/v1.0.0/`. Nội dung tar dùng đường dẫn tương đối và thời gian cố định. Phiên bản thư viện nén có thể ảnh hưởng SHA-256 của tệp nén.
