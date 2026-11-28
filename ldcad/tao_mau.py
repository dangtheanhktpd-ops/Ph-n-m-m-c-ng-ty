"""Tạo file mẫu: python -m ldcad.tao_mau"""
from pathlib import Path

from .core.config import tao_file_cong_ty, tao_file_mac_dinh
from .core.excel_io import ghi_excel
from .core.models import Cot, DuAn, ThongTin, Tuyen

GOC = Path(__file__).resolve().parents[1]


def du_an_mau() -> DuAn:
    # Số liệu GIẢ, chỉ để chạy thử. Có cố ý 1 khoảng cột 135 m để thấy cảnh báo;
    # đủ các trạng thái cột/dây và 1 tên cột dạng phân số (5/1) để duyệt cách thể hiện.
    ds = [
        Cot("1", "LT-12B", "Néo cuối", None, 0, xa="XNC-22", mong="MT-4", tiep_dia="TĐ-1",
            trang_thai="Hiện có"),
        Cot("2", "LT-12B", "Đỡ", 95, 0, xa="XĐ-22", mong="MT-3", trang_thai="Hiện có", trang_thai_day="Hiện có",
            day="AC-50"),
        Cot("3", "H-8.5", "Đỡ", 100, 2, xa="XĐ-22", mong="MT-3", trang_thai="Hiện có", trang_thai_day="Hiện có",
            day="AC-50"),
        Cot("4", "LT-12C", "Néo thẳng", 105, 0, xa="XNT-22", mong="MT-4", tiep_dia="TĐ-1",
            trang_thai="Thay mới", trang_thai_day="Sửa chữa"),
        Cot("5", "LT-12C", "Néo góc", 90, 30, xa="XNG-22", mong="MT-5", tiep_dia="TĐ-1",
            trang_thai="Hiện có", trang_thai_day="Sửa chữa"),
        Cot("5/1", "LT-12B", "Đỡ", 110, 0, xa="XĐ-22", mong="MT-3", trang_thai_day="Sửa chữa"),
        Cot("7", "LT-12B", "Đỡ", 135, 0, xa="XĐ-22", mong="MT-3"),
        Cot("8", "LT-12C", "Néo góc", 100, -25, xa="XNG-22", mong="MT-5", tiep_dia="TĐ-1"),
        Cot("9", "LT-12B", "Đỡ", 95, 0, xa="XĐ-22", mong="MT-3"),
        Cot("10", "LT-12C", "Néo cuối", 85, 0, xa="XNC-22", mong="MT-4", tiep_dia="TĐ-1"),
    ]
    # Thông tin khung tên để trống theo yêu cầu; chỉ ghi tên công trình chạy thử.
    # Dây dẫn chung của dự án là GIẢ ĐỊNH; 2 khoảng đầu ghi dây riêng để thấy ghi chú dây theo đoạn.
    tt = ThongTin(ten_cong_trinh="Công trình mẫu – chạy thử", cap_dien_ap="22 kV",
                  day_dan="AC70/11-XLPE", so_pha=3, ty_le=2000, quy_cach="Thái Nguyên")
    return DuAn(thong_tin=tt, tuyen=[Tuyen("Tuyến mẫu", 10.0, ds)])


if __name__ == "__main__":
    print(ghi_excel(du_an_mau(), GOC / "samples" / "mau_10_cot.xlsx"))
    print(tao_file_mac_dinh())
    print(tao_file_cong_ty())
