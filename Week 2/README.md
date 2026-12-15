# Self-Hosted BI Platform on AWS (Week 2)

Dự án xây dựng nền tảng Business Intelligence tự triển khai sử dụng **Metabase** kết hợp **Amazon Athena**, **Amazon S3** và **Amazon RDS (PostgreSQL)** trên môi trường **AWS Learner Lab**. Trong tuần 2, hệ thống đã đọc dữ liệu trên Athena và chạy thành công dashboard đầu tiên trong Metabase.

- **Sinh viên thực hiện (Owner)** — Lê Đăng Minh, `24110033`
- **Giảng viên hướng dẫn** — Huỳnh Xuân Phụng
- **Môi trường triển khai** — AWS Learner Lab (`us-east-1` — N. Virginia)
- **Công cụ BI** — Metabase `v0.65.8`, triển khai qua Docker trên EC2
- **Quy chuẩn Tagging** — `Project=Self-Hosted-BI-Platform`, `Owner=24110033`

---

## 1. Kiến trúc hệ thống (v1)

[Sơ đồ kiến trúc v1 từ tuần 1](../Week%201/diagrams/architecture-v1.png)

### Luồng dữ liệu chính

1. **Data Lake & Query Engine** — Tệp `2019.csv` nằm trong Amazon S3. Athena đọc dữ liệu qua bảng ngoài `bi_analytics_db.happiness_2019` và ghi kết quả truy vấn vào bucket riêng.
2. **BI Compute & Metadata** — Metabase chạy trong Docker trên EC2, truy vấn Athena qua JDBC và kết nối PostgreSQL trên RDS qua cổng `5432` để lưu tài khoản, câu hỏi và dashboard.
3. **Bảo mật & phân quyền** — EC2 sử dụng `LabInstanceProfile` và `LabRole`. RDS dùng `SG-RDS-Metadata`, chỉ nhận kết nối PostgreSQL từ `SG-BI-EC2`. Metabase xác thực chứng chỉ RDS qua TLS với `sslmode=verify-full`.

---

## 2. Hạ tầng đã thiết lập trong Tuần 2

| Dịch vụ AWS / công cụ | Tên tài nguyên / cấu hình | Vai trò & kết quả |
| :--- | :--- | :--- |
| **Amazon S3** | `bi-datalake-raw-24110033/raw/happiness/2019/2019.csv` | Lưu dữ liệu xếp hạng hạnh phúc năm 2019. [Dữ liệu gốc](../Week%201/2019.csv) |
| **Amazon S3** | `bi-athena-results-24110033/metabase/` | Lưu kết quả truy vấn Athena do Metabase thực thi. |
| **Amazon Athena** | `bi_analytics_db.happiness_2019`, workgroup `primary`, engine v3 | Truy vấn kiểm tra đọc đủ 156 bản ghi. [DDL tạo bảng](sql/02-create-happiness-2019.sql) · [SQL kiểm tra](sql/03-validate-happiness-2019.sql) |
| **Amazon RDS** | `bi-metabase-metadata`, PostgreSQL 16.13, `db.t3.micro`, gp3 mã hóa 20 GiB | Lưu metadata trong database `metabase`. Metabase đã xác nhận kết nối PostgreSQL trong nhật ký khởi động. |
| **Amazon EC2** | `bi-metabase-week2`, `t3.medium`, Amazon Linux 2023, gp3 mã hóa 16 GiB, IMDSv2 | Chạy Docker container Metabase tại `127.0.0.1:3000`. [Script Docker](deploy/start-metabase.sh) · [Mẫu cấu hình](deploy/metabase.env.example) |
| **Metabase** | Nguồn Athena và dashboard **Tổng quan chỉ số hạnh phúc 2019** | Cả ba truy vấn thành công. Dashboard hiển thị 156 quốc gia hoặc vùng lãnh thổ, điểm trung bình 5,41 và biểu đồ Top 10. [Script cấu hình](deploy/configure-metabase.py) · [SQL Top 10](sql/04-dashboard-top-10.sql) |

Truy vấn kiểm tra trên Athena trả điểm trung bình 5,407, thấp nhất 2,853 và cao nhất 7,769. Truy vấn quét 8,62 KB và chạy trong 463 ms ở lần đo ngày 15/12/2026.

---

## 3. Danh mục minh chứng Tuần 2 (`evidence/`)

- [01-s3-object-2019.png](evidence/01-s3-object-2019.png) — Tệp CSV đã tải lên S3.
- [02-athena-external-table.png](evidence/02-athena-external-table.png) — External table trên Athena.
- [03-athena-validation.png](evidence/03-athena-validation.png) — Kết quả truy vấn kiểm tra dữ liệu.
- [04a-athena-query-history.png](evidence/04a-athena-query-history.png) — Lịch sử chạy lệnh tạo bảng lúc 14:19:16.
- [04b-athena-query-history.png](evidence/04b-athena-query-history.png) — Lịch sử chạy truy vấn kiểm tra lúc 14:19:33.
- [05-ec2-running.png](evidence/05-ec2-running.png) — EC2 `t3.medium` ở trạng thái chạy.
- [06-rds-available.png](evidence/06-rds-available.png) — RDS PostgreSQL ở trạng thái `Available`.
- [07-rds-postgresql-config.png](evidence/07-rds-postgresql-config.png) — Thông số instance PostgreSQL.
- [08-metabase-dashboard.png](evidence/08-metabase-dashboard.png) — Dashboard đầu tiên, chụp trên Chromium chạy tại EC2 lúc 14:47:08 (UTC+07:00).

**Worklog và commit** — [Worklog tuần 2](worklog.csv) · [S3/Athena](https://github.com/Dmeo2051612/Cloud-Computing_24110033/commit/d8afe96) · [RDS](https://github.com/Dmeo2051612/Cloud-Computing_24110033/commit/0e3e572) · [EC2/Metabase](https://github.com/Dmeo2051612/Cloud-Computing_24110033/commit/00c00b2) · [Dashboard](https://github.com/Dmeo2051612/Cloud-Computing_24110033/commit/6ac45e1).

**Khai báo AI** — Codex hỗ trợ viết SQL, triển khai tài nguyên trên AWS Learner Lab, cấu hình Metabase, kiểm tra kết quả và chụp ảnh minh chứng.

**Mở lại để demo** — Khởi động RDS, đợi trạng thái `Available`, sau đó khởi động EC2 và đợi instance online trong Systems Manager. Dùng AWS CLI với thông tin phiên Learner Lab và Session Manager plugin để chuyển tiếp cổng. Mở `http://127.0.0.1:3300/dashboard/1` khi tunnel sẵn sàng. Tunnel từ laptop bị timeout trong phiên tuần 2. [Hướng dẫn của AWS](https://docs.aws.amazon.com/systems-manager/latest/userguide/session-manager-working-with-sessions-start.html)

```powershell
aws ssm start-session --region us-east-1 --target i-017ce82ae7159efd2 --document-name AWS-StartPortForwardingSession --parameters portNumber=3000,localPortNumber=3300
```
