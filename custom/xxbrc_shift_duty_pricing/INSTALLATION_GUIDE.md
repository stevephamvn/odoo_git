# HƯỚNG DẪN CÀI ĐỔT VÀ SỬ DỤNG MODULE
# Shift Duty Pricing Management - Odoo 18

## I. YÊU CẦU HỆ THỐNG

### 1. Phiên bản Odoo
- Odoo Community Edition 18.0 hoặc Enterprise Edition 18.0

### 2. Module phụ thuộc
- `base` (có sẵn)
- `hr` (có sẵn)

### 3. Quyền truy cập
- Quyền quản trị hệ thống (để cài đặt module)
- Quyền HR Manager (để sử dụng đầy đủ tính năng)

## II. CÀI ĐẶT MODULE

### Bước 1: Copy module vào thư mục addons

```bash
# Di chuyển đến thư mục addons của Odoo
cd /path/to/odoo/addons/

# Copy module vào thư mục addons
cp -r /path/to/shift_duty_pricing ./

# Kiểm tra quyền truy cập
chmod -R 755 shift_duty_pricing
chown -R odoo:odoo shift_duty_pricing  # Nếu chạy với user odoo
```

### Bước 2: Khởi động lại Odoo Server

**Cách 1: Sử dụng systemctl (nếu chạy dưới dạng service)**
```bash
sudo systemctl restart odoo
```

**Cách 2: Khởi động thủ công**
```bash
# Dừng Odoo server (Ctrl+C nếu đang chạy)
# Sau đó khởi động lại
./odoo-bin -c /path/to/odoo.conf
```

**Cách 3: Khởi động với update module list**
```bash
./odoo-bin -c /path/to/odoo.conf -u all -d database_name
```

### Bước 3: Cập nhật danh sách Apps

1. Đăng nhập vào Odoo với quyền Administrator
2. Vào menu **Apps**
3. Bỏ filter "Apps" để xem tất cả modules
4. Click nút **⋮** (góc trên bên phải)
5. Chọn **Update Apps List**
6. Click **Update** trong popup

### Bước 4: Cài đặt module

1. Trong menu **Apps**
2. Tìm kiếm: `Shift Duty Pricing` hoặc `shift_duty_pricing`
3. Click nút **Install** (hoặc **Activate**)
4. Chờ quá trình cài đặt hoàn tất

## III. KIỂM TRA SAU CÀI ĐẶT

### 1. Kiểm tra menu
- Menu mới sẽ xuất hiện: **Quản lý ca trực**
- Submenu: **Cấu hình → Đơn giá ca trực**

### 2. Kiểm tra model
Mở Python shell và kiểm tra:
```python
# Vào Settings → Technical → Database Structure → Models
# Tìm kiếm: shift.duty.pricing
```

### 3. Kiểm tra quyền truy cập
- User thường: Chỉ xem được dữ liệu
- HR Manager: Có thể tạo, sửa, xóa

## IV. SỬ DỤNG MODULE

### 1. Tạo bản ghi đơn giá ca trực

**Bước 1: Vào menu**
```
Quản lý ca trực → Cấu hình → Đơn giá ca trực
```

**Bước 2: Tạo mới**
- Click nút **Create**

**Bước 3: Điền thông tin**

*Thông tin cơ bản:*
- **Công ty**: Chọn công ty (mặc định: công ty hiện tại)
- **Ngày hiệu lực từ**: Chọn ngày bắt đầu
- **Đến ngày**: Chọn ngày kết thúc

*Đơn giá ca trực (Tab 1):*

**Ca 1: Ca tối 17h → 21h (4 giờ/ca)**
- Phụ cấp xăng xe: Nhập số tiền (VD: 50,000)
- Đơn giá trực: Nhập số tiền (VD: 100,000)

**Ca 2: Ngày CN (7h/ca) 2 ca**
- Phụ cấp xăng xe: Nhập số tiền
- Đơn giá trực: Nhập số tiền

**Ca 3: Ca tối 10.5h (21H → 7H30 sáng)**
- Phụ cấp xăng xe: Nhập số tiền
- Đơn giá trực: Nhập số tiền

**Ca 4: Ca tối 14.5h (17h → 7h hôm sau)**
- Phụ cấp xăng xe: Nhập số tiền
- Đơn giá trực: Nhập số tiền

*Ghi chú (Tab 2):*
- Thêm ghi chú nếu cần

**Bước 4: Lưu**
- Click nút **Save**

### 2. Tìm kiếm và lọc

**Filter có sẵn:**
- **Hiệu lực hiện tại**: Chỉ hiển thị đơn giá đang có hiệu lực
- **Sắp hết hạn**: Đơn giá sẽ hết hạn trong 30 ngày
- **Archived**: Các bản ghi đã archive

**Group By:**
- Theo công ty
- Theo ngày hiệu lực

**Tìm kiếm nâng cao:**
```
Công ty: [Tên công ty]
Ngày hiệu lực: [Ngày cụ thể]
```

### 3. Chỉnh sửa bản ghi

1. Mở bản ghi cần sửa
2. Click nút **Edit**
3. Chỉnh sửa thông tin
4. Click **Save**

### 4. Archive bản ghi

1. Mở bản ghi
2. Click **Action → Archive**
3. Bản ghi sẽ bị ẩn khỏi danh sách chính

## V. LƯU Ý QUAN TRỌNG

### 1. Validation Rules

**Kiểm tra khoảng thời gian:**
- Ngày hiệu lực từ PHẢI nhỏ hơn hoặc bằng Đến ngày
- Hệ thống sẽ báo lỗi nếu vi phạm

**Kiểm tra trùng lặp:**
- Không được phép tạo 2 bản ghi có khoảng thời gian trùng nhau cho cùng 1 công ty
- VD: Không thể có 2 bản ghi:
  - Bản ghi 1: 01/01/2024 → 31/12/2024
  - Bản ghi 2: 01/06/2024 → 30/06/2024 (TRÙNG!)

### 2. Quyền truy cập

**User thường (base.group_user):**
- Chỉ xem được danh sách và chi tiết
- Không thể tạo, sửa, xóa

**HR Manager (hr.group_hr_manager):**
- Toàn quyền: Tạo, đọc, sửa, xóa

### 3. Multi-company

- Mỗi công ty có thể có đơn giá riêng
- User chỉ thấy đơn giá của công ty họ có quyền truy cập
- Filter tự động theo công ty của user

## VI. XỬ LÝ LỖI THƯỜNG GẶP

### Lỗi 1: Module không xuất hiện trong Apps

**Nguyên nhân:**
- Chưa update Apps List
- Module không nằm trong đúng thư mục addons
- Lỗi cú pháp trong code

**Giải pháp:**
```bash
# Kiểm tra log
tail -f /var/log/odoo/odoo.log

# Kiểm tra đường dẫn addons
grep addons_path /etc/odoo/odoo.conf

# Update module list
# Apps → Update Apps List
```

### Lỗi 2: Access Denied

**Nguyên nhân:**
- User không có quyền

**Giải pháp:**
- Thêm user vào group HR Manager
- Settings → Users & Companies → Users → [Chọn user] → Access Rights → Human Resources: Manager

### Lỗi 3: Validation Error khi lưu

**Nguyên nhân:**
- Ngày không hợp lệ
- Trùng khoảng thời gian

**Giải pháp:**
- Kiểm tra lại ngày hiệu lực
- Kiểm tra các bản ghi hiện có của công ty

## VII. NÂNG CAP VÀ BẢO TRÌ

### Backup dữ liệu trước khi nâng cấp

```bash
# Backup database
pg_dump -U odoo database_name > backup.sql

# Backup filestore
tar -czf filestore_backup.tar.gz /path/to/odoo/filestore/database_name
```

### Cập nhật module

```bash
# Nâng cấp module
./odoo-bin -c /path/to/odoo.conf -u shift_duty_pricing -d database_name
```

## VIII. HỖ TRỢ

Nếu gặp vấn đề, vui lòng:
1. Kiểm tra log: `/var/log/odoo/odoo.log`
2. Kiểm tra quyền file: `ls -la shift_duty_pricing/`
3. Liên hệ hỗ trợ: support@yourcompany.com

---

**Phiên bản:** 18.0.1.0.0  
**Ngày cập nhật:** 2024  
**Tác giả:** Your Company
