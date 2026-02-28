# Tóm tắt Module BHXH Report

## Thông tin chung
- **Tên module**: XXBRC BHXH Report
- **Version**: 1.1.0
- **Ngày cập nhật**: 10/02/2025
- **Odoo version**: 18.0
- **Font**: Calibri 10pt

## Cấu trúc báo cáo

### Header
```
[Tên công ty]                    CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM
[Địa chỉ]                        Độc lập - Tự do - Hạnh phúc

BẢNG CHI TIẾT TRÍCH NỘP BHXH, BHYT, BHTN THÁNG XX NĂM YYYY
         CỦA CB CNV - CHI NHÁNH [TÊN CÔNG TY]
```

### Cột (24 cột: A-X)

#### Thông tin cơ bản (8 cột)
1. **TT**: Số thứ tự
2. **Họ và Tên**: Tên nhân viên
3. **Số sổ BHXH**: Mã số bảo hiểm xã hội
4. **Nữ (X)**: Đánh dấu X nếu là nữ
5. **Ngày Sinh**: dd/mm/yyyy
6. **Từ tháng năm**: MM/YYYY
7. **Số tháng**: 1
8. **Tiền lương đóng BHXH**: Mức lương cơ bản

#### Bảo hiểm (16 cột)

**BHXH - Bảo hiểm xã hội (3 cột)**
- Người sử dụng LĐ: 17%
- Người lao động: 8%
- Cộng: 25%

**BHYT - Bảo hiểm y tế (3 cột)**
- Người sử dụng LĐ: 3%
- Người lao động: 1.5%
- Cộng: 4.5%

**BHTN - Bảo hiểm thất nghiệp (3 cột)**
- Người sử dụng LĐ: 1%
- Người lao động: 1%
- Cộng: 2%

**BH TNLĐ-BNN - Bảo hiểm tai nạn lao động (3 cột)**
- Người sử dụng LĐ: 0.5%
- Người LĐ thu trên bảng lương: 0%
- Cộng: 0.5%

**TỔNG CỘNG (3 cột)**
- Người sử dụng LĐ: Tổng 4 loại BH công ty đóng (21.5%)
- Người LĐ thu trên bảng lương: Tổng 3 loại BH nhân viên đóng (10.5%)
- Cộng: Tổng tất cả (32%)

#### Ghi chú (1 cột)

## Công thức tính

### Công ty đóng (21.5%)
```
Tổng công ty = BHXH_CTY + BHYT_CTY + BHTN_CTY + BHTNLD
             = (Lương × 17%) + (Lương × 3%) + (Lương × 1%) + (Lương × 0.5%)
             = Lương × 21.5%
```

### Nhân viên đóng (10.5%)
```
Tổng nhân viên = BHXH_NV + BHYT_NV + BHTN_NV
               = (Lương × 8%) + (Lương × 1.5%) + (Lương × 1%)
               = Lương × 10.5%
```

### Tổng cộng (32%)
```
Tổng = Tổng công ty + Tổng nhân viên
     = (Lương × 21.5%) + (Lương × 10.5%)
     = Lương × 32%
```

## Ví dụ tính toán

### Lương: 10,000,000 VNĐ

| Loại BH | Công ty đóng | Nhân viên đóng | Cộng |
|---------|--------------|----------------|------|
| BHXH | 1,700,000 (17%) | 800,000 (8%) | 2,500,000 (25%) |
| BHYT | 300,000 (3%) | 150,000 (1.5%) | 450,000 (4.5%) |
| BHTN | 100,000 (1%) | 100,000 (1%) | 200,000 (2%) |
| BHTNLĐ | 50,000 (0.5%) | 0 (0%) | 50,000 (0.5%) |
| **TỔNG** | **2,150,000** | **1,050,000** | **3,200,000** |

## Màu sắc

| Phần | Màu | Mã màu | Mục đích |
|------|-----|--------|----------|
| Thông tin cơ bản | Xanh nhạt | #B4C7E7 | Phân biệt thông tin NV |
| Bảo hiểm | Vàng nhạt | #FFF2CC | Các cột tính toán BH |
| Phòng ban | Cam nhạt | #F4B084 | Tiêu đề phòng ban |
| Tổng cộng | Xanh dương nhạt | #DDEBF7 | Dòng tổng |

## Tính năng

✅ Chọn tháng/năm xuất báo cáo
✅ Chọn công ty
✅ Group theo phòng ban
✅ Tổng cộng từng phòng ban
✅ Tổng cộng toàn công ty
✅ Tên sheet động: "[Công ty] - TXX.YYYY"
✅ Font Calibri chuyên nghiệp
✅ Format số có dấu phẩy: 10,000,000
✅ Format ngày: dd/mm/yyyy

## Menu

**Payroll → Báo cáo BHXH (CN6)**

## Dependencies

- base
- hr
- hr_contract
- om_hr_payroll
- xlsxwriter (built-in)
