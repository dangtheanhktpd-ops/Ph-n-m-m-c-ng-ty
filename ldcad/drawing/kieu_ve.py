"""Quy cách thể hiện bản vẽ mặt bằng: nét, độ dày nét, ký hiệu, phông và cỡ chữ.

Số đo lấy từ bản vẽ mặt bằng tuyến mẫu của Điện lực (PDF anh gửi 28/11/2026),
scan 300 dpi, quy về khổ A3. Sai số đo ~ ±0,1 mm (chữ), ±0,05 mm (nét).
Khi có file DWG/DXF gốc của Điện lực thì chỉnh lại tại đây – mọi phần vẽ đều
đọc từ file này.

Đơn vị: mm trên giấy in. Phần vẽ trong Model nhân với (tỷ lệ / 1000) để ra mét.

Tiêu chuẩn tham chiếu (tra 28/11/2026, CHƯA xác minh hiệu lực hiện hành):
- TCVN 8-20:2002 (≡ ISO 128-20:1996) Quy ước cơ bản về nét vẽ – ban hành theo
  QĐ 21/2002/QĐ-BKHCN; ISO 128-20:1996 đã bị ISO rút bỏ. [cần xác minh hiệu lực]
- TCVN 8-21:2005 Nét vẽ trên hệ thống CAD. [cần xác minh hiệu lực]
- TCVN 7284-0:2003 (≡ ISO 3098-0:1997) Chữ viết trên tài liệu kỹ thuật. [cần xác minh hiệu lực]
Ưu tiên quy cách của bản vẽ mẫu Điện lực; tiêu chuẩn chỉ dùng khi bản mẫu không thể hiện.
"""

# ---- Phông chữ (tên kiểu chữ trong DXF -> file font) ----
KIEU_CHU = {
    "VN_ARIAL": "arial.ttf",
    "VN_ARIAL_DAM": "arialbd.ttf",
    "VN_TIMES": "times.ttf",
    "VN_TIMES_DAM": "timesbd.ttf",
}

# ---- Cỡ chữ (mm, chiều cao chữ in hoa) ----
CHU = {
    "so_hieu_cot": ("VN_ARIAL_DAM", 2.3),   # "2.14", phân số "2.4/1.3"
    "khoang_cot": ("VN_ARIAL", 2.0),        # "37", "50"
    "ghi_chu_tieu_de": ("VN_ARIAL_DAM", 1.8),
    "ghi_chu": ("VN_ARIAL", 1.8),
    "kt_don_vi_1": ("VN_ARIAL", 2.4),       # TỔNG CÔNG TY ...
    "kt_don_vi_2": ("VN_ARIAL_DAM", 2.4),   # CÔNG TY ĐIỆN LỰC ...
    "kt_cong_trinh": ("VN_TIMES_DAM", 2.0),
    "kt_ten_ban_ve": ("VN_TIMES_DAM", 2.4),
    "kt_chuc_danh": ("VN_ARIAL", 2.3),
    "kt_ho_ten": ("VN_TIMES", 2.3),
    "kt_o_nho": ("VN_ARIAL", 2.3),          # Tỷ lệ / Thời gian / BVS
}

# ---- Nét đường dây theo trạng thái khoảng cột ----
# (layer, kiểu nét, độ dày nét mm, màu ACI)
# "Nét hiện" = nét liền; "nét ẩn" = nét đứt DZ_NET_AN.
NET_DAY = {
    "Hiện có": ("DZ_DAY_HIEN_CO", "CONTINUOUS", 0.35, 7),
    "Sửa chữa": ("DZ_DAY_SUA_CHUA", "DZ_NET_AN", 0.50, 7),
    # Bản mẫu không có đường dây xây mới; dùng nét liền đậm 0.50 [cần xác minh theo quy định Điện lực]
    "Xây mới": ("DZ_DAY_XAY_MOI", "CONTINUOUS", 0.50, 1),
}
# Nét ẩn đo trên bản mẫu: gạch 4,3 mm – hở 3,0 mm (in ra giấy)
NET_AN = ("DZ_NET_AN", [7.3, 4.3, -3.0], "Nét ẩn (đường dây sửa chữa) __ __ __")

# ---- Ký hiệu cột (mm) ----
KICH_THUOC_COT = 2.0          # đường kính ● ○ / cạnh ■
NET_COT_MOI = 0.25            # nét vòng tròn cột xây mới
# Loại cột bắt đầu bằng các tiền tố này (sau khi bỏ số lượng, vd "2H7.5") -> ký hiệu vuông ■.
# Còn lại (LT = ly tâm) -> tròn ●.  [cần xác minh quy ước ký hiệu cột vuông]
TIEN_TO_COT_VUONG = ("H", "T")

# ---- Khoảng cách đặt chữ (mm) ----
CACH_CHU_COT = 1.5            # từ tâm cột tới số hiệu cột
CACH_CHU_KC = 1.2             # từ đường dây tới chữ khoảng cột


def la_cot_vuong(loai_cot: str) -> bool:
    s = loai_cot.strip().upper().lstrip("0123456789")
    return bool(s) and not s.startswith("LT") and s.startswith(TIEN_TO_COT_VUONG)


def rong_chu(text: str, h: float, dam: bool = False) -> float:
    """Ước lượng bề rộng chuỗi (Arial) để căn phân số / tránh đè chữ."""
    hep = set(".,:;/|!il'()-")
    em = h / 0.716                      # chiều cao chữ hoa Arial = 0,716 em
    w = sum((0.28 if c in hep else 0.556) for c in text) * em
    return w * (1.05 if dam else 1.0)
