# Hướng dẫn nhanh - Báo cáo BHXH

## 🚀 Cài đặt

### Bước 1: Upgrade module
```
Apps → Tìm "XXBRC BHXH Report" → Upgrade
```

### Bước 2: Restart Odoo (nếu cần)
```
Restart Odoo server để cập nhật font và cấu trúc mới
```

## 📊 Xuất báo cáo

### 1. Vào menu
```
Payroll → Báo cáo BHXH (CN6)
```

### 2. Điền thông tin
- **Tháng**: Chọn tháng (1-12)
- **Năm**: Chọn năm (2020-2030)
- **Công ty**: Chọn công ty cần xuất báo cáo

### 3. Xuất Excel
Nhấn nút **"Xuất Excel"**

## 📄 Kết quả

### Tên file
```
BaoCaoBHXH_TXX_YYYY.xlsx
Ví dụ: BaoCaoBHXH_T10_2025.xlsx
```

### Tên Sheet
```
[Tên công ty] - TXX.YYYY
Ví dụ: Chi nhánh 6 - T10.2025
```

## 🎨 Giao diện mới

### Font
- **Calibri 10pt** - Chuyên nghiệp, hiện đại

### Màu sắc
- 🔵 **Xanh nhạt**: Thông tin cơ bản (TT, Họ tên, Ngày sinh...)
- 🟡 **Vàng nhạt**: Các cột bảo hiểm (BHXH, BHYT, BHTN, Tổng cộng)
- 🟠 **Cam nhạt**: Tên phòng ban
- 🔵 **Xanh dương nhạt**: Dòng tổng cộng

### Cấu trúc mới

#### BH TNLĐ-BNN (3 cột)
| Người sử dụng LĐ | Người LĐ thu trên bảng lương | Cộng |
|------------------|------------------------------|------|
| 0.5% | 0% | 0.5% |

#### TỔNG CỘNG (3 cột)
| Người sử dụng LĐ | Người LĐ thu trên bảng lương | Cộng |
|------------------|------------------------------|------|
| 21.5% | 10.5% | 32% |

## 🧮 Công thức tính

### Với lương 10,000,000 VNĐ:

**Công ty đóng:**
- BHXH: 1,700,000 (17%)
- BHYT: 300,000 (3%)
- BHTN: 100,000 (1%)
- BHTNLĐ: 50,000 (0.5%)
- **Tổng: 2,150,000 (21.5%)**

**Nhân viên đóng:**
- BHXH: 800,000 (8%)
- BHYT: 150,000 (1.5%)
- BHTN: 100,000 (1%)
- **Tổng: 1,050,000 (10.5%)**

**Tổng cộng: 3,200,000 (32%)**

## ⚠️ Khắc phục sự cố

### Không có dữ liệu?

1. **Kiểm tra hợp đồng**
   - Vào: Employees → Contracts
   - Đảm bảo có hợp đồng "Running"
   - Ngày bắt đầu phải trước hoặc trong tháng xuất báo cáo

2. **Kiểm tra nhân viên**
   - Nhân viên phải ở trạng thái "Active"
   - Nhân viên phải thuộc đúng công ty

3. **Xem Log**
   - Check Odoo log để xem thông tin debug
   - Tìm dòng: "=== BHXH Report Debug ==="

### Lỗi font?
- Font Calibri đã có sẵn trên Windows
- Nếu dùng Linux/Mac, có thể tự động fallback sang font khác

## 📝 Lưu ý

- ✅ Báo cáo tự động group theo phòng ban
- ✅ Tự động tính tổng cho từng phòng ban
- ✅ Tự động tính tổng cuối cùng
- ✅ Định dạng số tự động có dấu phẩy
- ✅ Tên sheet tự động theo công ty + tháng
- ✅ Cột giới tính: Nữ = "X", Nam = trống

## 📞 Hỗ trợ

Nếu gặp vấn đề, vui lòng cung cấp:
1. Screenshot lỗi
2. Odoo log (phần BHXH Report Debug)
3. Số lượng nhân viên và hợp đồng
4. Tháng/năm đang xuất báo cáo
