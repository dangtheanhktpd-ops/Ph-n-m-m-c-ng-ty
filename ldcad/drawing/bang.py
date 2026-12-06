"""Vẽ bảng lên tờ giấy A3 (layout, đơn vị mm): danh mục bản vẽ, bảng kê cột, bảng vật liệu.

Bảng mô tả giống bảng Excel: tiêu đề, cấu trúc cột (tiêu đề nhóm + các cột con), các dòng.
Bảng dài tự chia thành nhiều tờ, tờ nào cũng lặp tiêu đề cột. Chữ dài hơn ô thì thu hẹp bề
ngang chữ cho vừa ô (không cắt chữ, không tràn sang ô bên).
"""
from __future__ import annotations

from dataclasses import dataclass, field

from ezdxf.enums import TextEntityAlignment as CL

from .quy_cach.chung import rong_chu

LAYER_BANG = "BANG"
# kiểu chữ trong bảng: (kiểu chữ DXF, chiều cao mm)
CHU_BANG = {
    "tieu_de": ("VN_ARIAL_DAM", 4.0),
    "dau": ("VN_ARIAL_DAM", 2.5),
    "o": ("VN_ARIAL", 2.5),
    "nhom": ("VN_ARIAL_DAM", 2.5),
    "ghi_chu": ("VN_ARIAL", 2.2),
}
CAO_TIEU_DE = 11.0        # dải tiêu đề bảng phía trên
CAO_DAU = 13.0            # hàng tiêu đề cột (hai tầng 6,5 mm)
CAO_DONG = 6.0            # mỗi dòng số liệu
CAO_DONG_GHI_CHU = 3.8    # mỗi dòng ghi chú dưới bảng
HO_GHI_CHU = 2.5          # khe giữa bảng và ghi chú
LE_O = 0.9                # lề chữ trong ô
LW_VIEN, LW_TRONG = 35, 18
HE_SO_HEP_NHAT = 0.45     # chữ không thu hẹp quá mức này
DU_PHONG = 1.08           # bề rộng chữ là ước lượng -> tính dư ra để chắc chắn không tràn ô


@dataclass
class Bang:
    tieu_de: str
    # [(tiêu đề nhóm, [(tiêu đề con, khóa, bề rộng tương đối)])] – cùng dạng với bảng Excel
    cau_truc: list
    # mỗi dòng: dict theo khóa (các ô) hoặc str (dòng nhóm gộp ngang cả bảng)
    dong: list
    ghi_chu: list[str] = field(default_factory=list)      # ghi ở tờ cuối, dưới bảng
    can_trai: tuple[str, ...] = ()                         # khóa các cột căn trái (còn lại căn giữa)
    rong: float | None = None                              # bề rộng bảng mm; None = hết vùng đặt bảng
    ma: str = "BANG"                                       # dùng đặt tên layout, vd "BANG_KE_COT"


def chu_o(v) -> str:
    """Giá trị ô -> chữ ghi trên bản vẽ. Số lẻ dùng dấu phẩy thập phân."""
    if v is None:
        return ""
    if isinstance(v, float):
        v = int(v) if v == int(v) else v
    if isinstance(v, (int, float)):
        return str(v).replace(".", ",")
    return str(v)


def _khoa(bang: Bang) -> list[tuple[str, float]]:
    return [(k, w) for _, con in bang.cau_truc for _, k, w in con]


def _rong_bang(bang: Bang, vung) -> float:
    return min(bang.rong or (vung[2] - vung[0]), vung[2] - vung[0])


def _ngat(text: str, rong: float, h: float, dam: bool) -> list[str]:
    """Ngắt chữ theo từ để mỗi dòng không dài hơn 'rong' mm (từ dài hơn ô thì để nguyên một dòng)."""
    dong, hien = [], ""
    for tu in text.split():
        thu = f"{hien} {tu}".strip()
        if hien and rong_chu(thu, h, dam) * DU_PHONG > rong:
            dong.append(hien)
            hien = tu
        else:
            hien = thu
    return dong + [hien] if hien else dong


def _dong_ghi_chu(bang: Bang, vung) -> list[str]:
    _, h = CHU_BANG["ghi_chu"]
    rong = _rong_bang(bang, vung)
    return [d for gc in bang.ghi_chu for d in (_ngat(gc, rong, h, False) or [""])]


def so_dong_moi_to(bang: Bang, vung) -> int:
    """Số dòng số liệu đặt vừa một tờ (đã chừa chỗ cho tiêu đề và ghi chú)."""
    gc = _dong_ghi_chu(bang, vung)
    cao_gc = HO_GHI_CHU + len(gc) * CAO_DONG_GHI_CHU if gc else 0.0
    return max(1, int((vung[3] - vung[1] - CAO_TIEU_DE - CAO_DAU - cao_gc + 1e-6) // CAO_DONG))


def chia_to(bang: Bang, vung) -> list[list]:
    """Chia các dòng của bảng thành từng tờ. Dòng nhóm không đứng lẻ ở cuối tờ."""
    n = so_dong_moi_to(bang, vung)
    cac_to, con_lai = [], list(bang.dong)
    while con_lai:
        lay = con_lai[:n]
        if len(con_lai) > n and len(lay) > 1 and isinstance(lay[-1], str):
            lay = lay[:-1]
        cac_to.append(lay)
        con_lai = con_lai[len(lay):]
    return cac_to or [[]]


def _chu(lay, text: str, pos, kieu: str, can=CL.MIDDLE_CENTER, he_so: float = 1.0):
    style, h = CHU_BANG[kieu]
    attribs = {"layer": LAYER_BANG, "style": style}
    if he_so < 0.999:
        attribs["width"] = round(he_so, 3)
    t = lay.add_text(text, height=h, dxfattribs=attribs)
    t.set_placement(pos, align=can)
    return t


def _he_so_vua(text: str, rong: float, kieu: str) -> float:
    style, h = CHU_BANG[kieu]
    dai = rong_chu(text, h, style.endswith("DAM")) * DU_PHONG
    return 1.0 if dai <= rong else max(HE_SO_HEP_NHAT, rong / dai)


def _chu_trong_o(lay, text: str, x0: float, x1: float, yc: float, kieu: str, trai: bool = False) -> None:
    """Một dòng chữ trong ô [x0, x1], căn giữa hoặc căn trái, thu hẹp nếu dài hơn ô."""
    if not text:
        return
    he_so = _he_so_vua(text, x1 - x0 - 2 * LE_O, kieu)
    if trai:
        _chu(lay, text, (x0 + LE_O, yc), kieu, CL.MIDDLE_LEFT, he_so)
    else:
        _chu(lay, text, ((x0 + x1) / 2, yc), kieu, CL.MIDDLE_CENTER, he_so)


def _chu_nhieu_dong(lay, text: str, x0: float, x1: float, y0: float, y1: float, kieu: str) -> None:
    """Chữ tiêu đề cột: tự xuống dòng trong ô [x0,x1]×[y0,y1], căn giữa cả hai chiều."""
    if not text:
        return
    style, h = CHU_BANG[kieu]
    dam = style.endswith("DAM")
    rong = x1 - x0 - 2 * LE_O
    cach = h * 1.5
    toi_da = max(1, int((y1 - y0 - 0.8) // cach))
    dong = _ngat(text, rong, h, dam)
    noi = rong
    while len(dong) > toi_da and noi < rong * 6:        # nhiều dòng quá: cho dòng dài hơn rồi thu hẹp chữ
        noi *= 1.15
        dong = _ngat(text, noi, h, dam)
    he_so = min(_he_so_vua(d, rong, kieu) for d in dong)
    y = (y0 + y1) / 2 + cach * (len(dong) - 1) / 2
    for d in dong:
        _chu(lay, d, ((x0 + x1) / 2, y), kieu, CL.MIDDLE_CENTER, he_so)
        y -= cach


def ve_bang(lay, vung, bang: Bang, dong: list, tieu_de: str | None = None, ve_ghi_chu: bool = True) -> tuple:
    """Vẽ một tờ của bảng vào vùng giấy 'vung' (x0, y0, x1, y1 – mm): tiêu đề, hàng tiêu đề cột,
    các dòng 'dong' (đã chia theo tờ bằng chia_to), ghi chú. Trả về hình bao bảng (x0, y0, x1, y1)."""
    def ke(p, q, lw=LW_TRONG):
        lay.add_line(p, q, dxfattribs={"layer": LAYER_BANG, "lineweight": lw})

    khoa = _khoa(bang)
    rong = _rong_bang(bang, vung)
    he_so = rong / sum(w for _, w in khoa)
    bx0 = vung[0] + (vung[2] - vung[0] - rong) / 2
    xs = [bx0]
    for _, w in khoa:
        xs.append(xs[-1] + w * he_so)
    y_tren = vung[3] - CAO_TIEU_DE                    # mép trên bảng
    y_dau = y_tren - CAO_DAU                          # đáy hàng tiêu đề cột
    y_duoi = y_dau - CAO_DONG * len(dong)

    _chu_trong_o(lay, tieu_de or bang.tieu_de, vung[0], vung[2], vung[3] - CAO_TIEU_DE / 2 + 0.5, "tieu_de")

    # ---- hàng tiêu đề cột (hai tầng) ----
    j = 0
    for nhom, con in bang.cau_truc:
        gx0, gx1 = xs[j], xs[j + len(con)]
        if any(t for t, _, _ in con):
            y_giua = (y_tren + y_dau) / 2
            _chu_nhieu_dong(lay, nhom, gx0, gx1, y_giua, y_tren, "dau")
            ke((gx0, y_giua), (gx1, y_giua))
            for i, (t, _, _) in enumerate(con):
                _chu_nhieu_dong(lay, t, xs[j + i], xs[j + i + 1], y_dau, y_giua, "dau")
                if i:
                    ke((xs[j + i], y_dau), (xs[j + i], y_giua))
        else:
            _chu_nhieu_dong(lay, nhom, gx0, gx1, y_dau, y_tren, "dau")
        if j:
            ke((gx0, y_dau), (gx0, y_tren))
        j += len(con)
    ke((bx0, y_dau), (xs[-1], y_dau))

    # ---- các dòng ----
    y = y_dau
    dau_doan = None                                    # y bắt đầu của một đoạn dòng số liệu liên tiếp

    def ke_doc(y_tu, y_den):
        for x in xs[1:-1]:
            ke((x, y_tu), (x, y_den))

    for i, d in enumerate(dong):
        yc = y - CAO_DONG / 2
        if isinstance(d, str):                         # dòng nhóm gộp ngang bảng
            if dau_doan is not None:
                ke_doc(dau_doan, y)
                dau_doan = None
            _chu_trong_o(lay, d, bx0, xs[-1], yc, "nhom", trai=True)
        else:
            if dau_doan is None:
                dau_doan = y
            for c, (k, _) in enumerate(khoa):
                _chu_trong_o(lay, chu_o(d.get(k)), xs[c], xs[c + 1], yc, "o", trai=k in bang.can_trai)
        y -= CAO_DONG
        if i < len(dong) - 1:
            ke((bx0, y), (xs[-1], y))
    if dau_doan is not None:
        ke_doc(dau_doan, y_duoi)
    lay.add_lwpolyline([(bx0, y_duoi), (xs[-1], y_duoi), (xs[-1], y_tren), (bx0, y_tren)], close=True,
                       dxfattribs={"layer": LAYER_BANG, "lineweight": LW_VIEN})

    # ---- ghi chú ----
    if ve_ghi_chu:
        y = y_duoi - HO_GHI_CHU - CAO_DONG_GHI_CHU / 2
        for s in _dong_ghi_chu(bang, vung):
            if s:
                _chu(lay, s, (bx0, y), "ghi_chu", CL.MIDDLE_LEFT)
            y -= CAO_DONG_GHI_CHU
    return bx0, y_duoi, xs[-1], y_tren
