# Self-Hosted BI Platform on AWS (Week 3)

Tuần 3 được triển khai trong hai phiên ngày 24/12/2026 tại `us-east-1`. Phiên 1 kiểm thử tích hợp và bảo mật. Phiên 2 thiết lập giám sát CloudWatch bằng CloudFormation.

## 1. Tích hợp Metabase, RDS và Athena

EC2 `bi-metabase-week2`, RDS `bi-metabase-metadata` và dashboard tuần 2 được dùng lại. Bài kiểm thử chạy trên EC2 qua Systems Manager kiểm tra `/api/health` và thực thi ba thẻ dashboard. Kết quả ghi nhận 156 quốc gia hoặc vùng lãnh thổ, điểm trung bình 5,407 và Phần Lan đứng đầu Top 10 với 7,769 điểm.

- [Kết quả trước thay đổi](evidence/01-metabase-integration.txt)
- [Kết quả sau thay đổi](evidence/03-metabase-after-hardening.txt)
- [Mã kiểm thử](tests/check_metabase_integration.py)

## 2. Bảo mật

- Thu hồi một luật inbound công khai TCP 3000 trên `SG-BI-EC2`. Metabase lắng nghe tại `127.0.0.1:3000` và Systems Manager thực thi được bài kiểm thử trên EC2 sau thay đổi. [Cấu hình AWS đã xác minh](evidence/02-network-security.json) · [Ảnh AWS Console](evidence/04-ec2-inbound-console.jpg)
- EC2 yêu cầu IMDSv2. RDS ở chế độ riêng tư, mã hóa lưu trữ và chỉ nhận TCP 5432 từ `SG-BI-EC2`. Chuỗi kết nối metadata của Metabase dùng `sslmode=verify-full`.
- Dashboard thực thi thành công khi đã đăng nhập. Yêu cầu đọc dashboard khi chưa đăng nhập trả về HTTP 401. Phép thử này xác minh yêu cầu đăng nhập cho dashboard.

## 3. Kết thúc phiên 1 và worklog

AWS tiếp nhận lệnh dừng EC2 và RDS sau khi kiểm thử. [Phản hồi AWS](evidence/05-session-stop.json)

[Worklog tuần 3](worklog.csv) ghi các đầu việc và minh chứng.

## 4. Giám sát CloudWatch và IaC

Phần 2 dùng CloudFormation để tạo stack `self-hosted-bi-week3-monitoring` tại `us-east-1`. Template nhận ID của EC2 và định danh RDS đã có. Mỗi cảnh báo mang tag `Project=Self-Hosted-BI-Platform` và `Owner=24110033`.

| Cảnh báo | Chỉ số | Điều kiện |
| --- | --- | --- |
| `bi-week3-ec2-status-check` | `AWS/EC2 StatusCheckFailed` | Ít nhất 1 lỗi trong cả hai chu kỳ 60 giây |
| `bi-week3-ec2-cpu-high` | `AWS/EC2 CPUUtilization` | CPU trung bình từ 80% trong 2 trên 3 chu kỳ 5 phút |
| `bi-week3-rds-storage-low` | `AWS/RDS FreeStorageSpace` | Dung lượng trống dưới 2 GiB trong 2 trên 3 chu kỳ 60 giây |

Theo dõi trạng thái trên CloudWatch Console. Cấu hình `TreatMissingData=missing` cho phép cảnh báo hiển thị `INSUFFICIENT_DATA` khi CloudWatch chưa nhận đủ số liệu, kể cả sau khi lab dừng tài nguyên.

### Triển khai lại

Chạy từ thư mục gốc của repository với phiên AWS Learner Lab đang hoạt động. Thay các tham số nếu EC2 hoặc RDS được cấp ID mới.

```powershell
aws cloudformation deploy --region us-east-1 --stack-name self-hosted-bi-week3-monitoring --template-file "Week 3/iac/cloudwatch-alarms.json" --parameter-overrides BiInstanceId=i-017ce82ae7159efd2 MetadataDbId=bi-metabase-metadata --tags Project=Self-Hosted-BI-Platform Owner=24110033 --no-fail-on-empty-changeset
```

- [Template CloudFormation](iac/cloudwatch-alarms.json)
- [Kết quả tạo stack và kiểm tra triển khai lại](evidence/06-cloudformation-monitoring.json)
- [Trạng thái cảnh báo, tag và mẫu số liệu thực](evidence/07-cloudwatch-alarms-and-metrics.json)
- [Ảnh CloudWatch Console](evidence/08-cloudwatch-alarms-console.jpg)
- [Phản hồi lệnh dừng tài nguyên cuối phần 2](evidence/09-session-stop-part-2.json)
- [Prompt AI phần 2](prompt-ai-phan-2.txt)

Tài liệu AWS về [Alarm trong CloudFormation](https://docs.aws.amazon.com/AWSCloudFormation/latest/TemplateReference/aws-resource-cloudwatch-alarm.html), [chỉ số EC2](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/viewing_metrics_with_cloudwatch.html) và [chỉ số RDS](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/rds-metrics.html).
