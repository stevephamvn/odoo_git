# 📊 Báo cáo Lương Tổng hợp - Odoo 18

## 🎯 Tổng quan

Module này cung cấp báo cáo tổng hợp lương từ 3 nguồn:
- 💼 **Lương Thuê Bao** (Subscription Salary)
- 🔧 **Lương Lắp Đặt** (Installation Salary)  
- 🛠️ **Lương Bảo Trì** (Maintenance Salary)

## ✨ Tính năng Mới (Phiên bản cải tiến)

### 📈 Biểu đồ (Graph View)
- **Bar Chart**: Biểu đồ cột xếp chồng theo tháng/năm
- **Line Chart**: Biểu đồ đường theo xu hướng (có thể chuyển đổi)
- **Pie Chart**: Biểu đồ tròn theo tỷ lệ (có thể chuyển đổi)
- Hỗ trợ drill-down để xem chi tiết

### 📊 Pivot View (Cải tiến)
- Phân tích đa chiều theo nhân viên, thời gian
- Display quantity enabled
- Sample data mode cho testing

### 📱 Kanban View (Dashboard Style)
- Card design chuyên nghiệp với badges màu sắc
- Hiển thị tối ưu trên mobile
- Hover effects và animations

### 📝 List View (Cải tiến)
- Avatar nhân viên với widget `many2one_avatar_employee`
- Icons cho từng loại lương (💼 🔧 🛠️ 💰)
- Màu sắc theo giá trị:
  - `decoration-info`: Lương Thuê Bao
  - `decoration-warning`: Lương Lắp Đặt
  - `decoration-primary`: Lương Bảo Trì
  - `decoration-success`: Tổng lương
- Optional columns với show/hide
- Sum totals trong footer

### 🔍 Search View (Nâng cao)
- **Filters theo thời gian**:
  - 🗓️ Tháng này
  - 📅 Năm nay
  - 📆 Năm trước

- **Filters theo loại lương**:
  - 💼 Có Lương Thuê Bao
  - 🔧 Có Lương Lắp Đặt
  - 🛠️ Có Lương Bảo Trì
  - 💰 Tổng Lương > 5 triệu
  - ⚠️ Chưa có lương

- **Group By**: Nhân viên, Công ty, Năm, Tháng

### 🎨 UI/UX Enhancements
- Custom CSS với animations
- Gradient backgrounds cho headers
- Hover effects và transitions
- Responsive design cho mobile
- Print-friendly styles

## 📦 Cài đặt

### Prerequisites
```bash
# Module dependencies
- om_hr_payroll
- xxbrc_hr_employee_extend
- xxbrc_hr_subscription_salary
- xxbrc_hr_installation_salary
- xxbrc_hr_maintenance_salary
```

### Bước cài đặt

1. **Copy module vào addons path**
```bash
cp -r xxbrc_hr_salary_report /path/to/odoo/addons/
```

2. **Restart Odoo server**
```bash
sudo service odoo restart
# hoặc
./odoo-bin -u xxbrc_hr_salary_report -d your_database
```

3. **Update Apps List**
- Vào Settings > Apps
- Click "Update Apps List"

4. **Install Module**
- Search "Báo cáo Lương Tổng hợp"
- Click "Install"

5. **Upgrade Module (nếu đã cài)**
```bash
./odoo-bin -u xxbrc_hr_salary_report -d your_database
```

## 🚀 Sử dụng

### Truy cập báo cáo
**Menu**: Payroll > 📊 Báo cáo Lương tổng hợp

### Các View modes
1. **Graph** (Default) - Xem biểu đồ trực quan
2. **Pivot** - Phân tích đa chiều
3. **List** - Xem danh sách chi tiết
4. **Kanban** - Dashboard cards

### Tips & Tricks

#### 1. Xem theo tháng/năm cụ thể
```
Search > Filters > 🗓️ Tháng này / 📅 Năm nay
```

#### 2. Phân tích theo nhân viên
```
Search > Group By > Nhân viên
```

#### 3. Lọc lương cao
```
Search > Filters > 💰 Tổng Lương > 5 triệu
```

#### 4. Export dữ liệu
```
List View > Select rows > Action > Export
```

#### 5. Chuyển đổi loại biểu đồ
```
Graph View > Chart Type (Bar/Line/Pie)
```

## 🏗️ Kiến trúc Kỹ thuật

### SQL View Pattern
```python
_auto = False  # Virtual model, no table creation
```

### Query Logic
```sql
-- UNION ALL từ 3 bảng lương
-- GROUP BY employee_id, month, year, company_id
-- Chỉ lấy state = 'confirmed'
```

### Performance Optimization
- ✅ `UNION ALL` thay vì `UNION` (faster)
- ✅ `CAST(year AS integer)` cho data consistency
- ✅ `row_number() OVER()` cho unique ID
- ✅ Index trên các bảng nguồn (recommended)

## 📊 Data Flow

```
subscription_salary_sheet (confirmed)
         ↓
subscription_salary_line
         ↓
         ↓ UNION ALL
         ↓
installation_salary_sheet (confirmed)
         ↓
installation_salary_line
         ↓
         ↓ UNION ALL
         ↓
maintenance_salary_sheet (confirmed)
         ↓
maintenance_salary_line
         ↓
         ↓ GROUP BY
         ↓
    SQL VIEW
         ↓
  salary_report_line (Virtual Model)
```

## 🎨 Customization

### Thay đổi màu sắc
Edit `/static/src/css/salary_report.css`:
```css
.o_pivot th {
    background: linear-gradient(135deg, #YOUR_COLOR_1 0%, #YOUR_COLOR_2 100%) !important;
}
```

### Thêm field mới
1. Update model: `/models/salary_report.py`
2. Update SQL VIEW trong `init()`
3. Update views: `/views/salary_report_views.xml`

### Thêm filter mới
Edit search view trong `/views/salary_report_views.xml`:
```xml
<filter string="Your Filter" name="your_filter" 
        domain="[('field', 'operator', value)]"/>
```

## 🐛 Troubleshooting

### Issue: View không tạo được
**Solution**: 
```bash
# Drop view manually
psql your_database -c "DROP VIEW IF EXISTS salary_report_line;"
# Update module
./odoo-bin -u xxbrc_hr_salary_report -d your_database
```

### Issue: Không thấy dữ liệu
**Check**:
- Bảng lương nguồn ở state = 'confirmed'?
- Data có tồn tại trong các bảng nguồn?
- SQL View đã được tạo? Check trong `pg_views`

### Issue: CSS không load
**Solution**:
```bash
# Clear browser cache
# Restart Odoo with --dev=all
./odoo-bin --dev=all -d your_database
# Update assets
./odoo-bin --update=xxbrc_hr_salary_report -d your_database
```

## 📚 Best Practices

1. **Always backup** database trước khi upgrade
2. **Test** trên dev environment trước
3. **Index** các field JOIN (employee_id, sheet_id)
4. **Monitor** performance nếu data > 100k rows
5. **Regular** vacuum & analyze PostgreSQL

## 🔒 Security

- Read-only access cho `base.group_user`
- No create/write/delete permissions
- Multi-company rules áp dụng tự động

## 📝 Changelog

### Version 18.0.1.0.0 (Enhanced)
- ✨ Added Graph view with multiple chart types
- ✨ Added Kanban view (dashboard style)
- 🎨 Enhanced UI with custom CSS
- 🔍 Improved search filters
- 📱 Mobile responsive design
- 🎯 Better UX with icons and colors
- 📊 Sample data mode for testing
- ⚡ Performance optimizations

### Version 18.0.1.0.0 (Original)
- Initial release
- Basic Pivot and List views
- SQL View implementation

## 👨‍💻 Development

### Structure
```
xxbrc_hr_salary_report/
├── __init__.py
├── __manifest__.py
├── models/
│   ├── __init__.py
│   └── salary_report.py
├── views/
│   └── salary_report_views.xml
├── security/
│   └── ir.model.access.csv
├── static/
│   └── src/
│       └── css/
│           └── salary_report.css
└── README.md
```

### Testing
```bash
# Run tests
./odoo-bin -u xxbrc_hr_salary_report -d test_db --test-enable

# Check SQL View
psql your_db -c "SELECT * FROM salary_report_line LIMIT 5;"
```

## 📞 Support

- **Author**: Linh Hoang Kim
- **Version**: 18.0.1.0.0
- **License**: LGPL-3

## 🙏 Credits

- Based on Odoo Community Framework
- Icons: Emoji Unicode Standard
- CSS Framework: Bootstrap 5 (Odoo native)

---

**Made with ❤️ for better HR reporting**
