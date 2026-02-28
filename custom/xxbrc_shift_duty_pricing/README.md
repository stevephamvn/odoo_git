# Shift Duty Pricing Management Module

## Mô tả
Module quản lý đơn giá ca trực cho Odoo 18, hỗ trợ quản lý đơn giá theo công ty và thời gian hiệu lực.

## Tính năng chính

### 1. Quản lý 4 loại ca trực
- **Ca tối 17h → 21h** (4 giờ/ca)
- **Ca ngày Chủ nhật** (7h/ca, 2 ca)
- **Ca tối 21h → 7h30 sáng** (10.5 giờ)
- **Ca tối 17h → 7h hôm sau** (14.5 giờ)

### 2. Đơn giá theo ca
Mỗi ca có 2 loại đơn giá:
- Đơn giá phụ cấp xăng xe
- Đơn giá trực

### 3. Quản lý theo thời gian
- Ngày hiệu lực từ - đến ngày
- Kiểm tra trùng lặp khoảng thời gian
- Lọc theo thời gian hiệu lực hiện tại

### 4. Quản lý theo công ty
- Hỗ trợ đa công ty
- Kế thừa từ hệ thống công ty có sẵn

## Cài đặt

### 1. Copy module vào thư mục addons
```bash
cp -r shift_duty_pricing /path/to/odoo/addons/
```

### 2. Khởi động lại Odoo server
```bash
./odoo-bin -c /path/to/odoo.conf
```

### 3. Cập nhật danh sách Apps
- Vào menu **Apps**
- Click **Update Apps List**

### 4. Cài đặt module
- Tìm kiếm "Shift Duty Pricing Management"
- Click **Install**

## Sử dụng

### 1. Truy cập menu
**Quản lý ca trực → Cấu hình → Đơn giá ca trực**

### 2. Tạo bản ghi mới
1. Click nút **Create**
2. Chọn công ty
3. Nhập ngày hiệu lực từ - đến ngày
4. Nhập đơn giá cho từng ca:
   - Phụ cấp xăng xe
   - Đơn giá trực
5. Thêm ghi chú (nếu cần)
6. Click **Save**

### 3. Tìm kiếm và lọc
- **Hiệu lực hiện tại**: Lọc các bản ghi đang hiệu lực
- **Sắp hết hạn**: Lọc các bản ghi sắp hết hạn trong 30 ngày
- **Group by**: Nhóm theo công ty hoặc ngày hiệu lực

## Cấu trúc dữ liệu

### Model: shift.duty.pricing

#### Thông tin cơ bản
- `company_id`: Công ty (many2one → res.company)
- `date_from`: Ngày hiệu lực từ
- `date_to`: Đến ngày
- `active`: Trạng thái hoạt động

#### Ca 1: Ca tối 17h-21h (4 giờ)
- `shift_evening_4h_fuel`: Phụ cấp xăng xe
- `shift_evening_4h_duty`: Đơn giá trực

#### Ca 2: Ngày CN (7h/ca, 2 ca)
- `shift_sunday_fuel`: Phụ cấp xăng xe
- `shift_sunday_duty`: Đơn giá trực

#### Ca 3: Ca tối 21h-7h30 (10.5 giờ)
- `shift_night_10_5h_fuel`: Phụ cấp xăng xe
- `shift_night_10_5h_duty`: Đơn giá trực

#### Ca 4: Ca tối 17h-7h hôm sau (14.5 giờ)
- `shift_evening_14_5h_fuel`: Phụ cấp xăng xe
- `shift_evening_14_5h_duty`: Đơn giá trực

## Validation Rules

### 1. Kiểm tra khoảng thời gian
- Ngày bắt đầu phải nhỏ hơn hoặc bằng ngày kết thúc

### 2. Kiểm tra trùng lặp
- Không cho phép trùng khoảng thời gian cho cùng một công ty

## Security

### Access Rights
- **User**: Chỉ đọc
- **HR Manager**: Đầy đủ quyền (đọc, ghi, tạo, xóa)

## Yêu cầu hệ thống
- Odoo 18.0
- Module: base, hr

## Tác giả
Your Company

## License
LGPL-3

## Hỗ trợ
Để được hỗ trợ, vui lòng liên hệ: support@yourcompany.com
