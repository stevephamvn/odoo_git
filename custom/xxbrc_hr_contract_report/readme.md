# Module Báo cáo Hợp đồng Lao động (xxbrc_hr_contract_report)

## Mô tả
Module này dùng để in các hợp đồng lao động theo mẫu Word (.docx)

## Cài đặt

1. Cài thư viện Python:
```bash
pip install python-docx
```

2. Cài module trong Odoo

## Sử dụng

1. Vào form hợp đồng của nhân viên
2. Nhấn nút **"In hợp đồng"** trên header
3. File Word sẽ được tải xuống tự động

---

## 📋 DANH SÁCH CÁC PLACEHOLDER CHO TEMPLATE DOCX

Đặt file template Word của bạn tại:
```
static/src/template/Mẫu in hợp đồng lao động phòng ban.docx
```

### 🧑 THÔNG TIN NHÂN VIÊN (BÊN B)

| Placeholder | Mô tả |
|-------------|-------|
| `{{HO_TEN}}` | Họ và tên đầy đủ |
| `{{NGAY_SINH}}` | Ngày sinh (dd/mm/yyyy) |
| `{{NGAY_SINH_NGAY}}` | Ngày sinh (chỉ ngày) |
| `{{NGAY_SINH_THANG}}` | Ngày sinh (chỉ tháng) |
| `{{NGAY_SINH_NAM}}` | Ngày sinh (chỉ năm) |
| `{{NOI_SINH}}` | Nơi sinh |
| `{{DIA_CHI_THUONG_TRU}}` | Địa chỉ thường trú đầy đủ |
| `{{DIA_CHI_DUONG}}` | Địa chỉ - Đường |
| `{{DIA_CHI_THANH_PHO}}` | Địa chỉ - Thành phố |
| `{{DIA_CHI_TINH}}` | Địa chỉ - Tỉnh |

### 🪪 CCCD/CMND

| Placeholder | Mô tả |
|-------------|-------|
| `{{CCCD}}` hoặc `{{SO_CCCD}}` | Số CCCD |
| `{{NOI_CAP_CCCD}}` | Nơi cấp CCCD |
| `{{NGAY_CAP_CCCD}}` | Ngày cấp (dd/mm/yyyy) |
| `{{NGAY_CAP_CCCD_NGAY}}` | Ngày cấp (chỉ ngày) |
| `{{NGAY_CAP_CCCD_THANG}}` | Ngày cấp (chỉ tháng) |
| `{{NGAY_CAP_CCCD_NAM}}` | Ngày cấp (chỉ năm) |

### 👤 THÔNG TIN KHÁC

| Placeholder | Mô tả |
|-------------|-------|
| `{{GIOI_TINH}}` | Giới tính |
| `{{QUOC_TICH}}` | Quốc tịch |
| `{{DAN_TOC}}` | Dân tộc |
| `{{DIEN_THOAI}}` | Số điện thoại |
| `{{EMAIL}}` | Email |
| `{{MA_NHAN_VIEN}}` | Mã nhân viên |

### 📄 HỢP ĐỒNG

| Placeholder | Mô tả |
|-------------|-------|
| `{{SO_HOP_DONG}}` | Số hợp đồng |
| `{{LOAI_HOP_DONG}}` | Loại hợp đồng |
| `{{TU_NGAY}}` | Ngày bắt đầu (dd/mm/yyyy) |
| `{{TU_NGAY_NGAY}}` | Ngày bắt đầu - ngày |
| `{{TU_NGAY_THANG}}` | Ngày bắt đầu - tháng |
| `{{TU_NGAY_NAM}}` | Ngày bắt đầu - năm |
| `{{DEN_NGAY}}` | Ngày kết thúc (dd/mm/yyyy) |
| `{{DEN_NGAY_NGAY}}` | Ngày kết thúc - ngày |
| `{{DEN_NGAY_THANG}}` | Ngày kết thúc - tháng |
| `{{DEN_NGAY_NAM}}` | Ngày kết thúc - năm |
| `{{NGAY_HET_THU_VIEC}}` | Ngày hết thử việc |

### ✍️ NGÀY KÝ

| Placeholder | Mô tả |
|-------------|-------|
| `{{NGAY_KY}}` | Ngày ký (dd/mm/yyyy) |
| `{{NGAY_KY_NGAY}}` | Ngày ký - ngày |
| `{{NGAY_KY_THANG}}` | Ngày ký - tháng |
| `{{NGAY_KY_NAM}}` | Ngày ký - năm |

### 💼 CÔNG VIỆC

| Placeholder | Mô tả |
|-------------|-------|
| `{{CHUC_VU}}` | Chức vụ |
| `{{PHONG_BAN}}` | Phòng ban |
| `{{CONG_TY}}` | Công ty |
| `{{DIA_DIEM_LAM_VIEC}}` | Địa điểm làm việc |

### 💰 LƯƠNG

| Placeholder | Mô tả |
|-------------|-------|
| `{{MUC_LUONG}}` | Mức lương cơ bản |
| `{{LUONG_HIEN_HUONG}}` | Lương hiện hưởng |
| `{{LUONG_KHOAN}}` | Lương khoán |
| `{{LUONG_TTV}}` | Lương TTV |
| `{{HE_SO_K}}` | Hệ số K |
| `{{BAC_LUONG}}` | Bậc lương |
| `{{LUONG_BANG_CHU}}` | Lương bằng chữ |

### 🏢 CÔNG TY (BÊN A)

| Placeholder | Mô tả |
|-------------|-------|
| `{{TEN_CONG_TY}}` | Tên công ty |
| `{{DIA_CHI_CONG_TY}}` | Địa chỉ công ty |
| `{{DIEN_THOAI_CONG_TY}}` | Điện thoại công ty |
| `{{EMAIL_CONG_TY}}` | Email công ty |
| `{{MA_SO_THUE}}` | Mã số thuế |
| `{{NGUOI_DAI_DIEN}}` | Người đại diện |

---

## Cấu trúc thư mục

```
xxbrc_hr_contract_report/
├── __init__.py
├── __manifest__.py
├── models/
│   ├── __init__.py
│   └── hr_contract_inherit.py
├── views/
│   └── hr_contract_report_views.xml
├── static/
│   └── src/
│       └── template/
│           └── Mẫu in hợp đồng lao động phòng ban.docx  <-- Đặt file mẫu ở đây
└── readme.md
```

## Dependencies
- `hr`
- `hr_contract`
- `xxbrc_hr_contract`
- `python-docx` (Python library)