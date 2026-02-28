# Hệ thống Báo cáo Nhân sự - My Custom HR

## Tổng quan

Module My Custom HR được bổ sung hệ thống báo cáo toàn diện cho quản lý nhân sự, đáp ứng đầy đủ các yêu cầu theo quy định về lý lịch cán bộ nhân viên mẫu 2C-98.

## Các loại báo cáo

### 1. Báo cáo Lý lịch Nhân viên

**Menu:** Nhân sự > Báo cáo > Lý lịch nhân viên

**Chức năng:**
- In lý lịch trích ngang theo từng nhân viên hoặc nhóm nhân viên
- In lý lịch theo mẫu 2C-98 chuẩn
- Lọc theo phòng ban
- Xuất ra PDF hoặc Excel

**Cách sử dụng:**
1. Vào menu "Lý lịch nhân viên"
2. Chọn phòng ban (nếu cần lọc)
3. Chọn nhân viên cần in lý lịch
4. Chọn loại báo cáo: Lý lịch trích ngang hoặc Mẫu 2C-98
5. Chọn định dạng xuất: PDF hoặc Excel
6. Click "Xuất báo cáo"

### 2. Báo cáo Danh sách Nhân viên

**Menu:** Nhân sự > Báo cáo > Danh sách nhân viên

**Chức năng:**
- Xem danh sách chi tiết nhân viên theo phòng ban, trung tâm, chi nhánh
- Danh sách tổng hợp theo đơn vị
- Lọc theo trạng thái: Đang làm việc / Đã nghỉ việc
- Lọc theo khoảng thời gian
- Xuất Excel với đầy đủ thông tin

**Cách sử dụng:**
1. Vào menu "Danh sách nhân viên"
2. Chọn khoảng thời gian (Từ ngày - Đến ngày)
3. Chọn trạng thái nhân viên
4. Chọn phòng ban cần báo cáo (có thể chọn nhiều)
5. Chọn loại báo cáo: Chi tiết hoặc Tổng hợp
6. Chọn định dạng xuất
7. Click "Xuất báo cáo"

### 3. Thống kê Nhân sự

**Menu:** Nhân sự > Báo cáo > Thống kê nhân sự

**Các loại thống kê:**
- **Thời gian làm việc:** Tính số năm, số tháng làm việc chính thức của từng nhân viên
- **Nguyên quán/Nơi sinh:** Thống kê theo địa phương
- **Tôn giáo:** Phân loại theo tín ngưỡng
- **Dân tộc:** Thống kê theo thành phần dân tộc
- **Độ tuổi:** Phân tích cơ cấu tuổi
- **Giới tính:** Tỷ lệ nam/nữ
- **Trình độ học vấn:** Phân loại theo bằng cấp

**Cách sử dụng:**
1. Vào menu "Thống kê nhân sự"
2. Chọn khoảng thời gian
3. Chọn loại thống kê
4. Chọn phòng ban (tùy chọn)
5. Chọn định dạng xuất (khuyến nghị Excel)
6. Click "Xuất báo cáo"

### 4. Lịch sử Nhân viên

**Menu:** Nhân sự > Báo cáo > Lịch sử nhân viên

**Chức năng:**
- Liệt kê toàn bộ thông tin liên quan đến một nhân viên
- Lịch sử hợp đồng
- Thông tin gia đình
- Quá trình công tác
- Lịch sử học vấn

**Cách sử dụng:**
1. Vào menu "Lịch sử nhân viên"
2. Chọn nhân viên cần xem lịch sử
3. Chọn các thông tin muốn bao gồm:
   - Hợp đồng
   - Quan hệ gia đình
   - Học vấn
   - Lịch sử công việc
4. Chọn định dạng xuất
5. Click "Xuất báo cáo"

### 5. Báo cáo Lao động

**Menu:** Nhân sự > Báo cáo > Báo cáo lao động

**Chức năng:**
- Báo cáo định kỳ theo mẫu Sở Lao động - Thương binh và Xã hội
- Tính lao động bình quân
- Phân loại theo loại hợp đồng
- Thống kê theo giới tính

**Cách sử dụng:**
1. Vào menu "Báo cáo lao động"
2. Chọn khoảng thời gian
3. Chọn loại báo cáo: Định kỳ hoặc Lao động bình quân
4. Chọn phòng ban (tùy chọn)
5. Chọn định dạng xuất (khuyến nghị Excel)
6. Click "Xuất báo cáo"

### 6. Dashboard & Thống kê trực quan

**Menu:** Nhân sự > Dashboard / Thống kê & Phân tích

**Chức năng:**
- Dashboard tổng quan tình hình nhân sự
- Biểu đồ phân bổ theo phòng ban
- Thống kê theo giới tính (biểu đồ tròn)
- Thống kê theo trình độ (biểu đồ tròn)
- Pivot table để phân tích chi tiết

**Các view:**
- **Dashboard:** Tổng quan với các biểu đồ và số liệu
- **Theo giới tính:** Biểu đồ tròn phân bổ nam/nữ
- **Theo phòng ban:** Biểu đồ cột so sánh số lượng nhân viên
- **Theo trình độ:** Phân loại theo bằng cấp

## Yêu cầu kỹ thuật

### Dependencies
- Python package: `xlsxwriter` (để xuất Excel)
- Odoo modules: `hr`, `web`, `hr_employee_updation`

### Cài đặt
```bash
pip install xlsxwriter
```

### Quyền truy cập
- Tất cả báo cáo yêu cầu quyền HR User (`hr.group_hr_user`)
- HR Manager có toàn quyền trên tất cả báo cáo

## Thông tin kỹ thuật

### Cấu trúc thư mục
```
my_custom_hr/
├── wizard/                          # Các wizard cho báo cáo
│   ├── hr_employee_cv_report_wizard.py
│   ├── hr_employee_list_report_wizard.py
│   ├── hr_employee_statistics_wizard.py
│   ├── hr_employee_history_report_wizard.py
│   └── hr_labor_report_wizard.py
├── report/                          # Report models và templates
│   ├── hr_employee_cv_report.py
│   ├── hr_employee_list_report.py
│   ├── hr_employee_statistics_report.py
│   ├── hr_employee_history_report.py
│   ├── hr_labor_report.py
│   ├── hr_employee_cv_templates.xml
│   └── hr_other_report_templates.xml
└── views/                           # View definitions
    ├── hr_report_wizard_views.xml
    └── hr_dashboard_views.xml
```

### Models

**Wizard Models:**
- `hr.employee.cv.report.wizard` - Lý lịch nhân viên
- `hr.employee.list.report.wizard` - Danh sách nhân viên
- `hr.employee.statistics.wizard` - Thống kê nhân sự
- `hr.employee.history.report.wizard` - Lịch sử nhân viên
- `hr.labor.report.wizard` - Báo cáo lao động

**Report Models:**
- `report.my_custom_hr.report_employee_cv_horizontal`
- `report.my_custom_hr.report_employee_cv_2c98`
- `report.my_custom_hr.report_employee_list_detailed`
- `report.my_custom_hr.report_employee_list_summary`
- `report.my_custom_hr.report_employee_statistics`
- `report.my_custom_hr.report_employee_history`
- `report.my_custom_hr.report_labor`

## Lưu ý

1. **Mẫu 2C-98:** Đảm bảo nhập đầy đủ thông tin nhân viên theo quy định
2. **Excel Export:** File Excel được tạo tự động với định dạng chuẩn, có thể mở bằng Microsoft Excel hoặc LibreOffice
3. **PDF Report:** Sử dụng template QWeb của Odoo, hỗ trợ in trực tiếp
4. **Performance:** Với số lượng nhân viên lớn (>1000), khuyến nghị sử dụng filter theo phòng ban

## Hỗ trợ

Liên hệ: DUCPC
Email: [your-email]
Version: 18.0.1.0.0


-- danh sách nhân viên thiếu: 
+ Xem, trích xuất, in lý lịch trích ngang theo tuỳ chọn từng CBCNV, người lao động (có thể export ra excel).
+ Xem, trích xuất, in danh sách chi tiết toàn bộ CBCNV toàn Công ty, danh sách chi tiết CBCNV từng phòng ban, Trung tâm, Chi nhánh đang làm việc/ đã nghỉ việc theo từng mốc thời gian tuỳ chọn.
+ Xem, in danh sách tổng hợp nhân sự theo từng đơn vị phòng ban, Trung tâm, Chi nhánh theo từng mốc thời gian tuỳ chọn.
+ Xem, trích xuất, in danh sách thống kê nhân sự theo thời gian làm việc chính thức (tính số tháng, số năm làm việc từng người).
+ Xem, in lý lịch trích ngang CBCNV, người lao động theo từng đơn vị
+ Xem, in lý lịch CBCNV, người lao động theo quy định mẫu 2c-98.
+ Xem, trích xuất, in danh sách thống kê chi tiết theo nguyên quán, nơi sinh, nơi thường trú, tôn giáo, v.v… theo tuỳ chọn tương ứng mốc thời gian tìm kiếm.
+ Báo cáo lịch sử nhân viên: Liệt kê tất cả dữ liệu thông tin liên quan đến một nhân viên từ ngày vào làm việc.
+ Xem, trích lọc, báo cáo lao động định kỳ và lao động bình quân theo mẫu Sở LĐTBXH.
+ Dashboard tổng hợp báo cáo về tình hình nhân sự (tổng thể tình hình nhân sự, giới tính, độ tuổi, trình độ, …)
Các thông tin nhập liệu phải cập nhật đầy đủ theo quy định về kê khai Lý lịch cán bộ nhân viên theo mẫu 2c – 98.