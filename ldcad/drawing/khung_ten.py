"""Khung bản vẽ A3 + khung tên, dựng theo mẫu bản vẽ mặt bằng của Điện lực
(mẫu PDF anh gửi, các trang mặt bằng tuyến).

Kích thước đo từ bản scan nên có sai số vài mm -> khi có file DXF/DWG gốc
thì chỉnh lại các hằng số bên dưới.

Khung tên là block KHUNG_TEN_A3 có thuộc tính (ATTDEF): trong AutoCAD
bấm đúp vào khung để điền. Ô nào chưa có số liệu thì để trống.
"""
from __future__ import annotations

from ezdxf.enums import TextEntityAlignment as CL

# ---- khổ giấy & lề (mm) ----
KHO = (420.0, 297.0)            # A3 ngang
LE_TRAI, LE_PHAI, LE_TREN, LE_DUOI = 25.0, 10.0, 10.0, 10.0

# ---- khung tên (mm) ----
COT = [30.0, 35.0, 25.0, 30.0, 30.0, 30.0]   # chức danh | họ tên | chữ ký | tỷ lệ | thời gian | BVS
CAO_DAU = 15.0                                 # hàng đơn vị / công trình
CAO_HANG = 7.0
CHUC_DANH = ["Phó giám đốc", "Trưởng phòng", "Kiểm soát", "Thiết kế", "Khảo sát"]
RONG_KT = sum(COT)                             # 180
CAO_KT = CAO_DAU + CAO_HANG * len(CHUC_DANH)   # 50

# ---- ô ghi chú / chú giải (trên khung tên, thẳng cột chữ ký) ----
RONG_GC = sum(COT[2:])                         # 115
CAO_GC = 40.0

# kiểu chữ: tên -> file font
KIEU_CHU = {
    "VN_ARIAL": "arial.ttf",
    "VN_ARIAL_DAM": "arialbd.ttf",
    "VN_TIMES": "times.ttf",
    "VN_TIMES_DAM": "timesbd.ttf",
}
LW_DAY, LW_MANH = 50, 18          # nét khung 0.5 mm, nét trong 0.18 mm


def vung_ve() -> tuple[float, float, float, float]:
    """Khung trong (x0, y0, x1, y1) trên giấy, mm."""
    return LE_TRAI, LE_DUOI, KHO[0] - LE_PHAI, KHO[1] - LE_TREN


def cac_vung_tuyen() -> list[tuple[float, float, float, float]]:
    """Các vùng đặt tuyến không đè khung tên + ghi chú (góc dưới phải):
    (1) phía trên dải khung tên – hợp tuyến nằm ngang;
    (2) bên trái cột khung tên – hợp tuyến nằm dọc."""
    x0, y0, x1, y1 = vung_ve()
    return [
        (x0 + 5, y0 + CAO_KT + CAO_GC + 5, x1 - 5, y1 - 5),
        (x0 + 5, y0 + 5, x1 - RONG_KT - 5, y1 - 5),
    ]


def tao_kieu_chu(doc) -> None:
    for ten, font in KIEU_CHU.items():
        if ten not in doc.styles:
            doc.styles.add(ten, font=font)


def _attdef(blk, tag, pos, h, style, align=CL.MIDDLE_LEFT, mac_dinh="", nhac=""):
    a = blk.add_attdef(tag, insert=pos, text=mac_dinh, height=h,
                       dxfattribs={"style": style, "layer": "0", "prompt": nhac or tag})
    a.set_placement(pos, align=align)
    return a


def _chu(blk, text, pos, h, style, align=CL.MIDDLE_LEFT):
    t = blk.add_text(text, height=h, dxfattribs={"style": style, "layer": "0"})
    t.set_placement(pos, align=align)


def tao_block_khung_ten(doc) -> str:
    """Block khung tên, gốc tọa độ = góc dưới phải khung tên."""
    ten = "KHUNG_TEN_A3"
    if ten in doc.blocks:
        return ten
    b = doc.blocks.new(ten)
    W, H = RONG_KT, CAO_KT
    x0 = -W
    xs = [x0]
    for w in COT:
        xs.append(xs[-1] + w)
    y_dau = H - CAO_DAU                          # đáy hàng đầu
    ys = [y_dau - i * CAO_HANG for i in range(len(CHUC_DANH) + 1)]  # đường ngang hàng chức danh

    def ln(p, q, lw=LW_MANH):
        b.add_line(p, q, dxfattribs={"lineweight": lw, "layer": "0"})

    # viền ngoài
    b.add_lwpolyline([(x0, 0), (0, 0), (0, H), (x0, H)], close=True,
                     dxfattribs={"lineweight": LW_DAY, "layer": "0"})
    x_phai = xs[3]                               # ranh giới trái / phải
    ln((x0, y_dau), (0, y_dau))
    ln((x_phai, 0), (x_phai, H))
    # bên trái: lưới chức danh / họ tên / chữ ký
    for y in ys[1:-1]:
        ln((x0, y), (x_phai, y))
    for x in xs[1:3]:
        ln((x, 0), (x, y_dau))
    # bên phải: tên bản vẽ (3 hàng trên), tiêu đề + giá trị tỷ lệ/thời gian/BVS (2 hàng dưới)
    y_tbv = ys[3]
    ln((x_phai, y_tbv), (0, y_tbv))
    ln((x_phai, ys[4]), (0, ys[4]))
    for x in xs[4:6]:
        ln((x, 0), (x, y_tbv))

    hc, hn = 2.5, 3.0
    # hàng đầu
    xm_trai = (x0 + x_phai) / 2
    _attdef(b, "DON_VI_CAP_TREN", (xm_trai, y_dau + CAO_DAU * 0.68), hn, "VN_ARIAL", CL.MIDDLE_CENTER,
            nhac="Đơn vị cấp trên")
    _attdef(b, "DON_VI", (xm_trai, y_dau + CAO_DAU * 0.3), hn, "VN_ARIAL_DAM", CL.MIDDLE_CENTER,
            nhac="Đơn vị lập bản vẽ")
    xm_phai = x_phai / 2
    _attdef(b, "CONG_TRINH_1", (xm_phai, y_dau + CAO_DAU * 0.75), hn, "VN_TIMES", CL.MIDDLE_CENTER,
            nhac="Công trình (dòng 1)")
    _attdef(b, "CONG_TRINH_2", (xm_phai, y_dau + CAO_DAU * 0.5), hn, "VN_TIMES", CL.MIDDLE_CENTER,
            nhac="Công trình (dòng 2)")
    _attdef(b, "CONG_TRINH_3", (xm_phai, y_dau + CAO_DAU * 0.25), hn, "VN_TIMES", CL.MIDDLE_CENTER,
            nhac="Công trình (dòng 3)")
    # chức danh + họ tên
    for i, cd in enumerate(CHUC_DANH, start=1):
        yc = (ys[i - 1] + ys[i]) / 2
        _attdef(b, f"CHUC_DANH_{i}", (xs[0] + 1.5, yc), hc, "VN_ARIAL", mac_dinh=cd,
                nhac=f"Chức danh {i}")
        _attdef(b, f"HO_TEN_{i}", (xs[1] + 1.5, yc), hc, "VN_TIMES", nhac=f"Họ tên {i}")
    # tên bản vẽ (3 dòng)
    for j in range(3):
        yy = ys[0] - (j + 0.5) * (ys[0] - y_tbv) / 3
        _attdef(b, f"TEN_BAN_VE_{j + 1}", (xm_phai, yy), hn, "VN_TIMES_DAM", CL.MIDDLE_CENTER,
                nhac=f"Tên bản vẽ (dòng {j + 1})")
    # tỷ lệ / thời gian / BVS
    for k, (nhan, tag) in enumerate((("Tỷ lệ", "TY_LE"), ("Thời gian", "THOI_GIAN"), ("BVS", "BVS"))):
        xm = (xs[3 + k] + xs[4 + k]) / 2
        _chu(b, nhan, (xm, (ys[3] + ys[4]) / 2), hc, "VN_ARIAL", CL.MIDDLE_CENTER)
        _attdef(b, tag, (xm, (ys[4] + ys[5]) / 2), hc, "VN_ARIAL", CL.MIDDLE_CENTER, nhac=nhan)
    return ten


def tao_block_ghi_chu(doc, chu_giai: list[tuple[str, str]]) -> str:
    """Ô GHI CHÚ + chú giải. chu_giai = [(tên block ký hiệu hoặc 'LINE:<linetype>', nhãn)].
    Gốc = góc dưới phải."""
    ten = "KHUNG_GHI_CHU_A3"
    if ten in doc.blocks:
        return ten
    b = doc.blocks.new(ten)
    W, H = RONG_GC, CAO_GC
    x0 = -W
    b.add_lwpolyline([(x0, 0), (0, 0), (0, H), (x0, H)], close=True,
                     dxfattribs={"lineweight": LW_MANH, "layer": "0"})
    hc = 2.2
    _chu(b, "GHI CHÚ:", (x0 + 2, H - 3), 2.5, "VN_ARIAL_DAM")
    b.add_line((x0 + 2, H - 4.6), (x0 + 15, H - 4.6), dxfattribs={"layer": "0"})
    for i in range(2):
        _attdef(b, f"GHI_CHU_{i + 1}", (x0 + 2, H - 8 - i * 4), hc, "VN_ARIAL", nhac=f"Ghi chú dòng {i + 1}")
    # chú giải: 2 cột
    y_dau = H - 18
    cot_rong = W / 2
    for i, (ky_hieu, nhan) in enumerate(chu_giai):
        cx = x0 + 3 + (i % 2) * cot_rong
        cy = y_dau - (i // 2) * 5.5
        if ky_hieu.startswith("LINE:"):
            b.add_line((cx, cy), (cx + 14, cy), dxfattribs={
                "layer": "0", "linetype": ky_hieu[5:], "ltscale": 0.3, "lineweight": 35})
            _chu(b, nhan, (cx + 16, cy), hc, "VN_ARIAL")
        else:
            b.add_blockref(ky_hieu, (cx + 3, cy), dxfattribs={"xscale": 3, "yscale": 3, "layer": "0"})
            _chu(b, nhan, (cx + 8, cy), hc, "VN_ARIAL")
    return ten


def _chia_dong(text: str, so_dong: int, toi_da: int = 42) -> list[str]:
    """Chia chuỗi thành tối đa so_dong dòng (ưu tiên xuống dòng '\\n' người dùng nhập)."""
    if not text:
        return [""] * so_dong
    if "\n" in text:
        dong = [s.strip() for s in text.split("\n")]
    else:
        dong, hien = [], ""
        for tu in text.split():
            if hien and len(hien) + 1 + len(tu) > toi_da:
                dong.append(hien)
                hien = tu
            else:
                hien = f"{hien} {tu}".strip()
        dong.append(hien)
    if len(dong) > so_dong:
        dong = dong[:so_dong - 1] + [" ".join(dong[so_dong - 1:])]
    return dong + [""] * (so_dong - len(dong))


def gia_tri_khung_ten(thong_tin, ten_ban_ve: str, ty_le: int) -> dict[str, str]:
    """Giá trị điền vào thuộc tính. Ô không có số liệu -> để trống."""
    tt = thong_tin
    gt = {
        "DON_VI_CAP_TREN": tt.don_vi_cap_tren,
        "DON_VI": tt.don_vi_thiet_ke,
        "TY_LE": f"1/{ty_le}",
        "THOI_GIAN": tt.thoi_gian,
        "BVS": tt.so_ban_ve,
    }
    ct = f"CT: {tt.ten_cong_trinh}" if tt.ten_cong_trinh else ""
    for i, s in enumerate(_chia_dong(ct, 3), start=1):
        gt[f"CONG_TRINH_{i}"] = s
    dong = [d for d in _chia_dong(ten_ban_ve, 3, 34) if d]
    dong = [""] * ((3 - len(dong)) // 2) + dong          # căn giữa theo chiều đứng
    dong += [""] * (3 - len(dong))
    for i, s in enumerate(dong, start=1):
        gt[f"TEN_BAN_VE_{i}"] = s
    return {k: ("" if v is None else str(v)) for k, v in gt.items()}
