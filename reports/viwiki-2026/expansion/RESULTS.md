# Mở rộng tập bài đích giúp dự đoán điều hướng Wikipedia tiếng Việt đến mức nào?

Trên **200 bài nguồn chưa dùng trong các báo cáo trước**, việc cho phép Markov gợi ý mọi đích liên kết trực tiếp đã giải được mã bài làm **full macro NDCG@10 tháng 7 tăng từ 0,4602 lên 0,8285**. Mức tăng tháng 8 là 0,3503 điểm khi giữ nguyên dự đoán. Lịch sử click, điểm của từng bài đích và quy tắc phá hòa đều giống nhau ở hai điều kiện. Phần chênh do những bài nào được phép tham gia xếp hạng. [Kết quả ghép cặp](evaluation/contrasts.csv) · [Benchmark ban đầu](../RESULTS.md)

## Ba đóng góp của đồ án

1. **Dữ liệu.** Từ bản lưu Wikipedia tiếng Việt ngày 01/05/2026, tái dựng các bài đích nằm ngoài tập 9.947 bài lịch sử. Nhóm 200 nguồn gốc dẫn tới 8.118 bài bổ sung. Nhóm 200 nguồn mới dẫn tới 7.444 bài bổ sung. Sau khi loại phần trùng, có **14.103 bài đích khác nhau**. Đã lưu wikitext, mã phiên bản và thời gian của tất cả các bài này cùng 400 bài nguồn. Đồ thị dùng để tính PPR lần lượt có 18.065 bài / 574.598 cạnh và 17.391 bài / 553.354 cạnh. [Tải wikitext, chỉ mục phiên bản và danh sách theo nhóm](https://github.com/kongwoang/wikipedia-navigation-mining/releases/download/data-viwiki-v1.0.0/viwiki-expanded-2026.tar.gz)
2. **Thực nghiệm.** Thiết kế một phép so sánh ghép cặp để tách độ phủ ứng viên khỏi năng lực sắp thứ tự. Mỗi mô hình chấm điểm toàn bộ đích một lần. Một bảng xếp hạng giữ các đích trong tập ban đầu, bảng kia giữ mọi đích liên kết trực tiếp. Cả hai cùng tính điểm trên tất cả các đích có click được công bố. Tiếp đó, phép phân rã đo số điểm thu được từ đích mới và số điểm đổi do đích cũ dịch hạng. [Thiết kế chốt trước khi đánh giá nguồn mới](../../../docs/VIWIKI_EXPANSION_PROTOCOL.md) · [Phân rã điểm](evaluation/decomposition.csv)
3. **Tín hiệu nội dung.** Kiểm tra xem vị trí xuất hiện đầu tiên của một wikilink trong bài có bổ sung tín hiệu cho lịch sử click hay không. Đối chứng gồm độ phổ biến của đích và phép tráo thứ tự liên kết trong từng bài. Kết quả cho thấy tín hiệu vị trí có ích ở một số điều kiện, với mức tăng nhỏ hơn nhiều so với mở rộng tập đích. [Bảng bảy mô hình](evaluation/metrics.csv) · [Kết quả theo lượng lịch sử](analysis/source_history.csv)

## Độ phủ tăng có chuyển thành gợi ý đúng?

Nhóm mới được chọn bằng mã băm cố định, 50 nguồn ở mỗi tầng lưu lượng tháng 3–5. Cả 600 nguồn từng được đánh giá đã được loại trước khi lấy mẫu. Chọn tham số bằng tháng 6 của nhóm gốc, chốt toàn bộ dự đoán rồi đánh giá hai nhóm ở tháng 7–8. Mỗi tháng có nhãn cho 133/200 nguồn mới. Những nguồn thiếu nhãn vẫn được giữ trong thống kê độ phủ nguồn. [Nhóm nguồn và tiêu đề](frozen/sources.json) · [Bảng độ phủ](evaluation/coverage.csv)

| Nhóm nguồn | Tháng | Nguồn có nhãn / 200 | Phần lượt chuyển nằm trong ứng viên, trước → sau | Markov NDCG@10, trước → sau | Chênh lệch, khoảng 95% |
|---|---|---:|---:|---:|---|
| Nguồn mới | 7 | 133 | 27,16% → 84,88% | 0,4602 → **0,8285** | +0,3683 [0,3107 đến 0,4253] |
| Nguồn mới | 8 | 133 | 26,23% → 82,74% | 0,4852 → **0,8355** | +0,3503 [0,2934 đến 0,4099] |
| Nguồn gốc | 7 | 131 | 36,54% → 78,15% | 0,4594 → **0,8130** | +0,3536 [0,2959 đến 0,4121] |
| Nguồn gốc | 8 | 127 | 39,35% → 79,54% | 0,5092 → **0,8520** | +0,3428 [0,2855 đến 0,4027] |

Trên nhóm mới tháng 7, các đích vừa được đưa vào tập ứng viên nhận **49.911** lượt chuyển. Markov đưa các đích chiếm **27.897** lượt trong số đó vào top 10, tương đương **55,89%**. Phân rã trên cùng mẫu số cho thấy đích mới đóng góp **+0,4737** NDCG, còn sự thay đổi thứ hạng của đích cũ làm mất **0,1054** điểm. Chênh lệch ròng là **+0,3683**. Mỗi nguồn có trọng số bằng nhau khi tính NDCG, còn tỷ lệ 55,89% tính theo lượt chuyển. [Biểu đồ](analysis/candidate_expansion.png) · [Bảng phân rã](evaluation/decomposition.csv)

Hai ví dụ tháng 7 minh họa cả hai chiều thay đổi:

- Từ **Chầu văn**, cả 12 lượt chuyển được công bố đều tới *Cô Đôi Thượng Ngàn*. Bài đích nằm ngoài tập ban đầu dù đã có 63 lượt chuyển trong kỳ huấn luyện. Sau mở rộng, Markov xếp bài này thứ nhất và NDCG@10 tăng từ 0 lên 1.
- Từ **Mưa**, cả 11 lượt chuyển được công bố đều tới *Giáng thủy*. Hai ứng viên mới có nhiều lượt chuyển hơn trong kỳ huấn luyện đã đẩy *Giáng thủy* từ hạng 1 xuống hạng 3. NDCG@10 giảm từ 1 xuống 0,5. Hai ví dụ được chọn sau đánh giá để minh họa. [Dự đoán đã chốt](frozen/ranks.json.gz) · [Nhãn hai tháng](evaluation/labels.json.gz)

## Vị trí liên kết bổ sung được gì?

Với mỗi cặp bài nguồn–đích, bộ trích ghi thứ tự xuất hiện đầu tiên của đích trong các wikilink tĩnh đã giải chuyển hướng và loại trùng. Bộ xếp hạng cộng vào số click huấn luyện một lượng giả đếm tỷ lệ nghịch với thứ tự này. Bài xuất hiện sớm nhận phần lớn hơn. Đối chứng hành vi dùng cùng công thức với lượng giả đếm phân bổ theo độ phổ biến toàn cục. Cả hai được chọn lượng giả đếm từ cùng bốn giá trị trên nhóm gốc tháng 6. Đối chứng tráo vị trí giữ nguyên tập đích và phân bố điểm vị trí trong từng bài. [Lưới validation](frozen/validation_trials.csv) · [Cấu hình đã chốt](frozen/freeze.json)

| Cách xếp hạng trên tập mở rộng | Nguồn mới, tháng 7 | Nguồn mới, tháng 8 |
|---|---:|---:|
| PPR trên đồ thị hyperlink | 0,2614 | 0,2601 |
| Chỉ dùng thứ tự wikilink | 0,3146 | 0,3227 |
| Markov | 0,8285 | 0,8355 |
| Click + độ phổ biến | 0,8320 | 0,8368 |
| Click + vị trí đã tráo | 0,8349 | 0,8390 |
| Click + vị trí thật | **0,8415** | **0,8399** |

So với điểm click có bổ sung độ phổ biến, vị trí thật tăng **0,0095** ở tháng 7 (khoảng 95% từ 0,0022 đến 0,0184) và **0,0031** ở tháng 8 (−0,0043 đến 0,0105). So với đối chứng tráo vị trí, khoảng 95% chứa 0 ở cả hai tháng. Vì vậy kết quả hiện tại chỉ hỗ trợ một lợi ích nhỏ, phụ thuộc điều kiện. Ở nhóm có tổng click huấn luyện trên các ứng viên bằng 0, chỉ 3 nguồn mới tháng 7 và 2 nguồn tháng 8 có nhãn. Mẫu này quá nhỏ để kết luận cho các bài chưa có lịch sử. [So sánh ghép cặp](evaluation/contrasts.csv) · [Kích thước từng nhóm](analysis/source_history.csv)

## Phạm vi kết luận và cách kiểm tra

Nghiên cứu đánh giá thứ tự wikilink trong mã nguồn lịch sử. Vị trí hiển thị trên màn hình còn phụ thuộc thiết bị và quá trình render. Tập 10.000 mã bài ban đầu được chọn hồi cứu quanh 20 chủ đề hạt giống. Hai nhóm nguồn tách biệt nhưng cùng chịu biến động theo tháng, và một số bài đích xuất hiện ở cả hai nhóm. Các khoảng 95% dùng 2.000 lần bootstrap theo bài nguồn và được báo riêng cho từng so sánh. Nhãn là số lượt chuyển tổng hợp do Wikimedia công bố. [Thiết kế và phạm vi](../../../docs/VIWIKI_EXPANSION_PROTOCOL.md)

Trên 200 nguồn gốc, tập ứng viên ban đầu và toàn bộ thứ hạng top 20 của Markov khớp với benchmark trước. Bộ kiểm tra phát lại **11.200** tổ hợp nguồn, mô hình, phạm vi ứng viên và tháng, đồng thời đối chiếu bảng chọn tham số, thời điểm chốt dự đoán, bảng độ phủ, chênh lệch và phân rã. [Biên bản](analysis/verification.json) · [Đầu vào và checksum](../../../data/versions/viwiki-v1.0.0/README.md)

Từ thư mục gốc của repo, sau khi cài các phụ thuộc của benchmark, kiểm tra lại số liệu bằng lệnh sau. Toàn bộ quy trình trích bản lưu, chạy mô hình và xuất bảng đã được tích hợp vào [script tái lập](../../../scripts/reproduce_vi_study.sh).

```sh
PYTHONPATH=src .venv/bin/python -m wikinav.vi_expansion verify
```
