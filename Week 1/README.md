# Self-Hosted BI Platform on AWS (Week 1)

Dự án xây dựng nền tảng Business Intelligence tự triển khai sử dụng **Metabase** kết hợp **Amazon Athena**, **Amazon S3** và **Amazon RDS (PostgreSQL)** trên môi trường **AWS Learner Lab**.

- **Sinh viên thực hiện (Owner):** `24110033`
- **Môi trường triển khai:** AWS Learner Lab (`us-east-1` - N. Virginia)
- **Công cụ BI lựa chọn:** Metabase (triển khai qua Docker trên EC2, Port `3000`)
- **Quy chuẩn Tagging:** `Project=Self-Hosted-BI-Platform`, `Owner=24110033`

---

## 1. Kiến trúc hệ thống (v1)

![Architecture Design v1](./diagrams/architecture-v1.png)

*File nguồn chỉnh sửa:* [`diagrams/architecture-v1.drawio`](./diagrams/architecture-v1.drawio)

### Luồng dữ liệu chính
1. **Data Lake & Query Engine:** Dữ liệu thô và dữ liệu đã xử lý được lưu trữ trên Amazon S3 (`raw/`, `processed/`). Amazon Athena đọc dữ liệu trực tiếp từ S3 để thực thi truy vấn SQL và lưu kết quả vào bucket riêng biệt.
2. **BI Compute & Metadata:** Máy chủ EC2 chạy Docker container Metabase, kết nối tới Athena qua JDBC Driver để truy vấn dữ liệu và kết nối tới RDS PostgreSQL qua cổng `5432` để lưu trữ cấu hình người dùng, dashboard.
3. **Bảo mật & Phân quyền:** Sử dụng `LabRole` / `LabInstanceProfile` sẵn có của AWS Learner Lab; cô lập truy cập mạng bằng 2 Security Groups riêng biệt.

---

## 2. Hạ tầng đã thiết lập trong Tuần 1

| Dịch vụ AWS | Tên tài nguyên / Cấu hình | Vai trò & Ghi chú |
| :--- | :--- | :--- |
| **IAM** | `LabRole` / `LabInstanceProfile` | Đã kiểm tra quyền truy cập S3, Athena, EC2, RDS (tuân thủ quy định không tự tạo Role mới) |
| **Amazon S3** | `bi-datalake-raw-24110033` | Data Lake chứa thư mục `raw/` và `processed/` (đã gắn đủ Tag) |
| **Amazon S3** | `bi-athena-results-24110033` | Lưu kết quả truy vấn của Amazon Athena (đã gắn đủ Tag) |
| **VPC / Security Group** | `SG-BI-EC2` | Inbound: SSH (`22`) và Metabase Web UI (`3000` - `0.0.0.0/0`) |
| **VPC / Security Group** | `SG-RDS-Metadata` | Inbound: PostgreSQL (`5432`) chỉ cho phép nguồn từ `SG-BI-EC2` |
| **Amazon Athena** | Database: `bi_analytics_db` | Đã trỏ Query Result Location về S3 và chạy thành công `sql/01-init-database.sql` |

---

## 3. Danh mục minh chứng Tuần 1 (`evidence/week1/`)

- `01-iam-labrole-summary.png` — Tổng quan `LabRole` trong IAM
- `02-iam-labrole-policies.png` — Danh sách Policy đính kèm `LabRole`
- `03-s3-buckets-list.png` — Danh sách 2 S3 buckets đã khởi tạo
- `04a-s3-datalake-tags.png` — Tag bắt buộc trên `bi-datalake-raw-24110033`
- `04b-s3-athena-results-tags.png` — Tag bắt buộc trên `bi-athena-results-24110033`
- `05a-sg-bi-ec2-inbound.png` — Inbound rules của `SG-BI-EC2` (Port 22, 3000)
- `05b-sg-bi-ec2-tags.png` — Tag bắt buộc trên `SG-BI-EC2`
- `06a-sg-rds-metadata-inbound.png` — Inbound rule của `SG-RDS-Metadata` (Port 5432 từ `SG-BI-EC2`)
- `06b-sg-rds-metadata-tags.png` — Tag bắt buộc trên `SG-RDS-Metadata`
- `07a-athena-query-settings.png` — Cấu hình S3 Query Result Location trên Athena
- `07b-athena-create-db.png` — Kết quả khởi tạo thành công database `bi_analytics_db`