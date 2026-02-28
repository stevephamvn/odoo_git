# HR Installation Bonus Calculation - Odoo 18

Module tính toán chi phí lắp đặt tăng cường cho nhân viên theo khu vực và đội tiếp thị.

## Tính năng chính

### Header (Thông tin chung)
- **Số chứng từ**: Tự động sinh theo sequence CPLD/YYYY/XXXXX
- **Khu vực tiếp thị**: Nhập tự do (free text)
- **Đội tiếp thị**: Chọn từ danh sách nhân viên
- **Nhân viên quyết toán vật tư**: Chọn từ danh sách nhân viên
- **Tháng/Năm**: Chọn tháng/năm tính lương
- **Tổng chi phí lương**: Nhập tổng chi phí cần phân bổ
- **Tổng hệ số thực lĩnh**: Tự động tính từ tổng các dòng

### Line (Chi tiết nhân viên)
- **Họ và tên**: Chọn nhân viên từ hr.employee
- **Mã nhân viên**: Tự động lấy từ trường x_manhanvien
- **Công việc**: Tự động lấy phòng ban theo nhân viên
- **Hệ số chức danh**: Nhập thủ công
- **Hệ số công việc**: Nhập thủ công (tối đa 10)
- **Số ngày tham gia**: Nhập thủ công
- **Tổng hệ số thực lĩnh**: Tự động tính = hệ số chức danh × hệ số công việc × số ngày tham gia
- **Tiền lương**: Tự động tính = ROUND((Tổng chi phí lương ÷ Tổng hệ số thực lĩnh của tất cả × Hệ số thực lĩnh), 0)
- **Ghi chú**: Nhập tự do

## Công thức tính toán

### Tổng hệ số thực lĩnh (Line)
```
Tổng hệ số thực lĩnh = Hệ số chức danh × Hệ số công việc × Số ngày tham gia
```

### Tiền lương (Line)
```
Tiền lương = ROUND((Tổng chi phí lương / Tổng hệ số thực lĩnh của tất cả lines) × Hệ số thực lĩnh của line, 0)
```

## Ràng buộc (Constraints)
- Hệ số công việc không được vượt quá 10
- Tất cả các trường bắt buộc phải được điền đầy đủ

## Cài đặt

### Yêu cầu
- Odoo 18.0
- Module `hr` (Human Resources)

### Các bước cài đặt
1. Copy thư mục `hr_installation_bonus` vào thư mục addons của Odoo
2. Khởi động lại Odoo server với tham số `-u all` hoặc update apps list
3. Vào Apps → tìm kiếm "HR Installation Bonus Calculation"
4. Click Install

### Cấu hình bổ sung
Đảm bảo trường `x_manhanvien` đã được tạo trên model `hr.employee`:
```python
x_manhanvien = fields.Char(string='Mã nhân viên')
```

Nếu chưa có, bạn có thể tạo custom field này trong Settings → Technical → Fields.

## Sử dụng

1. Vào menu **Chi phí lắp đặt → Quản lý chi phí → Bảng tính chi phí lắp đặt tăng cường**
2. Click **Create** để tạo bảng tính mới
3. Điền thông tin header:
   - Khu vực tiếp thị
   - Chọn đội tiếp thị
   - Chọn nhân viên quyết toán vật tư
   - Chọn tháng/năm
   - Nhập tổng chi phí lương
4. Thêm các dòng nhân viên trong tab "Chi tiết nhân viên"
5. Hệ thống sẽ tự động tính toán:
   - Tổng hệ số thực lĩnh cho từng nhân viên
   - Tiền lương phân bổ cho từng nhân viên
   - Tổng hệ số thực lĩnh của toàn bộ bảng tính

## Workflow
- **Nháp**: Trạng thái khởi tạo, có thể chỉnh sửa
- **Đã xác nhận**: Đã được xác nhận
- **Hoàn thành**: Đã hoàn tất

## Lưu ý kỹ thuật

### Store và Compute
Các trường computed được store để:
- Tối ưu hiệu suất truy vấn
- Hỗ trợ groupby và search
- Đảm bảo dữ liệu nhất quán

### Dependencies
Computed fields có dependencies đầy đủ để tự động recalculate khi:
- Thay đổi hệ số chức danh, hệ số công việc, số ngày tham gia
- Thay đổi tổng chi phí lương
- Thêm/xóa dòng nhân viên

## Best Practices
1. Luôn kiểm tra tổng chi phí lương trước khi thêm nhân viên
2. Xác nhận số liệu trước khi chuyển sang trạng thái "Hoàn thành"
3. Sử dụng ghi chú để lưu thông tin bổ sung về từng nhân viên

## Troubleshooting

### Lỗi: "Hệ số công việc không được lớn hơn 10"
- Kiểm tra lại giá trị nhập vào trường "Hệ số công việc"
- Giá trị hợp lệ: 0 < hệ số công việc ≤ 10

### Tiền lương = 0
- Kiểm tra "Tổng chi phí lương" đã được nhập chưa
- Kiểm tra các hệ số có > 0 không
- Kiểm tra số ngày tham gia có > 0 không

## License
LGPL-3

## Tác giả
Your Company
