# HR Department Extension - Decision History

Mô-đun Odoo mở rộng cho phép quản lý lịch sử các quyết định liên quan đến phòng ban.

## Tính năng

### 1. Quản lý Quyết định Phòng ban
Bổ sung chức năng quản lý lịch sử các quyết định của phòng ban với các thông tin:
- **Loại quyết định**: 
  + Quyết định Chức năng, nhiệm vụ
  + Quyết định thành lập
  + Quyết định sát nhập
  + **Quyết định Định biên** (mới)
- **Số quyết định**: Số hiệu quyết định
- **Tên quyết định**: Tên đầy đủ của quyết định
- **Ngày ký**: Ngày ký ban hành quyết định
- **Ngày hiệu lực**: Ngày quyết định có hiệu lực
- **Trạng thái**: 
  + Hiệu lực
  + Hết hiệu lực
- **Mô tả**: Mô tả chi tiết nội dung quyết định
- **Tài liệu đính kèm**: Upload các file PDF, Word, v.v.
- **Thông tin Định biên** (chỉ hiện khi loại là Quyết định Định biên):
  + Năm định biên: Năm áp dụng quyết định định biên
  + Số lượng định biên: Số lượng nhân sự được định biên cho phòng ban

### 2. Tích hợp với Form Phòng ban
- Thêm tab "Lịch sử quyết định" vào form hr.department
- Hiển thị lưới danh sách quyết định liên quan với tính năng chỉnh sửa nhanh (inline editing)
- Thống kê số lượng quyết định qua các nút trên form:
  + Tổng số quyết định
  + Số quyết định đang hiệu lực

### 3. Menu và Điều hướng
- Thêm menu "Quyết định phòng ban" trong menu HR
- Hỗ trợ bộ lọc và tìm kiếm linh hoạt:
  + Lọc theo trạng thái (Hiệu lực/Hết hiệu lực)
  + Lọc theo loại quyết định
  + Nhóm theo phòng ban, loại quyết định, trạng thái, tháng ký

## Phụ thuộc
Module này kế thừa và phụ thuộc vào:
- `hr`: Module HR cơ bản của Odoo
- `my_custom_hr`: Module HR tùy chỉnh

## Cài đặt
1. Copy module vào thư mục addons
2. Cập nhật danh sách apps trong Odoo
3. Tìm và cài đặt module "HR Department Extension - Decision History"
4. Module sẽ tự động kế thừa các tính năng từ hr và my_custom_hr

## Sử dụng

### Thêm quyết định mới
1. Vào menu "Nhân sự" > "Quyết định phòng ban"
2. Click "Tạo mới"
3. Nhập các thông tin bắt buộc
4. Lưu

### Xem lịch sử quyết định của phòng ban
1. Vào menu "Nhân sự" > "Phòng ban"
2. Chọn phòng ban cần xem
3. Click vào tab "Lịch sử quyết định"
4. Có thể thêm/sửa/xóa quyết định trực tiếp từ đây

### Thống kê nhanh
- Click vào nút "Quyết định" trên form phòng ban để xem tất cả quyết định
- Click vào nút "Hiệu lực" để xem các quyết định đang có hiệu lực

## Bảo mật
- Người dùng thường (Users): Đọc, tạo, sửa quyết định
- Quản lý HR (HR Managers): Đọc, tạo, sửa, xóa quyết định

## Tác giả
DUCPC

## Phiên bản
18.0.1.0.0

Bổ sung thêm quyết định định biên: tại form nhập quyết định thêm loại định biên có ô nhập định biên năm



-- Sơ đồ phòng ban
-- bổ sung ô nhập chức năng nhiệm vụ
-- bổ sung nút đính kèm file quyết định đã ký

--List quyết định phòng ban: bổ sung hiển thị ô tên phòng ban, nút tải file đính kèm