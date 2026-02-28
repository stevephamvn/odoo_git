# Module: HR Fuel Allowance (xxbrc_hr_fuel_allowance)

## Mô tả
Module quản lý **Bảng tính phụ cấp xăng xe thu thuê bao** theo tháng cho nhân viên.

## Tính năng chính

### 1. Quản lý bảng tính theo tháng
- Tạo bảng tính cho từng tháng/năm
- Quản lý theo chi nhánh/phòng giao dịch
- Workflow: Nháp → Xác nhận → Hoàn thành

### 2. Nhập liệu chi tiết nhân viên
**Thông tin mỗi dòng:**
- Họ và tên nhân viên
- Số hộ thu được
- Số hộ thu trước (6 tháng)
- Tỷ lệ % thu (tự động tính)
- Đơn giá thu trước (nhập thủ công)
- Đơn giá thu công nợ (tự động lookup từ bảng giá)
- Số tiền phụ cấp (tự động tính)

### 3. Import từ Excel
- Hỗ trợ import hàng loạt từ file Excel (.xlsx, .xls)
- 2 chế độ: Thêm vào hoặc Thay thế
- Tự động validate dữ liệu
- Hỗ trợ nhiều định dạng tên cột (có/không dấu, xuống dòng)

### 4. Tự động tính toán
- **Tỷ lệ % thu** = (Số hộ thu trước / Số hộ thu được) × 100
- **Đơn giá công nợ**: Tự động lookup từ `subscription.price.header/line` theo:
  - Tỷ lệ % thu (làm tròn)
  - Thời gian áp dụng (tháng/năm của bảng tính)
  - Công ty
- **Số tiền phụ cấp** = (Số hộ công nợ × Đơn giá công nợ) + (Số hộ thu trước × Đơn giá thu trước)

### 5. Báo cáo & Phân tích
- Pivot view: Phân tích theo tháng/năm/chi nhánh
- Graph view: Biểu đồ cột theo tháng
- Tổng hợp: Tổng số hộ, tổng phụ cấp

## Cài đặt

### Yêu cầu
- Odoo 18
- Module `om_hr_payroll`
- Module `xxbrc_hr_subscription_price` (để lookup đơn giá)
- Python packages: `pandas`, `openpyxl`

### Cài đặt dependencies Python
```bash
pip install pandas openpyxl --break-system-packages
```

### Cài đặt module
1. Copy thư mục `xxbrc_hr_fuel_allowance` vào addons path
2. Update Apps List trong Odoo
3. Tìm "HR Fuel Allowance" và Install

## Sử dụng

### 1. Tạo bảng tính mới
**Menu:** Payroll → Thuê bao → Bảng tính phụ cấp xăng xe

1. Click **Tạo mới**
2. Nhập thông tin:
   - Tháng/Năm
   - Chi nhánh (VD: PHÒNG GIAO DỊCH QUẬN 1)
3. Click **Lưu**

### 2. Import dữ liệu từ Excel

#### Chuẩn bị file Excel
File Excel cần có các cột (thứ tự tùy ý):
- **Họ và tên** hoặc **HỌ VÀ TÊN**
- **Số hộ thu được** (số nguyên)
- **Số hộ thu trước** (số nguyên)
- **Đơn giá thu trước** (số thập phân)

Ví dụ:
```
| STT | Họ và tên | Số hộ thu được | Số hộ thu trước | Tỷ lệ % thu | Đơn giá thu trước |
|-----|-----------|----------------|-----------------|-------------|-------------------|
| 1   | NGUYỄN B  | 1719           | 64              | 96%         | 3000              |
| 2   | NGUYỄN H  | 1584           | 74              | 95%         | 3000              |
```

#### Thực hiện import
1. Mở bảng tính đã tạo (ở trạng thái Nháp)
2. Click nút **Import Excel** (góc trên bên phải)
3. Chọn file Excel
4. Chọn chế độ:
   - **Thêm vào dòng hiện tại**: Giữ nguyên dòng cũ, thêm dòng mới
   - **Thay thế tất cả**: Xóa hết dòng cũ, chỉ giữ dòng mới
5. Click **Import**

### 3. Xác nhận và hoàn thành
1. Kiểm tra dữ liệu trong tab **Chi tiết nhân viên**
2. Click **Xác nhận** → Chuyển sang trạng thái "Xác nhận"
3. Click **Hoàn thành** → Khóa bảng tính (không sửa được)

## Cấu trúc dữ liệu

### Model: fuel.allowance.sheet (Header)
```python
- name: Số phiếu (auto: FUEL/YYYY/MM/001)
- month: Tháng (1-12)
- year: Năm
- branch: Chi nhánh/Phòng GD
- company_id: Công ty
- state: Trạng thái (draft/confirmed/done)
- line_ids: One2many → fuel.allowance.line
- total_amount: Tổng phụ cấp (computed)
```

### Model: fuel.allowance.line (Detail)
```python
- sheet_id: Many2one → fuel.allowance.sheet
- sequence: STT
- employee_name: Họ tên
- households_collected: Số hộ thu được
- households_advance: Số hộ thu trước
- collection_rate: Tỷ lệ % thu (computed)
- price_advance: Đơn giá thu trước (input)
- price_debt: Đơn giá công nợ (computed/lookup)
- total_amount: Số tiền phụ cấp (computed)
```

## Quy tắc nghiệp vụ

### Validations
1. **Số hộ thu trước ≤ Số hộ thu được**
2. **Không trùng bảng tính**: Cùng tháng/năm/chi nhánh/công ty
3. **Số hộ và đơn giá ≥ 0**

### Constraints
- SQL: Unique (sheet_id, employee_name) - có thể thêm nếu cần
- State transitions: draft → confirmed → done (có thể quay lại draft)

## Tích hợp với module khác

### Liên kết với xxbrc_hr_subscription_price
- Sử dụng `subscription.price.header` để tìm bảng giá theo thời gian
- Lookup `subscription.price.line.xang` theo tỷ lệ % thu (làm tròn)
- Nếu không tìm thấy bảng giá → price_debt = 0

### Menu Structure
```
Payroll (om_hr_payroll.menu_hr_payroll_root)
└── Thuê bao (menu_subscription_parent)
    ├── Bảng tính phụ cấp xăng xe [seq: 10] ← Module này
    └── Đơn giá trợ cấp thuê bao [seq: 20]
```

## Troubleshooting

### Import Excel bị lỗi
1. **"File Excel thiếu các cột bắt buộc"**
   - Kiểm tra tên cột trong file Excel
   - Đảm bảo có: Họ và tên, Số hộ thu được, Số hộ thu trước, Đơn giá thu trước

2. **"Dữ liệu không hợp lệ"**
   - Kiểm tra các ô có giá trị null/trống
   - Đảm bảo số hộ và đơn giá là số hợp lệ
   - Số hộ thu trước phải ≤ Số hộ thu được

3. **"Cannot find working tool" khi import**
   - Cài đặt: `pip install pandas openpyxl --break-system-packages`

### Đơn giá công nợ = 0
1. **Kiểm tra bảng giá**:
   - Menu: Payroll → Thuê bao → Đơn giá trợ cấp thuê bao
   - Đảm bảo có bảng giá active trong khoảng thời gian của bảng tính
   
2. **Kiểm tra tỷ lệ %**:
   - Bảng giá phải có dòng với tỷ lệ % khớp (làm tròn)
   - VD: Nếu tỷ lệ = 96.5% → Lookup tỷ lệ 97%

## Technical Notes

### Best Practices Applied
✅ Multi-company support  
✅ Odoo 18 syntax (list, column_invisible)  
✅ Computed fields with store=True  
✅ Cascade delete (One2many)  
✅ Sequence for ordering  
✅ State workflow  
✅ Pivot & Graph views  
✅ Import wizard pattern  

### Performance Considerations
- `collection_rate` và `price_debt` stored → Fast queries
- Bulk import với pandas → Nhanh hơn từng dòng
- Index on (month, year, company_id) - có thể thêm nếu cần

## License
Proprietary

## Author
Linh Hoang Kim

## Version
1.0 - Odoo 18