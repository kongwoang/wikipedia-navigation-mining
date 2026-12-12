# Chuẩn bị bảo vệ Wikipedia Navigation Mining

[PDF báo cáo](../reports/final_report_original_template/Wikipedia_Navigation_Original_Template.pdf) · [Bảng bổ sung](../reports/final_report_original_template/tables/followup/) · [Đối chiếu slide](COURSE_ALIGNMENT.md)

## Phân công

Mỗi thành viên phụ trách 25% khối lượng đã phân công. Bảng A.3 bao gồm cả nhóm thí nghiệm bổ sung. Khi tập trình bày, mỗi người chuẩn bị một ví dụ có số liệu và kiểm tra chéo một phần của bạn khác.

| Thành viên | Phần chính | Kiểm tra chéo |
|---|---|---|
| Pham Cong Hoang, trưởng nhóm | Điều phối, thiết kế phép so sánh, đánh giá độ bất định, tổng hợp báo cáo | Ngưỡng crawl và phân rã điểm |
| Nguyen Hoang Quan | Chuẩn hóa tiêu đề, dựng đồ thị tĩnh và gộp, kiểm tra độ phủ và ảnh hưởng của Trang Chính | Chia thời gian, trọng số, khoảng tin cậy |
| Doan Hai Dang | Phân tích liên kết, Node2Vec, kết hợp mô hình và hai quy tắc xử lý hòa điểm trên đồ thị gộp | Trích link và đo cạnh thiếu |
| Nguyen Ba Dat | Mô phỏng crawl trên hai đồ thị, kiểm tra dự đoán và vẽ biểu đồ | Ví dụ tám đỉnh và các bảng xếp hạng |

## Năm câu cả nhóm cần giải thích được

**Vì sao mẫu số IDCG tính cả đích ngoài danh sách?** Nếu hệ thống bỏ sót một đích quan trọng mà ta cũng bỏ nó khỏi mẫu số, hệ thống có thể đạt điểm tối đa dù thiếu câu trả lời. Ở mục 5.5, bài p₀ có ba đích tương lai với 30, 12 và 10 lượt. Không có cạnh tới bài p₆, nên ngay cả khi xếp hai đích còn lại đúng thứ tự, NDCG@3 cao nhất chỉ đạt 0,8082.

**Vì sao PPR chỉ phân xử hòa ở τ = 1?** Count là số nguyên. Với ít nhất năm đích và xác suất dương trên từng đích, phần cộng cho mỗi đích nằm giữa 0 và 1. Hai số đếm khác nhau chênh ít nhất một đơn vị nên không thể đảo thứ tự. Ngưỡng công bố 10 là lý do riêng giải thích khoảng cách giữa số đếm dương và số 0. Đã kiểm tra cả 503.674 vị trí. Tháng 6, Count đạt 0,726069 và Count + PPR đạt 0,729289. Count được tính lại riêng vì lưới ban đầu thiếu τ = 0.

**Trọng số 20,33 từ đâu?** Tầng không có lịch sử có 325.206 bài đủ điều kiện, lấy mẫu đánh giá 16.000 bài. Nghịch đảo xác suất được lấy là 325.206 / 16.000 ≈ 20,33. Chỉ 139 bài trong số đó có nhãn tháng 7. Trọng số hiệu chỉnh xác suất lấy mẫu, còn việc thiếu nhãn do ngưỡng công bố vẫn giới hạn kết luận.

**Vì sao F − O là đẳng thức?** Với Count, một nguồn đã tải trong chế độ mở có cùng danh sách và điểm như khi biết toàn bộ đồ thị. Nguồn chưa tải nhận 0. Vì vậy F − O bằng tỷ lệ nguồn có nhãn bị bỏ sót nhân điểm toàn đồ thị trung bình của chính các trường hợp đó, cùng trọng số và cùng lượt mô phỏng. Với BFS ở 100.000 bài, 0,4418 × 0,664 ≈ 0,29335. Chia cho toàn bộ phần hụt F − D cho ra 79,95%. Không áp dụng máy móc đẳng thức về nguồn này cho mô hình cần đọc thêm hàng liên kết.

**Vì sao 91,29% điểm mà chỉ tới 21,95% số nguồn?** 91,29% là 0,6401 / 0,7012 trên nguồn có nhãn. Chính sách ưu tiên lượt đến lịch sử vươn tới 89,88% nhóm có nhãn nhưng chỉ 21,95% toàn bộ mẫu đánh giá sau khi áp trọng số. Những nguồn có hoạt động thường xuất hiện trong cả lịch sử và nhãn tương lai. Tỷ lệ này không đo xác suất đoán đúng từng lượt bấm.

## Những kết luận cần đặt đúng phạm vi

- Ở tháng 7, với đích phải có bản sao, ngân sách đầu tiên giữ từ 90% điểm qua các mốc lớn hơn là 75.000 bài nếu biết lưu lượng đến, 175.000 nếu ưu tiên liên kết vào đã thấy, 275.000 với BFS và 375.000 nếu chọn ngẫu nhiên. Đây là trung bình 10 lần chạy. Để cả 10 lượt đều đạt từ đó trở đi, bốn mốc lần lượt là 100.000, 200.000, 300.000 và 400.000 bài.
- Khi chỉ cần tiêu đề, tải thẳng 42.238 nguồn có lịch sử chuyển đi giữ 96,68% điểm. Nếu phải tải cả đích, cùng cách chọn chỉ giữ 81,14%. Nhóm không có lịch sử chiếm 10,91% trọng số có nhãn và chỉ đạt 0,2135 với Count. Nếu thay Count bằng chu trình ngắn riêng cho nhóm này ở mẫu số, mức giữ lại giảm còn 93,64%.
- Trong tháng 7, ba khoảng chính được hiệu chỉnh Bonferroni. Tháng 8, PPR giảm 0,0097 và tương tác nhóm thưa trừ nhóm dày bằng −0,0193. Khoảng tin cậy tháng 8 là 95% riêng lẻ.
- Với seed 43 trên ví dụ tám đỉnh, cả tám đường đi trùng nhau giữa hai bộ lấy mẫu. Trên Wikipedia, mã băm hai tập đường đi khác nhau cho cả ba seed. Đổi số epoch làm thay đổi điểm đáng kể.
- Bỏ 17.221 lượt từ Trang Chính khỏi tín hiệu ưu tiên theo lượt đến làm thay đổi điểm Popularity chưa tới 0,0001. Cả 10 lượt crawl trên đồ thị tĩnh ở 100.000 bài giữ nguyên điểm đóng và mở tháng 7.

## Ba câu về kết quả bổ sung

**Vì sao Hình 7.1 thay đổi khuyến nghị?** Khi gộp liên kết tĩnh với các bảng SQL, mức trần tháng 7 tăng từ 0,8466 lên 0,9796. Nhóm chạy lại chiến lược ưu tiên lượt đến trên đồ thị gộp ở 100.000 bài và cùng 10 tập khởi đầu. Điểm đóng tăng từ 0,6401 lên 0,7277. Trong 0,2723 điểm còn thiếu, xếp hạng chiếm 0,1929 và thiếu liên kết chỉ chiếm 0,0204. Các ngưỡng ngân sách ở Bảng 6.8 vẫn chỉ áp dụng cho đồ thị tĩnh.

**Khi nào có thể bảo đảm điểm không giảm?** Với nguồn không có lịch sử, tất cả đích đều hòa. Giữ nguyên thứ tự đích tĩnh rồi nối thêm đích chỉ có trong SQL bảo toàn mọi thứ hạng cũ. IDCG cũng không đổi. Điều này đúng khi so với cùng quy tắc xếp hạng trên đồ thị tĩnh. Nếu đổi từ hàm băm sang hỗn hợp chu trình và vị trí, tháng 7 có 23 trong 139 nguồn bị giảm điểm so với hàm băm tĩnh.

**Phép thử tháng 11 độc lập ở điểm nào?** Nhóm loại toàn bộ nguồn cũ, lấy 21.000 nguồn từ 334.085 bài còn lại và khóa bảy bộ dự đoán trước khi chấm. Trong 3.604 nguồn có nhãn, quy tắc ưu tiên đích tĩnh khi hòa, kết hợp chu trình và vị trí, tăng 0,0320 điểm so với Count trên cùng đồ thị gộp. Khoảng 95% ghép cặp là [0,0234, 0,0406]. Tập nguồn mới vẫn dùng tháng 11 đã quan sát cùng đồ thị và có thể trùng đích. So sánh riêng hỗn hợp với chu trình trên đồ thị tĩnh cho khoảng [−0,0013, 0,0050], nên chưa thể kết luận vị trí luôn giúp ích.
