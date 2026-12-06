"""Tạo file mẫu: python -m ldcad.tao_mau"""
from pathlib import Path

from .core.config import tao_file_cong_ty, tao_file_mac_dinh
from .core.excel_io import ghi_excel
from .core.models import Cot, DuAn, ThongTin, Tuyen

GOC = Path(__file__).resolve().parents[1]


def du_an_mau() -> DuAn:
    # Số liệu GIẢ (kể cả mã vật tư), chỉ để chạy thử. Có cố ý 1 khoảng cột 135 m để thấy cảnh báo;
    # đủ các trạng thái cột/dây, 1 tên cột dạng 5/1, 1 cột đôi (2LT-12C) và vật tư cho bảng vật liệu.
    ds = [
        Cot("1", "LT-12B", "Néo cuối", None, 0, xa="XNC-22", tiep_dia="RC-4", trang_thai="Hiện có",
            ten_cu="12", cach_dien="6CN-22", bien_bao="BB-NN"),
        Cot("2", "LT-12B", "Đỡ", 95, 0, xa="XĐ-22", trang_thai="Hiện có", trang_thai_day="Hiện có", day="AC-50",
            ten_cu="13", cach_dien="3SĐ-22", bien_bao="BB-NN"),
        Cot("3", "H-8.5", "Đỡ", 100, 2, xa="XĐ-22", trang_thai="Hiện có", trang_thai_day="Hiện có", day="AC-50",
            ten_cu="14", cach_dien="3SĐ-22", bien_bao="BB-NN"),
        Cot("4", "LT-12C", "Néo thẳng", 105, 0, xa="XNT-22", mong="MT-4", tiep_dia="RC-4",
            trang_thai="Thay mới", trang_thai_day="Sửa chữa", ten_cu="15", loai_cot_cu="H-8.5", day_cu="AC-50",
            cach_dien="6CN-22", phu_kien="6KC35-95", bien_bao="BB-NN"),
        Cot("5", "LT-12C", "Néo góc", 90, 30, xa="XNG-22", tiep_dia="RC-4",
            trang_thai="Hiện có", trang_thai_day="Sửa chữa", ten_cu="16", day_cu="AC-50",
            cach_dien="6CN-22+1SĐ-22", phu_kien="6KC35-95", bien_bao="BB-NN"),
        Cot("5/1", "LT-12B", "Đỡ", 110, 0, xa="XĐ-22", mong="MT-3", trang_thai="Thay mới",
            trang_thai_day="Sửa chữa", day_cu="AC-50",
            ten_cu="17", loai_cot_cu="H-8.5", cach_dien="3SĐ-22", bien_bao="BB-NN"),
        Cot("7", "LT-12B", "Đỡ", 135, 0, xa="XĐ-22", mong="MT-3", cach_dien="3SĐ-22", bien_bao="BB-NN"),
        Cot("8", "2LT-12C", "Néo góc", 100, -25, xa="XNG-22", mong="MT-5", tiep_dia="RC-8",
            co_de="GC-12", cach_dien="6CN-22+1SĐ-22", phu_kien="6KC35-95", bien_bao="BB-NN"),
        Cot("9", "LT-12B", "Đỡ", 95, 0, xa="XĐ-22", mong="MT-3", cach_dien="3SĐ-22", bien_bao="BB-NN"),
        Cot("10", "LT-12C", "Néo cuối", 85, 0, xa="XNC-22", mong="MT-4", tiep_dia="RC-4",
            cau_dao="DCL-22", cach_dien="6CN-22", phu_kien="3KC35-95", bien_bao="BB-NN"),
    ]
    # Thông tin khung tên để trống theo yêu cầu; chỉ ghi tên công trình chạy thử.
    # Dây dẫn chung của dự án là GIẢ ĐỊNH; 2 khoảng đầu ghi dây riêng để thấy ghi chú dây theo đoạn.
    tt = ThongTin(ten_cong_trinh="Công trình mẫu – chạy thử", cap_dien_ap="22 kV",
                  day_dan="AC70/11-XLPE", so_pha=3, ty_le=2000, quy_cach="Thái Nguyên")
    return DuAn(thong_tin=tt, tuyen=[Tuyen("Tuyến mẫu", 10.0, ds)])


def tao_kml_mau(path: Path = GOC / "samples" / "mau_toa_do.kml") -> Path:
    """File KML mẫu để thử chức năng nhập tọa độ: 10 điểm ghim trùng tên 10 cột của mau_10_cot.xlsx,
    đặt đúng hình dạng tuyến mẫu. Vị trí là GIẢ (một điểm bất kỳ ở Thái Nguyên), không phải tuyến thật.
    Dùng với kinh tuyến trục 106°30', múi 3°."""
    from .core.toa_do import wgs84_sang_vn2000

    kinh_tuyen_truc, goc_x, goc_y = 106.5, 2388814.65, 431899.89          # VN-2000 của cột 1 (X Bắc, Y Đông)
    dong = []
    tuyen = du_an_mau().tuyen[0]
    for c, (ngang, dung) in zip(tuyen.cot, tuyen.toa_do()):
        x_dich, y_dich = goc_x + dung, goc_y + ngang
        vi, kinh = 21.5936, 105.8442
        for _ in range(8):                         # dò ngược: chỉnh kinh/vĩ độ tới khi đổi xuôi ra đúng X, Y
            x, y = wgs84_sang_vn2000(vi, kinh, kinh_tuyen_truc)
            vi += (x_dich - x) / 110_700.0
            kinh += (y_dich - y) / 103_500.0
        dong.append(f"    <Placemark><name>{c.ten}</name><Point><coordinates>{kinh:.8f},{vi:.8f},0"
                    f"</coordinates></Point></Placemark>")
    path.write_text('<?xml version="1.0" encoding="UTF-8"?>\n<kml xmlns="http://www.opengis.net/kml/2.2">\n'
                    "  <Document>\n    <name>Tuyến mẫu – số liệu giả để chạy thử LĐ-CAD</name>\n"
                    + "\n".join(dong) + "\n  </Document>\n</kml>\n", encoding="utf-8")
    return path


if __name__ == "__main__":
    print(ghi_excel(du_an_mau(), GOC / "samples" / "mau_10_cot.xlsx"))
    print(tao_kml_mau())
    print(tao_file_mac_dinh())
    print(tao_file_cong_ty())
