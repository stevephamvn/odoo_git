# HR Payroll Report Excel - Professional Edition

Module xuất báo cáo tổng hợp lương sang Excel với thiết kế chuyên nghiệp và nhiều tùy chọn filter.

## 🌟 Tính năng

### Tính năng cơ bản
- ✅ Xuất báo cáo Excel định dạng chuyên nghiệp
- ✅ Filter theo công ty (bắt buộc)
- ✅ Filter theo cấu trúc lương
- ✅ Filter theo kỳ lương (từ ngày - đến ngày)
- ✅ Filter theo trạng thái phiếu lương
- ✅ Filter theo nhân viên cụ thể

### Tính năng nâng cao - Mới! 🎉
- ✨ **Giao diện chuyên nghiệp**: Màu sắc hài hòa, phối màu hiện đại
- 📊 **Biểu đồ thống kê**: Sheet riêng với biểu đồ và phân tích chi tiết
- 🎨 **Màu xen kẽ**: Dòng dữ liệu có màu xen kẽ để dễ đọc
- 🔍 **AutoFilter**: Tự động thêm bộ lọc vào header
- 📑 **Nhóm theo phòng ban**: Dữ liệu được nhóm và tính tổng phụ theo phòng ban
- 💰 **Tổng cộng nổi bật**: Dòng tổng cộng có thiết kế nổi bật
- 🖨️ **Thiết lập in chuyên nghiệp**: Tự động cấu hình để in đẹp
- 📌 **Freeze Panes**: Cố định header và cột đầu tiên khi scroll
- 📈 **Thống kê tổng quan**: Hiển thị số liệu tổng quan ngay trong header
- 🎯 **Icon trực quan**: Sử dụng emoji để tăng tính trực quan

## Cài đặt

### Bước 1: Cài đặt openpyxl

```bash
pip3 install openpyxl --break-system-packages
```

Hoặc:

```bash
sudo apt-get install python3-openpyxl
```

### Bước 2: Copy module

```bash
# Copy module vào addons folder
cp -r xxbrc_hr_payroll_report /path/to/odoo/addons/

# Hoặc thêm vào custom addons path
```

### Bước 3: Restart Odoo

```bash
sudo systemctl restart odoo
```

### Bước 4: Cài đặt module

1. Vào **Apps**
2. Click **Update Apps List**
3. Tìm "HR Payroll Report Excel"
4. Click **Install**

## Sử dụng

### Menu

**Payroll → Báo cáo tổng hợp lương**

### Các bước xuất báo cáo

1. Chọn **Công ty** (bắt buộc)
2. Tùy chọn: Chọn các filter khác
   - Cấu trúc lương
   - Kỳ lương (từ ngày → đến ngày)
   - Trạng thái
   - Nhân viên
3. Xem thống kê (số phiếu lương, số nhân viên)
4. Click **Xuất Excel**
5. File sẽ tự động download

## 🎨 Thiết kế chuyên nghiệp

### Sheet 1: Báo cáo chi tiết

#### 📋 Header Section (Cải tiến mới!)
- **Tiêu đề chính**: Màu xanh navy (#1F4E78), font size 18, in đậm
- **Thông tin tổng quan**: 
  - 🏢 Công ty
  - 📅 Kỳ lương
  - 💼 Cấu trúc lương
  - 📊 Thống kê (Số phiếu lương, Số nhân viên)
- **Metadata**: Ngày xuất, Người xuất với icon trực quan
- **Background**: Màu xanh nhạt (#E7F3FF) cho các ô thông tin

#### 📊 Table Header (Cải tiến!)
- Màu xanh đậm (#2E5C8A) với chữ trắng
- Border dày để tách biệt rõ ràng
- AutoFilter tự động cho tất cả các cột
- Chiều cao 35px cho dễ đọc

#### 📁 Nhóm phòng ban (Mới!)
- Header phòng ban với icon 📁
- Màu nền xanh nhạt (#B4C7E7)
- Font đậm, màu navy (#1F4E78)
- Border dày phía trên để phân cách

#### 📝 Dữ liệu
- **Màu xen kẽ**: Trắng (#FFFFFF) và xám nhạt (#F8F9FA)
- **Font**: Calibri 10pt, tên nhân viên in đậm
- **Căn lề**: Số tiền căn phải, số lượng căn giữa
- **Format số**: Dấu phẩy nghìn cho tiền tệ

#### 📊 Tổng phụ (Subtotal)
- Màu xanh nhạt (#D9E2F3)
- Font đậm, màu navy
- Hiển thị tổng theo từng phòng ban

#### 💰 Tổng cộng (Grand Total - Cải tiến!)
- Màu xanh đậm (#4472C4), chữ trắng
- Font size 12, in đậm
- Icon 💰 để nổi bật
- Border dày
- Chiều cao 30px

### Sheet 2: 📊 Biểu đồ & Thống kê (Mới!)

#### 📈 Tổng quan
- **Summary Cards**: 4 thẻ thống kế chính
  - 👥 Tổng nhân viên
  - 📄 Tổng phiếu lương
  - 💰 Tổng chi phí
  - 💵 Trung bình/người

#### 📊 Bảng phân tích chi tiết
- Cột 1: Hạng mục
- Cột 2: Tổng cộng (VNĐ)
- Cột 3: Tỷ trọng (%)
- Màu xen kẽ cho dễ đọc
- Dòng tổng cộng nổi bật

#### 📈 Biểu đồ cột
- Kiểu: Column chart (cột dọc)
- Hiển thị phân bổ chi phí lương
- Data labels tự động
- Không có gridlines để gọn gàng
- Kích thước tối ưu: 20x12

### 🖨️ Thiết lập in ấn (Mới!)
- **Orientation**: Landscape (ngang)
- **Paper**: A4
- **Fit to page**: Tự động co dãn theo chiều ngang
- **Margins**: 0.5 inch (trái, phải), 0.75 inch (trên, dưới)
- **Header/Footer**: Tên công ty, số trang, ngày tháng
- **Centered**: Căn giữa theo chiều ngang

## Tùy chỉnh

### Thay đổi logic lấy dữ liệu

Sửa method `_get_payslip_data()` trong `wizards/hr_payslip_report_wizard.py`:

```python
def _get_payslip_data(self, payslip):
    # Custom logic here
    data['custom_field'] = payslip.custom_field
    return data
```

### Thay đổi format Excel

Sửa các method trong `wizards/hr_payslip_report_wizard.py`:
- `_create_excel_header()` - Header format
- `_create_excel_table_header()` - Table header format
- `action_generate_report()` - Data rows format

### Thêm cột mới

1. Sửa `_get_payslip_data()` - Thêm data
2. Sửa `_create_excel_table_header()` - Thêm header
3. Sửa `action_generate_report()` - Thêm column output

## Dependencies

- **Odoo 18.0**
- **om_hr_payroll** - OM Payroll module
- **hr_contract** - HR Contract module
- **openpyxl** - Python library cho Excel

## Ví dụ

### Xuất tất cả phiếu lương tháng 11

```
Công ty: CÔNG TY ABC
Từ ngày: 01/11/2025
Đến ngày: 30/11/2025
→ Xuất Excel
```

### Xuất chỉ phiếu đã xác nhận

```
Công ty: CÔNG TY ABC
Trạng thái: Đã xác nhận
→ Xuất Excel
```

### Xuất theo cấu trúc lương

```
Công ty: CÔNG TY ABC
Cấu trúc lương: Lương Nhân viên Chính thức
→ Xuất Excel
```

## 🎨 Bảng màu chuyên nghiệp

Module sử dụng bảng màu hiện đại, chuyên nghiệp:

| Màu | Mã màu | Sử dụng cho |
|-----|--------|-------------|
| Navy Blue | #1F4E78 | Tiêu đề chính, text quan trọng |
| Blue | #2E5C8A | Table header |
| Royal Blue | #4472C4 | Grand total background |
| Light Blue | #B4C7E7 | Department group header |
| Pale Blue | #D9E2F3 | Subtotal background |
| Sky Blue | #E7F3FF | Info boxes background |
| White | #FFFFFF | Dòng lẻ |
| Light Gray | #F8F9FA | Dòng chẵn |
| Medium Gray | #666666 | Text phụ |

## 📝 Changelog

### Version 2.0 (Tối ưu chuyên nghiệp)

**Cải tiến giao diện:**
- ✨ Redesign hoàn toàn header với màu sắc chuyên nghiệp
- 🎨 Thêm màu xen kẽ cho dòng dữ liệu
- 📁 Icon trực quan cho các section
- 💰 Grand total nổi bật với màu xanh đậm
- 🎯 Tên nhân viên được in đậm

**Tính năng mới:**
- 📊 Sheet biểu đồ & thống kê hoàn toàn mới
- 📈 Summary cards với 4 chỉ số chính
- 📉 Biểu đồ cột với data labels
- 📊 Bảng phân tích tỷ trọng chi phí
- 🔍 AutoFilter tự động
- 🖨️ Thiết lập in ấn chuyên nghiệp
- 📌 Freeze panes tại vị trí tối ưu

**Cải thiện UX:**
- Chiều cao dòng được tối ưu
- Border rõ ràng hơn
- Căn lề chính xác
- Format số chuẩn Việt Nam
- Font size phù hợp cho từng loại dữ liệu

### Version 1.0 (Ban đầu)
- Xuất báo cáo Excel cơ bản
- Filter theo các tiêu chí
- Tổng cộng đơn giản

## 📸 Screenshots

**Header Section:**
- Tiêu đề nổi bật với màu navy blue
- Thông tin tổng quan với icon
- Thống kê số lượng

**Data Table:**
- Màu xen kẽ dễ đọc
- Nhóm theo phòng ban
- Tổng phụ và tổng cộng rõ ràng

**Chart Sheet:**
- Summary cards với số liệu tổng quan
- Bảng phân tích chi tiết
- Biểu đồ cột trực quan

## Troubleshooting

### Lỗi: openpyxl not found

```bash
pip3 install openpyxl --break-system-packages
```

### Lỗi: Không có dữ liệu

Kiểm tra:
- Có phiếu lương trong hệ thống không?
- Filter có đúng không?
- Phiếu lương có thuộc công ty đã chọn không?

### File không download

- Check browser popup blocker
- Check Odoo logs
- Check file permissions

## License

LGPL-3

## Author

Your Company

## Version

18.0.1.0.0

## Support

For support, please contact: support@yourcompany.com
