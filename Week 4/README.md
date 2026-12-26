# Self-Hosted BI Platform on AWS (Week 4)

Phiên đầu ngày 26/12/2026 tại `us-east-1` bổ sung hai dashboard và kiểm thử quyền viewer theo nhận xét của giảng viên. Hệ thống dùng lại Metabase trên EC2, RDS PostgreSQL, Athena và S3. [Sơ đồ kiến trúc](../Week%201/diagrams/architecture-v1.png)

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

## 4. Worklog và phần còn lại

[Worklog Tuần 4](worklog.csv) ghi ba đầu việc đã hoàn thành trong phiên đầu, tổng cộng 5,5 giờ. AWS API xác nhận EC2 và RDS đều `stopped` lúc 09:07:17 (UTC+07). Sau đó Learner Lab hiển thị bộ đếm 00:00. [Kết quả dừng tài nguyên](evidence/06-session-stop.json) · [Ảnh kết thúc lab](evidence/07-learner-lab-ended.jpg)

Phiên sau thực hiện kiểm tra cache truy vấn, chạy bộ kiểm thử tổng, ghi video demo tối đa 10 phút, đối chiếu số liệu chi phí cuối kỳ và dọn tài nguyên sau khi hoàn tất minh chứng.
