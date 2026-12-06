"""Nhập tọa độ KML/KMZ/Excel/CSV và đổi WGS-84 -> VN-2000."""
import zipfile

import pytest
from openpyxl import Workbook

from ldcad.cli import main as cli_main
from ldcad.core.excel_io import LoiNhapLieu, doc_excel
from ldcad.core.models import Cot
from ldcad.core.toa_do import (KINH_TUYEN_TRUC, THAM_SO_NGUON, Diem, chieu_tm, doc_bang_diem, doc_diem, doc_goc, doc_kml,
                               doi_sang_vn2000, gan_toa_do, ghi_do_phut, goi_y_cach_gan, mo_ta_he_toa_do,
                               wgs84_sang_vn2000)

# Giá trị đối chiếu tính bằng PROJ 9.8.1 (pyproj 3.8.0, cơ sở dữ liệu EPSG v12.029), ngày 06/12/2026:
# phép chuyển EPSG "VN-2000 to WGS 84 (2)" (7 tham số của QĐ 05/2007/QĐ-BTNMT) nghịch đảo, rồi chiếu
# theo hệ EPSG ghi ở cột cuối. (vĩ độ, kinh độ, kinh tuyến trục, múi, X Bắc, Y Đông, hệ EPSG)
DOI_CHIEU = [
    (21.5936, 105.8442, 106.5, 3, 2388814.6545, 431899.8942, "EPSG:9213 TM-3 106-30"),
    (20.4500, 106.3400, 105.5, 3, 2262291.7284, 587448.5566, "EPSG:9209 TM-3 105-30"),
    (10.7769, 106.7009, 105.75, 3, 1191942.3050, 603797.2607, "EPSG:9210 TM-3 105-45"),
    (16.0544, 108.2022, 107.75, 3, 1775651.1606, 548188.2987, "EPSG:5899 TM-3 107-45"),
    (22.8000, 104.9800, 105.5, 3, 2522338.5122, 446419.3569, "EPSG:9209 TM-3 105-30"),
    (13.7820, 109.2190, 108.25, 3, 1524398.7599, 604581.9463, "EPSG:9217 TM-3 108-15"),
    (21.5936, 105.8442, 105.0, 6, 2388190.0155, 587191.2148, "EPSG:3405 UTM 48N"),
    (10.7769, 106.7009, 105.0, 6, 1191939.2002, 685780.7747, "EPSG:3405 UTM 48N"),
]


def kml(than: str) -> str:
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<kml xmlns="http://www.opengis.net/kml/2.2" '
            f'xmlns:gx="http://www.google.com/kml/ext/2.2"><Document><name>Tuyến thử</name>{than}</Document></kml>')


def ghim(ten: str, kinh: float, vi: float) -> str:
    return f"<Placemark><name>{ten}</name><Point><coordinates>{kinh},{vi},0</coordinates></Point></Placemark>"


# ---------- phép đổi ----------
@pytest.mark.parametrize("vi, kinh, kt, mui, x, y, he", DOI_CHIEU)
def test_doi_wgs84_sang_vn2000_khop_epsg(vi, kinh, kt, mui, x, y, he):
    kq = wgs84_sang_vn2000(vi, kinh, kt, mui)
    assert kq == pytest.approx((x, y), abs=0.001), he                      # lệch dưới 1 mm


def test_phep_chieu_tren_kinh_tuyen_truc():
    assert chieu_tm(0.0, 106.5, 106.5) == pytest.approx((0.0, 500000.0), abs=1e-6)
    x, y = chieu_tm(21.0, 106.5, 106.5)
    assert y == pytest.approx(500000.0, abs=1e-6)
    assert x == pytest.approx(2322844.56, abs=0.01)      # cung kinh tuyến 0° -> 21° (2 323 076,87 m) × 0,9999
    x6, _ = chieu_tm(21.0, 106.5, 106.5, 0.9996)
    assert x6 / x == pytest.approx(0.9996 / 0.9999, rel=1e-12)
    with pytest.raises(ValueError):
        wgs84_sang_vn2000(21, 106, 106.5, mui=4)


def test_wgs84_va_vn2000_lech_nhau_co_hai_tram_met():
    # cùng kinh độ, vĩ độ nhưng đọc trong hai hệ lệch nhau ~220 m ở miền Bắc: bỏ bước 7 tham số là sai
    co = wgs84_sang_vn2000(21.5936, 105.8442, 106.5)
    khong = chieu_tm(21.5936, 105.8442, 106.5)
    lech = ((co[0] - khong[0]) ** 2 + (co[1] - khong[1]) ** 2) ** 0.5
    assert 150 < lech < 300


def test_doc_goc_va_ghi_do_phut():
    assert doc_goc("21°35'37.1\"", "") == pytest.approx(21.5936389, abs=1e-6)
    assert doc_goc("106°30'", "") == 106.5 and doc_goc("105,8442", "") == 105.8442
    assert doc_goc(" 21 35 37,1 N", "") == pytest.approx(21.5936389, abs=1e-6)
    assert doc_goc(106.5, "") == 106.5 and doc_goc("", "") is None and doc_goc(None, "") is None
    for sai in ("abc", "21°75'", "21.5.3"):
        with pytest.raises(LoiNhapLieu):
            doc_goc(sai, "Ô thử")
    assert ghi_do_phut(106.5) == "106°30'" and ghi_do_phut(105) == "105°00'" and ghi_do_phut(107.75) == "107°45'"
    assert mo_ta_he_toa_do(106.5, 3) == "VN-2000, kinh tuyến trục 106°30', múi chiếu 3°"


def test_bang_kinh_tuyen_truc_hop_ly():
    assert len(KINH_TUYEN_TRUC) == 63                       # 63 tỉnh, thành phố theo địa giới trước 01/7/2025
    assert all(102 <= kt <= 109 and (kt * 4) == int(kt * 4) for kt in KINH_TUYEN_TRUC.values())   # bội của 15'
    assert KINH_TUYEN_TRUC["Thái Nguyên"] == 106.5 and KINH_TUYEN_TRUC["Thái Bình"] == 105.5
    assert KINH_TUYEN_TRUC["Lai Châu"] == 103 and KINH_TUYEN_TRUC["Đắk Lắk"] == 108.5
    # Bảng 34 tỉnh sau sáp nhập (Điều 8 khoản 5 Thông tư 23/2025/TT-BNNMT) chỉ dùng đúng 17 giá trị này
    assert sorted(set(KINH_TUYEN_TRUC.values())) == [103, 104, 104.5, 104.75, 105, 105.5, 105.75, 106, 106.25,
                                                     106.5, 107, 107.25, 107.5, 107.75, 108, 108.25, 108.5]
    ten = list(KINH_TUYEN_TRUC)
    assert ten[0] == "An Giang" and ten.index("Đà Nẵng") < ten.index("Gia Lai") < ten.index("Yên Bái")   # xếp theo vần
    assert set(THAM_SO_NGUON) == {"7 tham số", "chiều và quy ước góc xoay", "lưới chiếu", "kinh tuyến trục theo tỉnh"}


def test_diem_thu_da_cong_bo():
    """Điểm thử đăng trên Tạp chí Khoa học Đo đạc và Bản đồ số 28 (6/2016), Bảng 2: múi 3°, kinh tuyến trục
    105°45'. Nguồn độc lập với EPSG; số trên tạp chí làm tròn tới mm."""
    x, y = wgs84_sang_vn2000(21.765491503143, 104.858580017156, 105.75)
    assert x == pytest.approx(2407967.507, abs=0.003) and y == pytest.approx(407610.6775, abs=0.003)


# ---------- đọc KML / KMZ ----------
def test_doc_kml_diem_ghim(tmp_path):
    f = tmp_path / "t.kml"
    f.write_text(kml(ghim("C1", 105.8442, 21.5936) + "<Folder>" + ghim("  C2 ", 105.8452, 21.5940)
                     + ghim("", 105.8462, 21.5944) + "</Folder>"
                     + "<Placemark><name>nét</name><LineString><coordinates>105.84,21.59,0 105.85,21.60,0"
                       "</coordinates></LineString></Placemark>"), encoding="utf-8")
    ds, mo_ta = doc_kml(f)
    assert [(d.ten, d.vi_do, d.kinh_do) for d in ds] == [("C1", 21.5936, 105.8442), ("C2", 21.5940, 105.8452),
                                                         ("3", 21.5944, 105.8462)]
    assert mo_ta == "3 điểm ghim; bỏ qua 1 đường vẽ"


def test_doc_kml_duong_ve_va_kmz(tmp_path):
    than = ("<Placemark><name>Tuyến 471</name><LineString><coordinates>\n 105.8442,21.5936,0 105.8452,21.5940,0\n"
            " 105.8462,21.5944,35.5 </coordinates></LineString></Placemark>" + ghim("mốc", 105.9, 21.6))
    f = tmp_path / "t.kmz"
    with zipfile.ZipFile(f, "w") as z:
        z.writestr("doc.kml", kml(than))
    ds, mo_ta = doc_diem(f)                                # chỉ có 1 điểm ghim -> lấy đường vẽ
    assert [d.ten for d in ds] == ["1", "2", "3"] and ds[2].vi_do == 21.5944
    assert mo_ta == "đường vẽ 'Tuyến 471' gồm 3 đỉnh"


def test_kml_loi_bao_ro(tmp_path):
    f = tmp_path / "t.kml"
    f.write_text(kml(ghim("C1", 105.8, 21.5)), encoding="utf-8")
    with pytest.raises(LoiNhapLieu, match="từ 2 điểm ghim"):
        doc_kml(f)
    f.write_text(kml(ghim("C1", 21.5936, 105.8442) + ghim("C2", 21.5940, 105.8452)), encoding="utf-8")
    with pytest.raises(LoiNhapLieu, match="đảo"):          # kinh độ / vĩ độ đảo chỗ
        doc_kml(f)
    f.write_text('<!DOCTYPE kml [<!ENTITY a "b">]>' + kml(""), encoding="utf-8")
    with pytest.raises(LoiNhapLieu, match="DOCTYPE"):
        doc_kml(f)
    f.write_text("không phải KML", encoding="utf-8")
    with pytest.raises(LoiNhapLieu):
        doc_kml(f)
    with pytest.raises(LoiNhapLieu, match="Chưa đọc được loại file"):
        doc_diem(tmp_path / "t.shp")


# ---------- đọc Excel / CSV ----------
def test_doc_bang_diem_excel_va_csv(tmp_path):
    wb = Workbook()
    ws = wb.active
    ws.append(["Bảng tọa độ GPS"])
    ws.append(["Kinh độ (E)", "Tên cột", "Ghi chú", "Vĩ độ (N)"])
    ws.append([105.8442, 1, "", 21.5936])
    ws.append(["105°50'42.7\"", "2A", "góc", "21°35'38.4\""])
    ws.append([None, None, None, None])
    ws.append(["105,8462", "3", "", "21,5944"])
    wb.save(tmp_path / "d.xlsx")
    ds, mo_ta = doc_bang_diem(tmp_path / "d.xlsx")
    assert mo_ta == "3 điểm" and [d.ten for d in ds] == ["1", "2A", "3"]
    assert ds[1].kinh_do == pytest.approx(105.845194, abs=1e-6) and ds[2].vi_do == 21.5944

    (tmp_path / "d.csv").write_text("name;lat;lon\nC1;21,5936;105,8442\nC2;21,5940;105,8452\n", encoding="utf-8-sig")
    ds, _ = doc_diem(tmp_path / "d.csv")
    assert [(d.ten, d.vi_do, d.kinh_do) for d in ds] == [("C1", 21.5936, 105.8442), ("C2", 21.5940, 105.8452)]

    (tmp_path / "thieu.csv").write_text("ten,x,y\nA,1,2\n", encoding="utf-8")
    with pytest.raises(LoiNhapLieu, match="Vĩ độ"):
        doc_diem(tmp_path / "thieu.csv")


# ---------- gán vào tuyến ----------
def diem_mau() -> list[Diem]:
    ds = [Diem("1", 21.5936, 105.8442), Diem("2", 21.5936, 105.8452), Diem("3", 21.5927, 105.8452)]
    assert doi_sang_vn2000(ds, 106.5) == []
    return ds


def test_doi_sang_vn2000_canh_bao_sai_kinh_tuyen_truc():
    ds = [Diem("1", 21.5936, 105.8442), Diem("2", 21.5936, 105.8452)]
    cb = doi_sang_vn2000(ds, 108.25)                       # Thái Nguyên mà chọn nhầm kinh tuyến trục 108°15'
    assert len(cb) == 1 and "kinh tuyến trục" in cb[0]
    assert ds[0].x == round(ds[0].x, 2)                    # làm tròn tới cm


def test_gan_toa_do_theo_ten_va_thu_tu():
    cot = [Cot("1", "LT-12B", "Néo cuối"), Cot("2", "LT-12B", "Đỡ", 100, xa="XĐ-22"), Cot("4", "LT-12C", "Néo cuối", 90)]
    ds = diem_mau()
    assert goi_y_cach_gan(cot, ds) == "thu_tu"             # tên điểm "3" không khớp cột "4", cùng số lượng
    moi, tin = gan_toa_do(cot, ds, "ten")
    assert (moi[0].x, moi[0].y) == (ds[0].x, ds[0].y) and moi[1].xa == "XĐ-22" and moi[2].x is None
    assert cot[0].x is None                                # danh sách gốc không bị sửa
    assert "2/3 cột" in tin[0] and "4" in tin[1] and "3" in tin[2]
    moi, tin = gan_toa_do(cot, ds, "thu_tu")
    assert all(c.x == d.x and c.y == d.y for c, d in zip(moi, ds)) and moi[2].loai_cot == "LT-12C"
    assert goi_y_cach_gan([Cot("1"), Cot("2"), Cot("3"), Cot("9")], ds) == "ten"
    assert goi_y_cach_gan([Cot("1")], ds) == "thay" and goi_y_cach_gan([Cot("a"), Cot("b")], ds) == "thay"
    with pytest.raises(ValueError):
        gan_toa_do(cot, [Diem("1", 21.0, 105.0)], "ten")   # chưa đổi sang VN-2000


def test_gan_toa_do_thay_ca_tuyen():
    ds = diem_mau()                                        # đi về Đông ~104 m rồi rẽ về Nam ~100 m
    moi, tin = gan_toa_do([Cot("cũ")], ds, "thay")
    assert [c.ten for c in moi] == ["1", "2", "3"] and all(c.x and c.y for c in moi)
    assert [c.chuc_nang for c in moi] == ["Néo cuối", "Néo góc", "Néo cuối"]
    assert "soát lại" in tin[0]
    from ldcad.core.models import Tuyen
    t = Tuyen(cot=moi)
    assert t.dung_xy() and t.khoang_cot_thuc() == pytest.approx([103.6, 99.7], abs=1.0)
    assert t.goc_lai_thuc()[1] == pytest.approx(90, abs=1.0)               # rẽ phải


# ---------- dòng lệnh: nhập tọa độ rồi xuất bộ hồ sơ ----------
def test_cli_nhap_toa_do_va_xuat_ho_so(tmp_path, capsys):
    ten = ["1", "2", "3", "4", "5", "5/1", "7", "8", "9", "10"]            # tên cột của số liệu mẫu
    f = tmp_path / "tuyen.kml"
    f.write_text(kml("".join(ghim(t, 105.8442 + i * 0.0009, 21.5936 + (i % 3) * 0.0001)
                             for i, t in enumerate(ten))), encoding="utf-8")
    ma = cli_main(["samples/mau_10_cot.xlsx", "-o", str(tmp_path), "--toa-do", str(f),
                   "--kinh-tuyen-truc", "106°30'", "--ho-so"])
    ra = capsys.readouterr().out
    assert ma == 0, ra
    assert "10 điểm ghim" in ra and "10/10 cột theo tên" in ra and "bộ hồ sơ 5 tờ" in ra
    da = doc_excel(tmp_path / "mau_10_cot_co_toa_do.xlsx")
    assert da.thong_tin.he_toa_do == "VN-2000, kinh tuyến trục 106°30', múi chiếu 3°"
    assert da.tuyen[0].dung_xy() and da.tuyen[0].cot[5].xa == "XĐ-22"      # vật tư đã nhập còn nguyên
    assert da.tuyen[0].cot[0].x == pytest.approx(2388814.65, abs=0.01)
    import ezdxf
    chu = [e.dxf.text for e in ezdxf.readfile(tmp_path / "mau_10_cot_ho_so.dxf").paperspace("02_BANG_KE_COT").query("TEXT")]
    assert "2388814,65" in chu and "431899,89" in chu
    assert "Hệ tọa độ: VN-2000, kinh tuyến trục 106°30', múi chiếu 3°." in chu

    assert cli_main(["samples/mau_10_cot.xlsx", "-o", str(tmp_path), "--toa-do", str(f)]) == 1
    assert "--kinh-tuyen-truc" in capsys.readouterr().out
