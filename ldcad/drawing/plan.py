"""Sinh bản vẽ mặt bằng tuyến (DXF).

Mốc 1: ký hiệu cột là block TẠM. Mỗi chức năng cột là một block riêng
(DZ_COT_DO, DZ_COT_NEO_THANG, ...) để mốc 2 thay bằng block chuẩn của
công ty mà không phải sửa phần vẽ tuyến.
"""
from __future__ import annotations

import math
from pathlib import Path

import ezdxf
from ezdxf.enums import TextEntityAlignment

from ..core.models import DuAn, Tuyen

# Layer: tên -> (màu ACI, kiểu đường)
LAYERS = {
    "DZ_TUYEN": (1, "CONTINUOUS"),
    "DZ_COT": (7, "CONTINUOUS"),
    "DZ_TEXT_COT": (3, "CONTINUOUS"),
    "DZ_KHOANG_COT": (4, "CONTINUOUS"),
    "DZ_GOC_LAI": (6, "CONTINUOUS"),
    "KHUNG_TEN": (7, "CONTINUOUS"),
}

BLOCK_THEO_CHUC_NANG = {
    "Đỡ": "DZ_COT_DO",
    "Néo thẳng": "DZ_COT_NEO_THANG",
    "Néo góc": "DZ_COT_NEO_GOC",
    "Néo cuối": "DZ_COT_NEO_CUOI",
}

KIEU_CHU = "VN_ARIAL"


def _tao_block_tam(doc) -> None:
    """Ký hiệu tạm, đường kính 1 đơn vị (được scale khi chèn)."""
    r = 0.5
    b = doc.blocks.new("DZ_COT_DO")
    b.add_circle((0, 0), r)

    b = doc.blocks.new("DZ_COT_NEO_THANG")
    b.add_circle((0, 0), r)
    b.add_line((-r, 0), (r, 0))
    b.add_line((0, -r), (0, r))

    b = doc.blocks.new("DZ_COT_NEO_GOC")
    b.add_circle((0, 0), r)
    b.add_hatch(color=256).paths.add_edge_path().add_arc((0, 0), r, 0, 360)

    b = doc.blocks.new("DZ_COT_NEO_CUOI")
    b.add_circle((0, 0), r)
    b.add_lwpolyline([(-r * 0.7, -r * 0.4), (r * 0.7, -r * 0.4), (0, r * 0.8)], close=True)


def _chu(msp, text, pos, h, layer, rot=0.0, align=TextEntityAlignment.MIDDLE_CENTER):
    t = msp.add_text(text, height=h, rotation=rot,
                     dxfattribs={"layer": layer, "style": KIEU_CHU})
    t.set_placement(pos, align=align)
    return t


def _goc_doc_duoc(deg: float) -> float:
    """Xoay chữ sao cho không bị lộn ngược."""
    deg = deg % 360
    return deg - 180 if 90 < deg <= 270 else deg


def ve_tuyen(msp, tuyen: Tuyen, ty_le: int) -> tuple[float, float, float, float]:
    """Vẽ một tuyến vào modelspace. Trả về bbox (xmin, ymin, xmax, ymax)."""
    k = ty_le / 1000.0              # mm giấy -> m thực
    kt_ky_hieu = 4 * k              # ký hiệu 4 mm trên giấy
    h_chu = 2.5 * k                 # chữ 2.5 mm
    pts = tuyen.toa_do()
    msp.add_lwpolyline(pts, dxfattribs={"layer": "DZ_TUYEN"})

    n = len(pts)
    for i, (c, p) in enumerate(zip(tuyen.cot, pts)):
        blk = BLOCK_THEO_CHUC_NANG.get(c.chuc_nang, "DZ_COT_DO")
        msp.add_blockref(blk, p, dxfattribs={
            "layer": "DZ_COT", "xscale": kt_ky_hieu, "yscale": kt_ky_hieu})
        # hướng pháp tuyến để đặt chữ lệch khỏi đường tuyến
        a = pts[max(i - 1, 0)]
        b = pts[min(i + 1, n - 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / L, dx / L
        off = kt_ky_hieu * 1.6
        _chu(msp, f"C{c.ten}", (p[0] + nx * off, p[1] + ny * off), h_chu * 1.2, "DZ_TEXT_COT")
        if c.loai_cot:
            _chu(msp, c.loai_cot, (p[0] + nx * (off + h_chu * 1.8), p[1] + ny * (off + h_chu * 1.8)),
                 h_chu, "DZ_TEXT_COT")
        if c.goc_lai:
            huong = "P" if c.goc_lai > 0 else "T"
            _chu(msp, f"α={abs(c.goc_lai):g}°{huong}",
                 (p[0] - nx * off, p[1] - ny * off), h_chu, "DZ_GOC_LAI")

    # chiều dài khoảng cột, ghi giữa khoảng, song song tuyến
    for i in range(n - 1):
        a, b = pts[i], pts[i + 1]
        d = math.dist(a, b)
        goc = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        L = d or 1.0
        nx, ny = -(b[1] - a[1]) / L, (b[0] - a[0]) / L
        _chu(msp, f"{d:.0f}", (mid[0] - nx * h_chu, mid[1] - ny * h_chu), h_chu,
             "DZ_KHOANG_COT", rot=_goc_doc_duoc(goc))

    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    pad = kt_ky_hieu * 6
    return min(xs) - pad, min(ys) - pad, max(xs) + pad, max(ys) + pad


def ve_khung_ten(msp, du_an: DuAn, bbox, ty_le: int) -> None:
    """Khung bản vẽ + khung tên TẠM (mốc 4 thay bằng mẫu công ty)."""
    k = ty_le / 1000.0
    xmin, ymin, xmax, ymax = bbox
    kt_w, kt_h = 180 * k, 40 * k            # khung tên 180x40 mm
    ymin -= kt_h + 5 * k
    xmax = max(xmax, xmin + kt_w + 10 * k)
    msp.add_lwpolyline([(xmin, ymin), (xmax, ymin), (xmax, ymax), (xmin, ymax)],
                       close=True, dxfattribs={"layer": "KHUNG_TEN"})
    x0, y0 = xmax - kt_w, ymin
    msp.add_lwpolyline([(x0, y0), (xmax, y0), (xmax, y0 + kt_h), (x0, y0 + kt_h)],
                       close=True, dxfattribs={"layer": "KHUNG_TEN"})
    tt = du_an.thong_tin
    dong = [
        ("Đơn vị thiết kế", tt.don_vi_thiet_ke),
        ("Công trình", tt.ten_cong_trinh),
        ("Địa điểm", tt.dia_diem),
        ("Bản vẽ", f"MẶT BẰNG TUYẾN ĐƯỜNG DÂY {tt.cap_dien_ap}"),
        ("Tỷ lệ", f"1:{ty_le}"),
    ]
    h = kt_h / len(dong)
    for i, (nhan, gt) in enumerate(dong):
        y = y0 + kt_h - (i + 1) * h
        if i:
            msp.add_line((x0, y + h), (xmax, y + h), dxfattribs={"layer": "KHUNG_TEN"})
        _chu(msp, nhan, (x0 + 2 * k, y + h / 2), 2.5 * k, "KHUNG_TEN",
             align=TextEntityAlignment.MIDDLE_LEFT)
        _chu(msp, str(gt), (x0 + 40 * k, y + h / 2), 2.5 * k, "KHUNG_TEN",
             align=TextEntityAlignment.MIDDLE_LEFT)
    msp.add_line((x0 + 38 * k, y0), (x0 + 38 * k, y0 + kt_h), dxfattribs={"layer": "KHUNG_TEN"})

    # chú giải ký hiệu
    lx, ly = xmin + 5 * k, ymin + kt_h
    _chu(msp, "CHÚ GIẢI", (lx, ly), 3 * k, "KHUNG_TEN", align=TextEntityAlignment.MIDDLE_LEFT)
    for j, (cn, blk) in enumerate(BLOCK_THEO_CHUC_NANG.items(), start=1):
        yy = ly - j * 7 * k
        msp.add_blockref(blk, (lx + 3 * k, yy), dxfattribs={
            "layer": "KHUNG_TEN", "xscale": 4 * k, "yscale": 4 * k})
        _chu(msp, f"Cột {cn.lower()}", (lx + 9 * k, yy), 2.5 * k, "KHUNG_TEN",
             align=TextEntityAlignment.MIDDLE_LEFT)


def tao_ban_ve(du_an: DuAn) -> "ezdxf.document.Drawing":
    doc = ezdxf.new("R2013", setup=True)
    doc.units = ezdxf.units.M
    doc.styles.add(KIEU_CHU, font="arial.ttf")
    for ten, (mau, lt) in LAYERS.items():
        doc.layers.add(ten, color=mau, linetype=lt)
    _tao_block_tam(doc)
    msp = doc.modelspace()
    ty_le = du_an.thong_tin.ty_le
    bbox = None
    for t in du_an.tuyen:
        b = ve_tuyen(msp, t, ty_le)
        bbox = b if bbox is None else (min(bbox[0], b[0]), min(bbox[1], b[1]),
                                       max(bbox[2], b[2]), max(bbox[3], b[3]))
    if bbox:
        ve_khung_ten(msp, du_an, bbox, ty_le)
    return doc


def xuat_dxf(du_an: DuAn, path: str | Path) -> Path:
    doc = tao_ban_ve(du_an)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    doc.saveas(path)
    return Path(path)


def xuat_png(path_dxf: str | Path, path_png: str | Path, dpi: int = 150) -> Path:
    """Render DXF ra PNG để xem trước / gửi duyệt."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from ezdxf.addons.drawing import Frontend, RenderContext
    from ezdxf.addons.drawing.config import BackgroundPolicy, ColorPolicy, Configuration
    from ezdxf.addons.drawing.matplotlib import MatplotlibBackend

    doc = ezdxf.readfile(path_dxf)
    fig = plt.figure(figsize=(16, 10))
    ax = fig.add_axes([0, 0, 1, 1])
    cfg = Configuration(background_policy=BackgroundPolicy.WHITE,
                        color_policy=ColorPolicy.BLACK)
    Frontend(RenderContext(doc), MatplotlibBackend(ax), config=cfg).draw_layout(doc.modelspace())
    fig.savefig(path_png, dpi=dpi)
    plt.close(fig)
    return Path(path_png)
