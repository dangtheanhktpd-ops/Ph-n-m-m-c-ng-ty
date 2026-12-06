"""Phần dùng chung của các bộ quy cách thể hiện bản vẽ.

Mỗi Điện lực có cách thể hiện mặt bằng riêng (nét, ký hiệu, nhãn cột, ghi chú,
khung tên). Mỗi bộ quy cách là một lớp con của QuyCach; phần vẽ tuyến trong
plan.py chỉ gọi qua lớp này nên thêm Điện lực mới không phải sửa plan.py.

Đơn vị: mm trên giấy in. Vẽ trong Model thì nhân k = tỷ lệ/1000 để ra mét.

Tiêu chuẩn tham chiếu (tra 28/11/2026, CHƯA xác minh hiệu lực hiện hành):
- TCVN 8-20:2002 (≡ ISO 128-20:1996) Quy ước cơ bản về nét vẽ. [cần xác minh hiệu lực]
- TCVN 8-21:2005 Nét vẽ trên hệ thống CAD. [cần xác minh hiệu lực]
- TCVN 7284-0:2003 (≡ ISO 3098-0:1997) Chữ viết trên tài liệu kỹ thuật. [cần xác minh hiệu lực]
- TCVN 5571:2012 Khung tên bản vẽ xây dựng (tối đa 3 kiểu chữ, 4 cỡ chữ). [cần xác minh hiệu lực]
Ưu tiên quy cách của bản vẽ mẫu từng Điện lực; tiêu chuẩn chỉ dùng khi bản mẫu không thể hiện.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from ezdxf.enums import TextEntityAlignment as CL

from ...core.dien_ap import cap_dien_ap_kv, nhom_dien_ap  # noqa: F401 – dùng lại ở các bộ quy cách

# ---- Phông chữ (tên kiểu chữ trong DXF -> file font) ----
KIEU_CHU = {
    "VN_ARIAL": "arial.ttf",
    "VN_ARIAL_DAM": "arialbd.ttf",
    "VN_TIMES": "times.ttf",
    "VN_TIMES_DAM": "timesbd.ttf",
}

KHO_A3 = (420.0, 297.0)
# Loại cột bắt đầu bằng các tiền tố này (sau khi bỏ số lượng, vd "2H7.5") -> ký hiệu vuông.
# Còn lại (LT = ly tâm) -> tròn.  [cần xác minh quy ước ký hiệu cột vuông]
TIEN_TO_COT_VUONG = ("H", "T")
BULGE_90 = math.tan(math.pi / 8)       # cung 1/4 đường tròn cho góc bo


@dataclass
class To:
    """Một tờ của bộ hồ sơ bản vẽ = một layout trong file DXF.
    Khung tên của tờ lấy tên bản vẽ, ký hiệu, tỷ lệ ở đây thay cho số liệu chung của dự án."""
    layout: str                  # tên layout (thẻ) trong DXF
    ten: str                     # tên bản vẽ: ghi ở khung tên và ở danh mục bản vẽ
    ky_hieu: str = ""            # ký hiệu / số bản vẽ
    ty_le: str = ""              # vd "1/2000"; tờ bảng để trống
    chu_giai: bool = False       # tờ mặt bằng: có ô ghi chú ký hiệu
    ghi_chu: str = ""            # cột "Ghi chú" trong danh mục bản vẽ


def tao_kieu_chu(doc) -> None:
    for ten, font in KIEU_CHU.items():
        if ten not in doc.styles:
            doc.styles.add(ten, font=font)


def la_cot_vuong(loai_cot: str) -> bool:
    s = loai_cot.strip().upper().lstrip("0123456789")
    return bool(s) and not s.startswith("LT") and s.startswith(TIEN_TO_COT_VUONG)


def rong_chu(text: str, h: float, dam: bool = False, he_so: float = 1.0) -> float:
    """Ước lượng bề rộng chuỗi (Arial) để căn nhãn / tránh đè chữ."""
    hep = set(".,:;/|!il'()- ")
    em = h / 0.716                      # chiều cao chữ hoa Arial = 0,716 em
    w = sum((0.28 if c in hep else 0.60 if c.isupper() else 0.556) for c in text) * em
    return w * (1.05 if dam else 1.0) * he_so


def chia_dong(text: str, so_dong: int, toi_da: int = 42, can_giua: bool = False) -> list[str]:
    """Chia chuỗi thành đúng so_dong phần tử (ưu tiên '\\n' người dùng nhập).
    can_giua: dồn các dòng có chữ vào giữa theo chiều đứng."""
    if not text:
        return [""] * so_dong

    def ngat(gioi_han):
        kq, hien = [], ""
        for tu in text.split():
            if hien and len(hien) + 1 + len(tu) > gioi_han:
                kq.append(hien)
                hien = tu
            else:
                hien = f"{hien} {tu}".strip()
        return kq + [hien]

    if "\n" in text:
        dong = [s.strip() for s in text.split("\n")]
        if len(dong) > so_dong:
            dong = dong[:so_dong - 1] + [" ".join(dong[so_dong - 1:])]
    else:
        dong = ngat(toi_da)
        while len(dong) > so_dong:           # chữ quá dài: chia đều ra các dòng, không dồn vào dòng cuối
            toi_da += 4
            dong = ngat(toi_da)
    dong = [d for d in dong if d]
    if can_giua:
        dong = [""] * ((so_dong - len(dong)) // 2) + dong
    return dong + [""] * (so_dong - len(dong))


def phap_tuyen(pts, i):
    """Pháp tuyến trái (đơn vị) tại cột i: phân giác hai đoạn kề."""
    n = len(pts)
    vs = []
    for a, b in ((i - 1, i), (i, i + 1)):
        if 0 <= a and b < n:
            dx, dy = pts[b][0] - pts[a][0], pts[b][1] - pts[a][1]
            L = math.hypot(dx, dy)
            if L > 0:
                vs.append((-dy / L, dx / L))
    if not vs:
        return (0.0, 1.0)
    nx, ny = sum(v[0] for v in vs), sum(v[1] for v in vs)
    L = math.hypot(nx, ny)
    return (nx / L, ny / L) if L > 1e-9 else vs[0]


def huong_nhan(pts, i):
    """Hướng đặt nhãn cột: bên trái tuyến; tại góc lái gắt (> 45°) thì đặt ra PHÍA NGOÀI góc
    để nhãn không nằm kẹp giữa hai đoạn dây."""
    if 0 < i < len(pts) - 1:
        a, p, b = pts[i - 1], pts[i], pts[i + 1]
        l1, l2 = math.dist(a, p), math.dist(p, b)
        if l1 > 0 and l2 > 0:
            u1 = ((p[0] - a[0]) / l1, (p[1] - a[1]) / l1)
            u2 = ((b[0] - p[0]) / l2, (b[1] - p[1]) / l2)
            goc = math.degrees(math.acos(max(-1.0, min(1.0, u1[0] * u2[0] + u1[1] * u2[1]))))
            ox, oy = u1[0] - u2[0], u1[1] - u2[1]
            d = math.hypot(ox, oy)
            if goc > 45 and d > 1e-9:
                return (ox / d, oy / d)
    return phap_tuyen(pts, i)


def hcn_giao(a, b) -> bool:
    """Hai hình chữ nhật (xmin, ymin, xmax, ymax) có chồng nhau không."""
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def doan_cat_hcn(p, q, r) -> bool:
    """Đoạn thẳng p–q có đi qua hình chữ nhật r không (Liang–Barsky)."""
    dx, dy = q[0] - p[0], q[1] - p[1]
    t0, t1 = 0.0, 1.0
    for d, lo, hi in ((dx, r[0] - p[0], r[2] - p[0]), (dy, r[1] - p[1], r[3] - p[1])):
        if abs(d) < 1e-12:
            if lo > 0 or hi < 0:
                return False
        else:
            ta, tb = lo / d, hi / d
            if ta > tb:
                ta, tb = tb, ta
            t0, t1 = max(t0, ta), min(t1, tb)
            if t0 > t1:
                return False
    return True


def hop_xoay(tam, w, h, goc_do):
    """Hình chữ nhật bao của hộp w×h xoay goc_do quanh tâm."""
    c, s_ = abs(math.cos(math.radians(goc_do))), abs(math.sin(math.radians(goc_do)))
    bw, bh = (w * c + h * s_) / 2, (w * s_ + h * c) / 2
    return (tam[0] - bw, tam[1] - bh, tam[0] + bw, tam[1] + bh)


def vi_tri_hop(p, n, cach, w, h, k):
    """Tâm hộp chữ (w×h mm, nằm ngang) đặt cạnh p theo hướng n, mép gần cách p 'cach' mm."""
    ban_kinh = abs(n[0]) * w / 2 + abs(n[1]) * h / 2
    d = (cach + ban_kinh) * k
    return p[0] + n[0] * d, p[1] + n[1] * d


def goc_doc_duoc(deg: float) -> float:
    """Góc xoay chữ dọc theo đường dây sao cho không bị lộn ngược."""
    deg = deg % 360
    return deg - 180 if 90 < deg <= 270 else deg


def hinh_bo_goc(x0, y0, x1, y1, r):
    """Điểm LWPOLYLINE (x, y, bulge) của hình chữ nhật bo góc bán kính r."""
    b = BULGE_90
    return [(x0 + r, y0, 0), (x1 - r, y0, b), (x1, y0 + r, 0), (x1, y1 - r, b),
            (x1 - r, y1, 0), (x0 + r, y1, b), (x0, y1 - r, 0), (x0, y0 + r, b)]


class QuyCach:
    """Giao diện một bộ quy cách. Lớp con khai báo số đo và cách vẽ."""

    ten = ""                                   # tên hiển thị, vd "Thái Nguyên"
    KHO = KHO_A3
    LE = (25.0, 5.0, 5.0, 5.0)                 # lề trái, phải, trên, dưới (mm)
    LW_KHUNG, LW_MANH = 50, 18                 # nét khung 0,5 mm; nét trong 0,18 mm
    KICH_THUOC_COT = 2.0                       # đường kính / cạnh ký hiệu cột (mm)
    LE_CHU = 8.0                               # chừa chỗ cho chữ quanh tuyến (mm giấy)
    CHU: dict[str, tuple[str, float]] = {}
    # trạng thái dây -> (layer, kiểu nét, độ dày mm, màu ACI)
    NET_DAY: dict[str, tuple[str, str, float, int]] = {}
    # các kiểu nét đứt tự định nghĩa: (tên, mẫu [tổng, gạch, -hở...], mô tả)
    NET_DUT: list[tuple[str, list[float], str]] = []

    # ---- khung ----
    def vung_ve(self):
        """Khung trong (x0, y0, x1, y1) trên giấy, mm."""
        t, p, tr, d = self.LE
        return t, d, self.KHO[0] - p, self.KHO[1] - tr

    def cac_vung_tuyen(self, du_an) -> list[tuple[float, float, float, float]]:
        """Các vùng giấy đặt được tuyến mà không đè khung tên / ghi chú."""
        raise NotImplementedError

    def vung_bang(self):
        """Vùng giấy đặt bảng (tờ danh mục, bảng kê cột, bảng vật liệu): phía trên khung tên."""
        x0, y0, x1, y1 = self.vung_ve()
        return x0 + 5, y0 + self.CAO_KT + 5, x1 - 5, y1 - 5

    def ten_mat_bang(self, du_an) -> str:
        """Tên bản vẽ mặt bằng khi người dùng không tự đặt."""
        raise NotImplementedError

    def ve_khung(self, doc, lay, du_an, ty_le: int, cong_ty: dict, to: To | None = None) -> None:
        """Chèn khung tên + ghi chú vào layout. to: tờ của bộ hồ sơ (tên, ký hiệu, tỷ lệ riêng);
        không truyền = bản vẽ mặt bằng một tờ như trước."""
        raise NotImplementedError

    # ---- tuyến ----
    def net_day(self, trang_thai_day: str):
        return self.NET_DAY.get(trang_thai_day) or self.NET_DAY["Xây mới"]

    def tao_block_ky_hieu(self, doc) -> None:
        raise NotImplementedError

    def ten_block_cot(self, cot) -> str:
        raise NotImplementedError

    def kieu_cot(self, cot) -> tuple[bool, bool, bool]:
        """(vuông?, tô đặc?, kèm vòng cột mới?) – cho khung xem trước trên giao diện."""
        raise NotImplementedError

    # vat_can: danh sách hình chữ nhật (xmin, ymin, xmax, ymax – tọa độ model) của các nhãn đã đặt,
    # để nhãn đặt sau né được nhãn đặt trước.
    def ve_nhan_cot(self, msp, cot, p, n, k: float, vat_can: list) -> None:
        raise NotImplementedError

    def ve_khoang_cot(self, msp, L: float, a, b, n_trai, k: float, vat_can: list) -> None:
        raise NotImplementedError

    def ve_ghi_chu_day(self, msp, tuyen, pts, k: float, day_mac_dinh: str, vat_can: list) -> None:
        """Ghi chú dây theo đoạn (nếu Điện lực có thể hiện). Mặc định: không vẽ."""

    # ---- khung tên: ép chữ vừa ô ----
    def ep_vua_o(self, ref, gioi_han: dict[str, float], toi_thieu: float = 0.5) -> None:
        """Chữ thuộc tính dài hơn bề rộng ô (mm) thì thu hẹp bề ngang chữ cho vừa ô."""
        kieu = {a.dxf.tag: a for a in ref.attribs}
        for tien_to, rong_o in gioi_han.items():
            for tag, a in kieu.items():
                if tag != tien_to and not (tag.startswith(tien_to) and tag[len(tien_to):].lstrip("_").isdigit()):
                    continue
                he_so = a.dxf.get("width", 1.0)
                dai = rong_chu(a.dxf.text, a.dxf.height, a.dxf.style.endswith("DAM"), he_so)
                if dai > rong_o:
                    a.dxf.width = max(toi_thieu, he_so * rong_o / dai)

    # ---- tiện ích chữ ----
    def chu(self, khong_gian, text, pos, loai, k=1.0, layer="0", align=CL.MIDDLE_CENTER,
            rot=0.0, he_so_rong=1.0):
        style, h = self.CHU[loai]
        attribs = {"layer": layer, "style": style}
        if rot:
            attribs["rotation"] = rot
        if he_so_rong != 1.0:
            attribs["width"] = he_so_rong
        t = khong_gian.add_text(text, height=h * k, dxfattribs=attribs)
        t.set_placement(pos, align=align)
        return t

    def attdef(self, blk, tag, pos, loai, align=CL.MIDDLE_LEFT, mac_dinh="", nhac="",
               he_so_rong=1.0):
        style, h = self.CHU[loai]
        attribs = {"style": style, "layer": "0", "prompt": nhac or tag}
        if he_so_rong != 1.0:
            attribs["width"] = he_so_rong
        a = blk.add_attdef(tag, insert=pos, text=mac_dinh, height=h, dxfattribs=attribs)
        a.set_placement(pos, align=align)
        return a
