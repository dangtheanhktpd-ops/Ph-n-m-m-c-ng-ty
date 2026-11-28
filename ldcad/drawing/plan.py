"""Sinh bản vẽ mặt bằng tuyến (DXF): tuyến vẽ ở Model (đơn vị m),
khung A3 + khung tên ở Layout "A3_MAT_BANG" với viewport đúng tỷ lệ.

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
from . import khung_ten as kt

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
    goc = tuyen.goc_lai_thuc()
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
        if abs(goc[i]) >= 0.5:
            huong = "P" if goc[i] > 0 else "T"
            _chu(msp, f"α={abs(goc[i]):g}°{huong}",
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


TY_LE_CHUAN = [200, 500, 1000, 2000, 2500, 5000, 10000, 20000, 25000, 50000]
LE_CHU_MM = 8.0         # chừa chỗ cho chữ quanh tuyến (mm giấy)


def chon_ty_le(du_an: DuAn) -> tuple[int, tuple[float, float, float, float]]:
    """Chọn (tỷ lệ, vùng giấy đặt tuyến). Giữ tỷ lệ người dùng nếu tuyến vừa khung A3,
    ngược lại tăng lên tỷ lệ chuẩn kế tiếp."""
    vung = kt.cac_vung_tuyen()
    pts = [p for t in du_an.tuyen for p in t.toa_do()]
    if not pts:
        return du_an.thong_tin.ty_le, vung[0]
    bw = max(p[0] for p in pts) - min(p[0] for p in pts)
    bh = max(p[1] for p in pts) - min(p[1] for p in pts)

    def can(v):
        w, h = v[2] - v[0] - 2 * LE_CHU_MM, v[3] - v[1] - 2 * LE_CHU_MM
        return max(bw / w, bh / h) * 1000           # mẫu số tỷ lệ tối thiểu

    v_tot = min(vung, key=can)
    c = can(v_tot)
    mong_muon = du_an.thong_tin.ty_le
    if mong_muon >= c:
        return mong_muon, v_tot
    for tl in TY_LE_CHUAN:
        if tl >= c:
            return tl, v_tot
    return int(math.ceil(c / 1000) * 1000), v_tot


def ve_layout_a3(doc, du_an: DuAn, ty_le: int, bbox_tuyen, vung) -> None:
    """Layout A3: khung, khung tên, ghi chú, viewport nhìn vào tuyến."""
    kt.tao_kieu_chu(doc)
    blk_kt = kt.tao_block_khung_ten(doc)
    chu_giai = [("LINE:CONTINUOUS", "Đường dây xây dựng mới")] + [
        (blk, f"Cột {cn.lower()}") for cn, blk in BLOCK_THEO_CHUC_NANG.items()]
    blk_gc = kt.tao_block_ghi_chu(doc, chu_giai)

    doc.layouts.rename("Layout1", "A3_MAT_BANG")
    lay = doc.layouts.get("A3_MAT_BANG")
    lay.page_setup(size=kt.KHO, margins=(0, 0, 0, 0), units="mm")
    for e in list(lay):          # bỏ viewport mặc định
        if e.dxftype() == "VIEWPORT" and e.dxf.id != 1:
            lay.delete_entity(e)
    W, H = kt.KHO
    lay.add_lwpolyline([(0, 0), (W, 0), (W, H), (0, H)], close=True,
                       dxfattribs={"layer": "KHUNG_TEN", "lineweight": 13})
    x0, y0, x1, y1 = kt.vung_ve()
    lay.add_lwpolyline([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], close=True,
                       dxfattribs={"layer": "KHUNG_TEN", "lineweight": kt.LW_DAY})

    # viewport phủ khung trong; tâm tuyến đặt vào giữa vùng dành cho tuyến
    k = ty_le / 1000.0
    vp_c = ((x0 + x1) / 2, (y0 + y1) / 2)
    vx0, vy0, vx1, vy1 = vung
    p_c = ((vx0 + vx1) / 2, (vy0 + vy1) / 2)
    m_c = ((bbox_tuyen[0] + bbox_tuyen[2]) / 2, (bbox_tuyen[1] + bbox_tuyen[3]) / 2)
    view_c = (m_c[0] - (p_c[0] - vp_c[0]) * k, m_c[1] - (p_c[1] - vp_c[1]) * k)
    vp = lay.add_viewport(center=vp_c, size=(x1 - x0, y1 - y0),
                          view_center_point=view_c, view_height=(y1 - y0) * k,
                          dxfattribs={"layer": "VIEWPORT"})
    vp.dxf.flags |= 16384        # khóa tỷ lệ viewport (Display Locked)

    ten_bv = f"MẶT BẰNG TUYẾN ĐƯỜNG DÂY {du_an.thong_tin.cap_dien_ap}".strip()
    ref = lay.add_blockref(blk_kt, (x1, y0), dxfattribs={"layer": "KHUNG_TEN"})
    ref.add_auto_attribs(kt.gia_tri_khung_ten(du_an.thong_tin, ten_bv, ty_le))
    ref = lay.add_blockref(blk_gc, (x1, y0 + kt.CAO_KT), dxfattribs={"layer": "KHUNG_TEN"})
    ref.add_auto_attribs({"GHI_CHU_1": "", "GHI_CHU_2": ""})


def tao_ban_ve(du_an: DuAn) -> tuple["ezdxf.document.Drawing", int]:
    """Trả về (bản vẽ, tỷ lệ thực dùng)."""
    doc = ezdxf.new("R2013", setup=True)
    doc.units = ezdxf.units.M
    doc.styles.add(KIEU_CHU, font="arial.ttf")
    for ten, (mau, lt) in LAYERS.items():
        doc.layers.add(ten, color=mau, linetype=lt)
    vp_layer = doc.layers.add("VIEWPORT", color=8)
    vp_layer.dxf.plot = 0                       # không in khung viewport
    _tao_block_tam(doc)
    msp = doc.modelspace()
    ty_le, vung = chon_ty_le(du_an)
    bbox = None
    for t in du_an.tuyen:
        if not t.cot:
            continue
        b = ve_tuyen(msp, t, ty_le)
        bbox = b if bbox is None else (min(bbox[0], b[0]), min(bbox[1], b[1]),
                                       max(bbox[2], b[2]), max(bbox[3], b[3]))
    ve_layout_a3(doc, du_an, ty_le, bbox or (0, 0, 1, 1), vung)
    doc.header["$INSUNITS"] = 6
    return doc, ty_le


def xuat_dxf(du_an: DuAn, path: str | Path) -> tuple[Path, int]:
    """Ghi DXF. Trả về (đường dẫn, tỷ lệ thực dùng)."""
    doc, ty_le = tao_ban_ve(du_an)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    doc.saveas(path)
    return Path(path), ty_le


def xuat_png(path_dxf: str | Path, path_png: str | Path, dpi: int = 150) -> Path:
    """Render layout A3 (khung + tuyến) ra PNG để xem trước / gửi duyệt."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from ezdxf.addons.drawing import Frontend, RenderContext
    from ezdxf.addons.drawing.config import BackgroundPolicy, ColorPolicy, Configuration
    from ezdxf.addons.drawing.matplotlib import MatplotlibBackend

    doc = ezdxf.readfile(path_dxf)
    lay = doc.paperspace("A3_MAT_BANG") if "A3_MAT_BANG" in doc.layout_names() else doc.modelspace()
    fig = plt.figure(figsize=(420 / 25.4, 297 / 25.4))
    ax = fig.add_axes([0, 0, 1, 1])
    cfg = Configuration(background_policy=BackgroundPolicy.WHITE,
                        color_policy=ColorPolicy.BLACK)
    Frontend(RenderContext(doc), MatplotlibBackend(ax), config=cfg).draw_layout(lay, finalize=True)
    if lay.name != "Model":
        ax.set_xlim(0, 420)
        ax.set_ylim(0, 297)
    fig.savefig(path_png, dpi=dpi)
    plt.close(fig)
    return Path(path_png)
