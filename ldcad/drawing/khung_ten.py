"""Khung bản vẽ A3 + khung tên + ô ghi chú, dựng theo bản vẽ mặt bằng tuyến
mẫu của Điện lực (PDF anh gửi 28/11/2026, trang mặt bằng).

Kích thước đo từ bản scan (giả định bản gốc A3 in thu nhỏ ra A4) nên có sai số
~1 mm -> khi có file DXF/DWG gốc thì chỉnh lại các hằng số bên dưới.

Khung tên là block KHUNG_TEN_A3 có thuộc tính (ATTDEF): trong AutoCAD bấm đúp
vào khung để điền. Ô nào chưa có số liệu thì để trống.
"""
from __future__ import annotations

from ezdxf.enums import TextEntityAlignment as CL

from . import kieu_ve as kv

# ---- khổ giấy & lề (mm) ----
KHO = (420.0, 297.0)            # A3 ngang
LE_TRAI, LE_PHAI, LE_TREN, LE_DUOI = 25.0, 5.0, 5.0, 5.0

# ---- khung tên (mm), đo trên bản mẫu ----
COT = [25.0, 29.0, 18.0, 23.0, 27.0, 20.0]   # chức danh | họ tên | chữ ký | tỷ lệ | thời gian | BVS
CAO_DAU = 13.5                                 # hàng đơn vị / công trình
CAO_HANG = 6.3
CHUC_DANH = ["Phó giám đốc", "Trưởng phòng", "Kiểm soát", "Thiết kế", "Khảo sát"]
RONG_KT = sum(COT)                             # 142
CAO_KT = CAO_DAU + CAO_HANG * len(CHUC_DANH)   # 45

# ---- ô ghi chú / chú giải (ngay trên khung tên, thẳng cột chữ ký) ----
RONG_GC = sum(COT[2:])                         # 88
CAO_GC = 33.0

LW_DAY, LW_MANH = 50, 18          # nét khung 0.5 mm, nét trong 0.18 mm


def vung_ve() -> tuple[float, float, float, float]:
    """Khung trong (x0, y0, x1, y1) trên giấy, mm."""
    return LE_TRAI, LE_DUOI, KHO[0] - LE_PHAI, KHO[1] - LE_TREN


def cac_vung_tuyen(cao_gc: float = CAO_GC) -> list[tuple[float, float, float, float]]:
    """Các vùng đặt tuyến không đè khung tên + ghi chú (góc dưới phải):
    (1) phía trên dải khung tên – hợp tuyến nằm ngang;
    (2) bên trái cột khung tên – hợp tuyến nằm dọc."""
    x0, y0, x1, y1 = vung_ve()
    return [
        (x0 + 5, y0 + CAO_KT + cao_gc + 5, x1 - 5, y1 - 5),
        (x0 + 5, y0 + 5, x1 - RONG_KT - 5, y1 - 5),
    ]


def tao_kieu_chu(doc) -> None:
    for ten, font in kv.KIEU_CHU.items():
        if ten not in doc.styles:
            doc.styles.add(ten, font=font)


def _attdef(blk, tag, pos, loai, align=CL.MIDDLE_LEFT, mac_dinh="", nhac=""):
    style, h = kv.CHU[loai]
    a = blk.add_attdef(tag, insert=pos, text=mac_dinh, height=h,
                       dxfattribs={"style": style, "layer": "0", "prompt": nhac or tag})
    a.set_placement(pos, align=align)
    return a


def _chu(blk, text, pos, loai, align=CL.MIDDLE_LEFT):
    style, h = kv.CHU[loai]
    t = blk.add_text(text, height=h, dxfattribs={"style": style, "layer": "0"})
    t.set_placement(pos, align=align)
    return t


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
    ys = [y_dau - i * CAO_HANG for i in range(len(CHUC_DANH) + 1)]

    def ln(p, q, lw=LW_MANH):
        b.add_line(p, q, dxfattribs={"lineweight": lw, "layer": "0"})

    b.add_lwpolyline([(x0, 0), (0, 0), (0, H), (x0, H)], close=True,
                     dxfattribs={"lineweight": LW_DAY, "layer": "0"})
    x_phai = xs[3]                               # ranh giới trái / phải
    ln((x0, y_dau), (0, y_dau))
    ln((x_phai, 0), (x_phai, H))
    for y in ys[1:-1]:                           # lưới chức danh / họ tên / chữ ký
        ln((x0, y), (x_phai, y))
    for x in xs[1:3]:
        ln((x, 0), (x, y_dau))
    y_tbv = ys[3]                                # tên bản vẽ chiếm 3 hàng trên
    ln((x_phai, y_tbv), (0, y_tbv))
    ln((x_phai, ys[4]), (0, ys[4]))
    for x in xs[4:6]:
        ln((x, 0), (x, y_tbv))

    xm_trai = (x0 + x_phai) / 2
    _attdef(b, "DON_VI_CAP_TREN", (xm_trai, y_dau + CAO_DAU * 0.68), "kt_don_vi_1", CL.MIDDLE_CENTER,
            nhac="Đơn vị cấp trên")
    _attdef(b, "DON_VI", (xm_trai, y_dau + CAO_DAU * 0.3), "kt_don_vi_2", CL.MIDDLE_CENTER,
            nhac="Đơn vị lập bản vẽ")
    xm_phai = x_phai / 2
    for j in range(3):
        _attdef(b, f"CONG_TRINH_{j + 1}", (xm_phai, y_dau + CAO_DAU * (0.77 - j * 0.27)),
                "kt_cong_trinh", CL.MIDDLE_CENTER, nhac=f"Công trình (dòng {j + 1})")
    for i, cd in enumerate(CHUC_DANH, start=1):
        yc = (ys[i - 1] + ys[i]) / 2
        _attdef(b, f"CHUC_DANH_{i}", (xs[0] + 1.5, yc), "kt_chuc_danh", mac_dinh=cd,
                nhac=f"Chức danh {i}")
        _attdef(b, f"HO_TEN_{i}", (xs[1] + 1.5, yc), "kt_ho_ten", nhac=f"Họ tên {i}")
    for j in range(3):
        yy = ys[0] - (j + 0.5) * (ys[0] - y_tbv) / 3
        _attdef(b, f"TEN_BAN_VE_{j + 1}", (xm_phai, yy), "kt_ten_ban_ve", CL.MIDDLE_CENTER,
                nhac=f"Tên bản vẽ (dòng {j + 1})")
    for k, (nhan, tag) in enumerate((("Tỷ lệ", "TY_LE"), ("Thời gian", "THOI_GIAN"), ("BVS", "BVS"))):
        xm = (xs[3 + k] + xs[4 + k]) / 2
        _chu(b, nhan, (xm, (ys[3] + ys[4]) / 2), "kt_o_nho", CL.MIDDLE_CENTER)
        _attdef(b, tag, (xm, (ys[4] + ys[5]) / 2), "kt_o_nho", CL.MIDDLE_CENTER, nhac=nhan)
    return ten


def chu_giai_mac_dinh(cap_dien_ap: str, day_dung: set[str], cot_dung: set[str]) -> list[tuple]:
    """Các dòng chú giải theo bản mẫu; thêm dòng khi bản vẽ có trạng thái khác.
    Mỗi phần tử: ("day", trạng thái, nhãn) | ("cot", None, None) | ("cot_thay", None, None)."""
    u = cap_dien_ap.replace(" ", "").upper() or "[cấp điện áp]"
    dong = [("day", "Hiện có", f"- Đường dây {u} hiện có"),
            ("day", "Sửa chữa", f"- Đường dây {u} sửa chữa")]
    if "Xây mới" in day_dung:
        dong.append(("day", "Xây mới", f"- Đường dây {u} xây dựng mới"))
    dong.append(("cot", None, None))
    if "Thay mới" in cot_dung:
        dong.append(("cot_thay", None, None))
    return dong


def cao_ghi_chu(chu_giai) -> float:
    return max(CAO_GC, 14.5 + 4.2 * len(chu_giai))


def tao_block_ghi_chu(doc, chu_giai, net_day: dict) -> str:
    """Ô GHI CHÚ + chú giải theo bản mẫu. Gốc = góc dưới phải.
    Cần các block ký hiệu cột đã có trong doc."""
    ten = "KHUNG_GHI_CHU_A3"
    if ten in doc.blocks:
        return ten
    b = doc.blocks.new(ten)
    W, H = RONG_GC, cao_ghi_chu(chu_giai)
    x0 = -W
    b.add_lwpolyline([(x0, 0), (0, 0), (0, H), (x0, H)], close=True,
                     dxfattribs={"lineweight": LW_MANH, "layer": "0"})
    _chu(b, "GHI CHÚ:", (x0 + 2, H - 2.8), "ghi_chu_tieu_de")
    rong = kv.rong_chu("GHI CHÚ:", kv.CHU["ghi_chu_tieu_de"][1], dam=True)
    b.add_line((x0 + 2, H - 4.1), (x0 + 2 + rong, H - 4.1),
               dxfattribs={"layer": "0", "lineweight": LW_MANH})
    for i in range(2):
        _attdef(b, f"GHI_CHU_{i + 1}", (x0 + 2, H - 6.8 - i * 3.0), "ghi_chu",
                nhac=f"Ghi chú dòng {i + 1}")
    d = kv.KICH_THUOC_COT
    for i, (loai, tt, nhan) in enumerate(chu_giai):
        y = H - 14.5 - i * 4.2
        if loai == "day":
            _chu(b, nhan, (x0 + 2, y), "ghi_chu")
            _, lt, lw, _ = net_day[tt]
            b.add_line((x0 + 50, y), (x0 + 80, y), dxfattribs={
                "layer": "0", "linetype": lt, "lineweight": int(round(lw * 100))})
        elif loai == "cot":
            _chu(b, "-Cột điện hiện có", (x0 + 2, y), "ghi_chu")
            b.add_blockref("DZ_COT_HIEN_CO_TRON", (x0 + 30, y), dxfattribs={"layer": "0"})
            b.add_blockref("DZ_COT_HIEN_CO_VUONG", (x0 + 30 + 2 * d, y), dxfattribs={"layer": "0"})
            b.add_blockref("DZ_COT_XAY_MOI", (x0 + 50, y), dxfattribs={"layer": "0"})
            _chu(b, "- Cột điện xây dựng mới", (x0 + 52, y), "ghi_chu")
        elif loai == "cot_thay":
            b.add_blockref("DZ_COT_THAY_MOI_TRON", (x0 + 4, y - 0.6), dxfattribs={"layer": "0"})
            _chu(b, "- Cột điện thay mới (cột cũ thu hồi)", (x0 + 8, y), "ghi_chu")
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
    for i, s in enumerate(_chia_dong(ct, 3, 48), start=1):
        gt[f"CONG_TRINH_{i}"] = s
    dong = [d for d in _chia_dong(ten_ban_ve, 3, 26) if d]
    dong = [""] * ((3 - len(dong)) // 2) + dong          # căn giữa theo chiều đứng
    dong += [""] * (3 - len(dong))
    for i, s in enumerate(dong, start=1):
        gt[f"TEN_BAN_VE_{i}"] = s
    return {k: ("" if v is None else str(v)) for k, v in gt.items()}
