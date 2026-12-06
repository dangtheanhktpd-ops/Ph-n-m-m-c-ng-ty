"""Sinh bản vẽ mặt bằng tuyến (DXF).

- Tuyến vẽ ở Model (đơn vị m). Nét, ký hiệu, nhãn cột, ghi chú, khung tên lấy theo
  BỘ QUY CÁCH của Điện lực mà dự án chọn (thư mục quy_cach/), nhân theo tỷ lệ để in
  ra đúng kích thước.
- Khung A3 + khung tên + ghi chú ở Layout "A3_MAT_BANG", viewport đúng tỷ lệ.
- Nét đứt dùng PSLTSCALE = 1, LTSCALE = 1: trong Layout nét đứt tính theo mm giấy,
  nên in ra đúng độ dài gạch ở mọi tỷ lệ viewport, không bị dính thành nét liền.
"""
from __future__ import annotations

import math
from pathlib import Path

import ezdxf

from ..core.config import doc_cong_ty
from ..core.models import DuAn, Tuyen
from .quy_cach import QuyCach, lay_quy_cach
from .quy_cach.chung import KHO_A3, huong_nhan, tao_kieu_chu

# layer chung: tên -> (màu ACI, độ dày nét mm)
LAYER_KHAC = {
    "DZ_COT": (7, 0.25),
    "DZ_SO_HIEU_COT": (7, 0.18),
    "DZ_KHOANG_COT": (7, 0.18),
    "DZ_GHI_CHU_DAY": (7, 0.18),
    "KHUNG_TEN": (7, 0.18),
    "BANG": (7, 0.18),                # bảng trên các tờ danh mục, bảng kê cột, bảng vật liệu
}

# (khổ giấy, máy in, bảng nét in) cho trang in A3 – Plot/Publish ra PDF trong AutoCAD
TRANG_IN = ("ISO_full_bleed_A3", "DWG To PDF.pc3", "monochrome.ctb")

TEN_LAYOUT_MAT_BANG = "A3_MAT_BANG"       # tên layout của bản vẽ mặt bằng một tờ

TY_LE_CHUAN = [200, 500, 1000, 2000, 2500, 5000, 10000, 20000, 25000, 50000]


def ve_tuyen(msp, tuyen: Tuyen, ty_le: int, qc: QuyCach, day_mac_dinh: str = ""):
    """Vẽ một tuyến vào modelspace theo bộ quy cách.
    Trả về hình bao (xmin, ymin, xmax, ymax – mét) của tuyến KỂ CẢ nhãn cột, chữ, ghi chú dây."""
    k = ty_le / 1000.0                       # 1 mm giấy = k mét
    r = qc.KICH_THUOC_COT / 2
    pts = tuyen.toa_do()
    n_cot = len(pts)
    vat_can: list[tuple[float, float, float, float]] = []    # hình bao các nhãn đã đặt

    # dây: từng khoảng cột, cắt ngắn ở mép ký hiệu để ký hiệu cột rỗng không bị gạch qua
    for i in range(1, n_cot):
        a, b = pts[i - 1], pts[i]
        L = math.dist(a, b)
        if L < 1e-9:
            continue
        ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        cat = min(r * k, L / 3)
        p0 = (a[0] + ux * cat, a[1] + uy * cat)
        p1 = (b[0] - ux * cat, b[1] - uy * cat)
        layer = qc.net_day(tuyen.cot[i].trang_thai_day)[0]
        msp.add_lwpolyline([p0, p1], dxfattribs={
            "layer": layer, "linetype": "BYLAYER", "lineweight": -1})
        qc.ve_khoang_cot(msp, L, a, b, (-uy, ux), k, vat_can)

    for i, (c, p) in enumerate(zip(tuyen.cot, pts)):
        msp.add_blockref(qc.ten_block_cot(c), p, dxfattribs={
            "layer": "DZ_COT", "xscale": k, "yscale": k})
        qc.ve_nhan_cot(msp, c, p, huong_nhan(pts, i), k, vat_can)
    qc.ve_ghi_chu_day(msp, tuyen, pts, k, day_mac_dinh, vat_can)

    le = 3 * r * k                           # ký hiệu cột (kể cả cột thay mới) + khe hở
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    hop = [(min(xs) - le, min(ys) - le, max(xs) + le, max(ys) + le)] + vat_can
    return (min(h[0] for h in hop), min(h[1] for h in hop),
            max(h[2] for h in hop), max(h[3] for h in hop))


def chon_ty_le(du_an: DuAn, qc: QuyCach | None = None):
    """Chọn (tỷ lệ, vùng giấy đặt tuyến). Giữ tỷ lệ người dùng nếu tuyến vừa khung A3,
    ngược lại tăng lên tỷ lệ chuẩn kế tiếp."""
    qc = qc or lay_quy_cach(du_an.thong_tin.quy_cach)
    vung = qc.cac_vung_tuyen(du_an)
    pts = [p for t in du_an.tuyen for p in t.toa_do()]
    if not pts:
        return du_an.thong_tin.ty_le, vung[0]
    bw = max(p[0] for p in pts) - min(p[0] for p in pts)
    bh = max(p[1] for p in pts) - min(p[1] for p in pts)

    def can(v):
        w, h = v[2] - v[0] - 2 * qc.LE_CHU, v[3] - v[1] - 2 * qc.LE_CHU
        if w <= 0 or h <= 0:
            return math.inf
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


def dung_khung_giay(lay, qc: QuyCach) -> None:
    """Trang in A3 + khung ngoài + khung trong của một layout (tờ nào cũng giống nhau)."""
    # Trang in sẵn: DWG To PDF, A3 tràn lề, tỷ lệ 1:1, in đen trắng theo độ dày nét
    lay.page_setup(size=qc.KHO, margins=(0, 0, 0, 0), units="mm", scale=(1, 1),
                   name=TRANG_IN[0], device=TRANG_IN[1])
    ps = lay.dxf_layout.dxf
    ps.current_style_sheet = TRANG_IN[2]
    ps.plot_layout_flags = 16 | 32 | 128      # tỷ lệ chuẩn, theo plot style, in độ dày nét
    W, H = qc.KHO
    lay.add_lwpolyline([(0, 0), (W, 0), (W, H), (0, H)], close=True,
                       dxfattribs={"layer": "KHUNG_TEN", "lineweight": 13})
    x0, y0, x1, y1 = qc.vung_ve()
    lay.add_lwpolyline([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], close=True,
                       dxfattribs={"layer": "KHUNG_TEN", "lineweight": qc.LW_KHUNG})


def ve_layout_a3(doc, du_an: DuAn, ty_le: int, bbox_tuyen, vung, qc: QuyCach, cong_ty: dict,
                 lay=None, to=None) -> None:
    """Layout A3: khung, khung tên, ghi chú, viewport nhìn vào tuyến.
    lay/to: tờ mặt bằng của bộ hồ sơ; không truyền = bản vẽ một tờ, layout "A3_MAT_BANG"."""
    if lay is None:
        doc.layouts.rename("Layout1", TEN_LAYOUT_MAT_BANG)
        lay = doc.layouts.get(TEN_LAYOUT_MAT_BANG)
    dung_khung_giay(lay, qc)
    x0, y0, x1, y1 = qc.vung_ve()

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

    qc.ve_khung(doc, lay, du_an, ty_le, cong_ty, to)


LE_GIAY = 2.0            # khe hở giữa hình bao tuyến và mép vùng đặt tuyến (mm giấy)


def _dung_model(du_an: DuAn, qc: QuyCach, ty_le: int):
    """Tạo bản vẽ, vẽ các tuyến vào Model ở tỷ lệ cho trước. Trả về (doc, hình bao thật theo mét)."""
    doc = ezdxf.new("R2013", setup=True)
    doc.units = ezdxf.units.M
    doc.header["$INSUNITS"] = 6
    doc.header["$LTSCALE"] = 1.0
    doc.header["$PSLTSCALE"] = 1          # nét đứt trong viewport tính theo mm giấy
    doc.header["$LWDISPLAY"] = 1
    for ten_lt, mau, mo_ta in qc.NET_DUT:
        doc.linetypes.add(ten_lt, pattern=mau, description=mo_ta)
    tao_kieu_chu(doc)
    for layer, lt, lw, mau_aci in dict.fromkeys(qc.NET_DAY.values()):
        doc.layers.add(layer, color=mau_aci, linetype=lt, lineweight=int(round(lw * 100)))
    for ten, (mau_aci, lw) in LAYER_KHAC.items():
        doc.layers.add(ten, color=mau_aci, lineweight=int(round(lw * 100)))
    vp_layer = doc.layers.add("VIEWPORT", color=8)
    vp_layer.dxf.plot = 0                 # không in khung viewport
    qc.tao_block_ky_hieu(doc)

    msp = doc.modelspace()
    bbox = None
    for t in du_an.tuyen:
        if not t.cot:
            continue
        b = ve_tuyen(msp, t, ty_le, qc, du_an.thong_tin.day_dan)
        bbox = b if bbox is None else (min(bbox[0], b[0]), min(bbox[1], b[1]),
                                       max(bbox[2], b[2]), max(bbox[3], b[3]))
    return doc, bbox


def _vung_vua(bbox, ty_le: int, cac_vung):
    """Vùng giấy đầu tiên chứa vừa hình bao tuyến ở tỷ lệ này (None nếu không vùng nào vừa)."""
    k = ty_le / 1000.0
    w, h = (bbox[2] - bbox[0]) / k + 2 * LE_GIAY, (bbox[3] - bbox[1]) / k + 2 * LE_GIAY
    return next((v for v in cac_vung if w <= v[2] - v[0] and h <= v[3] - v[1]), None)


def dung_mat_bang(du_an: DuAn, qc: QuyCach):
    """Vẽ tuyến vào Model ở tỷ lệ vừa khổ A3. Trả về (bản vẽ, tỷ lệ, hình bao tuyến, vùng giấy đặt tuyến).

    Tỷ lệ: bắt đầu từ ước lượng theo vị trí cột, vẽ thử, đo hình bao THẬT (kể cả nhãn cột và
    ghi chú dây); chưa vừa vùng đặt tuyến thì tăng lên tỷ lệ chuẩn kế tiếp và vẽ lại – để không
    có chữ nào nằm đè khung tên, ô ghi chú hay tràn ra ngoài khung."""
    cac_vung = qc.cac_vung_tuyen(du_an)
    ty_le, vung = chon_ty_le(du_an, qc)
    for _ in range(len(TY_LE_CHUAN) + 2):
        doc, bbox = _dung_model(du_an, qc, ty_le)
        if bbox is None:
            break
        vua = _vung_vua(bbox, ty_le, cac_vung)
        if vua is not None:
            vung = vua
            break
        lon_hon = [t for t in TY_LE_CHUAN if t > ty_le]
        ty_le = lon_hon[0] if lon_hon else ty_le * 2
    return doc, ty_le, bbox or (0, 0, 1, 1), vung


def tao_ban_ve(du_an: DuAn, cong_ty: dict | None = None) -> tuple["ezdxf.document.Drawing", int]:
    """Bản vẽ mặt bằng một tờ. Trả về (bản vẽ, tỷ lệ thực dùng). cong_ty: hồ sơ đơn vị thiết kế
    cho khung tên (mặc định đọc templates/cong_ty.xlsx)."""
    qc = lay_quy_cach(du_an.thong_tin.quy_cach)
    cong_ty = doc_cong_ty() if cong_ty is None else cong_ty
    doc, ty_le, bbox, vung = dung_mat_bang(du_an, qc)
    ve_layout_a3(doc, du_an, ty_le, bbox, vung, qc, cong_ty)
    return doc, ty_le


def xuat_dxf(du_an: DuAn, path: str | Path, cong_ty: dict | None = None) -> tuple[Path, int]:
    """Ghi DXF. Trả về (đường dẫn, tỷ lệ thực dùng)."""
    doc, ty_le = tao_ban_ve(du_an, cong_ty)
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


def cac_to_giay(doc) -> list:
    """Các layout giấy CÓ NỘI DUNG, theo thứ tự thẻ (bỏ layout trống do chương trình CAD tự tạo)."""
    kq = []
    for ten in doc.layouts.names_in_taborder():
        lay = doc.layouts.get(ten)
        if ten != "Model" and any(not (e.dxftype() == "VIEWPORT" and e.dxf.get("id", 0) == 1) for e in lay):
            kq.append(lay)
    return kq


def _mo_de_dung(path_dxf: str | Path, ten_layout: str | None = None):
    """Đọc DXF, chuẩn bị phông và nét đứt cho việc dựng ảnh. Trả về (bản vẽ, các layout cần dựng).
    Không có layout giấy nào có nội dung thì dựng Model."""
    doc = ezdxf.readfile(path_dxf)
    _chuan_bi_phong_xem_truoc()
    cac_to = cac_to_giay(doc)
    co_cua_so = next((lay for lay in cac_to if any(v.dxf.get("id", 0) != 1 for v in lay.query("VIEWPORT"))), None)
    if co_cua_so is not None:
        _bu_net_dut_xem_truoc(doc, co_cua_so)             # chỉ một lần cho cả bản vẽ
    if ten_layout is not None:
        cac_to = [lay for lay in cac_to if lay.name == ten_layout]
        if not cac_to:
            raise ValueError(f"Bản vẽ không có layout '{ten_layout}'")
    return doc, cac_to or [doc.modelspace()]


def _dung_hinh(doc, lay):
    """Dựng một layout thành hình matplotlib đúng khổ 420×297 mm.
    Khớp bản in AutoCAD: phông cùng kích thước Arial/Times, nét đứt đúng mm giấy."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from ezdxf.addons.drawing import Frontend, RenderContext
    from ezdxf.addons.drawing.config import (BackgroundPolicy, ColorPolicy, Configuration,
                                             LineweightPolicy)
    from ezdxf.addons.drawing.matplotlib import MatplotlibBackend

    W, H = KHO_A3
    fig = plt.figure(figsize=(W / 25.4, H / 25.4))
    ax = fig.add_axes([0, 0, 1, 1])
    cfg = Configuration(background_policy=BackgroundPolicy.WHITE, color_policy=ColorPolicy.BLACK,
                        lineweight_policy=LineweightPolicy.ABSOLUTE)
    Frontend(RenderContext(doc), MatplotlibBackend(ax), config=cfg).draw_layout(lay, finalize=True)
    if lay.name != "Model":
        ax.set_xlim(0, W)
        ax.set_ylim(0, H)
    fig.set_size_inches(W / 25.4, H / 25.4)     # backend có thể đổi cỡ hình – trả về đúng A3
    return fig


def xuat_png(path_dxf: str | Path, path_png: str | Path, dpi: int = 200, layout: str | None = None) -> Path:
    """Ảnh xem trước / gửi duyệt (A3, mặc định 200 dpi ≈ 3300×2340 điểm ảnh).
    layout: tên tờ cần dựng; không chỉ định = tờ đầu tiên."""
    import matplotlib.pyplot as plt
    doc, cac_to = _mo_de_dung(path_dxf, layout)
    fig = _dung_hinh(doc, cac_to[0])
    fig.savefig(path_png, dpi=dpi)
    plt.close(fig)
    return Path(path_png)


def xuat_png_tung_to(path_dxf: str | Path, thu_muc: str | Path, dpi: int = 200) -> list[Path]:
    """Mỗi tờ của bộ hồ sơ một ảnh PNG, đặt tên theo layout."""
    import matplotlib.pyplot as plt
    doc, cac_to = _mo_de_dung(path_dxf)
    thu_muc = Path(thu_muc)
    thu_muc.mkdir(parents=True, exist_ok=True)
    kq = []
    for lay in cac_to:
        fig = _dung_hinh(doc, lay)
        kq.append(thu_muc / f"{Path(path_dxf).stem}_{lay.name}.png")
        fig.savefig(kq[-1], dpi=dpi)
        plt.close(fig)
    return kq


def xuat_pdf(path_dxf: str | Path, path_pdf: str | Path) -> Path:
    """PDF vector khổ A3 ngang, in 1:1 ra giấy A3 đúng kích thước chữ và nét.
    Bản vẽ nhiều tờ (bộ hồ sơ) -> một file PDF nhiều trang, mỗi tờ một trang, theo thứ tự thẻ."""
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_pdf import PdfPages
    doc, cac_to = _mo_de_dung(path_dxf)
    with PdfPages(path_pdf) as pdf:
        for lay in cac_to:
            fig = _dung_hinh(doc, lay)
            pdf.savefig(fig, dpi=300)
            plt.close(fig)
    return Path(path_pdf)
