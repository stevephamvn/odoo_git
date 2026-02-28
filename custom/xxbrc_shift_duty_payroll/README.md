# Shift Duty Payroll Module

## Mô tả
Module quản lý bảng lương phụ cấp trực ca cho Odoo 18, tích hợp với module Shift Duty Pricing để tính toán tự động.

## Tính năng chính

### 1. Quản lý bảng lương theo kỳ
- Tạo bảng lương theo tháng/năm
- Tự động sinh tên bảng lương
- Quản lý trạng thái: Nháp → Xác nhận → Hoàn thành

### 2. Chi tiết nhân viên
- Quản lý 4 loại ca trực:
  - Ca tối 17h-21h (4 giờ)
  - Ca Chủ nhật (7h/ca, 2 ca)
  - Ca tối 21h-7h30 (10.5 giờ)
  - Ca tối 17h-7h hôm sau (14.5 giờ)
- Tự động tính lương trực ca = Số lượng × Đơn giá trực
- Tự động tính phụ cấp xăng xe = Số lượng × Đơn giá phụ cấp
- Tổng hợp theo từng nhân viên

### 3. Import từ Excel
- Import hàng loạt dữ liệu từ file Excel
- Tải file mẫu có sẵn
- Tùy chọn: Thêm vào hoặc Thay thế dữ liệu
- Báo cáo chi tiết lỗi khi import

### 4. Tổng hợp thông tin
- Tổng số nhân viên
- Tổng lương trực ca
- Tổng phụ cấp xăng xe
- Tổng cộng tất cả

## Cài đặt

### Yêu cầu
- Odoo 18.0
- Module: base, hr, shift_duty_pricing

### Các bước cài đặt
1. Copy module vào thư mục addons
2. Cài đặt module `shift_duty_pricing` trước
3. Restart Odoo server
4. Update Apps List
5. Install module `Shift Duty Payroll`

## Sử dụng

### 1. Tạo bảng lương mới
**Menu:** Quản lý ca trực → Bảng lương - Phụ cấp trực ca

1. Click **Create**
2. Chọn **Công ty**
3. Chọn **Kỳ lương** (tháng/năm)
4. Tên bảng lương tự động sinh: `PC-MM/YYYY-XXX`

### 2. Nhập dữ liệu

**Cách 1: Nhập thủ công**
- Thêm dòng trong tab "Chi tiết nhân viên"
- Chọn nhân viên
- Nhập số lượng cho từng ca
- Lương tự động tính

**Cách 2: Import Excel**
1. Click nút **Import Excel**
2. Click **Tải file mẫu** để tải template
3. Điền dữ liệu vào file Excel:
   - Cột A: Mã nhân viên (bắt buộc)
   - Cột B: Tên nhân viên (tham khảo)
   - Cột C: Số lượng ca 17h-21h
   - Cột D: Số lượng ca CN
   - Cột E: Số lượng ca 21h-7h30
   - Cột F: Số lượng ca 17h-7h
   - Cột G: Ghi chú
4. Upload file và click **Import**

### 3. Xác nhận và hoàn thành
1. Kiểm tra dữ liệu
2. Click **Xác nhận** để chốt bảng lương
3. Click **Hoàn thành** khi đã thanh toán

## Cấu trúc dữ liệu

### Model: shift.duty.payroll (Header)
- `name`: Tên bảng lương (tự động)
- `company_id`: Công ty
- `payroll_period`: Kỳ lương
- `state`: Trạng thái (draft/confirmed/done)
- `line_ids`: Chi tiết nhân viên
- `total_shift_amount`: Tổng lương trực
- `total_fuel_amount`: Tổng phụ cấp xăng
- `total_amount`: Tổng cộng
- `total_employees`: Số nhân viên

### Model: shift.duty.payroll.line (Line)
- `payroll_id`: Link đến header
- `employee_id`: Nhân viên
- `employee_code`: Mã nhân viên (x_manhanvien)
- `shift_*_qty`: Số lượng ca (4 loại)
- `shift_*_amount`: Lương trực ca (tự động)
- `fuel_*_amount`: Phụ cấp xăng xe (tự động)
- `total_shift_amount`: Tổng lương trực
- `total_fuel_amount`: Tổng phụ cấp xăng
- `total_amount`: Tổng cộng

## Tính toán tự động

### Công thức
```python
# Lấy đơn giá từ shift.duty.pricing theo:
- company_id
- date_from <= payroll_period <= date_to

# Tính lương trực ca
shift_amount = quantity × shift_duty_price

# Tính phụ cấp xăng xe
fuel_amount = quantity × fuel_price

# Tổng từng nhân viên
total_amount = total_shift_amount + total_fuel_amount
```

## Validation Rules

### 1. Unique Payroll Period
- Không cho phép tạo 2 bảng lương cho cùng kỳ và công ty

### 2. Import Excel
- Mã nhân viên phải tồn tại trong hệ thống
- Số lượng phải là số hợp lệ

## Security

### Access Rights
- **User**: Chỉ đọc
- **HR Manager**: Đầy đủ quyền (CRUD)

## Workflow

```
Nháp (Draft) → Xác nhận (Confirmed) → Hoàn thành (Done)
     ↑__________________|__________________|
           (Có thể chuyển về Nháp)
```

## Excel Template Format

| Mã NV | Tên NV | Ca 17h-21h | Ca CN | Ca 21h-7h30 | Ca 17h-7h | Ghi chú |
|-------|--------|------------|-------|-------------|-----------|---------|
| NV001 | Nguyễn Văn A | 10 | 4 | 8 | 2 | Ghi chú |
| NV002 | Trần Thị B | 8 | 4 | 6 | 0 | |

## Dependencies

```
shift_duty_payroll
    ├── shift_duty_pricing (lấy đơn giá)
    ├── hr (quản lý nhân viên)
    └── base
```

## Troubleshooting

### Lỗi: Không tìm thấy đơn giá
**Nguyên nhân:** Chưa tạo đơn giá cho kỳ lương
**Giải pháp:** Tạo đơn giá trong module Shift Duty Pricing

### Lỗi: Import không tìm thấy nhân viên
**Nguyên nhân:** Mã nhân viên không đúng hoặc chưa có
**Giải pháp:** Kiểm tra field `x_manhanvien` trong hr.employee

### Lỗi: Trùng kỳ lương
**Nguyên nhân:** Đã tồn tại bảng lương cho kỳ này
**Giải pháp:** Sửa bảng lương cũ hoặc chọn kỳ khác

## Support
Email: support@yourcompany.com

## License
LGPL-3
