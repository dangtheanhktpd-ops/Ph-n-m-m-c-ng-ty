"""Sinh bản vẽ mặt bằng tuyến (DXF).

- Tuyến vẽ ở Model (đơn vị m); ký hiệu, chữ, nét lấy theo kieu_ve.py (đo từ
  bản vẽ mẫu của Điện lực) và nhân theo tỷ lệ để in ra đúng kích thước.
- Khung A3 + khung tên + ghi chú ở Layout "A3_MAT_BANG", viewport đúng tỷ lệ.
- Nét ẩn (đường dây sửa chữa) dùng linetype DZ_NET_AN với PSLTSCALE = 1,
  LTSCALE = 1: trong Layout nét đứt tính theo mm giấy, nên in ra gạch 4,3 mm –
  hở 3 mm ở mọi tỷ lệ viewport, không bị dính thành nét liền.
"""
from __future__ import annotations

import math
from pathlib import Path

import ezdxf
from ezdxf.enums import TextEntityAlignment as CL

from ..core.models import DuAn, Tuyen
from . import khung_ten as kt
from . import kieu_ve as kv

LAYER_KHAC = {
    "DZ_COT": (7, 0.25),
    "DZ_SO_HIEU_COT": (7, 0.25),
    "DZ_KHOANG_COT": (7, 0.18),
    "KHUNG_TEN": (7, 0.18),
}

# (khổ giấy, máy in, bảng nét in) cho trang in A3 – Plot/Publish ra PDF trong AutoCAD
TRANG_IN = ("ISO_full_bleed_A3", "DWG To PDF.pc3", "monochrome.ctb")

TY_LE_CHUAN = [200, 500, 1000, 2000, 2500, 5000, 10000, 20000, 25000, 50000]
LE_CHU_MM = 8.0         # chừa chỗ cho chữ quanh tuyến (mm giấy)


# ---------------- ký hiệu cột ----------------
def _tao_block_ky_hieu(doc) -> None:
    """Ký hiệu cột theo chú giải bản mẫu, kích thước in thật (mm)."""
    r = kv.KICH_THUOC_COT / 2
    lw_moi = int(kv.NET_COT_MOI * 100)

    def tron_dac(b, c=(0, 0)):
        b.add_circle(c, r)
        h = b.add_hatch(color=256)
        h.paths.add_edge_path().add_arc(c, r, 0, 360)

    def vuong_dac(b):
        pts = [(-r, -r), (r, -r), (r, r), (-r, r)]
        b.add_lwpolyline(pts, close=True)
        h = b.add_hatch(color=256)
        h.paths.add_polyline_path(pts, is_closed=True)

    b = doc.blocks.new("DZ_COT_HIEN_CO_TRON")
    tron_dac(b)
    b = doc.blocks.new("DZ_COT_HIEN_CO_VUONG")
    vuong_dac(b)
    b = doc.blocks.new("DZ_COT_XAY_MOI")
    b.add_circle((0, 0), r, dxfattribs={"lineweight": lw_moi})
    # Thay mới: cột cũ (đặc) + cột mới (○) ngay cạnh  [cần xác minh quy ước]
    for ten, ve_cu in (("DZ_COT_THAY_MOI_TRON", tron_dac), ("DZ_COT_THAY_MOI_VUONG", vuong_dac)):
        b = doc.blocks.new(ten)
        ve_cu(b)
        b.add_circle((0, 2 * r + 0.2), r * 0.8, dxfattribs={"lineweight": lw_moi})


def ten_block_cot(trang_thai: str, loai_cot: str) -> str:
    vuong = kv.la_cot_vuong(loai_cot)
    if trang_thai == "Hiện có":
        return "DZ_COT_HIEN_CO_VUONG" if vuong else "DZ_COT_HIEN_CO_TRON"
    if trang_thai == "Thay mới":
        return "DZ_COT_THAY_MOI_VUONG" if vuong else "DZ_COT_THAY_MOI_TRON"
    return "DZ_COT_XAY_MOI"


# ---------------- chữ ----------------
def _chu(msp, text, pos, loai, k, layer, align=CL.MIDDLE_CENTER):
    style, h = kv.CHU[loai]
    t = msp.add_text(text, height=h * k, dxfattribs={"layer": layer, "style": style})
    t.set_placement(pos, align=align)
    return t


def _hop_chu(text: str, loai: str) -> tuple[float, float]:
    """(rộng, cao) mm của nhãn; tên có '/' được viết dạng phân số 2 tầng."""
    style, h = kv.CHU[loai]
    dam = style.endswith("DAM")
    if "/" in text:
        tren, duoi = text.rsplit("/", 1)
        return max(kv.rong_chu(tren, h, dam), kv.rong_chu(duoi, h, dam)), 2 * h + 1.2
    return kv.rong_chu(text, h, dam), h


def ve_so_hieu_cot(msp, ten: str, tam, k: float) -> None:
    loai = "so_hieu_cot"
    h = kv.CHU[loai][1]
    if "/" in ten:
        tren, duoi = ten.rsplit("/", 1)
        w, _ = _hop_chu(ten, loai)
        g = 0.6 * k                       # khe giữa chữ và gạch phân số (mm giấy)
        nho_ra = 0.4 * k                     # gạch dài hơn chữ mỗi bên
        _chu(msp, tren, (tam[0], tam[1] + g), loai, k, "DZ_SO_HIEU_COT", CL.BOTTOM_CENTER)
        msp.add_line((tam[0] - w / 2 * k - nho_ra, tam[1]), (tam[0] + w / 2 * k + nho_ra, tam[1]),
                     dxfattribs={"layer": "DZ_SO_HIEU_COT", "lineweight": 25})
        _chu(msp, duoi, (tam[0], tam[1] - g), loai, k, "DZ_SO_HIEU_COT", CL.TOP_CENTER)
    else:
        _chu(msp, ten, tam, loai, k, "DZ_SO_HIEU_COT", CL.MIDDLE_CENTER)


# ---------------- tuyến ----------------
def _phap_tuyen(pts, i):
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


def _vi_tri_hop(p, n, cach, w, h, k):
    """Đặt hộp chữ (w×h mm) bên cạnh p theo hướng n, mép gần cách p 'cach' mm."""
    # khoảng từ tâm hộp tới mép theo hướng n (hộp chữ nhật nằm ngang)
    ban_kinh = abs(n[0]) * w / 2 + abs(n[1]) * h / 2
    d = (cach + ban_kinh) * k
    return p[0] + n[0] * d, p[1] + n[1] * d


def ve_tuyen(msp, tuyen: Tuyen, ty_le: int) -> tuple[float, float, float, float]:
    """Vẽ một tuyến vào modelspace. Trả về bbox (xmin, ymin, xmax, ymax) theo m."""
    k = ty_le / 1000.0                       # 1 mm giấy = k mét
    r = kv.KICH_THUOC_COT / 2
    pts = tuyen.toa_do()
    n_cot = len(pts)

    # dây: từng khoảng cột, cắt ngắn ở mép ký hiệu để vòng tròn cột mới không bị gạch qua
    for i in range(1, n_cot):
        a, b = pts[i - 1], pts[i]
        L = math.dist(a, b)
        if L < 1e-9:
            continue
        ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        cat = min(r * k, L / 3)
        p0 = (a[0] + ux * cat, a[1] + uy * cat)
        p1 = (b[0] - ux * cat, b[1] - uy * cat)
        layer, lt, lw, _ = kv.NET_DAY.get(tuyen.cot[i].trang_thai_day, kv.NET_DAY["Xây mới"])
        msp.add_lwpolyline([p0, p1], dxfattribs={
            "layer": layer, "linetype": "BYLAYER", "lineweight": -1})

        # chiều dài khoảng cột: chữ ngang, phía phải tuyến (ngược phía số hiệu cột)
        nx, ny = -uy, ux
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        s = f"{L:.0f}"
        w, h = _hop_chu(s, "khoang_cot")
        _chu(msp, s, _vi_tri_hop(mid, (-nx, -ny), kv.CACH_CHU_KC, w, h, k),
             "khoang_cot", k, "DZ_KHOANG_COT")

    for i, (c, p) in enumerate(zip(tuyen.cot, pts)):
        msp.add_blockref(ten_block_cot(c.trang_thai, c.loai_cot), p, dxfattribs={
            "layer": "DZ_COT", "xscale": k, "yscale": k})
        n = _phap_tuyen(pts, i)
        w, h = _hop_chu(c.ten, "so_hieu_cot")
        cach = kv.CACH_CHU_COT + (2 * r + 0.2 if c.trang_thai == "Thay mới" else 0)
        ve_so_hieu_cot(msp, c.ten, _vi_tri_hop(p, n, cach, w, h, k), k)

    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    pad = LE_CHU_MM * k
    return min(xs) - pad, min(ys) - pad, max(xs) + pad, max(ys) + pad


# ---------------- tỷ lệ & layout ----------------
def chon_ty_le(du_an: DuAn, cao_gc: float = kt.CAO_GC) -> tuple[int, tuple[float, float, float, float]]:
    """Chọn (tỷ lệ, vùng giấy đặt tuyến). Giữ tỷ lệ người dùng nếu tuyến vừa khung A3,
    ngược lại tăng lên tỷ lệ chuẩn kế tiếp."""
    vung = kt.cac_vung_tuyen(cao_gc)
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


def _chu_giai(du_an: DuAn):
    day = {c.trang_thai_day for t in du_an.tuyen for c in t.cot[1:]}
    cot = {c.trang_thai for t in du_an.tuyen for c in t.cot}
    return kt.chu_giai_mac_dinh(du_an.thong_tin.cap_dien_ap, day, cot)


def ve_layout_a3(doc, du_an: DuAn, ty_le: int, bbox_tuyen, vung, chu_giai) -> None:
    """Layout A3: khung, khung tên, ghi chú, viewport nhìn vào tuyến."""
    blk_kt = kt.tao_block_khung_ten(doc)
    blk_gc = kt.tao_block_ghi_chu(doc, chu_giai, kv.NET_DAY)

    doc.layouts.rename("Layout1", "A3_MAT_BANG")
    lay = doc.layouts.get("A3_MAT_BANG")
    # Trang in sẵn: DWG To PDF, A3 tràn lề, tỷ lệ 1:1, in đen trắng theo độ dày nét
    lay.page_setup(size=kt.KHO, margins=(0, 0, 0, 0), units="mm", scale=(1, 1),
                   name=TRANG_IN[0], device=TRANG_IN[1])
    ps = lay.dxf_layout.dxf
    ps.current_style_sheet = TRANG_IN[2]
    ps.plot_layout_flags = 16 | 32 | 128      # tỷ lệ chuẩn, theo plot style, in độ dày nét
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
    doc.header["$INSUNITS"] = 6
    doc.header["$LTSCALE"] = 1.0
    doc.header["$PSLTSCALE"] = 1          # nét đứt trong viewport tính theo mm giấy
    doc.header["$LWDISPLAY"] = 1
    ten_lt, mau, mo_ta = kv.NET_AN
    doc.linetypes.add(ten_lt, pattern=mau, description=mo_ta)
    kt.tao_kieu_chu(doc)
    for layer, lt, lw, mau_aci in kv.NET_DAY.values():
        doc.layers.add(layer, color=mau_aci, linetype=lt, lineweight=int(round(lw * 100)))
    for ten, (mau_aci, lw) in LAYER_KHAC.items():
        doc.layers.add(ten, color=mau_aci, lineweight=int(round(lw * 100)))
    vp_layer = doc.layers.add("VIEWPORT", color=8)
    vp_layer.dxf.plot = 0                 # không in khung viewport
    _tao_block_ky_hieu(doc)

    msp = doc.modelspace()
    chu_giai = _chu_giai(du_an)
    ty_le, vung = chon_ty_le(du_an, kt.cao_ghi_chu(chu_giai))
    bbox = None
    for t in du_an.tuyen:
        if not t.cot:
            continue
        b = ve_tuyen(msp, t, ty_le)
        bbox = b if bbox is None else (min(bbox[0], b[0]), min(bbox[1], b[1]),
                                       max(bbox[2], b[2]), max(bbox[3], b[3]))
    ve_layout_a3(doc, du_an, ty_le, bbox or (0, 0, 1, 1), vung, chu_giai)
    return doc, ty_le


def xuat_dxf(du_an: DuAn, path: str | Path) -> tuple[Path, int]:
    """Ghi DXF. Trả về (đường dẫn, tỷ lệ thực dùng)."""
    doc, ty_le = tao_ban_ve(du_an)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    doc.saveas(path)
    return Path(path), ty_le


# Máy không cài Arial/Times (vd máy chủ Linux): ảnh xem trước dùng Liberation – bộ phông
# có kích thước chữ trùng Arial/Times New Roman. Máy Windows có phông thật thì không đổi gì.
PHONG_THAY_THE = {
    "LiberationSans-Regular.ttf": "arial.ttf",
    "LiberationSans-Bold.ttf": "arialbd.ttf",
    "LiberationSerif-Regular.ttf": "times.ttf",
    "LiberationSerif-Bold.ttf": "timesbd.ttf",
}


def _chuan_bi_phong_xem_truoc() -> None:
    from ezdxf.fonts import fonts
    fonts.font_manager.add_synonyms(PHONG_THAY_THE, reverse=False)


def _bu_net_dut_xem_truoc(doc, lay) -> None:
    """Bộ dựng ảnh (ezdxf) nhân nét đứt trong viewport thêm một lần tỷ lệ, khác AutoCAD.
    Chỉ sửa bản sao trong bộ nhớ để ảnh khớp bản in AutoCAD; file DXF giữ nguyên."""
    vps = [v for v in lay.query("VIEWPORT") if v.dxf.id != 1 and v.dxf.height > 0]
    if not vps:
        return
    k = vps[0].dxf.view_height / vps[0].dxf.height        # mét model / mm giấy
    for e in doc.modelspace():
        if e.dxf.is_supported("ltscale"):
            e.dxf.ltscale = e.dxf.get("ltscale", 1.0) / k


def _ve_trang_a3(path_dxf: str | Path, path_out: str | Path, dpi: int) -> Path:
    """Dựng layout A3 ra file ảnh/PDF đúng khổ 420×297 mm.
    Khớp bản in AutoCAD: phông cùng kích thước Arial/Times, nét đứt đúng mm giấy."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from ezdxf.addons.drawing import Frontend, RenderContext
    from ezdxf.addons.drawing.config import (BackgroundPolicy, ColorPolicy, Configuration,
                                             LineweightPolicy)
    from ezdxf.addons.drawing.matplotlib import MatplotlibBackend

    doc = ezdxf.readfile(path_dxf)
    lay = doc.paperspace("A3_MAT_BANG") if "A3_MAT_BANG" in doc.layout_names() else doc.modelspace()
    _chuan_bi_phong_xem_truoc()
    if lay.name != "Model":
        _bu_net_dut_xem_truoc(doc, lay)
    W, H = kt.KHO
    fig = plt.figure(figsize=(W / 25.4, H / 25.4))
    ax = fig.add_axes([0, 0, 1, 1])
    cfg = Configuration(background_policy=BackgroundPolicy.WHITE, color_policy=ColorPolicy.BLACK,
                        lineweight_policy=LineweightPolicy.ABSOLUTE)
    Frontend(RenderContext(doc), MatplotlibBackend(ax), config=cfg).draw_layout(lay, finalize=True)
    if lay.name != "Model":
        ax.set_xlim(0, W)
        ax.set_ylim(0, H)
    fig.set_size_inches(W / 25.4, H / 25.4)     # backend có thể đổi cỡ hình – trả về đúng A3
    fig.savefig(path_out, dpi=dpi)
    plt.close(fig)
    return Path(path_out)


def xuat_png(path_dxf: str | Path, path_png: str | Path, dpi: int = 200) -> Path:
    """Ảnh xem trước / gửi duyệt (A3, mặc định 200 dpi ≈ 3300×2340 điểm ảnh)."""
    return _ve_trang_a3(path_dxf, path_png, dpi)


def xuat_pdf(path_dxf: str | Path, path_pdf: str | Path) -> Path:
    """PDF vector khổ A3 ngang, in 1:1 ra giấy A3 đúng kích thước chữ và nét."""
    return _ve_trang_a3(path_dxf, path_pdf, 300)
