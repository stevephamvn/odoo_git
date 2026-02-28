# Module Báo cáo Thống kê Chi tiết HĐLĐ

Module kế thừa module hr, hr_contract tạo thêm trong Nhân sự menu **Báo cáo Thống kê Chi tiết HĐLĐ**

## Tính năng

### Báo cáo Thâm niên Công tác
Xuất Excel báo cáo thâm niên công tác với các trường:

| Trường | Mô tả |
|--------|-------|
| Mã bộ phận | Mã của phòng ban/bộ phận |
| Tên bộ phận | Tên phòng ban/bộ phận (Department) |
| Mã nhân viên | Mã nhân viên trong hệ thống |
| Họ và tên | Họ tên đầy đủ của nhân viên |
| Chức danh chuyên môn | Vị trí công việc (Job Position) |
| Giới tính | Nam/Nữ/Khác |
| Ngày sinh | Ngày sinh của nhân viên |
| Thâm niên - Năm | Số năm làm việc |
| Thâm niên - Tháng | Số tháng (sau khi trừ năm) |
| Thâm niên - Ngày | Số ngày (sau khi trừ năm, tháng) |
| Ghi chú | Ghi chú bổ sung |

## Cài đặt

1. Copy module vào thư mục addons
2. Cài đặt thư viện: `pip install openpyxl`
3. Cập nhật danh sách module trong Odoo
4. Cài đặt module "Báo cáo Thống kê Chi tiết HĐLĐ"

## Sử dụng

1. Vào menu **Nhân sự** > **Báo cáo Thống kê Chi tiết** > **Báo cáo Thâm niên Công tác**
2. Chọn ngày báo cáo và bộ phận cần lọc (để trống để lấy tất cả)
3. Click **Xuất Excel** để tải file báo cáo

## Yêu cầu

- Odoo 18.0
- Module hr, hr_contract
- Thư viện Python: openpyxl

### Báo cáo Thống kê theo Chức danh
Xuất Excel báo cáo thống kê theo chức danh với các trường:

| Trường | Mô tả |
|--------|-------|
| STT | Số thứ tự |
| Mã bộ phận | Mã của phòng ban/bộ phận |
| Tên bộ phận | Tên phòng ban/bộ phận (Department) |
| Mã nhân viên | Mã nhân viên trong hệ thống |
| Họ và tên | Họ tên đầy đủ của nhân viên |
| Chức danh chuyên môn | Vị trí công việc (Job Position) |
| Giới tính | Nam/Nữ/Khác |
| Ngày sinh | Ngày sinh của nhân viên |
| Bằng cấp chuyên môn | Học vị cao nhất (certificate) |
| Ghi chú | Ghi chú bổ sung |

## Sử dụng

### Báo cáo Thâm niên Công tác
1. Vào menu **Nhân sự** > **Báo cáo Thống kê Chi tiết** > **Báo cáo Thâm niên Công tác**
2. Chọn ngày báo cáo và bộ phận cần lọc (để trống để lấy tất cả)
3. Click **Xuất Excel** để tải file báo cáo

### Báo cáo Thống kê theo Chức danh
1. Vào menu **Nhân sự** > **Báo cáo Thống kê Chi tiết** > **Báo cáo Thống kê theo Chức danh**
2. Chọn ngày báo cáo, bộ phận và chức danh cần lọc (để trống để lấy tất cả)
3. Click **Xuất Excel** để tải file báo cáo

## Yêu cầu

- Odoo 18.0
- Module hr, hr_contract
- Thư viện Python: openpyxl

## Tác giả

XXBRC
