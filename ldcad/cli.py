"""Chạy không giao diện:  python -m ldcad.cli samples/mau_10_cot.xlsx -o output [--ho-so --pdf --png]
Nhập tọa độ rồi xuất:    python -m ldcad.cli tuyen.xlsx -o output --toa-do tuyen.kml --kinh-tuyen-truc 106.5 --ho-so"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .core.bom import canh_bao_vat_lieu, ghi_bang_vat_lieu
from .core.checks import kiem_tra, kiem_tra_thong_tin
from .core.config import chuan_bi_dau_ra, doc_cau_hinh, doc_cong_ty
from .core.excel_io import LoiNhapLieu, doc_excel, ghi_excel
from .core.toa_do import doc_diem, doc_goc, doi_sang_vn2000, gan_toa_do, goi_y_cach_gan, mo_ta_he_toa_do
from .drawing.ho_so import xuat_ho_so
from .drawing.plan import xuat_dxf, xuat_pdf, xuat_png, xuat_png_tung_to


def main(argv=None) -> int:
    chuan_bi_dau_ra()
    ap = argparse.ArgumentParser(description="Sinh mặt bằng tuyến + bảng vật tư từ Excel")
    ap.add_argument("excel")
    ap.add_argument("-o", "--out", default="output")
    ap.add_argument("--png", action="store_true", help="xuất thêm ảnh xem trước PNG")
    ap.add_argument("--pdf", action="store_true", help="xuất thêm PDF khổ A3 để nộp")
    ap.add_argument("--ho-so", action="store_true",
                    help="xuất thêm bộ hồ sơ: một DXF nhiều layout (danh mục, mặt bằng, bảng kê cột, bảng vật liệu)")
    ap.add_argument("--toa-do", metavar="FILE",
                    help="nhập tọa độ cột từ KML/KMZ/Excel/CSV (kinh độ, vĩ độ WGS-84), đổi sang VN-2000")
    ap.add_argument("--kinh-tuyen-truc", metavar="ĐỘ", help="kinh tuyến trục của tỉnh, vd 106.5 hoặc 106°30'")
    ap.add_argument("--mui", type=int, choices=(3, 6), default=3, help="múi chiếu (độ), mặc định 3")
    ap.add_argument("--cach-gan", choices=("ten", "thu_tu", "thay"),
                    help="đưa điểm vào tuyến: theo tên cột / theo thứ tự / thay cả tuyến (mặc định: tự chọn)")
    a = ap.parse_args(argv)

    try:
        du_an = doc_excel(a.excel)
        if a.toa_do:
            if not a.kinh_tuyen_truc:
                raise LoiNhapLieu("Nhập tọa độ cần --kinh-tuyen-truc (kinh tuyến trục của tỉnh)")
            kt = doc_goc(a.kinh_tuyen_truc, "Kinh tuyến trục")
            ds_diem, mo_ta = doc_diem(a.toa_do)
            tuyen = du_an.tuyen[0]
            cach = a.cach_gan or goi_y_cach_gan(tuyen.cot, ds_diem)
            tin = doi_sang_vn2000(ds_diem, kt, a.mui)
            tuyen.cot, tin_gan = gan_toa_do(tuyen.cot, ds_diem, cach)
            du_an.thong_tin.he_toa_do = mo_ta_he_toa_do(kt, a.mui)
            print(f"[Tọa độ] {Path(a.toa_do).name}: {mo_ta} -> {du_an.thong_tin.he_toa_do}")
            for dong in tin_gan + tin:
                print(f"[Tọa độ] {dong}")
            luu = ghi_excel(du_an, Path(a.out) / f"{Path(a.excel).stem}_co_toa_do.xlsx")
            print(f"Đã lưu số liệu kèm tọa độ: {luu}")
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
    if a.ho_so:
        hs, _, cac_to = xuat_ho_so(du_an, out / f"{ten}_ho_so.dxf", cfg)
        print(f"Đã xuất bộ hồ sơ {len(cac_to)} tờ: {hs}")
        for to in cac_to:
            print(f"   {to.layout:<24} {to.ky_hieu:<22} {to.ten}")
        if a.pdf:
            print(f"Đã xuất: {xuat_pdf(hs, out / f'{ten}_ho_so.pdf')}")
        if a.png:
            for f in xuat_png_tung_to(hs, out):
                print(f"Đã xuất: {f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
