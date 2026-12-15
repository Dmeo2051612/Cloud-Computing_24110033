# Báo cáo tiến độ tuần 2 — Self-Hosted BI Platform

- **Sinh viên** Lê Đăng Minh — 24110033
- **GVHD** Huỳnh Xuân Phụng
- **Môi trường** AWS Learner Lab, `us-east-1`
- **Ngày thực hiện** 15/12/2026 (UTC+07:00)

## 1. Nạp dữ liệu và truy vấn Athena

Đã tải `2019.csv` lên `s3://bi-datalake-raw-24110033/raw/happiness/2019/2019.csv`. Ảnh S3 ghi thời điểm cập nhật 14:18:15. Tệp chứa bảng xếp hạng hạnh phúc năm 2019 theo quốc gia hoặc vùng lãnh thổ. [Dữ liệu gốc trong repo](https://github.com/Dmeo2051612/Cloud-Computing_24110033/blob/3ccd9de94ceb569e2e4a4bee43def02937e653ad/Week%201/2019.csv) · [Ảnh đối tượng trên S3](evidence/01-s3-object-2019.jpg) · [Commit S3 và Athena `d8afe96`](https://github.com/Dmeo2051612/Cloud-Computing_24110033/commit/d8afe96).

Chạy [DDL tạo external table](sql/02-create-happiness-2019.sql) trong workgroup `primary` (Athena engine v3) lúc 14:19:16. Bảng `bi_analytics_db.happiness_2019` đọc CSV trong prefix dành riêng cho năm 2019. `OpenCSVSerde` xử lý trường có dấu ngoặc kép và cấu hình bảng bỏ qua dòng tiêu đề. [Ảnh tạo bảng](evidence/02-athena-external-table.jpg) · [Lịch sử và thời điểm truy vấn](evidence/04-athena-query-history.jpg).

[Truy vấn kiểm tra](sql/03-validate-happiness-2019.sql) chạy thành công lúc 14:19:33. Athena quét 8,62 KB, thời gian chạy quan sát được là 463 ms. Đây là số đo của một lần chạy.

| Chỉ số | Kết quả |
| --- | ---: |
| Tổng bản ghi | 156 |
| Quốc gia hoặc vùng lãnh thổ khác nhau | 156 |
| Bản ghi có điểm | 156 |
| Điểm trung bình | 5,407 |
| Điểm thấp nhất | 2,853 |
| Điểm cao nhất | 7,769 |

[Ảnh kết quả trên Athena](evidence/03-athena-validation.jpg).

## 2. PostgreSQL trên RDS

Đã tạo `bi-metabase-metadata` trên `db.t3.micro` ở một Availability Zone. Instance chạy PostgreSQL 16.13 với 20 GiB gp3 mã hóa. Cơ sở dữ liệu `metabase` lưu người dùng, câu hỏi và dashboard. RDS dùng `SG-RDS-Metadata`, chỉ nhận PostgreSQL ở cổng 5432 từ `SG-BI-EC2`. [Ảnh trạng thái RDS](evidence/06-rds-available.jpg) · [Ảnh thông số PostgreSQL](evidence/07-rds-postgresql-config.jpg) · [Commit RDS `0e3e572`](https://github.com/Dmeo2051612/Cloud-Computing_24110033/commit/0e3e572).

## 3. Metabase bằng Docker trên EC2

EC2 `bi-metabase-week2` dùng Amazon Linux 2023, loại `t3.medium`, 16 GiB gp3 mã hóa, `SG-BI-EC2` và `LabInstanceProfile` chứa `LabRole`. EC2 yêu cầu IMDSv2. Container `metabase/metabase:v0.65.8` bind cổng `127.0.0.1:3000`. Nhóm tài nguyên được gắn `Project=Self-Hosted-BI-Platform` và `Owner=24110033`. [Ảnh EC2 đang chạy](evidence/05-ec2-running.jpg) · [Script chạy Docker](deploy/start-metabase.sh) · [Commit EC2 và Metabase `00c00b2`](https://github.com/Dmeo2051612/Cloud-Computing_24110033/commit/00c00b2).

Metabase xác thực chứng chỉ và tên máy chủ RDS bằng `sslmode=verify-full` và CA bundle của AWS. Lúc 14:32:51, nhật ký ứng dụng xác nhận kết nối thành công đến PostgreSQL 16.13. Lúc 14:33:53, Metabase hoàn tất khởi động và `/api/health` trả về `{"status":"ok"}`. [Mẫu biến môi trường](deploy/metabase.env.example) · [Tài liệu Metabase về application database](https://www.metabase.com/docs/latest/installation-and-operation/configuring-application-database).

## 4. Kết nối Athena và dashboard đầu tiên

Metabase kết nối `AwsDataCatalog` và `bi_analytics_db` qua workgroup `primary`. Driver Athena tự lấy thông tin phiên từ `LabRole` trên EC2. Kết quả truy vấn được ghi vào `s3://bi-athena-results-24110033/metabase/`. [Script cấu hình qua API](deploy/configure-metabase.py) · [Tài liệu Metabase về kết nối Athena](https://www.metabase.com/docs/latest/databases/connections/athena).

Dashboard **Tổng quan chỉ số hạnh phúc 2019** có hai KPI và một biểu đồ xếp hạng. Cả ba truy vấn trong Metabase hoàn tất. Kết quả ghi nhận 156 quốc gia hoặc vùng lãnh thổ, điểm trung bình 5,407 (thẻ KPI hiển thị 5,41) và Phần Lan dẫn đầu với 7,769 điểm. Ảnh được chụp từ trình duyệt Chromium chạy trên EC2 lúc 14:47:08. [SQL Top 10](sql/04-dashboard-top-10.sql) · [Ảnh dashboard](evidence/08-metabase-dashboard.png) · [Commit dashboard `6ac45e1`](https://github.com/Dmeo2051612/Cloud-Computing_24110033/commit/6ac45e1).

## 5. Worklog và khai báo AI

Worklog tuần 2 chuyển tiếp công việc đã ghi ngày 11/12 ở tuần 1. Các đầu việc mới sẽ điền giờ theo thời lượng thực tế do sinh viên xác nhận. [Worklog tuần 2](worklog.csv) · [Commit sửa worklog tuần 1 `1f7fd79`](https://github.com/Dmeo2051612/Cloud-Computing_24110033/commit/1f7fd79).

Codex hỗ trợ viết SQL và cấu hình Docker, tạo tài nguyên qua AWS SDK, triển khai và kiểm tra Metabase qua Systems Manager, đối chiếu số liệu và lưu ảnh minh chứng. Sinh viên mở phiên Learner Lab và cần rà soát cấu hình, giải thích luồng dữ liệu và xác nhận nhật ký giờ làm. Ảnh AWS Console đã che dòng thông tin đăng nhập của sinh viên và giữ phần Account ID.

## 6. Kết thúc phiên lab và hạng mục tuần sau

Sau khi chụp dashboard, đã yêu cầu AWS dừng EC2 và RDS để tiết kiệm ngân sách lab. Khi mở lại để demo, khởi động RDS trước, đợi `Available` rồi khởi động EC2. Container được cấu hình tự chạy lại với Docker.

Tuần sau tiếp tục kiểm thử quyền viewer, bổ sung hai dashboard cho mốc toàn đề tài, đo kết quả cache và thiết lập giám sát.

Để mở dashboard từ laptop, dùng AWS CLI đã cấu hình thông tin phiên Learner Lab và Session Manager plugin. Chạy lệnh dưới đây khi EC2 đã online trong Systems Manager, rồi mở `http://127.0.0.1:3300/dashboard/1`. [Tài liệu AWS về chuyển tiếp cổng bằng Session Manager](https://docs.aws.amazon.com/systems-manager/latest/userguide/session-manager-working-with-sessions-start.html).

```powershell
aws ssm start-session --region us-east-1 --target i-017ce82ae7159efd2 --document-name AWS-StartPortForwardingSession --parameters portNumber=3000,localPortNumber=3300
```
