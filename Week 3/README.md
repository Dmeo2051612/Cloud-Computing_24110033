# Self-Hosted BI Platform on AWS (Week 3 — Phần 1)

Phiên ngày 24/12/2026 tại `us-east-1` tập trung vào tích hợp và bảo mật. Phiên tiếp theo dành cho CloudWatch và tự động hóa/IaC.

## 1. Tích hợp Metabase, RDS và Athena

EC2 `bi-metabase-week2`, RDS `bi-metabase-metadata` và dashboard tuần 2 được dùng lại. Bài kiểm thử chạy trên EC2 qua Systems Manager kiểm tra `/api/health` và thực thi ba thẻ dashboard. Kết quả ghi nhận 156 quốc gia hoặc vùng lãnh thổ, điểm trung bình 5,407 và Phần Lan đứng đầu Top 10 với 7,769 điểm.

- [Kết quả trước thay đổi](evidence/01-metabase-integration.txt)
- [Kết quả sau thay đổi](evidence/03-metabase-after-hardening.txt)
- [Mã kiểm thử](tests/check_metabase_integration.py)

## 2. Bảo mật

- Thu hồi một luật inbound công khai TCP 3000 trên `SG-BI-EC2`. Metabase lắng nghe tại `127.0.0.1:3000` và Systems Manager thực thi được bài kiểm thử trên EC2 sau thay đổi. [Cấu hình AWS đã xác minh](evidence/02-network-security.json) · [Ảnh AWS Console](evidence/04-ec2-inbound-console.jpg)
- EC2 yêu cầu IMDSv2. RDS ở chế độ riêng tư, mã hóa lưu trữ và chỉ nhận TCP 5432 từ `SG-BI-EC2`. Chuỗi kết nối metadata của Metabase dùng `sslmode=verify-full`.
- Dashboard thực thi thành công khi đã đăng nhập. Yêu cầu đọc dashboard khi chưa đăng nhập trả về HTTP 401. Phép thử này xác minh yêu cầu đăng nhập cho dashboard.

## 3. Kết thúc phiên và worklog

AWS tiếp nhận lệnh dừng EC2 và RDS sau khi kiểm thử. [Phản hồi AWS](evidence/05-session-stop.json)

[Worklog phần 1](worklog.csv) ghi các đầu việc và minh chứng. Sinh viên điền số giờ trực tiếp thực hiện sau khi đối chiếu.
