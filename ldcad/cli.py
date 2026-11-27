"""Chạy không giao diện:  python -m ldcad.cli samples/mau_10_cot.xlsx -o output"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .core.bom import ghi_bang_vat_tu
from .core.checks import kiem_tra
from .core.config import doc_cau_hinh
from .core.excel_io import doc_excel
from .drawing.plan import xuat_dxf, xuat_png


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Sinh mặt bằng tuyến + bảng vật tư từ Excel")
    ap.add_argument("excel")
    ap.add_argument("-o", "--out", default="output")
    ap.add_argument("--png", action="store_true", help="xuất thêm ảnh xem trước PNG")
    a = ap.parse_args(argv)

    du_an = doc_excel(a.excel)
    cfg = doc_cau_hinh()
    co_loi = False
    for t in du_an.tuyen:
        for cb in kiem_tra(t, cfg):
            print(cb)
            co_loi |= cb.muc == "Lỗi"
    if co_loi:
        print("Có lỗi nhập liệu, dừng xuất.")
        return 1
    out = Path(a.out)
    ten = Path(a.excel).stem
    dxf = xuat_dxf(du_an, out / f"{ten}_mat_bang.dxf")
    vt = ghi_bang_vat_tu(du_an, cfg, out / f"{ten}_vat_tu.xlsx")
    print(f"Đã xuất: {dxf}\nĐã xuất: {vt}")
    if a.png:
        print(f"Đã xuất: {xuat_png(dxf, out / f'{ten}_mat_bang.png')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
