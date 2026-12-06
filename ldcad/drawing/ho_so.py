"""Bộ hồ sơ bản vẽ trong MỘT file DXF: mỗi tờ một layout A3, kèm tờ danh mục bản vẽ.

Thứ tự tờ:
  00  Danh mục bản vẽ
  01  Mặt bằng tuyến (viewport nhìn vào Model, đúng tỷ lệ)
  02… Bảng kê cột
  …   Liệt kê vật liệu từng vị trí cột
  …   Tổng hợp khối lượng vật liệu (sơ bộ)
Bảng dài tự chia nhiều tờ. Số liệu các bảng lấy từ đúng các hàm lập bảng Excel (core/bom.py,
core/bang_ke.py) nên bản vẽ và Excel không lệch nhau.

Ký hiệu bản vẽ từng tờ: lấy ô "Bản vẽ số" của dự án làm ký hiệu TỜ MẶT BẰNG rồi đánh số tiếp
("…-BS-01" -> 01, 02, 03…); ô đó không kết thúc bằng số thì thêm "-01", "-02"…; để trống thì chỉ
ghi số thứ tự. Tờ danh mục mang số 00.  [GIẢ ĐỊNH về cách đánh số – chỉnh theo quy định của Điện lực]
"""
from __future__ import annotations

import re
from pathlib import Path

from ..core import bang_ke
from ..core.bom import (TIEU_DE_TONG_HOP, cau_truc_cot, ghi_chu_tong_hop, lap_bang_vat_tu, lap_liet_ke,
                        tieu_de_liet_ke)
from ..core.config import doc_cau_hinh, doc_cong_ty
from ..core.models import DuAn
from .bang import Bang, chia_to, ve_bang
from .plan import dung_khung_giay, dung_mat_bang, ve_layout_a3
from .quy_cach import lay_quy_cach
from .quy_cach.chung import To

MA_DANH_MUC, MA_MAT_BANG = "DANH_MUC", "MAT_BANG"


def _toa_do(v) -> str:
    """Tọa độ ghi 2 số lẻ (cm); số liệu nhập tới mm thì ghi đủ 3 số lẻ."""
    if v is None:
        return ""
    s = f"{v:.3f}"
    return (s[:-1] if s.endswith("0") else s).replace(".", ",")


def bang_ke_cot(du_an: DuAn) -> Bang:
    dong: list = []
    nhieu_tuyen = len(du_an.tuyen) > 1
    for stt, t in enumerate(du_an.tuyen, start=1):
        if nhieu_tuyen:
            dong.append(f"{stt}. {t.ten.upper()}")
        for d in bang_ke.lap_bang_ke_cot(t):
            dong.append({**d, "x": _toa_do(d["x"]), "y": _toa_do(d["y"])})
    return Bang(bang_ke.TIEU_DE, bang_ke.CAU_TRUC, dong, bang_ke.ghi_chu_bang_ke(du_an),
                can_trai=("ghi_chu",), ma="BANG_KE_COT")


def bang_liet_ke(du_an: DuAn) -> Bang:
    dong: list = []
    for stt, t in enumerate(du_an.tuyen, start=1):
        dong.append(f"{stt}. {t.ten.upper()}")
        dong.extend(lap_liet_ke(t, du_an.thong_tin.day_dan))
    return Bang(tieu_de_liet_ke(du_an), cau_truc_cot(du_an), dong, ma="LIET_KE_VAT_LIEU")


def bang_tong_hop(du_an: DuAn, cfg: dict) -> Bang:
    cau_truc = [("STT", [("", "stt", 12)]), ("Nhóm", [("", "nhom", 62)]), ("Mã vật tư", [("", "ma", 86)]),
                ("Đơn vị", [("", "don_vi", 22)]), ("Số lượng", [("", "so_luong", 28)])]
    dong = [{"stt": i, "nhom": nhom, "ma": ma, "don_vi": dv, "so_luong": sl}
            for i, (nhom, ma, dv, sl) in enumerate(lap_bang_vat_tu(du_an, cfg), start=1)]
    return Bang(TIEU_DE_TONG_HOP, cau_truc, dong, ghi_chu_tong_hop(cfg), can_trai=("nhom", "ma"),
                rong=280.0, ma="TONG_HOP_VAT_LIEU")


def bang_danh_muc(cac_to: list[To]) -> Bang:
    cau_truc = [("STT", [("", "stt", 14)]), ("Tên bản vẽ", [("", "ten", 160)]),
                ("Ký hiệu bản vẽ", [("", "ky_hieu", 70)]), ("Tỷ lệ", [("", "ty_le", 26)]),
                ("Ghi chú", [("", "ghi_chu", 60)])]
    dong = [{"stt": i, "ten": t.ten, "ky_hieu": t.ky_hieu, "ty_le": t.ty_le, "ghi_chu": t.ghi_chu}
            for i, t in enumerate(cac_to, start=1)]
    return Bang("DANH MỤC BẢN VẼ", cau_truc, dong, can_trai=("ten",), rong=330.0, ma=MA_DANH_MUC)


def danh_so(so_ban_ve: str):
    """Cách đánh ký hiệu các tờ từ ô 'Bản vẽ số'. Trả về (hàm số thứ tự -> ký hiệu, ký hiệu tờ danh mục).
    '2025-CQT-BS-01' -> 01, 02…; 'ABC' -> ABC-01, ABC-02…; '' -> 01, 02…; danh mục: …00."""
    s = (so_ban_ve or "").strip()
    m = re.match(r"^(.*?)(\d+)$", s)
    if m:
        dau, bat_dau, rong = m.group(1), int(m.group(2)), len(m.group(2))
    else:
        dau, bat_dau, rong = (s + "-" if s else ""), 1, 2

    def ky_hieu(i: int) -> str:                       # i = 0 là tờ mặt bằng
        return f"{dau}{bat_dau + i:0{rong}d}"

    if bat_dau == 0:                                  # người dùng đã đánh từ 00: danh mục giữ 00, các tờ lùi 1 số
        return (lambda i: f"{dau}{i + 1:0{rong}d}"), f"{dau}{0:0{rong}d}"
    return ky_hieu, f"{dau}{0:0{rong}d}"


def _ten_to(tieu_de: str, j: int, n: int) -> str:
    return tieu_de if n == 1 else f"{tieu_de} (tờ {j}/{n})"


def tao_ho_so(du_an: DuAn, cfg: dict | None = None, cong_ty: dict | None = None):
    """Trả về (bản vẽ, tỷ lệ mặt bằng, danh sách tờ theo thứ tự layout)."""
    qc = lay_quy_cach(du_an.thong_tin.quy_cach)
    cfg = doc_cau_hinh() if cfg is None else cfg
    cong_ty = doc_cong_ty() if cong_ty is None else cong_ty
    doc, ty_le, bbox, vung = dung_mat_bang(du_an, qc)
    vung_bang = qc.vung_bang()
    tt = du_an.thong_tin
    ky_hieu, ky_hieu_dm = danh_so(tt.so_ban_ve)

    # ---- danh sách tờ (trừ danh mục): (tờ, bảng, các dòng của tờ, là tờ cuối của bảng) ----
    muc = [(To("", tt.ten_ban_ve or qc.ten_mat_bang(du_an), ty_le=f"1/{ty_le}", chu_giai=True), None, None, False)]
    ma_layout = [MA_MAT_BANG]
    for bang in (bang_ke_cot(du_an), bang_liet_ke(du_an), bang_tong_hop(du_an, cfg)):
        if not bang.dong:
            continue
        cac_trang = chia_to(bang, vung_bang)
        for j, dong in enumerate(cac_trang, start=1):
            muc.append((To("", _ten_to(bang.tieu_de, j, len(cac_trang))), bang, dong, j == len(cac_trang)))
            ma_layout.append(bang.ma if len(cac_trang) == 1 else f"{bang.ma}_{j}")
    for i, (to, *_rest) in enumerate(muc):
        to.ky_hieu = ky_hieu(i)

    # ---- tờ danh mục đứng đầu ----
    dm = bang_danh_muc([m[0] for m in muc])
    trang_dm = chia_to(dm, vung_bang)
    dau = [(To("", _ten_to(dm.tieu_de, j, len(trang_dm)), ky_hieu=ky_hieu_dm), dm, dong, j == len(trang_dm))
           for j, dong in enumerate(trang_dm, start=1)]
    ma_dau = [MA_DANH_MUC if len(trang_dm) == 1 else f"{MA_DANH_MUC}_{j}" for j in range(1, len(trang_dm) + 1)]
    tat_ca = dau + muc
    so_to = len(dau)                                  # số thứ tự layout: danh mục 00, mặt bằng 01…
    for i, ((to, *_rest), ma) in enumerate(zip(tat_ca, ma_dau + ma_layout)):
        to.layout = f"{max(0, i - so_to + 1):02d}_{ma}"

    # ---- dựng từng layout ----
    for i, (to, bang, dong, cuoi) in enumerate(tat_ca):
        if i == 0:
            doc.layouts.rename("Layout1", to.layout)
            lay = doc.layouts.get(to.layout)
        else:
            lay = doc.layouts.new(to.layout)
        lay.dxf_layout.dxf.taborder = i + 1
        if bang is None:
            ve_layout_a3(doc, du_an, ty_le, bbox, vung, qc, cong_ty, lay=lay, to=to)
        else:
            dung_khung_giay(lay, qc)
            qc.ve_khung(doc, lay, du_an, ty_le, cong_ty, to)
            ve_bang(lay, vung_bang, bang, dong, tieu_de=to.ten, ve_ghi_chu=cuoi)
    return doc, ty_le, [m[0] for m in tat_ca]


def xuat_ho_so(du_an: DuAn, path: str | Path, cfg: dict | None = None, cong_ty: dict | None = None):
    """Ghi bộ hồ sơ ra một file DXF. Trả về (đường dẫn, tỷ lệ mặt bằng, danh sách tờ)."""
    doc, ty_le, cac_to = tao_ho_so(du_an, cfg, cong_ty)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    doc.saveas(path)
    return Path(path), ty_le, cac_to
