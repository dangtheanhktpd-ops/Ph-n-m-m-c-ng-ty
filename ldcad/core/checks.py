"""Kiểm tra số liệu tuyến trước khi xuất bản vẽ."""
from __future__ import annotations

from dataclasses import dataclass

from .models import CHUC_NANG, TRANG_THAI_COT, TRANG_THAI_DAY, Tuyen


@dataclass
class CanhBao:
    muc: str        # "Lỗi" | "Cảnh báo"
    cot: str        # tên cột liên quan ("" nếu chung)
    noi_dung: str

    def __str__(self) -> str:
        vt = f"Cột {self.cot}: " if self.cot else ""
        return f"[{self.muc}] {vt}{self.noi_dung}"


LA_NEO = {"Néo thẳng", "Néo góc", "Néo cuối"}


def kiem_tra(tuyen: Tuyen, cfg: dict[str, float]) -> list[CanhBao]:
    kq: list[CanhBao] = []
    ds = tuyen.cot
    if len(ds) < 2:
        kq.append(CanhBao("Lỗi", "", "Tuyến cần ít nhất 2 cột"))
        return kq

    # trùng tên
    da_gap = set()
    for c in ds:
        if c.ten in da_gap:
            kq.append(CanhBao("Lỗi", c.ten, "Trùng tên cột"))
        da_gap.add(c.ten)

    dung_xy = tuyen.dung_xy()
    if tuyen.xy_mot_phan():
        kq.append(CanhBao("Cảnh báo", "", "Chỉ một số cột có X,Y – đang bỏ qua tọa độ, vẽ theo khoảng cột + góc lái"))
    goc = tuyen.goc_lai_thuc()
    for i, c in enumerate(ds):
        if not c.loai_cot:
            kq.append(CanhBao("Lỗi", c.ten, "Chưa nhập loại cột"))
        if c.chuc_nang not in CHUC_NANG:
            kq.append(CanhBao("Lỗi", c.ten, f"Chức năng '{c.chuc_nang}' không hợp lệ ({', '.join(CHUC_NANG)})"))
        if c.trang_thai not in TRANG_THAI_COT:
            kq.append(CanhBao("Lỗi", c.ten, f"Trạng thái cột '{c.trang_thai}' không hợp lệ ({', '.join(TRANG_THAI_COT)})"))
        if i > 0 and c.trang_thai_day not in TRANG_THAI_DAY:
            kq.append(CanhBao("Lỗi", c.ten, f"Trạng thái dây '{c.trang_thai_day}' không hợp lệ ({', '.join(TRANG_THAI_DAY)})"))
        if i > 0 and not dung_xy and (c.khoang_cot is None or c.khoang_cot <= 0):
            kq.append(CanhBao("Lỗi", c.ten, "Thiếu khoảng cột"))
        if c.chuc_nang == "Đỡ" and abs(goc[i]) > cfg["goc_toi_da_cot_do"]:
            kq.append(CanhBao("Cảnh báo", c.ten,
                              f"Góc lái {goc[i]:g}° > {cfg['goc_toi_da_cot_do']:g}° nhưng đang là cột đỡ"))
        if c.chuc_nang == "Néo góc" and abs(goc[i]) < 0.5:
            kq.append(CanhBao("Cảnh báo", c.ten, "Cột néo góc nhưng góc lái = 0"))

    for dau_cuoi in (ds[0], ds[-1]):
        if dau_cuoi.chuc_nang != "Néo cuối":
            kq.append(CanhBao("Cảnh báo", dau_cuoi.ten, "Cột đầu/cuối tuyến nên là néo cuối"))

    # khoảng cột (theo hình học thực tế)
    kc = tuyen.khoang_cot_thuc()
    for i, d in enumerate(kc):
        ten = f"{ds[i].ten}–{ds[i + 1].ten}"
        if d < 1e-6:
            kq.append(CanhBao("Lỗi", ds[i + 1].ten, f"Cột {ds[i].ten} và {ds[i + 1].ten} trùng vị trí"))
        elif d > cfg["kc_toi_da"]:
            kq.append(CanhBao("Cảnh báo", ds[i + 1].ten, f"Khoảng cột {ten} = {d:.1f} m > {cfg['kc_toi_da']:g} m"))
        elif d < cfg["kc_canh_bao_ngan"]:
            kq.append(CanhBao("Cảnh báo", ds[i + 1].ten, f"Khoảng cột {ten} = {d:.1f} m ngắn bất thường"))

    # khoảng néo
    tich = 0.0
    neo_truoc = ds[0].ten
    for i, d in enumerate(kc):
        tich += d
        c = ds[i + 1]
        if c.chuc_nang in LA_NEO:
            if tich > cfg["kc_neo_toi_da"]:
                kq.append(CanhBao("Cảnh báo", c.ten, f"Khoảng néo {neo_truoc}–{c.ten} = {tich:.0f} m > {cfg['kc_neo_toi_da']:g} m"))
            tich = 0.0
            neo_truoc = c.ten
    return kq


def kiem_tra_thong_tin(thong_tin) -> list[CanhBao]:
    """Kiểm tra phần thông tin dự án (ngoài số liệu cột)."""
    from ..drawing.quy_cach import DANH_SACH
    kq = []
    ten = (thong_tin.quy_cach or "").strip()
    if ten and ten not in DANH_SACH:              # để trống = dùng quy cách mặc định
        kq.append(CanhBao("Lỗi", "", f"Quy cách Điện lực '{thong_tin.quy_cach}' chưa có "
                                     f"(đang có: {', '.join(DANH_SACH)})"))
    return kq
