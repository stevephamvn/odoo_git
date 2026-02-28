# 🔄 Hướng dẫn Nâng cấp Module

## 📋 Checklist trước khi nâng cấp

- [ ] Backup database
- [ ] Test trên môi trường dev trước
- [ ] Đọc changelog để hiểu thay đổi
- [ ] Thông báo users về downtime (nếu có)

## 🚀 Các bước nâng cấp

### Bước 1: Backup Database
```bash
# Backup PostgreSQL
pg_dump -U odoo -d your_database > backup_$(date +%Y%m%d_%H%M%S).sql

# Hoặc dùng Odoo backup
# Settings > Database Management > Backup
```

### Bước 2: Backup Module cũ
```bash
cd /path/to/odoo/addons/
cp -r xxbrc_hr_salary_report xxbrc_hr_salary_report.backup
```

### Bước 3: Thay thế files mới
```bash
# Xóa module cũ (giữ backup)
rm -rf xxbrc_hr_salary_report

# Copy module mới
unzip xxbrc_hr_salary_report_enhanced.zip -d /path/to/odoo/addons/
```

### Bước 4: Restart Odoo
```bash
# Ubuntu/Debian
sudo systemctl restart odoo

# Manual
./odoo-bin -c /etc/odoo.conf
```

### Bước 5: Upgrade Module
```bash
# Command line (recommended)
./odoo-bin -u xxbrc_hr_salary_report -d your_database --stop-after-init

# Hoặc qua UI
# Apps > Báo cáo Lương Tổng hợp > Upgrade
```

### Bước 6: Clear Cache
```bash
# Browser cache
Ctrl+Shift+R (Chrome/Firefox)

# Odoo assets
./odoo-bin --dev=all -d your_database

# Or regenerate assets
Settings > Technical > User Interface > Assets Bundles > Regenerate
```

### Bước 7: Verify
```bash
# Check SQL View exists
psql -U odoo -d your_database -c "\dv salary_report_line"

# Check data
psql -U odoo -d your_database -c "SELECT COUNT(*) FROM salary_report_line;"
```

## 🆕 Các thay đổi chính

### Views
- ✅ **Graph View**: Biểu đồ mới (bar/line/pie)
- ✅ **Kanban View**: Dashboard style cards
- ✅ **Enhanced List**: Icons, colors, avatars
- ✅ **Better Pivot**: Sample data, display quantity

### Search & Filters
- ✅ Thêm filters theo loại lương
- ✅ Filters theo mức lương
- ✅ Quick filters (tháng này, năm nay)
- ✅ Enhanced search domain

### Styling
- ✅ Custom CSS file
- ✅ Animations và transitions
- ✅ Responsive design
- ✅ Print-friendly styles

### Technical
- ✅ Assets bundle trong manifest
- ✅ Better documentation
- ✅ Code comments

## ⚠️ Breaking Changes

**Không có breaking changes** - Module tương thích 100% với dữ liệu cũ

## 🔧 Troubleshooting nâng cấp

### Issue 1: CSS không load
```bash
# Clear assets
rm -rf /var/lib/odoo/.local/share/Odoo/filestore/your_database/assets/

# Regenerate
./odoo-bin --dev=all -u xxbrc_hr_salary_report -d your_database
```

### Issue 2: View bị lỗi
```bash
# Drop và recreate view
psql -U odoo -d your_database
DROP VIEW IF EXISTS salary_report_line CASCADE;
\q

# Update module
./odoo-bin -u xxbrc_hr_salary_report -d your_database
```

### Issue 3: Permission denied
```bash
# Fix ownership
sudo chown -R odoo:odoo /path/to/odoo/addons/xxbrc_hr_salary_report

# Fix permissions
chmod -R 755 /path/to/odoo/addons/xxbrc_hr_salary_report
```

## 🔙 Rollback (nếu cần)

### Bước 1: Stop Odoo
```bash
sudo systemctl stop odoo
```

### Bước 2: Restore module cũ
```bash
cd /path/to/odoo/addons/
rm -rf xxbrc_hr_salary_report
cp -r xxbrc_hr_salary_report.backup xxbrc_hr_salary_report
```

### Bước 3: Restore database (nếu cần)
```bash
# Drop database
dropdb -U odoo your_database

# Restore backup
psql -U odoo -d your_database < backup_YYYYMMDD_HHMMSS.sql
```

### Bước 4: Start Odoo
```bash
sudo systemctl start odoo
```

## 📊 Testing sau nâng cấp

### Test checklist:
- [ ] Mở menu Báo cáo Lương tổng hợp
- [ ] Kiểm tra Graph view hiển thị đúng
- [ ] Kiểm tra Pivot view hoạt động
- [ ] Kiểm tra List view có dữ liệu
- [ ] Kiểm tra Kanban view (mobile)
- [ ] Test filters và search
- [ ] Test group by
- [ ] Export dữ liệu thử
- [ ] Print preview
- [ ] Mobile responsive test

## 📝 Notes

1. **Downtime**: Nâng cấp mất khoảng 2-5 phút
2. **Data**: Không mất dữ liệu, chỉ thay đổi views
3. **Permissions**: Giữ nguyên, không cần cấu hình lại
4. **Training**: Users cần làm quen với views mới

## 🎓 Training Users

### Điểm mới cần hướng dẫn:
1. **Graph View**: Cách chuyển đổi loại biểu đồ
2. **Filters**: Các quick filters mới
3. **Kanban**: Dashboard view trên mobile
4. **Icons**: Ý nghĩa các icons 💼 🔧 🛠️ 💰

## 📞 Support

Nếu gặp vấn đề trong quá trình nâng cấp:
1. Check logs: `/var/log/odoo/odoo-server.log`
2. Enable debug mode: `?debug=1` trong URL
3. Contact: [Author email/support]

---

**Chuẩn bị kỹ, nâng cấp an toàn! 🚀**
