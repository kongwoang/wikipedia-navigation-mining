# Khi nào cấu trúc liên kết cải thiện dự đoán điều hướng?

**Giao thức vi-full-v1 · 12/12/2026 · Wikipedia tiếng Việt**

Mục tiêu là tách giá trị của việc tìm được nguồn, nhận diện được đích và sắp đúng thứ tự. Đơn vị quan sát là bài nguồn trong một tháng. Đầu ra là danh sách có thứ tự các bài đích liên kết trực tiếp. Phạm vi kết luận giới hạn ở lượt chuyển nội bộ được công bố, không suy ra phiên đọc, xác suất click trên mỗi lần hiển thị hoặc tác động của việc triển khai gợi ý.

[Cơ sở nghiên cứu](../reports/viwiki-2026/research/LITERATURE.md) · [EDA dùng tháng 3–5](../reports/viwiki-2026/research/README.md) · [Cấu hình](../configs/vi-full-v1.toml) · [Mẫu và checksum](../reports/viwiki-2026/research/frozen-v1/manifest.json)

## 1. Ba câu hỏi, ba phép so sánh chính

| Câu hỏi | Đại lượng kiểm định trong tháng 7 | Điều kiện giữ cố định |
|---|---|---|
| RQ1. Biết cấu trúc liên kết có cải thiện xếp hạng ngoài lịch sử chuyển trang? | Δ₁ là trung bình NDCG@10 của Count+PPR trừ Count | Cùng bài nguồn, cùng toàn bộ đích trực tiếp, cùng số đếm |
| RQ2. Giá trị bổ sung đó có lớn hơn khi ít lịch sử? | Δ₂ là Δ₁ trong nhóm 0–99 lượt trừ Δ₁ trong nhóm từ 100 lượt trở lên | Cùng mô hình và tham số ở mọi tầng. Báo riêng từng tầng, kể cả 0 |
| RQ3. Khi đã tải cùng một tập bài, cho phép đích chưa tải có ích đến mức nào? | Δ₃ là NDCG@10 của chế độ mở trừ đóng trên cùng 100.000 bài do BFS tải, trung bình qua 10 seed | Giữ nguyên điểm Count, thứ tự phá hòa và trạng thái tìm được nguồn |

Kỳ vọng trước khi chạy là ba chênh lệch dương. Chấp nhận chênh lệch âm hoặc gần 0. RQ2 là tương tác giữa hai nhóm. Không kết luận từ việc một nhóm riêng lẻ có ý nghĩa còn nhóm kia thì không. RQ3 là phép đo thay đổi tập đích của hệ thống dưới một ngân sách, không phải can thiệp lên độc giả. Các so sánh chính sách, đường cong ngân sách, tháng khác và tín hiệu vị trí là phân tích bổ sung.

## 2. Thời gian và phạm vi dữ liệu

| Giai đoạn | Đầu vào được dùng | Việc cần hoàn tất trước khi sang bước sau |
|---|---|---|
| Chuẩn bị | Đồ thị tĩnh 01/05/2026, Clickstream tháng 3–5, ID các nguồn cũ | Khóa câu hỏi, khung mẫu, danh sách dev và evaluation, seed, mô hình, chỉ số và kiểm tra mã |
| Chọn tham số | Tháng 6 trên dev | Lưu tất cả điểm validation theo lưới, chọn một cấu hình cho mỗi mô hình |
| Dự đoán | Chỉ dùng đặc trưng tháng 3–5 và tham số đã chọn | Ghi dấu SHA-256 cho mã, đầu vào, thứ tự crawl, hạng và tập đích của mọi cấu hình trước khi ghép nhãn evaluation |
| Đánh giá chính | Tháng 7 trên evaluation | Công bố mọi đối chứng, mẫu số và chênh lệch đã định |
| Độ bền | Tháng 8 trên evaluation, tiếp theo tháng 9–11 | Dùng nguyên dự đoán. Báo từng tháng riêng và số nguồn giao nhau |

Bản lưu tháng 5 xác định tập bài, chuyển hướng và liên kết, kể cả khi ánh xạ hành vi tháng 3–4. Đây là thiết kế hồi cứu dự đoán tháng 7 từ thông tin có trước tháng đó. Các tháng 6–11 từng được phân tích trong nghiên cứu cũ. Mẫu mới tách theo ID nguồn, có thể chia sẻ đích và sự kiện với mẫu cũ. Không coi đây là kỳ tương lai độc lập hoặc đăng ký trước tại tổ chức bên ngoài.

Dùng quy tắc [xử lý Clickstream](../src/wikinav/study_data.py) của dự án. Chỉ lấy loại link, kiểm tra số đếm tối thiểu 10 trong các tệp này, cách ly toàn bộ khóa thô trùng, chuẩn hóa tiêu đề, giải chuyển hướng theo danh mục tháng 5, bỏ tự liên kết và cộng số lượt theo cặp. Train dùng cặp đã ánh xạ cả hai đầu. Với nhãn của nguồn đã biết, giữ đích chưa ánh xạ bằng khóa `oov:<tiêu đề chuẩn hóa>` trong mẫu số đầy đủ. Ghi riêng số hàng và khối lượng loại bỏ từng bước. Không dùng nhãn để tìm seed, lọc bài hoặc đổi đồ thị.

## 3. Chọn nguồn và cách ước lượng

Khung mẫu gồm bài có 5–500 đích trực tiếp phân biệt trên đồ thị toàn phần, loại 9.947 bài lõi hồi cứu, bao gồm cả 800 nguồn từng đánh giá. Giới hạn bậc là tiêu chí phân tích, crawler không nhận trước danh sách này. Tầng dựa trên tổng các lượt chuyển đi tháng 3–5 đã ánh xạ, kể cả cặp không khớp liên kết tĩnh.

| Tầng | Lượt | Quần thể N | Dev | Evaluation |
|---|---:|---:|---:|---:|
| zero | 0 | 325.206 | 4.000 | 16.000 |
| low | 1–99 | 20.860 | 500 | 2.000 |
| medium | 100–999 | 12.004 | 500 | 2.000 |
| high | ≥ 1.000 | 2.265 | 250 | 1.000 |
| **Tổng** | | **360.335** | **5.250** | **21.000** |

Trong từng tầng, xếp tăng theo SHA-256 của chuỗi UTF-8 `vi-full-v1:sources:<page_id>`, hòa theo ID số tăng dần. Lấy dev trước rồi evaluation, không hoàn lại. Giữ nguyên mọi nguồn kể cả khi thiếu nhãn. Không chọn nguồn từ tập 100K đã làm giàu bằng hai đầu cặp train. Không cấm trùng đích giữa nguồn hoặc trùng với trang khởi tạo của crawler.

Tỷ lệ có nhãn tháng 5 ở nhóm không lịch sử tháng 3–4 của EDA là 4.101/333.572. Nếu giữ nguyên tỷ lệ, 16.000 bài sẽ cho khoảng 197 nguồn có nhãn. Đây là ước lượng lập kế hoạch, không phải cam kết lực kiểm định. Cửa sổ ba tháng, việc loại lõi và thay đổi thời điểm có thể làm số này khác đi. Không bổ sung nguồn sau khi xem nhãn.

Với mỗi tầng h trong từng tập, gán trọng số wᵢ = Nₕ/nₕ, trong đó nₕ là số nguồn đã lấy của tầng trong tập đó, trước khi lọc nhãn. Ước lượng trung bình theo bài có nhãn bằng Σ wᵢ Iᵢ mᵢ / Σ wᵢ Iᵢ, với Iᵢ = 1 nếu nguồn có ít nhất một nhãn công bố. Áp dụng cùng công thức trong từng nhóm RQ2. Báo thêm trung bình không cân trên mẫu, trung bình theo lượt với trọng số wᵢ nhân tổng nhãn và số bài thực có nhãn. Nhóm không có nguồn quan sát được nhận NA.

## 4. Những điểm số nào được so sánh?

Gọi C(u) là tập đích trực tiếp đã giải ID, c(u,v) là số đếm cục bộ và b(v) là tổng lượt đến v trên toàn bộ train. Chuẩn hóa mỗi prior để tổng bằng 1 trên C(u).

| Mô hình | Điểm hoặc quy tắc | Vai trò |
|---|---|---|
| Uniform | Mọi điểm bằng nhau | Tham chiếu theo phá hòa cố định |
| Popularity | b(v) | Độ phổ biến toàn cục |
| Count | c(u,v) | Markov bậc một xếp theo tần suất |
| PPR local | Prior q theo cấu trúc cục bộ | Đo riêng tín hiệu đồ thị |
| Count+Pop | c + τ × prior tỷ lệ với b(v)+1 | Kiểm tra lợi ích của một prior hành vi đơn giản |
| Count+PPR | c + τ × q | Mô hình chính cho RQ1 và RQ2 |
| Count+Position | c + τ × prior tỷ lệ nghịch với thứ tự wikilink đầu tiên | Đo tín hiệu trong wikitext |
| Count+Shuffled | Cùng τ và tập trọng số của Position, phân lại theo hash | Đối chứng âm cho vị trí |

**PPR local** chạy trên đồ thị cảm sinh có hướng gồm u và toàn bộ C(u), tối đa 501 nút. Giữ cả cạnh giữa các đích và cạnh quay về nguồn. Chuẩn hóa theo hàng, xác suất đi tiếp 0,5, khởi động lại và chuyển khối lượng nút cụt về u. Dùng [bộ giải của dự án](../src/wikinav/sparse_models.py), sai số phương trình L1 ≤ 10⁻¹⁰ trong tối đa 1.000 vòng. Ghi sai số cực đại. Nếu không hội tụ, dừng lần chạy và báo, không bỏ nguồn. Chuẩn hóa khối lượng trên C(u) thành q rồi làm tròn q đến 10 chữ số thập phân để giảm nhiễu phá hòa. Tín hiệu phản ánh cách các đích liên kết với nhau trong lân cận trực tiếp, không ước lượng PPR trên cả 1,3 triệu bài. Phép so chính dùng đủ đồ thị lân cận ở mọi nguồn.

Vị trí là hạng liên tục từ 1 sau khi sắp theo first_title_rank rồi ID. Đối chứng hoán vị theo `digest(["position-control",2026,str(u),str(v)])`. Hạng cuối dùng [rank_candidates](../src/wikinav/ranking.py), ID dạng chuỗi, seed 2026. Trả tối đa 20 kết quả duy nhất. Khi mọi đếm bằng 0, Count chỉ còn phá hòa, do đó phải báo cả Count+PPR trừ Count+Pop. Nếu chỉ hơn Count, chưa chứng minh cấu trúc hơn prior phổ biến.

Chọn τ riêng cho từng mô hình kết hợp từ 1, 10, 100, 1000 theo NDCG@10 đầy đủ có trọng số thiết kế ở dev tháng 6. Giữ giá trị nhỏ nhất nếu chênh với cực đại không quá 10⁻¹². Shuffled dùng τ của Position. Không chọn riêng theo tầng hoặc theo tháng. Không tái huấn luyện bằng tháng 6. Node2Vec và HITS đã có trong benchmark trước và không thuộc các phép so mới.

## 5. Mô phỏng ngân sách crawl

Đơn vị ngân sách là một bài có ID phân biệt được tải và đọc danh sách đích. Đây là mô phỏng ngoại tuyến. Mọi chiến lược được cấp cùng danh mục ID để khởi tạo và khởi động lại, cùng bảng tên và chuyển hướng để phân giải đích. Ghi chi phí lưu, dựng các bảng dùng chung và tổng byte wikitext đã đọc. Không diễn giải số bài thành số request API thật. Chỉ đọc hàng liên kết đi ra khi bài đã tải.

- **Khởi tạo.** Mỗi seed 2601–2610 xác định một thứ tự danh mục theo SHA-256 của `vi-full-v1:start:<seed>:<page_id>`, hòa theo ID số. Tải 20 bài đầu theo thứ tự đó trước khi áp dụng chính sách. Nếu hết ứng viên, tải bài chưa thăm tiếp theo trong thứ tự danh mục. Mọi lượt khởi tạo đều tính vào ngân sách. Ghi số lần khởi động lại.
- **Tiến trình.** Khi tải u, duyệt cạnh theo first_title_rank rồi ID tăng dần. Thêm đích chưa tải vào danh sách chờ tối đa một lần. Mỗi cạnh từ một bài đã tải cập nhật số nguồn đã nhìn thấy trỏ tới đích. Không dùng bậc toàn đồ thị, nhãn tương lai, danh sách nguồn đánh giá hoặc lịch sử của mô hình để chọn URL ngoài điều kiện được phép.
- **Mốc.** Ghi một thứ tự tải tới 500.000 bài cho mỗi cặp seed và chính sách. Dùng các tiền tố 1.000, 5.000, 10.000, 25.000, 50.000, 100.000 và 500.000. Mọi cặp chiến lược dùng cùng khởi tạo theo seed. Bản toàn phần là chuẩn riêng, không tính như một lần crawl thành công. Tổng cộng 40 lần mô phỏng, 280 điểm dừng.
- **Chính sách.** BFS lấy theo thứ tự phát hiện đầu tiên trong hàng đợi. Random-frontier rút đều từ danh sách chờ bằng NumPy PCG64(seed), chỉ số từ 0 đến độ dài trừ 1, thay ô đã rút bằng phần tử cuối rồi cắt đuôi. Observed-inlinks lấy số nguồn đã tải trỏ tới đích cao nhất. Train-popularity lấy b(v) lớn nhất, có quyền dùng thêm thống kê train và phải báo riêng. Hai chính sách ưu tiên phá hòa theo thứ tự danh mục.

Gọi S là tập đã tải ở một mốc. Nếu u chưa tải, cả hai chế độ trả danh sách rỗng. Khi u đã tải, **đóng** chỉ cho phép C(u) ∩ S, **mở** cho phép C(u) nhờ bảng phân giải dùng chung. Cả hai xếp bằng Count. Phải lọc từ danh sách đầy đủ trước khi cắt top 20, vì đích xếp thấp có thể lên hạng sau khi lọc. Cùng một nguồn đã tải, thứ hạng mở bắt buộc trùng chuẩn Count toàn phần.

### Tách cơ chế

Với mỗi nguồn có nhãn, đặt F là NDCG@10 của Count trên C(u) khi toàn bộ nguồn sẵn có, O là điểm mở và D là điểm đóng tại cùng mốc. Báo đẳng thức **F − D = (F − O) + (O − D)**. Phần đầu mất do chưa tải nguồn. Phần sau là thay đổi do tập đích, có thể âm nếu đích mới đẩy kết quả tốt xuống. Tính trên cùng nguồn và kiểm tra sai số đẳng thức dưới 10⁻¹². Báo thêm tỷ lệ nguồn tải được, độ phủ cặp và lượt, trần điểm trên tập hợp lệ. Chỉ số điều kiện trên nguồn đã tìm được là chẩn đoán phụ.

Để tách tác động của cấu trúc, tại mốc BFS 100.000 so thêm Count+PPR local toàn lân cận với Count+PPR local chỉ biết các hàng của bài đã tải. Giữ C(u) mở, cùng τ, cùng nguồn đã tải có nhãn. Các hàng chưa biết coi như hàng rỗng. Phiên bản toàn lân cận dùng thêm dữ liệu và chỉ là đối chứng. Báo số bài và byte bổ sung phải đọc nếu muốn có đủ các hàng này.

Đường cong phụ dùng tỷ lệ điểm trung bình **đóng** chia điểm chuẩn Count toàn phần, cùng mẫu số và trung bình qua seed trước khi chia. Nếu chuẩn bằng 0 ghi NA. Báo mốc nhỏ nhất trong bảy mốc đạt ít nhất 90% và giữ được mức đó ở mọi mốc lớn hơn đã đo. Nếu không có thì ghi chưa đạt trong phạm vi khảo sát. Không nội suy hoặc đưa bản chuẩn vào danh sách mốc.

## 6. Chỉ số, bất định và kết luận

- [NDCG@10 đầy đủ](../src/wikinav/evaluation.py) dùng gain log₂(1 + lượt) và chiết khấu 1/log₂(i+1) với hạng i tính từ 1. IDCG dựa trên mọi nhãn của nguồn. Trần ứng viên xếp tối ưu những đích được phép nhưng vẫn chia cùng IDCG đầy đủ. Báo thêm Recall@5/10/20 theo cặp, tỷ lệ lượt được thu hồi tại 10, MRR@10, số nguồn có nhãn và không có ứng viên.
- Nếu có nhãn nhưng chưa tải được nguồn hoặc không có đích phù hợp, điểm đầy đủ bằng 0. Nếu thiếu nhãn, điểm là NA. Tỷ lệ nguồn được tải dùng mọi nguồn đã lấy mẫu, kể cả nguồn thiếu nhãn. Mẫu số độ phủ cặp và lượt dùng tổng có trọng số thiết kế trên toàn bộ nhãn. Báo riêng độ thu hồi đích chưa có số đếm train và tỷ lệ nguồn có ít nhất một đích như vậy.
- Tính chênh lệch ghép cặp ở từng bài nguồn rồi lấy trung bình theo thiết kế. Bootstrap 5.000 lần bằng PCG64(962026). Mỗi lần lấy có hoàn lại đúng nₕ bài trong từng tầng theo thứ tự zero, low, medium, high từ thứ tự CSV evaluation, giữ cả bài không nhãn. Dùng cùng chỉ số cho mọi mô hình. Với RQ3 rút thêm 10 seed có hoàn lại trong cùng lần lặp, dùng chung bộ seed cho mọi nguồn và chính sách. Mỗi seed là một lần crawl, không nhân số quan sát độc lập lên 10 lần. Giữ tham số validation cố định.
- Trình bày khoảng percentile 95% cho từng chênh lệch và khoảng Bonferroni hai phía **98,33%** cho ba phép chính tháng 7 (phân vị 0,05/6 và 1−0,05/6, nội suy tuyến tính). Chỉ gọi là bằng chứng tăng khi cận dưới đã hiệu chỉnh lớn hơn 0. Nếu không có mẫu số ở một nhóm cần thiết, ghi NA và không kết luận cho phép so đó. Báo số lần bootstrap không xác định, không thay chúng bằng 0. Khoảng này mô tả biến thiên theo nguồn và seed với một snapshot, chưa bao quát phụ thuộc do đích chung hay cú sốc thời gian.
- Tháng 8 kiểm tra độ bền bằng cùng dấu chênh lệch và khoảng riêng từng phép. Tháng 9–11 đo suy giảm khi giữ nguyên dự đoán. Không chọn tháng đẹp nhất. Mọi so sánh phụ chỉ nhằm giải thích và phải công bố cả khi hiệu ứng bằng 0.
- Báo thời gian thực, CPU, bộ nhớ đỉnh, kích thước dữ liệu, tỷ lệ truy vấn phục vụ và thời gian mỗi nguồn. Tách chi phí chuẩn bị đồ thị, chọn tham số, tính điểm và đánh giá. Không dùng chi phí đã bỏ qua cho bảng tra để kết luận về tốc độ trên mạng thật.

## 7. Kiểm tra trước khi mở nhãn

1. Chạy lệnh kiểm tra mẫu bên dưới. So 100% ID, bậc, số đếm, phân tầng và thứ tự khởi tạo với bản đã khóa. Giữ nguyên đồ thị toàn phần và bộ 100K.
2. Chạy kiểm thử trên đồ thị nhỏ gồm đích ngoài mẫu, nguồn bị ngắt, đích đồng điểm, hàng cụt và nhãn ngoài từ điển. Xác nhận mọi danh sách hợp lệ, độ phủ cặp không vượt 1, điểm không vượt trần và đẳng thức phân rã đúng. Thử chi phí trên train trước khi chạy lớn.
3. Đọc nhãn tháng 6 cho dev để chọn tham số, lưu cả lưới. Tạo toàn bộ dự đoán evaluation mà chưa ghép nhãn evaluation. Lưu cấu hình, mã, dự đoán, số liệu hội tụ và checksum trước khi đánh giá tháng 7.
4. Nếu thay đổi cách chọn nguồn, chỉ số chính, lưới, phạm vi hoặc quy tắc sau khi mở nhãn, lưu phiên bản mới kèm lý do. Giữ nguyên v1 và đánh dấu những phần mới mang tính khám phá.

Từ máy đã có [dữ liệu và EDA](../reports/viwiki-2026/research/README.md), dựng lại mẫu trong bộ nhớ và đối chiếu từng byte bằng lệnh sau.

```sh
PYTHONPATH=src .venv/bin/python scripts/freeze_vi_full.py verify
```

Lệnh `freeze` chỉ dùng khi tạo phiên bản v1 ở thư mục chưa tồn tại. Bộ khóa cục bộ gồm [nguồn](../reports/viwiki-2026/research/frozen-v1/sources.csv), [điểm xuất phát](../reports/viwiki-2026/research/frozen-v1/starts.csv) và manifest. Checksum cho phép phát hiện thay đổi so với bản này. Bộ khóa thiết kế không phải bằng chứng đã chạy thí nghiệm hoặc bảo đảm một đăng ký độc lập.

### Rà soát phạm vi

| Câu hỏi | Quyết định |
|---|---|
| Đóng góp cụ thể là gì? | Tách tìm nguồn, giữ đích và đổi thứ tự. Chưa khẳng định tính mới tuyệt đối. |
| Cách diễn giải có nhất quán? | Phân biệt PageRank toàn cục, PPR local theo nguồn và lưu lượng quan sát được. |
| Bằng chứng nào còn thiếu? | Chưa có chênh lệch trên nhóm mới. Cỡ mẫu tầng 0 dựa trên tỷ lệ tham khảo. |
| Đủ đối chứng chưa? | So Count, prior phổ biến, cấu trúc, vị trí và tráo vị trí trên chung ứng viên. |
| Giả định nào dễ gây nhầm? | Danh mục toàn phần là tài nguyên bổ sung. Kết quả không đại diện mọi bài hoặc mọi crawler triển khai thực. |
