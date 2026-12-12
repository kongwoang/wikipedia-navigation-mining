# Kiểm tra trước thực nghiệm vi-full-v1

**Ngày 12/12/2026.** Đã khóa [giao thức](../../../docs/VIWIKI_FULL_PROTOCOL.md), [cấu hình](../../../configs/vi-full-v1.toml), [nguồn](frozen-v1/sources.csv) và [điểm xuất phát](frozen-v1/starts.csv). [Manifest](frozen-v1/manifest.json) ghi dấu đầu vào và đầu ra. Chỉ dùng danh mục lịch sử, đồ thị, thống kê train tháng 3–5 và danh sách nguồn cũ. Không đọc nhãn từ tháng 6 trở đi trong bước này.

| Tập | Số bài | Cặp ứng viên trực tiếp | Bậc ra nhỏ nhất – lớn nhất |
|---|---:|---:|---:|
| Chọn tham số | 5.250 | 126.615 | 5–486 |
| Đánh giá | 21.000 | 503.674 | 5–469 |

Hai tập không giao nhau, không trùng 9.947 bài lõi. Thứ hạng băm theo từng tầng đã được tính lại bằng DuckDB và khớp với phương án chọn bằng Python. Mỗi seed có 20 bài bắt đầu khác nhau thuộc danh mục. Tổng số lần mô phỏng dự kiến là 40, với 280 mốc quan sát.

## Kiểm tra tính khả thi

Trong mỗi tổ hợp tập và tầng, chọn 16 ID nhỏ nhất cùng bài có bậc ra lớn nhất, hòa chọn ID nhỏ nhất. Cả 136 đồ thị lân cận đều có đúng tập đích, bậc ra lớn nhất 486. Bộ giải PPR cục bộ hội tụ trong tối đa 34 vòng, sai số L1 lớn nhất 9,919 × 10⁻¹¹. Không dùng bài thử để chọn tham số. Đây là kiểm tra số học, chưa đo độ chính xác hay chi phí của một lần chạy đầy đủ.

Các kiểm thử nhỏ bao gồm nguồn chưa tải, nhãn không quan sát, đích ngoài từ điển, trường hợp mở đích làm giảm điểm, thứ tự phá hòa, nút cụt và tách tập theo hash. Kết quả tại thời điểm khóa là 17/17 kiểm thử tiếng Việt đạt.

## Chạy lại

Từ thư mục gốc, dùng môi trường benchmark đã cài phụ thuộc.

```sh
export PYTHONPATH=src
.venv/bin/python scripts/freeze_vi_full.py verify
.venv/bin/python scripts/check_vi_full_protocol.py
.venv/bin/python -m unittest discover -s tests -p 'test_vi*.py'
```

## Sau khi khóa thiết kế

Biên bản này ghi lại thời điểm trước thực nghiệm. Nhóm đã chạy bốn chính sách, chọn tham số trên tập phát triển tháng 6 và khóa dự đoán trước khi đánh giá tháng 7. Xem [kết quả](../full-v1/RESULTS.md) và [hướng dẫn tái lập](../../../docs/REPRODUCE_V1.md).
