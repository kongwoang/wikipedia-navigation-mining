# Dữ liệu cho biết gì về ngân sách crawl?

**Wikipedia tiếng Việt · Đồ thị ngày 01/05/2026 · Clickstream tháng 3–5/2026**

Trên cùng nhóm bài nguồn lõi, tỷ lệ lượt chuyển đã công bố khớp với một đích được phép tăng từ **34,12% lên 84,95%** khi mở ra ngoài mẫu. Tuy vậy, đồ thị toàn phần vẫn thiếu cạnh tương ứng với **15,05%** lượt từ nhóm này. Hai con số có ý nghĩa khác nhau cho thiết kế nghiên cứu. Mở danh sách đích có thể khắc phục giới hạn thứ nhất. Giới hạn thứ hai cần kiểm tra cách trích và thời điểm xuất hiện liên kết.

Phần này chỉ phân tích dữ liệu huấn luyện trước khi chọn mô hình. Xem [kết quả mô phỏng và NDCG@10](../full-v1/RESULTS.md) ở giai đoạn tiếp theo. [Tổng quan 26 công trình](LITERATURE.md) giải thích cách phân biệt chất lượng thu thập, thứ hạng và nhãn hành vi. [Tóm tắt máy đọc được](summary.json) lưu kiểm tra đầu vào và chẩn đoán số.

## 1. Khi nào mất một lượt chuyển vì ranh giới mẫu?

Giữ cố định 9.947 bài nguồn lịch sử, trong đó 5.172 bài có lượt chuyển đi đã công bố và ánh xạ được. Có 54.349 cặp khác nhau với tổng cộng 5.104.662 lượt. Mỗi cặp thuộc đúng một trong ba nhóm sau.

| Trạng thái khi chỉ cho phép đích trong lõi | Lượt | Tỷ trọng |
|---|---:|---:|
| Có cạnh tĩnh, đích trong lõi | 1.741.822 | 34,12% |
| Có cạnh tĩnh, đích ngoài lõi | 2.594.615 | 50,83% |
| Thiếu cạnh trên cả đồ thị toàn phần | 768.225 | 15,05% |

Trong điều kiện cho phép mọi đích trực tiếp giải được mã bài, có 45.327 cặp với 4.336.437 lượt khớp cạnh. Tỷ lệ theo cặp là 83,40%. Tỷ lệ theo lượt là 84,95%. Mẫu số luôn giữ các chuyển tiếp có đích nằm ngoài tập ứng viên. [Bảng đối chiếu theo nhóm nguồn và đích](coverage.csv)

![So sánh độ phủ đích và khả năng quan sát nhãn tháng 5](coverage.png)

**Tại sao 100K và toàn bộ lại cho cùng độ phủ trên train?** Quy tắc xây [bộ 100K](../../../docs/VIWIKI_100K.md) giữ hai đầu của mọi cặp train. Khi cố định đích và nguồn, các cạnh tĩnh giữa chúng khớp với bản toàn phần. Do vậy 100K đương nhiên thu hồi mọi đích có cạnh tĩnh trong số này. Con số ấy không chứng minh một crawler có ngân sách 100.000 bài sẽ đạt cùng kết quả. Cần mô phỏng việc chọn bài độc lập với tập đánh giá.

**Trên toàn bộ nguồn**, 182.392 trong 218.318 cặp đã ánh xạ khớp cạnh tĩnh (83,54%). Chúng chiếm 13.930.406 trong 16.577.924 lượt (84,03%). Có 2.647.518 lượt không khớp. Phiên bản bài, liên kết sinh từ template, chuẩn hóa tiêu đề hoặc thay đổi trong ba tháng đều là giả thuyết cần kiểm tra. Không gán toàn bộ chênh lệch cho một nguyên nhân.

## 2. Nhóm thiếu lịch sử có đủ dữ liệu để chấm điểm?

**Xác suất quan sát nhãn quyết định cỡ mẫu thực sự.** Dùng tháng 3–4 để chia nhóm và chỉ đếm xem tháng 5 có chuyển tiếp đi đã công bố hay không. Bộ lọc 5–500 đích áp dụng trên đồ thị lịch sử toàn phần. Phép kiểm tra này nằm trọn trong train, không có mô hình dự đoán.

| Lượt chuyển đi tháng 3–4 | Số nguồn | Có nhãn tháng 5 | Tỷ lệ | Có ít nhất một đích tháng 5 khớp đồ thị |
|---|---:|---:|---:|---:|
| 0 | 333.572 | 4.101 | 1,23% | 3.636 |
| 1–99 | 22.486 | 14.076 | 62,60% | 12.534 |
| 100–999 | 11.424 | 11.091 | 97,09% | 10.694 |
| ≥ 1.000 | 2.133 | 2.124 | 99,58% | 2.119 |

Với tỷ lệ 4.101/333.572, lấy ngẫu nhiên 200 nguồn thuộc tầng 0 chỉ cho kỳ vọng **2,46 nguồn có nhãn**. Muốn kỳ vọng 100 nguồn có nhãn cần khoảng 8.134 nguồn nếu tỷ lệ giữ nguyên. Đây là phép tính lập kế hoạch, không bảo đảm đủ lực thống kê. Thời lượng lịch sử, tháng đích và phạm vi nguồn mới có thể làm tỷ lệ thay đổi. [Đối chiếu có và không lọc bậc](availability.csv)

Ba định nghĩa cần báo riêng cho lịch sử tháng 3–5.

- **Nguồn thiếu lịch sử** có liên kết ra nhưng không có lượt chuyển đi công bố đã ánh xạ. Có 1.253.709 trong 1.295.915 bài có cạnh ra (96,74%).
- **Nguồn thiếu lịch sử trên ứng viên** có cạnh ra nhưng không có lượt công bố nào khớp cạnh. Có 1.257.145 bài, kể cả 3.436 bài có lịch sử ở các đích khác.
- **Cặp thiếu lịch sử** là cạnh tĩnh không có lượt chuyển công bố đã ánh xạ. Tỷ lệ là 98,11% trong 9.632.559 cạnh. Nhiều cặp như vậy có nguồn vẫn có lịch sử.

Ngưỡng quan sát của tệp và bước ánh xạ giới hạn các phép đếm. Giá trị 0 không xác nhận chưa từng có người bấm. [Phân bố lịch sử theo tầng](history.csv)

## 3. Mẫu hiện tại ưu tiên những bài nào?

Để so sánh cùng một đại lượng, tính bậc của mọi bài trên đồ thị toàn phần trước khi chọn nhóm. Phần cạnh nội bộ dùng số cạnh đi ra từ nhóm làm mẫu số. Phần nguồn có lịch sử dùng số bài trong nhóm làm mẫu số.

| Nhóm | Bậc ra trung vị | Bậc vào trung vị | Cạnh ra nội bộ | Nguồn có lịch sử | Tỷ trọng PageRank toàn cục |
|---|---:|---:|---:|---:|---:|
| Lõi 9.947 | 30 | 50 | 49,44% | 52,00% | 31,75% |
| 100.000 | 16 | 11 | 82,09% | 42,24% | 61,56% |
| 1.300.130 | 2 | 0 | 100% | 3,25% | 100% |

Lõi chọn hồi cứu quanh 20 chủ đề, còn mẫu 100K ưu tiên các bài có tương tác. Cả hai tập đều tập trung những bài kết nối mạnh. Ba dòng thể hiện ba quy tắc lấy mẫu khác nhau. Không dùng chúng như ba điểm của một đường hiệu năng theo ngân sách. [Thống kê nhóm](cohorts.csv) · [Phân bố tích lũy đuôi](ccdf.csv)

![So sánh bậc ra của các nhóm và mức tập trung traffic](structure.png)

**Lưu lượng tập trung vào một số ít bài.** Trong 42.238 bài có lịch sử chuyển đi, 423 bài đứng đầu chiếm 30,58% lượt, còn 4.224 bài đầu chiếm 72,37%. Nguồn có lịch sử điển hình theo trung vị có 68 lượt trên hai đích. Nên báo cả trung bình đều theo bài và trung bình có trọng số theo lượt. [Độ tập trung](concentration.csv) · [Phân vị](distributions.csv)

## 4. Cấu trúc đồ thị có phản ánh mức độ được đọc?

Đồ thị có 1.300.130 nút và 9.632.559 cạnh có hướng phân biệt sau khi bỏ tự liên kết. Mật độ bằng số cạnh chia cho số cặp có thứ tự khác nút, xấp xỉ 0,000570%. Có 1.046.112 cạnh có chiều ngược lại (10,86%, tính cả hai chiều). Có 701.339 bài không nhận cạnh, 4.215 bài không có cạnh ra, 1.964 bài cô lập.

| Kiểu liên thông | Số thành phần | Số thành phần một nút | Số nút trong thành phần lớn nhất | Tỷ lệ |
|---|---:|---:|---:|---:|
| Yếu, bỏ hướng | 1.978 | 1.964 | 1.298.138 | 99,85% |
| Mạnh, có đường đi hai chiều | 824.477 | 822.577 | 468.016 | 36,00% |

Vì phần lớn các bài nằm ngoài thành phần liên thông mạnh lớn nhất, chỉ giữ thành phần này sẽ đổi quần thể nghiên cứu. Phân tích giữ tất cả các nút. PageRank toàn cục dùng cạnh nhị phân, xác suất đi tiếp 0,85, khởi động lại đều, phân phối đều khối lượng tại nút cụt. Sau 92 vòng, chuẩn L1 của sai số phương trình là 7,65 × 10⁻¹². Đây là phép đo toàn cục, khác PPR khởi động lại từ từng nguồn.

Tương quan Spearman với **lượt đi tới bài**, dùng hạng trung bình khi hòa, thay đổi rõ khi điều kiện hóa trên nhóm có lượt đến đã công bố.

| Quần thể | Bậc vào | Bậc ra | PageRank |
|---|---:|---:|---:|
| Toàn bộ 1.300.130 bài, kể cả số 0 | 0,377 | 0,344 | 0,357 |
| 69.373 bài có lượt đến | 0,271 | 0,295 | 0,163 |

Ví dụ, *Thực vật có hoa* đứng đầu PageRank với 265.430 cạnh vào nhưng chỉ có 164 lượt đến đã ánh xạ. *Lê Minh Hưng* có 70 cạnh vào và 44.529 lượt đến. Hai bài minh họa sự khác biệt giữa cấu trúc và lưu lượng. Số lượt đến chỉ gồm chuyển tiếp nội bộ đã giữ, không phải tổng lượt xem. Tương quan toàn cục chưa đánh giá xếp hạng theo từng nguồn. [Bảng 12 tương quan](correlations.csv) · [Các bài đứng đầu theo ba tiêu chí](examples.csv)

## 5. Hành vi quan sát được thay đổi theo tháng ra sao?

| Tháng năm 2026 | Nguồn có lịch sử | Cặp phân biệt | Lượt chuyển | Cặp có đúng 10 lượt |
|---|---:|---:|---:|---:|
| Tháng 3 | 31.562 | 147.625 | 5.461.258 | 14.357 |
| Tháng 4 | 31.956 | 150.952 | 5.894.714 | 14.504 |
| Tháng 5 | 32.791 | 151.285 | 5.221.952 | 14.749 |

Jaccard của hai tập cặp là số cặp chung chia số cặp trong hợp. Dạng có trọng số dùng tổng số đếm nhỏ hơn chia tổng số đếm lớn hơn trên từng cặp trong hợp. Cột cuối tính theo toàn bộ lượt của tháng sau trên cặp vắng ở tháng trước được so sánh.

| Hai tháng | Cặp chung | Jaccard cặp | Jaccard có trọng số | Lượt tháng sau trên cặp trước đó chưa quan sát |
|---|---:|---:|---:|---:|
| 3 và 4 | 109.083 | 0,576 | 0,517 | 13,81% |
| 4 và 5 | 110.773 | 0,579 | 0,533 | 11,67% |
| 3 và 5 | 104.760 | 0,540 | 0,496 | 15,46% |

Nguồn ổn định hơn cặp. Ví dụ giữa tháng 4 và 5, Jaccard nguồn là 0,681. Nguồn chưa quan sát ở tháng 4 chiếm 2,72% lượt tháng 5, trong khi cặp chưa quan sát chiếm 11,67%. Biến động gồm cả ảnh hưởng của mức tối thiểu công bố, độ dài tháng và khả năng ánh xạ. Chưa đủ căn cứ để suy luận xu hướng dài hạn. [Theo tháng](monthly.csv) · [Độ chồng lấn nguồn và cặp](drift.csv)

## 6. Quyết định cần thảo luận

1. **Câu hỏi chính đề xuất.** Khi giữ cùng bài nguồn và lịch sử, phần điểm tăng đến từ việc cho phép thêm đích hay từ các đường đi gián tiếp? Giữ điểm để kiểm tra đích, giữ đích để kiểm tra cấu trúc. Coi việc có sẵn chỉ mục giải chuyển hướng là một giả định công khai.
2. **Ngân sách.** Đếm bài thực tải. So BFS, chọn ngẫu nhiên trong danh sách đã phát hiện và ưu tiên bằng thông tin quan sát được. Nếu cung cấp trước thống kê lưu lượng hay danh mục đầy đủ, tách thành điều kiện có thông tin phụ. Không dùng bậc toàn đồ thị để giả lập crawler chỉ nhìn được bài vừa tải.
3. **Đánh giá.** Dùng chung nguồn, seed và nhãn giữa các chiến lược. Báo độ phủ nguồn, độ phủ đích, trần NDCG và NDCG thực. Trong bài toán tự tìm nguồn, nguồn có nhãn nhưng chưa tải nhận điểm 0. Nguồn không có nhãn nằm trong thống kê khả năng quan sát, không tự động nhận điểm 0.
4. **Cỡ mẫu và thời gian.** Ưu tiên lấy nhiều hơn ở tầng không có lịch sử. Khi báo số chung cho quần thể cần cân lại theo xác suất lấy mẫu. Tách các nguồn từng đánh giá. Ghi rõ các tháng 6–11 đã từng được nhóm dùng trong nghiên cứu cũ. Không gọi chúng là kỳ kiểm thử hoàn toàn mới.

## Kiểm tra và tái lập

Dữ liệu gốc đã chuẩn bị theo [hướng dẫn toàn đồ thị](../../../docs/VIWIKI_FULL.md). Phân tích đọc ba bảng của đồ thị, chỉ mục và bảng tháng của mẫu 100K, chỉ mục lõi và biên bản huấn luyện. Từ 16.672.141 lượt thuộc loại link trong ba tệp tháng, bước xử lý loại 94.098 lượt không ánh xạ và 119 lượt tự liên kết, giữ 16.577.924 lượt. Các tệp trong nghiên cứu này có số đếm nhỏ nhất bằng 10. Số liệu EDA tính trên cặp đã ánh xạ, khác chỉ số full ở bước chấm ranking có thể giữ đích ngoài từ điển.

Chạy ở thư mục gốc với môi trường Python của benchmark. Chương trình đối chiếu checksum, tái tính bậc từ cạnh và xác nhận số đếm theo bài. Phép kiểm tra SQL độc lập dùng bảng train gốc để đối chiếu các tổng chính. Các biểu đồ có bản [SVG cấu trúc](structure.svg) và [SVG độ phủ](coverage.svg).

```sh
export PYTHONPATH=src
.venv/bin/python scripts/vi_full_eda.py
.venv/bin/python scripts/verify_vi_full_eda.py
.venv/bin/python scripts/plot_vi_full_eda.py
.venv/bin/python -m unittest discover -s tests -p 'test_vi*.py'
```

### Tự rà soát trước khi thiết kế thí nghiệm

| Câu hỏi | Trả lời |
|---|---|
| Đóng góp nào đã có bằng chứng? | Đã định lượng phần mất do ranh giới trên train. Tác động đến xếp hạng tương lai cần thí nghiệm. |
| Cách diễn giải có nhất quán? | Đã tách nguồn, cặp, lượt, nhóm lõi và toàn thể. Không dùng lượt chuyển thay lượt xem. |
| Bằng chứng thực nghiệm đủ đến đâu? | Thống kê toàn bộ snapshot và ba tháng đã ánh xạ. Chưa có phân phối qua nhiều lần crawl. |
| Phạm vi đánh giá thiếu gì? | Chưa so thuật toán, chi phí hay khoảng tin cậy về tháng tương lai. |
| Giả định nào dễ làm sai kết luận? | Tập 100K có thông tin train, bảng tra toàn cục làm thay đổi chi phí, và việc chỉ chấm bài có nhãn làm thay đổi cơ cấu nguồn. |
