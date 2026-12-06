"""Bảng kê cột và bộ hồ sơ nhiều tờ trong một file DXF."""
import re

import ezdxf
import pytest
from openpyxl import load_workbook

from ldcad.core.bang_ke import do_phut, ghi_chu_bang_ke, lap_bang_ke_cot
from ldcad.core.bom import ghi_bang_vat_lieu
from ldcad.core.config import MAC_DINH
from ldcad.core.models import Cot, DuAn, ThongTin, Tuyen
from ldcad.drawing.bang import HE_SO_HEP_NHAT, Bang, chia_to, so_dong_moi_to
from ldcad.drawing.ho_so import danh_so, xuat_ho_so
from ldcad.drawing.plan import cac_to_giay, xuat_pdf, xuat_png
from ldcad.drawing.quy_cach import lay_quy_cach
from ldcad.tao_mau import du_an_mau

CFG = {k: v[0] for k, v in MAC_DINH.items()}


def tuyen_dai(n: int) -> DuAn:
    """Tuyến thẳng n cột, cách nhau 50 m, để thử bảng dài nhiều tờ."""
    ds = [Cot(str(i), "LT-12B", "Đỡ", 50.0 if i > 1 else None, xa="XĐ-22", mong="MT-3") for i in range(1, n + 1)]
    ds[0].chuc_nang = ds[-1].chuc_nang = "Néo cuối"
    return DuAn(ThongTin(ten_cong_trinh="Tuyến thử", cap_dien_ap="22 kV", day_dan="AC-70", so_ban_ve="TD-BV-01"),
                [Tuyen("Tuyến thử", 0.0, ds)])


def chu_tren_to(lay) -> list[str]:
    return [e.dxf.text for e in lay.query("TEXT")]


def khung_ten(lay) -> dict[str, str]:
    ref = next(e for e in lay.query("INSERT") if e.dxf.name.startswith("KHUNG_TEN"))
    return {a.dxf.tag: a.dxf.text for a in ref.attribs}


# ---------- bảng kê cột ----------
def test_do_phut():
    assert do_phut(25.5) == "25°30'" and do_phut(-2) == "2°00'"
    assert do_phut(0.004) == "" and do_phut(-0.07) == ""   # dưới 5 phút: coi như thẳng (nhiễu làm tròn tọa độ)
    assert do_phut(0.09) == "0°05'"
    assert do_phut(59.9999) == "60°00'"               # làm tròn phút không ra 59°60'


def test_bang_ke_cot_theo_khoang_cot_goc_lai():
    t = du_an_mau().tuyen[0]
    r = lap_bang_ke_cot(t)
    assert [d["stt"] for d in r] == list(range(1, 11)) and [d["ten"] for d in r][5] == "5/1"
    assert (r[0]["khoang_cot"], r[0]["cong_don"]) == (None, None)
    assert (r[3]["khoang_cot"], r[3]["cong_don"]) == (105, 300) and r[-1]["cong_don"] == 915
    assert (r[4]["goc_trai"], r[4]["goc_phai"]) == ("", "30°00'")          # + là lái phải
    assert (r[7]["goc_trai"], r[7]["goc_phai"]) == ("25°00'", "")
    assert all(d["x"] is None and d["y"] is None for d in r)                # chưa có tọa độ thì để trống
    assert r[0]["mong"] == "Hiện có" and r[3]["mong"] == "MT-4" and r[3]["xa"] == "XNT-22"
    ghi_chu = ghi_chu_bang_ke(du_an_mau())
    assert ghi_chu[0] == "Tổng: 10 vị trí cột; chiều dài tuyến 915 m." and "chưa có tọa độ" in ghi_chu[1]


def test_bang_ke_cot_co_toa_do():
    # X = Bắc, Y = Đông: đi về Đông 100 m rồi rẽ về Nam 50 m = lái phải 90°
    t = Tuyen(cot=[Cot("A", "LT", "Néo cuối", x=2388000.0, y=431000.0),
                   Cot("B", "LT", "Néo góc", x=2388000.0, y=431100.0),
                   Cot("C", "LT", "Néo cuối", x=2387950.0, y=431100.0)])
    r = lap_bang_ke_cot(t)
    assert (r[1]["x"], r[1]["y"]) == (2388000.0, 431100.0)
    assert (r[1]["khoang_cot"], r[2]["khoang_cot"], r[2]["cong_don"]) == (100, 50, 150)
    assert (r[1]["goc_trai"], r[1]["goc_phai"]) == ("", "90°00'")
    da = DuAn(ThongTin(), [t])
    assert any("[cần điền]" in s for s in ghi_chu_bang_ke(da))             # chưa ghi kinh tuyến trục
    da.thong_tin.he_toa_do = "VN-2000, kinh tuyến trục 106°30', múi chiếu 3°"
    assert "Hệ tọa độ: VN-2000, kinh tuyến trục 106°30', múi chiếu 3°." in ghi_chu_bang_ke(da)


def test_sheet_bang_ke_trong_file_excel(tmp_path):
    ws = load_workbook(ghi_bang_vat_lieu(du_an_mau(), CFG, tmp_path / "vl.xlsx"))["BangKeCot"]
    assert ws["A1"].value.startswith("BẢNG KÊ CỘT")
    assert [c.value for c in ws[2] if c.value] == [
        "STT", "Số hiệu cột", "Loại cột", "Chức năng", "Trạng thái cột", "Khoảng cột (m)", "Cộng dồn (m)",
        "Góc lái", "Tọa độ VN-2000 (m)", "Móng", "Xà", "Tiếp địa", "Ghi chú"]
    assert [c.value for c in ws[3] if c.value] == ["Trái", "Phải", "X (Bắc)", "Y (Đông)"]
    assert [ws.cell(8, c).value for c in (1, 2, 3, 4, 6, 7, 9)] == [5, "5", "LT-12C", "Néo góc", 90, 390, "30°00'"]
    assert ws.page_setup.orientation == "landscape" and ws.page_setup.paperSize == 8
    assert ws.print_title_rows == "$2:$3"
    assert ws.cell(15, 1).value == "Tổng: 10 vị trí cột; chiều dài tuyến 915 m."


# ---------- đánh ký hiệu bản vẽ ----------
def test_danh_so():
    f, dm = danh_so("2025-CQT-BS-01")
    assert (dm, f(0), f(1), f(9)) == ("2025-CQT-BS-00", "2025-CQT-BS-01", "2025-CQT-BS-02", "2025-CQT-BS-10")
    f, dm = danh_so("ĐD-07")                           # bắt đầu từ số người dùng ghi
    assert (dm, f(0), f(3)) == ("ĐD-00", "ĐD-07", "ĐD-10")
    f, dm = danh_so("ABC")                             # không có số: thêm -01, -02…
    assert (dm, f(0), f(1)) == ("ABC-00", "ABC-01", "ABC-02")
    f, dm = danh_so("")
    assert (dm, f(0), f(1)) == ("00", "01", "02")
    f, dm = danh_so("BV-00")                           # đã đánh từ 00: danh mục giữ 00, các tờ lùi một số
    assert (dm, f(0), f(1)) == ("BV-00", "BV-01", "BV-02")


# ---------- bộ hồ sơ ----------
def test_ho_so_mau_du_cac_to(tmp_path):
    da = du_an_mau()
    da.thong_tin.so_ban_ve = "MAU-BS-01"
    f, ty_le, cac_to = xuat_ho_so(da, tmp_path / "hs.dxf", CFG, {})
    assert [t.layout for t in cac_to] == ["00_DANH_MUC", "01_MAT_BANG", "02_BANG_KE_COT",
                                          "03_LIET_KE_VAT_LIEU", "04_TONG_HOP_VAT_LIEU"]
    assert [t.ky_hieu for t in cac_to] == [f"MAU-BS-{i:02d}" for i in range(5)]
    doc = ezdxf.readfile(f)
    assert not doc.audit().errors
    assert doc.layouts.names_in_taborder() == ["Model"] + [t.layout for t in cac_to]   # đúng thứ tự thẻ
    for to in cac_to:
        lay = doc.paperspace(to.layout)
        kt = khung_ten(lay)
        assert kt["KY_HIEU"] == to.ky_hieu                                  # mỗi tờ một ký hiệu riêng
        ten_kt = " ".join(kt[f"TEN_BAN_VE_{i}"] for i in (1, 2, 3)).split()
        assert ten_kt == to.ten.upper().split()                             # tên tờ trong khung tên
        cua_so = [v for v in lay.query("VIEWPORT") if v.dxf.id != 1]
        co_chu_giai = any(e.dxf.name.startswith("KHUNG_GHI_CHU") for e in lay.query("INSERT"))
        if to.layout == "01_MAT_BANG":
            assert len(cua_so) == 1 and co_chu_giai and kt["TY_LE"] == f"1/{ty_le}"
        else:
            assert not cua_so and not co_chu_giai and kt["TY_LE"] == ""
        assert lay.dxf_layout.dxf.paper_width == 420 and lay.dxf_layout.dxf.paper_height == 297
    # danh mục liệt kê đủ 4 tờ còn lại, đúng tên và ký hiệu
    chu = chu_tren_to(doc.paperspace("00_DANH_MUC"))
    for to in cac_to[1:]:
        assert to.ten in chu and to.ky_hieu in chu
    assert f"1/{ty_le}" in chu
    # bảng kê cột trên bản vẽ khớp số liệu
    chu = chu_tren_to(doc.paperspace("02_BANG_KE_COT"))
    assert {"BẢNG KÊ CỘT", "5/1", "XNG-22", "30°00'", "915", "Néo thẳng"} <= set(chu)
    assert "Tổng: 10 vị trí cột; chiều dài tuyến 915 m." in chu
    # bảng tổng hợp: số lẻ ghi dấu phẩy
    assert "2203,2" in chu_tren_to(doc.paperspace("04_TONG_HOP_VAT_LIEU"))


def test_bang_dai_chia_nhieu_to_khong_mat_dong(tmp_path):
    da = tuyen_dai(80)
    f, _, cac_to = xuat_ho_so(da, tmp_path / "dai.dxf", CFG, {})
    to_ke = [t for t in cac_to if t.layout.startswith(("02_", "03_", "04_")) and "BANG_KE_COT" in t.layout]
    assert len(to_ke) == 3 and [t.ten for t in to_ke] == [f"BẢNG KÊ CỘT (tờ {j}/3)" for j in (1, 2, 3)]
    assert [t.layout for t in to_ke] == ["02_BANG_KE_COT_1", "03_BANG_KE_COT_2", "04_BANG_KE_COT_3"]
    assert len({t.ky_hieu for t in cac_to}) == len(cac_to)                  # không tờ nào trùng ký hiệu
    doc = ezdxf.readfile(f)
    qc = lay_quy_cach("Thái Nguyên")
    x0, y0, x1, y1 = qc.vung_bang()
    cong_don = []
    for t in to_ke:
        lay = doc.paperspace(t.layout)
        chu = chu_tren_to(lay)
        assert chu.count("Loại cột") == 1 and t.ten in chu                  # tờ nào cũng lặp tiêu đề cột
        cong_don += [s for s in chu if re.fullmatch(r"\d+", s) and int(s) % 50 == 0 and int(s) >= 50]
        for e in lay.query("TEXT LINE LWPOLYLINE"):                         # bảng nằm gọn phía trên khung tên
            if e.dxf.layer != "BANG":
                continue
            diem = ([e.dxf.start, e.dxf.end] if e.dxftype() == "LINE" else
                    [p[:2] for p in e.get_points()] if e.dxftype() == "LWPOLYLINE" else
                    [e.get_placement()[1]])
            assert all(x0 - 0.01 <= p[0] <= x1 + 0.01 and y0 - 0.01 <= p[1] <= y1 + 0.01 for p in diem)
        assert all(e.dxf.get("width", 1.0) >= HE_SO_HEP_NHAT for e in lay.query("TEXT"))
    # đủ 79 khoảng cột cộng dồn 50…3950, mỗi giá trị ít nhất một lần -> không mất, không lặp dòng
    assert {int(s) for s in cong_don} >= set(range(50, 3951, 50))
    assert "Tổng: 80 vị trí cột; chiều dài tuyến 3950 m." in chu_tren_to(doc.paperspace(to_ke[-1].layout))
    assert not any("Tổng:" in s for s in chu_tren_to(doc.paperspace(to_ke[0].layout)))   # ghi chú chỉ ở tờ cuối


def test_chia_to_khong_de_dong_nhom_le_cuoi_to():
    vung = (0, 0, 300, 11 + 13 + 6 * 4)                                     # vừa đúng 4 dòng
    bang = Bang("T", [("A", [("", "a", 10)])], [{"a": 1}, {"a": 2}, {"a": 3}, "Nhóm 2", {"a": 4}])
    assert so_dong_moi_to(bang, vung) == 4
    assert chia_to(bang, vung) == [[{"a": 1}, {"a": 2}, {"a": 3}], ["Nhóm 2", {"a": 4}]]
    assert chia_to(Bang("T", bang.cau_truc, []), vung) == [[]]


def test_pdf_bo_ho_so_moi_to_mot_trang_a3(tmp_path):
    f, _, cac_to = xuat_ho_so(du_an_mau(), tmp_path / "hs.dxf", CFG, {})
    pdf = xuat_pdf(f, tmp_path / "hs.pdf")
    khung = re.findall(rb"/MediaBox\s*\[\s*([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s*\]", pdf.read_bytes())
    assert len(khung) == len(cac_to) == 5
    for k in khung:
        assert float(k[2]) == pytest.approx(1190.55, abs=1) and float(k[3]) == pytest.approx(841.89, abs=1)
    assert [lay.name for lay in cac_to_giay(ezdxf.readfile(f))] == [t.layout for t in cac_to]
    png = xuat_png(f, tmp_path / "ke.png", dpi=60, layout="02_BANG_KE_COT")
    assert png.stat().st_size > 5000
    with pytest.raises(ValueError):
        xuat_png(f, tmp_path / "x.png", layout="KHONG_CO")


def test_ho_so_quy_cach_thai_binh(tmp_path):
    da = du_an_mau()
    da.thong_tin.quy_cach = "Thái Bình"
    da.thong_tin.so_ban_ve = "05"
    f, ty_le, cac_to = xuat_ho_so(da, tmp_path / "tb.dxf", CFG, {})
    doc = ezdxf.readfile(f)
    assert [t.ky_hieu for t in cac_to] == ["00", "05", "06", "07", "08"]
    for to in cac_to:
        kt = khung_ten(doc.paperspace(to.layout))
        assert kt["BVS"] == to.ky_hieu and kt["TY_LE"] == (f"1/{ty_le}" if to.layout == "01_MAT_BANG" else "")
    qc = lay_quy_cach("Thái Bình")
    assert qc.vung_bang()[1] >= qc.vung_ve()[1] + qc.CAO_KT                 # bảng không đè khung tên


def test_ban_ve_mot_to_van_nhu_cu(tmp_path):
    from ldcad.drawing.plan import xuat_dxf
    da = du_an_mau()
    da.thong_tin.so_ban_ve = "MAU-BS-01"
    f, _ = xuat_dxf(da, tmp_path / "mb.dxf", {})
    doc = ezdxf.readfile(f)
    assert [lay.name for lay in cac_to_giay(doc)] == ["A3_MAT_BANG"]
    assert khung_ten(doc.paperspace("A3_MAT_BANG"))["KY_HIEU"] == "MAU-BS-01"
