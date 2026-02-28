# MODULE: hr_subscription_price - Đơn giá trợ cấp thuê bao

## 🎯 MỤC ĐÍCH:

Quản lý bảng đơn giá trợ cấp thuê bao theo:
- Công ty
- Thời gian hiệu lực (từ ngày → đến ngày)
- Nhiều mức giá theo tỷ lệ % số hộ

---

## 📊 CẤU TRÚC BẢNG GIÁ:

### Header (Tiêu đề):
- Tên bảng giá
- Công ty
- Thời gian hiệu lực
- Kích hoạt

### Lines (Chi tiết):
| Tỷ lệ % số hộ | THC | NET | KTS | Xăng |
|---------------|-----|-----|-----|------|
| 92% | 2.200 | 1.300 | 500 | 300 |
| 93% | 2.500 | 1.400 | 550 | 500 |
| 95% | 2.800 | 1.600 | 700 | 600 |
| 97% | 3.100 | 1.800 | 800 | 800 |
| 99% | 3.400 | 1.900 | 1.000 | 1.000 |
| 101% | 3.500 | 2.000 | 1.100 | 1.100 |

---

## 🎨 GIAO DIỆN:

### Form view:
```
┌─────────────────────────────────────────────┐
│ Tên bảng giá: Bảng giá Q1 2025              │
│ Công ty: [...]                              │
│ Kích hoạt: ☑                                │
│                                              │
│ ⏰ Thời gian hiệu lực:                      │
│    Từ ngày: [01/01/2025] → [31/03/2025]   │
└─────────────────────────────────────────────┘

┌─────────────────────────────────────────────┐
│ 📋 BẢNG ĐỚN GIÁ                             │
│ ┌───────────────────────────────────────┐   │
│ │ % │ THC │ NET │ KTS │ Xăng │         │   │
│ ├───────────────────────────────────────┤   │
│ │92%│2.200│1.300│ 500 │  300 │         │   │
│ │93%│2.500│1.400│ 550 │  500 │         │   │
│ │...│ ... │ ... │ ... │  ... │         │   │
│ └───────────────────────────────────────┘   │
│ (Editable tree - nhập trực tiếp)           │
└─────────────────────────────────────────────┘
```

---

## 🔒 VALIDATIONS:

✅ `date_from` ≤ `date_to`  
✅ Không overlap với bảng giá khác  
✅ Tỷ lệ % unique trong mỗi bảng  
✅ Tỷ lệ % từ 0-200%  
✅ Tất cả số tiền ≥ 0

---

## 🎨 FEATURES:

### ✅ Editable Tree
Nhập liệu trực tiếp trong bảng (editable="bottom")

### ✅ Color Coding
- Màu xanh: % < 95
- Màu vàng: 95% ≤ % < 99
- Màu đỏ: % ≥ 99

### ✅ Filters
- Đang áp dụng
- Sắp áp dụng
- Đã hết hạn

---

## 📂 CẤU TRÚC MODULE:

```
hr_subscription_price/
├── __manifest__.py
├── __init__.py
├── models/
│   ├── __init__.py
│   └── subscription_price.py (2 models: header + line)
├── views/
│   └── subscription_price_views.xml
└── security/
    └── ir.model.access.csv
```

---

## 🚀 CÀI ĐẶT:

```bash
# Copy module
cp -r hr_subscription_price /path/to/odoo/addons/

# Restart Odoo
sudo systemctl restart odoo

# Install module
odoo-bin -i hr_subscription_price -d your_database
```

---

## 💡 CÁCH SỬ DỤNG:

### Tạo bảng giá mới:
1. Vào menu: **Bảng lương → Đơn giá trợ cấp thuê bao**
2. Click **Tạo mới**
3. Nhập tên, chọn công ty, thời gian
4. Tab **Bảng đơn giá**: thêm từng dòng với %

### Nhập dữ liệu nhanh:
- Click vào ô trống → nhập trực tiếp
- Tab để chuyển ô
- Enter để thêm dòng mới

---

## 📊 VÍ DỤ DỮ LIỆU:

```python
# Bảng giá Q1 2025
Name: "Bảng giá Q1 2025"
From: 01/01/2025
To: 31/03/2025

Lines:
92%  -> THC: 2,200 | NET: 1,300 | KTS: 500  | Xăng: 300
93%  -> THC: 2,500 | NET: 1,400 | KTS: 550  | Xăng: 500
95%  -> THC: 2,800 | NET: 1,600 | KTS: 700  | Xăng: 600
97%  -> THC: 3,100 | NET: 1,800 | KTS: 800  | Xăng: 800
99%  -> THC: 3,400 | NET: 1,900 | KTS: 1,000| Xăng: 1,000
101% -> THC: 3,500 | NET: 2,000 | KTS: 1,100| Xăng: 1,100
```

---

## ✅ CHECKLIST:

- [x] 2 Models: header + line (one2many)
- [x] Editable tree view
- [x] Validations đầy đủ
- [x] Color coding theo %
- [x] Filters hữu ích
- [x] Menu trong Bảng lương
- [x] Security access

---

**Version:** 1.0  
**Author:** Linh Hoang Kim  
**Date:** 02/11/2025  
**Status:** ✅ Ready to use