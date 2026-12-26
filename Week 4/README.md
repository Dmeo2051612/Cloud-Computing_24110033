# Self-Hosted BI Platform on AWS (Week 4)

Phiên đầu ngày 26/12/2026 tại `us-east-1` bổ sung hai dashboard và kiểm thử quyền viewer theo nhận xét của giảng viên. Hệ thống dùng lại Metabase trên EC2, RDS PostgreSQL, Athena và S3. [Sơ đồ kiến trúc sau Tuần 4](Kien-truc-Self-Hosted-BI-Platform.png)

## 1. Khởi động RDS trước EC2

EC2 đã chạy khi phiên Learner Lab được mở. Để kiểm chứng đúng trình tự, thao tác trên AWS Console gồm bật RDS, xác nhận `Available`, dừng EC2, xác nhận RDS vẫn `available` khi EC2 đã `stopped`, rồi bật lại EC2. AWS API ghi RDS đã `available` lúc 08:52:55 và EC2 bắt đầu chạy lại lúc 08:53:03 (UTC+07). Sau đó EC2 ở trạng thái `Running` và Metabase trả `{"status":"ok"}` qua kiểm tra trên máy chủ bằng Systems Manager.

- RDS — [Console lúc khởi động](evidence/01a-rds-starting.jpg), [Console khi Available](evidence/01b-rds-available.jpg), [trạng thái AWS API trước khi bật EC2](evidence/01c-before-ec2-start.json)
- EC2 — [Console khi Running](evidence/02a-ec2-running.jpg), [kiểm tra Metabase health](evidence/02b-ec2-metabase-health.json)

## 2. Dashboard và nguồn dữ liệu

Cả ba dashboard dùng bảng ngoài `bi_analytics_db.happiness_2019` của Athena, trỏ đến dữ liệu CSV trên S3. RDS PostgreSQL lưu metadata của Metabase.

| Dashboard | Kết quả kiểm tra |
| --- | --- |
| Tổng quan chỉ số hạnh phúc 2019 | Dùng dashboard Tuần 2. Có 156 quốc gia hoặc vùng lãnh thổ, trung bình 5,407 điểm, Phần Lan dẫn đầu với 7,769 điểm. |
| 2019 — Xếp hạng cuối và khoảng cách điểm | Thêm bảng xếp hạng 10 quốc gia hoặc vùng lãnh thổ có điểm thấp nhất và chỉ số chênh lệch 4,916 điểm. Nam Sudan thấp nhất với 2,853 điểm. |
| 2019 — Kinh tế và hỗ trợ xã hội | Thêm bảng phân nhóm theo GDP và hỗ trợ xã hội và biểu đồ phân tán có 156 điểm. Nhóm có cả hai chỉ số từ mức trung bình trở lên gồm 75 quốc gia hoặc vùng lãnh thổ, điểm hạnh phúc trung bình 6,228. |

- [Xếp hạng cuối dưới quyền viewer](evidence/04-viewer-ranking.png)
- [Kinh tế và hỗ trợ xã hội dưới quyền viewer](evidence/05-viewer-factors.png)
- [Mã cấu hình dashboard và kiểm thử](deploy/configure-dashboards-and-viewer.py)

## 3. Kiểm thử quyền viewer

Nhóm Metabase `BI Viewers` có quyền xem collection `Báo cáo BI — Happiness 2019`. Tài khoản kiểm thử xem được ba dashboard và chạy thành công 7 thẻ đã lưu. Metabase trả HTTP 403 khi tài khoản này thử sửa dashboard, đọc cấu hình phân quyền hoặc chạy truy vấn SQL mới trên bảng Athena. Yêu cầu đọc dashboard chưa đăng nhập trả HTTP 401. Phép thử phân quyền dữ liệu dùng truy vấn tham chiếu bảng Athena thực tế. [Kết quả API](evidence/03-dashboard-viewer-api.json) · [Tài liệu phân quyền collection của Metabase](https://www.metabase.com/docs/latest/permissions/collections)

## 4. Kiểm thử cache truy vấn và kiểm thử tổng

Phiên sau ngày 26/12/2026, RDS đạt `Available` lúc 17:25:10 (UTC+07) trước lệnh khởi động EC2. Kiểm thử chạy trên AWS Learner Lab, workgroup `primary`, cùng bảng ngoài `bi_analytics_db.happiness_2019`. Hai lần chạy trực tiếp dùng cùng SQL và cùng cấu hình nơi lưu kết quả. Lần đầu tắt tái sử dụng, lần sau bật với tuổi tối đa 15 phút.

| Phép thử | Lần quét mới | Lần tái sử dụng | Kết quả |
| --- | --- | --- | --- |
| Athena trực tiếp | 8.822 byte, 1.312 ms | 0 byte, 254 ms | 156 quốc gia hoặc vùng lãnh thổ, trung bình 5,407 điểm, khoảng cách 4,916 điểm |
| Thẻ đếm quốc gia trên Metabase | 8.822 byte, 543 ms | 0 byte, 263 ms và 261 ms | 156 ở cả ba lần, Athena xác nhận hai cache hit |

Thời gian trong bảng là `TotalExecutionTimeInMillis` của Athena. Trên Metabase, nguồn Athena dùng `EnableResultReuseByAge=TRUE;MaxResultReuseAgeInMinutes=15;` qua JDBC. Tùy chọn chèn ID người dùng và query hash vào SQL được tắt để các lần gửi giữ cùng chuỗi SQL. Cache hoạt động ở Athena, dashboard Metabase lấy kết quả qua JDBC. Cấu hình này giảm dữ liệu quét trong phép thử trên bộ CSV tĩnh.

Phiên viewer chạy thành công **3 dashboard và 7 thẻ** sau khi bật cache. Kiểm tra AWS xác nhận IMDSv2 bắt buộc, TCP 3000 không mở công khai, RDS riêng tư và mã hóa, TCP 5432 chỉ nhận từ security group của EC2. EC2 có một luật SSH giới hạn IPv4 /32. Ba cảnh báo CloudWatch còn tồn tại. Tại lần đọc, CPU EC2 và dung lượng RDS ở trạng thái OK, cảnh báo status check EC2 đang ở `INSUFFICIENT_DATA` sau khi khởi động lại.

- [Thứ tự khởi động phiên sau](evidence/08-session2-startup.json)
- [Số liệu Athena API](evidence/10-athena-cache-ab.json) · [Console baseline](evidence/10a-athena-baseline-console.jpg) · [Console cache hit](evidence/10b-athena-cache-console.jpg)
- [Kiểm thử Metabase và viewer qua SSM](evidence/11-metabase-cache-run.json) · [Các lượt thực thi JDBC trên Athena](evidence/11b-athena-jdbc-executions.json) · [Console cache hit của Metabase](evidence/11d-metabase-cache-console.jpg)
- [Kiểm thử hạ tầng AWS](evidence/11c-aws-regression.json)
- [Mã kiểm thử Athena trực tiếp](deploy/test-athena-result-reuse.py) · [Mã cấu hình và kiểm thử qua Metabase](deploy/metabase-dashboard-cache.py)
- [Athena Result Reuse](https://docs.aws.amazon.com/athena/latest/ug/reusing-query-results.html) · [Tùy chọn Athena JDBC](https://docs.aws.amazon.com/athena/latest/ug/jdbc-v3-driver-advanced-connection-parameters.html) · [Kết nối Athena bằng Metabase](https://www.metabase.com/docs/latest/databases/connections/athena)

## 5. Chi phí, dọn tài nguyên và demo

AWS Cost Explorer ghi nhận **5,28 USD** chi phí `UnblendedCost` toàn tài khoản từ 01/12 đến hết 26/12/2026. Số liệu còn được AWS đánh dấu `Estimated`. RDS chiếm khoảng 4,68 USD, tương đương 88,6% tổng số liệu. EC2 Compute khoảng 0,12 USD, EC2 Other khoảng 0,44 USD và Athena khoảng 0,00245 USD. Bộ đếm ngân sách Learner Lab hiển thị `Used $5.2 of $50`.

Phiên thử nghiệm xóa 2 tệp kết quả tạm thuộc phép thử cache trực tiếp. AWS xác nhận cả EC2 và RDS đã dừng lúc 17:36:52 (UTC+07). Sau đó Learner Lab hiển thị 00:00. Hệ thống, dữ liệu và cấu hình được giữ để mở lại khi vấn đáp. Dung lượng lưu trữ được giữ lại vẫn có thể phát sinh phí. AWS có thể tự khởi động lại một RDS đã dừng sau 7 ngày.

- [Chi phí theo dịch vụ](evidence/13-cost-api.json) · [Ảnh mức sử dụng Learner Lab](evidence/14c-session-ended.jpg) · [Hướng dẫn dừng RDS](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_StopInstance.html)
- [Kiểm kê trước khi dọn](evidence/09-resource-inventory.json) · [Xóa kết quả tạm](evidence/14a-cache-cleanup.json) · [Trạng thái dừng EC2/RDS](evidence/14b-session2-stop.json)
- [Video demo có phụ đề, 1 phút 54 giây](Demo-Self-Hosted-BI-Platform.mp4)
- [Báo cáo Tuần 4 dạng TXT](Bao-cao-tien-do-tuan-4.txt)

## 6. Worklog

[Worklog Tuần 4](worklog.csv) ghi 10 giờ, gồm 5,5 giờ ở phiên đầu và 4,5 giờ ở phiên sau. [Dừng tài nguyên phiên đầu](evidence/06-session-stop.json) · [Đóng Learner Lab phiên đầu](evidence/07-learner-lab-ended.jpg)
