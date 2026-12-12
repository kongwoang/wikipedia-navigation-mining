# Khi nào việc crawl thêm có ích cho dự đoán điều hướng?

**Tổng quan có chọn lọc · 12/12/2026 · 26 công trình**

Các đề xuất ở cuối tài liệu ghi lại bước chuẩn bị nghiên cứu. Xem [giao thức đã chốt](../../../docs/VIWIKI_FULL_PROTOCOL.md) và [kết quả thực nghiệm](../full-v1/RESULTS.md).

Với một bài nguồn đã tải, crawler có thể đọc tiêu đề các đích ngay cả khi chưa tải nội dung của chúng. Nếu cần thêm thông tin để giải mã bài hoặc tính điểm, chi phí lại khác. Vì vậy câu hỏi quan trọng nhất là **ngân sách mua thêm điều gì**. Ta có thể tìm được nhiều bài nguồn hơn, nhận diện được nhiều đích hơn, hoặc học được cấu trúc tốt hơn cho cùng một tập đích. Mỗi tác động cần một phép đo riêng.

## Phạm vi rà soát

Xuất phát từ [tổng quan ban đầu](../../../docs/LITERATURE_REVIEW.md) và các tài liệu tham khảo đã thu thập, nhóm tìm thêm theo bốn cụm truy vấn tiếng Anh dưới đây. Nhóm đối chiếu bản tác giả, kho bài báo, kỷ yếu và trang nhà xuất bản. Một số mục chỉ kiểm tra được tóm tắt hoặc phần mô tả phương pháp. Các hàng tóm tắt phát hiện ở mức nguồn cung cấp, không quy đổi điểm giữa các bài. Năm gắn với bản công bố hoặc bản thảo được ghi rõ. Đây là tổng quan theo câu hỏi, không dùng quy trình sàng lọc toàn bộ lĩnh vực. [Danh mục tài liệu tham khảo của báo cáo cuối kỳ](../../final_report_original_template/references.tex).

| Hướng | Cụm tìm kiếm tiêu biểu | Điều kiện đưa vào |
|---|---|---|
| Hành vi và liên kết | Wikipedia reader navigation, clickstream, link placement | Đo hành vi thật, trò chơi điều hướng hoặc đối chiếu hai loại |
| Đồ thị | Wikipedia link networks, personalized ranking, graph embeddings, temporal link prediction | Tách nguồn đồ thị, cách cho điểm và mục tiêu dự đoán |
| Thu thập | URL ordering, BFS sampling bias, PageRank deviations in crawled graphs | Có mục tiêu đo độ phủ, sai lệch mẫu hoặc thứ hạng |
| Dữ liệu thưa và đánh giá | cold-start, sampled ranking metrics, data leakage offline evaluation | Nêu giả định có thể kiểm tra trong bài toán này |

Mỗi dòng dẫn tới công trình gốc. Cột cuối là diễn giải cho dự án. Bản tiền ấn phẩm và bản xuất bản của cùng công trình chỉ tính một lần.

## 1. Người đọc đang làm gì khi đi từ bài này sang bài khác?

**Cùng một cặp bài có thể thuộc nhiều hành trình.** Piccardi mô tả sự đa dạng của phiên thật, trong khi West nghiên cứu người chơi biết trước đích. Arora cho thấy số đếm công khai xấp xỉ được một số đại lượng từ phiên thật. Do đó, ta có thể đánh giá xếp hạng có điều kiện theo bài hiện tại. Không đủ thông tin để đo mức cá nhân hóa hay suy ra mục tiêu cuối của một độc giả.

| Mã và công trình | Dữ liệu và phương pháp | Phát hiện hoặc đóng góp | Giới hạn khi áp dụng |
|---|---|---|---|
| A1 · Arora và cs. (2022) [Wikipedia Reader Navigation: When Synthetic Data Is Enough](https://arxiv.org/abs/2201.00812) | Tám phiên bản Wikipedia, sáu phân tích so chuỗi thật với chuỗi mô phỏng từ Clickstream | Các sai khác thường nhỏ về độ lớn dù đo được về thống kê | Chưa xác nhận độ khớp riêng trên viwiki hay từng nhóm lưu lượng |
| A2 · Piccardi và cs. (2023) [A Large-Scale Characterization of How Readers Browse Wikipedia](https://arxiv.org/abs/2112.11848) | Nhật ký máy chủ, tái dựng đường đi | Nhiều hành trình chỉ có một trang, độ sâu và hình dạng khác theo chủ đề, thiết bị và thời điểm | Điều kiện có chuyển tiếp đã loại những lần rời trang |
| A3 · Singer và cs. (2014) [Detecting Memory and Structure in Human Navigation Patterns Using Markov Chain Models of Varying Order](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0102070) | Điều hướng tự do và có mục tiêu, so bậc Markov ở mức trang và chủ đề | Mô hình bậc một hữu dụng ở mức trang, phụ thuộc lịch sử rõ hơn khi gom chủ đề | Dữ liệu cặp không cho phép tự kiểm chứng các bậc cao |
| A4 · West và Leskovec (2012) [Human Wayfinding in Information Networks](https://cs.stanford.edu/~jure/pubs/wayfinding-www12.pdf) | Wikispeedia, so hành trình có mục tiêu với đường ngắn nhất | Người chơi thường đi qua các nút bậc cao trong giai đoạn đầu | Suy đích cuối trong trò chơi khác với xếp hạng lượt chuyển kế tiếp |
| A5 · Lamprecht và cs. (2016, bản online) [How the structure of Wikipedia articles influences user navigation](https://pmc.ncbi.nlm.nih.gov/articles/PMC5468769/) | Wikipedia tiếng Anh và trò chơi, mô hình lựa chọn hyperlink | Phần mở đầu giải thích nhiều lựa chọn trong điều hướng tự do, trò chơi có các giai đoạn khác nhau | Thứ tự wikilink chỉ xấp xỉ cấu trúc hiển thị |
| A6 · Dimitrov và cs. (2017) [What Makes a Link Successful on Wikipedia?](https://arxiv.org/abs/1611.02508) | Thuộc tính liên kết và click, hồi quy hai phần, prior Markov | Vị trí, tương đồng nội dung và cấu trúc đều liên hệ với lựa chọn | Độ khớp trong mẫu không bảo đảm tăng NDCG tháng sau |
| A7 · Schwarzer và cs. (2016) [Evaluating Link-based Recommendations for Wikipedia](https://d-nb.info/1163536415/34) | Đích “See also” và Clickstream, CPA, CoCit, tìm kiếm văn bản | Tín hiệu trích dẫn và tương đồng văn bản thu được các kiểu liên quan khác nhau | Đề xuất bài liên quan cho biên tập và dự đoán traffic cần nhãn riêng |
| A8 · West và cs. (2015) [Mining Missing Hyperlinks from Human Navigation Traces](https://www-cs.stanford.edu/~jure/pubs/wiki-www15.pdf) | Dấu vết trò chơi, sinh và xếp hạng cặp có thể thêm liên kết | Hành trình giúp nhận diện những đường tắt hữu ích còn thiếu | Phải phân biệt liên kết chưa tồn tại với đích nằm ngoài mẫu |
| A9 · Paranjape và cs. (2016) [Improving Website Hyperlink Structure Using Server Logs](https://upload.wikimedia.org/wikipedia/commons/1/18/Improving_Website_Hyperlink_Structure_Using_Server_Logs.pdf) | Nhật ký máy chủ và lịch sử sửa Wikipedia, tối ưu thêm liên kết dưới ngân sách | Dấu vết truy cập cho tín hiệu về ích lợi của liên kết sẽ thêm | Ngân sách biên tập khác chi phí tải bài. Giữ phiên bản cố định khi so crawler |

**Hàm ý.** Một cặp có lượt chuyển công bố nhưng thiếu trong đồ thị tĩnh có thể do khác thời điểm, cách trích hoặc ánh xạ. Chỉ gọi là mất do ranh giới mẫu khi cạnh có trên đồ thị toàn phần và bị loại bởi quy tắc lấy mẫu.

## 2. Điểm cao trên đồ thị dự báo đại lượng nào?

**Quan trọng toàn cục, gần một bài nguồn và có xác suất được chọn là ba mục tiêu khác nhau.** CycleRank gần bài toán của nhóm vì đánh giá theo nguồn. Các nghiên cứu về biểu diễn nút giúp chọn phương pháp so sánh, nhưng điểm phân loại nút hoặc AUC dự đoán cạnh không quy đổi được thành chất lượng top 10. So sánh với số đếm cục bộ trên cùng đích và cùng tháng giúp kiểm tra giá trị bổ sung.

| Mã và công trình | Dữ liệu và phương pháp | Phát hiện hoặc đóng góp | Giới hạn khi áp dụng |
|---|---|---|---|
| B1 · Consonni và cs. (2019) [WikiLinkGraphs](https://arxiv.org/abs/1902.04298) | Phiên bản lịch sử chín Wikipedia, trích liên kết trong văn bản và giải chuyển hướng | Loại liên kết tự sinh làm thay đổi lớn quy mô đồ thị | Ghi rõ quy tắc trích của viwiki và phạm vi đồ thị tĩnh |
| B2 · Jeh và Widom (2003) [Scaling Personalized Web Search](https://www.cse.iitb.ac.in/~soumen/readings/papers/JehW2002personalized.pdf) | Đồ thị web, tái sử dụng các vectơ PageRank thành phần | Chia sẻ tính toán cho nhiều phân phối khởi động lại | Ở đây PPR bắt đầu từ bài nguồn. PageRank toàn cục trong EDA chỉ mô tả cấu trúc |
| B3 · Consonni và cs. (2020) [CycleRank, or there and back again](https://pmc.ncbi.nlm.nih.gov/articles/PMC7544349/) | Đồ thị Wikipedia, click và “See also”, so đường vòng với xếp hạng đồ thị | Xếp nhiều đích được click cao hơn và giảm ảnh hưởng của nút trung tâm trong thiết lập đã thử | Cần thêm đối chứng lịch sử và so ở thời điểm sau |
| B4 · Perozzi và cs. (2014) [DeepWalk](https://arxiv.org/abs/1403.6652) | BlogCatalog, Flickr, YouTube, học ngữ cảnh từ bước đi ngẫu nhiên | Cải thiện phân loại đa nhãn trên các mạng đã thử | Đường đi mô phỏng không chứa ý định của độc giả |
| B5 · Grover và Leskovec (2016) [node2vec](https://arxiv.org/abs/1607.00653) | Các mạng thực, bước đi có thiên hướng, phân loại và dự đoán cạnh | Điều chỉnh lân cận giúp học biểu diễn phục vụ nhiều tác vụ | Cosine đối xứng trong khi lượt chuyển có hướng |
| B6 · Dallmann và cs. (workshop 2016) [Extracting Semantics from Random Walks on Wikipedia](https://ojs.aaai.org/index.php/ICWSM/article/view/14831) | Đường đi từ liên kết và hành vi, so embedding với đồng xuất hiện | Ưu thế biểu diễn trên đồ thị không lặp lại tương tự trên dấu vết người dùng | Độ liên quan ngữ nghĩa là mục tiêu khác dự đoán click |
| B7 · Cui và Yan (hội nghị 2025) [Evaluating the Temporal Generalization of TGAT for Link Prediction on Dynamic Wikipedia Graph](https://ieeexplore.ieee.org/abstract/document/11455025) | Clickstream theo tháng, TGAT và lấy mẫu âm | Tác giả báo cáo suy giảm ở giai đoạn sau | Chỉ đối chiếu tóm tắt. Dự đoán cạnh trên đồ thị hành vi khác xếp hạng trong tập hyperlink |

**Hàm ý.** Có thể thay đổi phần đồ thị phục vụ tính điểm nhưng cố định các đích hợp lệ để đo ảnh hưởng của các đường đi gián tiếp. Khi đo độ phủ, cố định điểm của từng đích rồi thay mặt nạ ứng viên.

## 3. Thứ tự crawl và chất lượng đồ thị

**Một crawler có thể tìm sớm các trang PageRank cao và cùng lúc làm méo phân bố bậc.** Cho và Najork đặt trọng tâm vào tốc độ tiếp cận trang quan trọng. Leskovec và Kurant xem xét sai khác giữa mẫu và tổng thể. Holzmann đo độ ổn định thứ hạng. Cả ba tiêu chí đều hữu ích, nhưng chưa trực tiếp trả lời bao nhiêu lượt chuyển đi từ một nguồn có thể được gợi ý.

| Mã và công trình | Dữ liệu và phương pháp | Phát hiện hoặc đóng góp | Giới hạn khi áp dụng |
|---|---|---|---|
| C1 · Cho và cs. (1998) [Efficient Crawling Through URL Ordering](https://www.cse.iitb.ac.in/~soumen/readings/papers/ChoGP1998crawl.pdf) | Web Stanford, so cách ưu tiên URL đã phát hiện | Thứ tự duyệt giúp tiếp cận sớm trang quan trọng theo mục tiêu chọn | Phải định nghĩa lợi ích theo traffic và bài nguồn |
| C2 · Najork và Wiener (2001) [Breadth-First Search Crawling Yields High-Quality Pages](https://marc.najork.org/papers/www2001.pdf) | 328 triệu trang web, đo PageRank theo thứ tự BFS | BFS có xu hướng gặp trang PageRank cao sớm | Chưa kiểm tra độ phủ những đích cụ thể từ bài đang đọc |
| C3 · Leskovec và Faloutsos (2006) [Sampling from Large Graphs](https://www.cs.cmu.edu/~jure/pub/sampling-paper.pdf) | Năm đồ thị, mười chiến lược, so nhiều thuộc tính | Lựa chọn tốt phụ thuộc mục tiêu thu nhỏ hay tái hiện giai đoạn trước | Có thể giữ phân bố bậc mà vẫn mất những cặp có nhiều click |
| C4 · Kurant và cs. (bản thảo 2010) [On the Bias of BFS](https://arxiv.org/abs/1004.1729) | Phân tích mô hình đồ thị ngẫu nhiên có phân bố bậc cho trước | Mức thiên lệch theo bậc thay đổi theo tỷ lệ đã duyệt | Đồ thị có hướng và hạt giống theo chủ đề cần đo thực nghiệm |
| C5 · Holzmann và cs. (2019) [Estimating PageRank deviations in crawled graphs](https://link.springer.com/article/10.1007/s41109-019-0201-9) | Web, mạng xã hội và đồ thị mô phỏng, ước lượng sai khác thứ tự | PageRank trên đồ thị thu một phần có thể đổi thứ tự đáng kể | Có thể đo trực tiếp trên đồ thị tham chiếu của nhóm, song vẫn cần nhãn hành vi để đánh giá gợi ý |

**Hàm ý.** Tách thí nghiệm có cùng các bài nguồn đã tải sẵn khỏi thí nghiệm crawler tự tìm nguồn. Trong thí nghiệm thứ hai, chỉ tính điểm trên nguồn crawler đã tìm được sẽ ưu ái các chiến lược chỉ gặp bài dễ. Khi đánh giá trên nguồn cố định, cần báo cả tỷ lệ nguồn tìm được và điểm tính cả nguồn bị bỏ sót.

## 4. Thiếu dữ liệu và cách đánh giá

**Một đích vắng trong lịch sử của một nguồn vẫn có thể rất phổ biến toàn cục.** Nghiên cứu về khởi đầu lạnh cho thấy đặc trưng phụ giúp ích trong một số thiết lập nhưng cũng có thể truyền thiên lệch phổ biến. Khi xem vị trí liên kết, cần so với độ phổ biến đích và một đối chứng tráo vị trí trong bài. Phép đánh giá phải giữ nguyên nhãn tương lai cho mọi chiến lược.

| Mã và công trình | Dữ liệu và phương pháp | Phát hiện hoặc đóng góp | Giới hạn khi áp dụng |
|---|---|---|---|
| D1 · Kula (2015) [Metadata Embeddings for User and Item Cold-start Recommendations](https://ceur-ws.org/Vol-1448/paper4.pdf) | MovieLens và CrossValidated, LightFM kết hợp metadata và tương tác | Metadata hỗ trợ khi lịch sử thưa hoặc đối tượng mới | Nguồn là bài viết, thiếu số đếm không đồng nghĩa bài vừa tạo |
| D2 · Volkovs và cs. (2017) [DropoutNet](https://proceedings.neurips.cc/paper/2017/file/dbd22ba3bd0df8f385bdac3e9f8be207-Paper.pdf) | CiteULike và XING, che tín hiệu sở thích khi học | Học dưới điều kiện thiếu lịch sử cải thiện kết quả khởi đầu lạnh trên các bộ thử | Che ngẫu nhiên không tái hiện ngưỡng công bố từng cặp |
| D3 · Meehan và Pauwels (2025) [On Inherited Popularity Bias in Cold-Start Item Recommendation](https://arxiv.org/abs/2510.11402) | Ba tập đa phương tiện, mô hình học từ hệ gợi ý có lịch sử | Một số mô hình kế thừa và khuếch đại thiên lệch phổ biến | Phân nhóm theo độ phổ biến đích trước khi giải thích hiệu ứng vị trí |
| D4 · Krichene và Rendle (2020) [On Sampled Metrics for Item Recommendation](https://research.google/pubs/on-sampled-metrics-for-item-recommendation/) | Phân tích chỉ số tính trên mẫu đối thủ | So sánh tương đối giữa mô hình có thể đổi do lấy mẫu | Mất đích có click do crawl là cơ chế khác. Giữ nguyên mẫu số trên mọi đích đã ánh xạ |
| D5 · Ji và cs. (bản thảo 2020) [A Critical Study on Data Leakage in Recommender System Offline Evaluation](https://arxiv.org/abs/2010.11060) | Bốn bộ tương tác, bốn mô hình, kiểm tra thứ tự thời gian | Chia riêng theo người dùng có thể đưa dữ liệu tương lai vào train và làm đổi so sánh | Giữ chung mốc thời gian cho mọi nguồn, kể cả khi chọn seed và tính popularity |

## Khoảng trống có thể kiểm tra

Trong 26 công trình trên, chưa thấy phép so sánh đồng thời **ngân sách truy cập bài, độ phủ đích và thứ hạng theo tháng trên cùng bộ nguồn viwiki**. Đây là phạm vi có thể khảo sát. Chưa có cơ sở để tuyên bố nhóm là công trình đầu tiên.

| Mệnh đề | Căn cứ | Tình trạng |
|---|---|---|
| Dùng lịch sử cặp để xếp hạng theo nguồn có cơ sở | A1–A4 | Có căn cứ cho mục tiêu trên dữ liệu tổng hợp |
| Việc mở tập đích có thể cải thiện điểm ngay khi không đổi điểm từng bài | [So sánh ghép cặp trước đây](../expansion/RESULTS.md) | Đã đo trên mẫu cũ. Chưa biết hiệu ứng ở mẫu mới |
| Đọc được tên đích có thể đủ cho bộ xếp hạng số đếm nếu có sẵn bảng giải mã | B1, C1 và điều kiện đầu vào | Hệ quả của thiết kế, phải báo chi phí bảng giải mã |
| Tăng ngân sách cải thiện xếp hạng nhờ cấu trúc riêng | B3, C3–C5 | Cần thí nghiệm cố định ứng viên và tái tính điểm |
| Có thể xác định ngân sách nhỏ nhất đạt 90% điểm tham chiếu | C1–C5, D4–D5 | Chưa đo. Có thể không đạt hoặc không tăng đơn điệu |

**Đề xuất cho buổi chốt thiết kế.** Giữ số đếm cục bộ làm chuẩn. Tách ba điều kiện gồm chỉ cho phép đích đã tải, cho phép mọi đích giải được từ bài nguồn với bảng tra cố định, và giữ nguyên đích trong khi mở thêm cấu trúc cho PPR. Đóng băng thứ tự xử lý hòa và ngân sách cho từng điều kiện. Bảng tra toàn cục là một tài nguyên bổ sung, không được mặc định crawler thực tế có miễn phí.
