"""Chạy không giao diện:  python -m ldcad.cli samples/mau_10_cot.xlsx -o output"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .core.bom import canh_bao_vat_lieu, ghi_bang_vat_lieu
from .core.checks import kiem_tra, kiem_tra_thong_tin
from .core.config import chuan_bi_dau_ra, doc_cau_hinh, doc_cong_ty
from .core.excel_io import LoiNhapLieu, doc_excel
from .drawing.plan import xuat_dxf, xuat_pdf, xuat_png


def main(argv=None) -> int:
    chuan_bi_dau_ra()
    ap = argparse.ArgumentParser(description="Sinh mặt bằng tuyến + bảng vật tư từ Excel")
    ap.add_argument("excel")
    ap.add_argument("-o", "--out", default="output")
    ap.add_argument("--png", action="store_true", help="xuất thêm ảnh xem trước PNG")
    ap.add_argument("--pdf", action="store_true", help="xuất thêm PDF khổ A3 để nộp")
    a = ap.parse_args(argv)

    try:
        du_an = doc_excel(a.excel)
    except LoiNhapLieu as e:
        print(f"[Lỗi] {e}")
        return 1
    for s in du_an.canh_bao_nhap:
        print(f"[Khi đọc file] {s}")
    cfg = doc_cau_hinh()
    loi_ct = doc_cong_ty().get("_loi")
    if loi_ct:
        print(f"[Cảnh báo] {loi_ct} – khung tên để trống tên đơn vị")
    co_loi = False
    for cb in kiem_tra_thong_tin(du_an.thong_tin):
        print(cb)
        co_loi |= cb.muc == "Lỗi"
    for t in du_an.tuyen:
        for cb in kiem_tra(t, cfg):
            print(cb)
            co_loi |= cb.muc == "Lỗi"
    if co_loi:
        print("Có lỗi nhập liệu, dừng xuất.")
        return 1
    for s in canh_bao_vat_lieu(du_an):
        print(f"[Vật liệu] {s}")
    out = Path(a.out)
    ten = Path(a.excel).stem
    dxf, ty_le = xuat_dxf(du_an, out / f"{ten}_mat_bang.dxf")
    if ty_le != du_an.thong_tin.ty_le:
        print(f"Lưu ý: tuyến không vừa khổ A3 ở 1/{du_an.thong_tin.ty_le}, đã dùng tỷ lệ 1/{ty_le}")
    vt = ghi_bang_vat_lieu(du_an, cfg, out / f"{ten}_vat_lieu.xlsx")
    print(f"Đã xuất: {dxf}\nĐã xuất: {vt}")
    if a.png:
        print(f"Đã xuất: {xuat_png(dxf, out / f'{ten}_mat_bang.png')}")
    if a.pdf:
        print(f"Đã xuất: {xuat_pdf(dxf, out / f'{ten}_mat_bang.pdf')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
