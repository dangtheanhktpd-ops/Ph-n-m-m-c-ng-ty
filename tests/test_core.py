import math

import ezdxf
import pytest
from openpyxl import load_workbook

from ldcad.core.bom import ghi_bang_vat_tu, lap_bang_vat_tu
from ldcad.core.checks import kiem_tra
from ldcad.core.config import MAC_DINH, doc_cau_hinh, tao_file_mac_dinh
from ldcad.core.excel_io import LoiNhapLieu, doc_excel, ghi_excel
from ldcad.core.models import Cot, Tuyen
from ldcad.drawing.plan import BLOCK_THEO_CHUC_NANG, xuat_dxf
from ldcad.tao_mau import du_an_mau

CFG = {k: v[0] for k, v in MAC_DINH.items()}


def tuyen_thang(*kc, goc=None):
    goc = goc or [0] * (len(kc) + 1)
    ds = [Cot("1", "LT", "Néo cuối")]
    for i, d in enumerate(kc, start=2):
        ds.append(Cot(str(i), "LT", "Đỡ", d, goc[i - 1]))
    ds[-1].chuc_nang = "Néo cuối"
    return Tuyen(cot=ds)


# ---------- hình học ----------
def test_toa_do_thang():
    t = tuyen_thang(100, 50)
    assert t.toa_do() == [(0, 0), (100, 0), (150, 0)]
    assert t.chieu_dai() == pytest.approx(150)


def test_goc_lai_phai_quay_cung_chieu_kim_dong_ho():
    t = tuyen_thang(100, 100, goc=[0, 90, 0])
    x, y = t.toa_do()[2]
    assert x == pytest.approx(100) and y == pytest.approx(-100)


def test_uu_tien_toa_do_xy():
    t = Tuyen(cot=[Cot("1", x=0, y=0), Cot("2", khoang_cot=999, x=30, y=40)])
    assert t.khoang_cot_thuc() == [pytest.approx(50)]


# ---------- kiểm tra ----------
def test_mau_chi_co_canh_bao_kc_135():
    cbs = kiem_tra(du_an_mau().tuyen[0], CFG)
    assert [c.muc for c in cbs] == ["Cảnh báo"]
    assert "6–7" in cbs[0].noi_dung and cbs[0].cot == "7"


def test_cot_do_goc_lon():
    t = tuyen_thang(100, 100, goc=[0, 10, 0])
    assert any("đang là cột đỡ" in c.noi_dung for c in kiem_tra(t, CFG))


def test_loi_thieu_loai_cot_va_trung_ten():
    t = tuyen_thang(100, 100)
    t.cot[1].loai_cot = ""
    t.cot[2].ten = "1"
    nd = [c.noi_dung for c in kiem_tra(t, CFG) if c.muc == "Lỗi"]
    assert "Chưa nhập loại cột" in nd and "Trùng tên cột" in nd


def test_khoang_neo_qua_dai():
    t = tuyen_thang(*[110] * 10)
    assert any("Khoảng néo" in c.noi_dung for c in kiem_tra(t, CFG))


# ---------- Excel ----------
def test_excel_khu_hoi(tmp_path):
    da = du_an_mau()
    f = ghi_excel(da, tmp_path / "a.xlsx")
    db = doc_excel(f)
    assert db.thong_tin == da.thong_tin
    assert db.tuyen[0].cot == da.tuyen[0].cot
    assert db.tuyen[0].huong_dau == da.tuyen[0].huong_dau


def test_excel_so_sai_bao_loi(tmp_path):
    f = ghi_excel(du_an_mau(), tmp_path / "a.xlsx")
    wb = load_workbook(f)
    wb["Cot"]["D3"] = "abc"
    wb.save(f)
    with pytest.raises(LoiNhapLieu, match="Dòng 3"):
        doc_excel(f)


def test_excel_dau_phay_thap_phan(tmp_path):
    f = ghi_excel(du_an_mau(), tmp_path / "a.xlsx")
    wb = load_workbook(f)
    wb["Cot"]["D3"] = "95,5"
    wb.save(f)
    assert doc_excel(f).tuyen[0].cot[1].khoang_cot == 95.5


def test_cau_hinh(tmp_path):
    f = tao_file_mac_dinh(tmp_path / "c.xlsx")
    wb = load_workbook(f)
    wb["QuyTac"]["B2"] = 150
    wb.save(f)
    assert doc_cau_hinh(f)["kc_toi_da"] == 150


# ---------- vật tư ----------
def test_vat_tu(tmp_path):
    da = du_an_mau()
    ds = {(n, t): sl for n, t, _, sl in lap_bang_vat_tu(da, CFG)}
    assert ds[("Cột", "LT-12B")] == 6 and ds[("Cột", "LT-12C")] == 4
    assert ds[("Dây dẫn", da.thong_tin.day_dan)] == pytest.approx(915 * 3 * 1.02, abs=0.1)
    ghi_bang_vat_tu(da, CFG, tmp_path / "vt.xlsx")


# ---------- DXF ----------
def test_dxf(tmp_path):
    da = du_an_mau()
    f = xuat_dxf(da, tmp_path / "a.dxf")
    doc = ezdxf.readfile(f)
    msp = doc.modelspace()
    refs = [e for e in msp.query("INSERT") if e.dxf.layer == "DZ_COT"]
    assert len(refs) == 10
    for b in BLOCK_THEO_CHUC_NANG.values():
        assert b in doc.blocks
    texts = {e.dxf.text for e in msp.query("TEXT")}
    assert {"C1", "C10", "135", "α=30°P"} <= texts
    for e in refs:
        assert not math.isnan(e.dxf.insert.x)
