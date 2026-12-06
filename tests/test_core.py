import math

import ezdxf
import pytest
from openpyxl import load_workbook

from ldcad.core.bom import (canh_bao_vat_lieu, ghi_bang_vat_lieu, lap_bang_vat_tu, lap_liet_ke, tach_day,
                            tach_ma)
from ldcad.core.checks import kiem_tra
from ldcad.core.config import MAC_DINH, doc_cau_hinh, tao_file_mac_dinh
from ldcad.core.excel_io import LoiNhapLieu, doc_excel, ghi_excel
from ldcad.core.models import Cot, Tuyen
from ldcad.drawing.plan import xuat_dxf, xuat_pdf, xuat_png
from ldcad.drawing.quy_cach import DANH_SACH, lay_quy_cach
from ldcad.tao_mau import du_an_mau

CFG = {k: v[0] for k, v in MAC_DINH.items()}


def mau_tb():
    """Dự án mẫu thể hiện theo quy cách Thái Bình."""
    da = du_an_mau()
    da.thong_tin.quy_cach = "Thái Bình"
    return da


def o(attr: str, dong: int) -> str:
    """Địa chỉ ô Excel sheet Cot theo thuộc tính (không phụ thuộc thứ tự cột)."""
    from openpyxl.utils import get_column_letter
    from ldcad.core.excel_io import COT_EXCEL
    return f"{get_column_letter([a for _, a, _ in COT_EXCEL].index(attr) + 1)}{dong}"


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
    assert "5/1–7" in cbs[0].noi_dung and cbs[0].cot == "7"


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
    wb["Cot"][o("khoang_cot", 3)] = "abc"
    wb.save(f)
    with pytest.raises(LoiNhapLieu, match="Dòng 3"):
        doc_excel(f)


def test_excel_dau_phay_thap_phan(tmp_path):
    f = ghi_excel(du_an_mau(), tmp_path / "a.xlsx")
    wb = load_workbook(f)
    wb["Cot"][o("khoang_cot", 3)] = "95,5"
    wb.save(f)
    assert doc_excel(f).tuyen[0].cot[1].khoang_cot == 95.5


def test_cau_hinh(tmp_path):
    f = tao_file_mac_dinh(tmp_path / "c.xlsx")
    wb = load_workbook(f)
    wb["QuyTac"]["B2"] = 150
    wb.save(f)
    assert doc_cau_hinh(f)["kc_toi_da"] == 150


# ---------- vật tư ----------
def test_tong_hop_vat_lieu():
    da = du_an_mau()
    ds = {(n, t): sl for n, t, _, sl in lap_bang_vat_tu(da, CFG)}
    # cột: "2LT-12C" = cột đôi, tính 2 cột; cột hiện có là tận dụng; cột bị thay là thu hồi
    assert ds[("Cột trồng mới", "LT-12B")] == 3 and ds[("Cột trồng mới", "LT-12C")] == 4
    assert ds[("Cột tận dụng", "LT-12B")] == 2 and ds[("Cột tận dụng", "H-8.5")] == 1
    assert ds[("Cột thu hồi", "H-8.5")] == 2
    assert ("Móng", "Hiện có") not in ds and ds[("Móng", "MT-3")] == 3
    # "6CN-22+1SĐ-22": tách theo dấu + và số lượng đứng trước mã
    assert ds[("Cách điện", "CN-22")] == 30 and ds[("Cách điện", "SĐ-22")] == 17
    assert ds[("Phụ kiện", "KC35-95")] == 21 and ds[("Biển báo", "BB-NN")] == 10
    # dây: xây mới + cải tạo 720 m × 3 pha × 1,02; thu hồi 305 m × 3 pha; dây giữ nguyên không tính
    assert ds[("Dây dẫn xây dựng mới", "AC70/11-XLPE")] == pytest.approx(720 * 3 * 1.02, abs=0.1)
    assert ds[("Dây dẫn thu hồi", "AC-50")] == pytest.approx(305 * 3, abs=0.1)
    assert not any(n.startswith("Dây") and t == "AC-50 (giữ nguyên)" for n, t in ds)


def test_tach_ma_vat_tu():
    assert tach_ma("3CN-35+2SĐ-35") == [(3, "CN-35"), (2, "SĐ-35")]
    assert tach_ma("2KH4x120") == [(2, "KH4x120")] and tach_ma("4GN 25-120") == [(4, "GN 25-120")]
    assert tach_ma("CDLT-1") == [(1, "CDLT-1")] and tach_ma("2NPC.I-8,5-190-5(M)") == [(2, "NPC.I-8,5-190-5(M)")]
    assert tach_ma("Hiện có") == [] and tach_ma("tận dụng") == [] and tach_ma("") == []


def test_liet_ke_tung_cot():
    da = du_an_mau()
    r = lap_liet_ke(da.tuyen[0], da.thong_tin.day_dan)
    assert len(r) == 10 and r[0]["khoang_cot"] is None and r[0]["trang_thai"] == ""
    c2, c4 = r[1], r[3]
    # cột hiện có, dây giữ nguyên
    assert (c2["cot_moi"], c2["cot_cu"], c2["mong"]) == ("tận dụng", "LT-12B", "Hiện có")
    assert (c2["trang_thai"], c2["day_moi"], c2["day_cu"]) == ("hiện có", "", "AC-50 (giữ nguyên)")
    # cột thay mới, dây cải tạo
    assert (c4["ten_cu"], c4["ten"], c4["trang_thai"]) == ("15", "4", "cải tạo")
    assert (c4["day_moi"], c4["day_cu"]) == ("AC70/11-XLPE", "AC-50")
    assert (c4["khoang_cot"], c4["cong_don"]) == (105, 300)
    assert (c4["cot_moi"], c4["cot_cu"], c4["mong"]) == ("LT-12C", "H-8.5", "MT-4")
    assert r[-1]["cong_don"] == 915


def test_file_bang_vat_lieu(tmp_path):
    da = du_an_mau()
    wb = load_workbook(ghi_bang_vat_lieu(da, CFG, tmp_path / "vl.xlsx"))
    assert wb.sheetnames == ["LietKeTungCot", "TongHop", "BangKeCot"]
    ws = wb["LietKeTungCot"]
    assert ws.page_setup.orientation == "landscape" and ws.page_setup.paperSize == 8      # A3 ngang
    assert ws.print_title_rows == "$2:$3"                                                 # lặp tiêu đề
    dau = [c.value for c in ws[2] if c.value]
    assert dau == ["Số cột", "Trạng thái", "Loại dây", "Khoảng cột (m)", "Cộng dồn (m)", "Loại cột", "Móng",
                   "Xà", "Cổ dề, giằng cột", "Cầu dao cách ly", "Cách điện", "Phụ kiện", "Tiếp địa"]
    assert ws["A4"].value == "1. TUYẾN MẪU" and ws["B5"].value == "1" and ws.max_row == 14
    # hạ áp: đúng 19 cột như bảng mẫu
    da.thong_tin.cap_dien_ap = "0,4 kV"
    ws = load_workbook(ghi_bang_vat_lieu(da, CFG, tmp_path / "ha.xlsx"))["LietKeTungCot"]
    dau = [c.value for c in ws[2] if c.value]
    assert ws.max_column == 19 and dau[-6:] == [
        "Gông cột, phụ kiện", "Kẹp treo, hãm cáp, cách điện", "Ghíp đấu", "Bịt đầu cáp",
        "Cắt phá hoàn trả bê tông + chụp đầu cột", "Tiếp địa"]
    assert "HẠ ÁP" in ws["A1"].value


def test_cap_nhieu_loi_khong_nhan_so_pha():
    from ldcad.core.models import DuAn, ThongTin
    ds = [Cot("1", "LT10", "Néo cuối"), Cot("2", "LT10", "Đỡ", 40, 0, day="2AL/XLPE4x120", day_cu="VX4x50"),
          Cot("3", "LT10", "Néo cuối", 60, 0, trang_thai_day="Sửa chữa", day_cu="VX4x50")]
    da = DuAn(ThongTin(cap_dien_ap="0,4 kV", day_dan="AL/XLPE4x95", so_pha=3), [Tuyen("Lộ 1", 0, ds)])
    vt = {(n, t): sl for n, t, _, sl in lap_bang_vat_tu(da, CFG)}
    assert vt[("Dây dẫn xây dựng mới", "AL/XLPE4x120")] == pytest.approx(40 * 2 * 1.02)   # 2 mạch, không ×3
    assert vt[("Dây dẫn xây dựng mới", "AL/XLPE4x95")] == pytest.approx(60 * 1.02)
    assert vt[("Dây dẫn thu hồi", "VX4x50")] == pytest.approx(100)


# ---------- DXF ----------
def test_dxf(tmp_path):
    da = mau_tb()
    f, ty_le = xuat_dxf(da, tmp_path / "a.dxf", cong_ty={})
    assert ty_le == 2500                      # 1/2000 không vừa A3 -> tự tăng
    doc = ezdxf.readfile(f)
    msp = doc.modelspace()
    refs = [e for e in msp.query("INSERT") if e.dxf.layer == "DZ_COT"]
    assert len(refs) == 10
    texts = {e.dxf.text for e in msp.query("TEXT")}
    assert {"1", "10", "135", "5", "1"} <= texts            # "5/1" viết dạng phân số 5 trên 1
    assert "5/1" not in texts
    for e in refs:
        assert not math.isnan(e.dxf.insert.x)
    assert len(doc.audit().errors) == 0


def test_khung_ten_a3(tmp_path):
    da = mau_tb()
    f, ty_le = xuat_dxf(da, tmp_path / "a.dxf", cong_ty={})
    doc = ezdxf.readfile(f)
    assert "A3_MAT_BANG" in doc.layout_names()
    psp = doc.paperspace("A3_MAT_BANG")
    kt = [e for e in psp.query("INSERT") if e.dxf.name == "KHUNG_TEN_A3"]
    assert len(kt) == 1
    gt = {a.dxf.tag: a.dxf.text for a in kt[0].attribs}
    assert gt["TY_LE"] == "1/2500"
    assert gt["CHUC_DANH_1"] == "Phó giám đốc" and gt["CHUC_DANH_5"] == "Khảo sát"
    # thông tin chưa có -> để trống
    for tag in ("DON_VI", "DON_VI_CAP_TREN", "HO_TEN_1", "THOI_GIAN", "BVS"):
        assert gt[tag] == ""
    assert "MẶT BẰNG TUYẾN" in gt["TEN_BAN_VE_1"] + gt["TEN_BAN_VE_2"]
    vp = [e for e in psp.query("VIEWPORT") if e.dxf.id != 1]
    assert len(vp) == 1
    assert vp[0].dxf.view_height / vp[0].dxf.height == pytest.approx(ty_le / 1000)


def test_tuyen_vua_ty_le_nguoi_dung_giu_nguyen(tmp_path):
    t = tuyen_thang(100, 100)
    from ldcad.core.models import DuAn, ThongTin
    _, ty_le = xuat_dxf(DuAn(ThongTin(ty_le=1000, quy_cach="Thái Bình"), [t]), tmp_path / "b.dxf")
    assert ty_le == 1000


# ---------- các lỗi agent soát code đã báo ----------
def test_goc_lai_cot_dau_khong_lam_lech_huong():
    t = tuyen_thang(100, 100)
    t.cot[0].goc_lai = 30
    assert t.toa_do()[1] == (pytest.approx(100), pytest.approx(0))


def test_goc_lai_tinh_tu_toa_do():
    # VN-2000: X = Bắc, Y = Đông. Đi về Đông rồi rẽ xuống Nam = lái phải 90°
    t = Tuyen(cot=[Cot("1", "LT", "Néo cuối", x=0, y=0), Cot("2", "LT", "Đỡ", x=0, y=100),
                   Cot("3", "LT", "Néo cuối", x=-100, y=100)])
    assert t.goc_lai_thuc()[1] == pytest.approx(90)
    assert any("đang là cột đỡ" in c.noi_dung for c in kiem_tra(t, CFG))


def test_xy_mot_phan_va_trung_vi_tri():
    t = tuyen_thang(100, 100)
    t.cot[1].x = 5
    assert any("Chỉ một số cột có X,Y" in c.noi_dung for c in kiem_tra(t, CFG))
    assert any(c.muc == "Lỗi" and "trùng vị trí" in c.noi_dung
               for c in kiem_tra(Tuyen(cot=[Cot("1", "LT", "Néo cuối", x=0, y=0),
                                            Cot("2", "LT", "Néo cuối", x=0, y=0)]), CFG))


def test_excel_giu_sheet_khac_va_chuoi_dau_bang(tmp_path):
    da = du_an_mau()
    da.tuyen[0].cot[0].ghi_chu = "=cột cũ"
    f = tmp_path / "a.xlsx"
    ghi_excel(da, f)
    wb = load_workbook(f)
    wb.create_sheet("RiengCuaToi")["A1"] = "giữ lại"
    wb.save(f)
    ghi_excel(da, f)
    wb = load_workbook(f)
    assert wb["RiengCuaToi"]["A1"].value == "giữ lại"
    assert doc_excel(f).tuyen[0].cot[0].ghi_chu == "=cột cũ"


def test_excel_tieu_de_linh_hoat_nfd_va_nan(tmp_path):
    import unicodedata
    f = ghi_excel(du_an_mau(), tmp_path / "a.xlsx")
    wb = load_workbook(f)
    ws = wb["Cot"]
    ws[o("goc_lai", 1)] = "Góc lái (độ)"                      # tiêu đề khác mẫu
    ws[o("chuc_nang", 3)] = unicodedata.normalize("NFD", "Đỡ")  # bộ gõ tổ hợp
    dong = next(r[0].row for r in wb["ThongTin"].iter_rows() if r[0].value == "Hướng đoạn đầu (độ)")
    wb["ThongTin"].cell(row=dong, column=2, value="10,5")     # hướng đầu, dấu phẩy
    wb.save(f)
    da = doc_excel(f)
    assert da.tuyen[0].cot[4].goc_lai == 30
    assert da.tuyen[0].huong_dau == 10.5
    assert da.tuyen[0].cot[1].chuc_nang == "Đỡ"
    assert not [c for c in kiem_tra(da.tuyen[0], CFG) if c.muc == "Lỗi"]
    ws[o("khoang_cot", 3)] = "nan"
    wb.save(f)
    with pytest.raises(LoiNhapLieu):
        doc_excel(f)


def test_excel_file_hong(tmp_path):
    f = tmp_path / "x.xlsx"
    f.write_text("không phải excel")
    with pytest.raises(LoiNhapLieu):
        doc_excel(f)


# ---------- thể hiện theo bản vẽ mẫu Điện lực ----------
def test_ky_hieu_cot_theo_trang_thai():
    tb = lay_quy_cach("Thái Bình")
    assert tb.ten_block_cot(Cot("1", "LT-12B", trang_thai="Hiện có")) == "DZ_COT_HIEN_CO_TRON"
    assert tb.ten_block_cot(Cot("1", "2H7.5", trang_thai="Hiện có")) == "DZ_COT_HIEN_CO_VUONG"
    assert tb.ten_block_cot(Cot("1", "H-8.5", trang_thai="Xây mới")) == "DZ_COT_XAY_MOI"
    assert tb.ten_block_cot(Cot("1", "LT7.5", trang_thai="Thay mới")) == "DZ_COT_THAY_MOI_TRON"


def test_net_day_va_co_chu(tmp_path):
    f, ty_le = xuat_dxf(mau_tb(), tmp_path / "a.dxf")
    doc = ezdxf.readfile(f)
    msp = doc.modelspace()
    k = ty_le / 1000
    # nét ẩn cho dây sửa chữa, PSLTSCALE=1 để in đúng gạch 4,3 mm ở mọi tỷ lệ
    assert doc.layers.get("DZ_DAY_SUA_CHUA").dxf.linetype == "DZ_NET_AN"
    assert doc.layers.get("DZ_DAY_HIEN_CO").dxf.linetype == "CONTINUOUS"
    assert doc.layers.get("DZ_DAY_SUA_CHUA").dxf.lineweight == 50
    assert doc.layers.get("DZ_DAY_HIEN_CO").dxf.lineweight == 35
    assert doc.header["$PSLTSCALE"] == 1
    assert len(msp.query('LWPOLYLINE[layer=="DZ_DAY_SUA_CHUA"]')) == 3
    # cỡ chữ in ra: số hiệu cột 2,3 mm đậm; khoảng cột 2,0 mm
    so_hieu = [e for e in msp.query("TEXT") if e.dxf.layer == "DZ_SO_HIEU_COT"]
    kc = [e for e in msp.query("TEXT") if e.dxf.layer == "DZ_KHOANG_COT"]
    assert all(e.dxf.height == pytest.approx(2.3 * k) and e.dxf.style == "VN_ARIAL_DAM" for e in so_hieu)
    assert all(e.dxf.height == pytest.approx(2.0 * k) and e.dxf.style == "VN_ARIAL" for e in kc)
    assert all(e.dxf.rotation == 0 for e in so_hieu + kc)      # chữ nằm ngang như bản mẫu


def test_chu_giai_theo_ban_mau(tmp_path):
    f, _ = xuat_dxf(mau_tb(), tmp_path / "a.dxf")
    doc = ezdxf.readfile(f)
    chu = {e.dxf.text for e in doc.blocks.get("KHUNG_GHI_CHU_A3").query("TEXT")}
    assert {"GHI CHÚ:", "- Đường dây 22KV hiện có", "- Đường dây 22KV sửa chữa",
            "-Cột điện hiện có", "- Cột điện xây dựng mới"} <= chu


def test_trang_thai_sai_bao_loi():
    t = tuyen_thang(100, 100)
    t.cot[1].trang_thai = "Cũ"
    t.cot[2].trang_thai_day = "Mới"
    nd = " ".join(c.noi_dung for c in kiem_tra(t, CFG) if c.muc == "Lỗi")
    assert "Trạng thái cột" in nd and "Trạng thái dây" in nd


# ---------- hồ sơ nộp: CAD + PDF ----------
def test_trang_in_a3_san_sang_plot(tmp_path):
    f, _ = xuat_dxf(du_an_mau(), tmp_path / "a.dxf")
    lay = ezdxf.readfile(f).paperspace("A3_MAT_BANG").dxf_layout.dxf
    assert lay.plot_configuration_file == "DWG To PDF.pc3"
    assert lay.paper_size == "ISO_full_bleed_A3_(420.00_x_297.00_MM)"
    assert lay.current_style_sheet == "monochrome.ctb"


def test_xuat_pdf_dung_kho_a3(tmp_path):
    import re
    f, _ = xuat_dxf(du_an_mau(), tmp_path / "a.dxf")
    pdf = xuat_pdf(f, tmp_path / "a.pdf")
    # đọc khổ trang ngay trong file PDF (không phụ thuộc công cụ ngoài -> chạy được cả trên Windows)
    khung = re.findall(rb"/MediaBox\s*\[\s*([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s*\]", pdf.read_bytes())
    assert len(khung) == 1                                                            # đúng một trang
    x0, y0, w, h = (float(v) for v in khung[0])
    assert (x0, y0) == (0, 0)
    assert w == pytest.approx(1190.55, abs=1) and h == pytest.approx(841.89, abs=1)   # A3 ngang


def test_xuat_png_du_net(tmp_path):
    from PIL import Image
    f, _ = xuat_dxf(du_an_mau(), tmp_path / "a.dxf")
    png = xuat_png(f, tmp_path / "a.png")
    w, h = Image.open(png).size
    assert w > 3000 and abs(w / h - 420 / 297) < 0.01


# ---------- bộ quy cách Thái Nguyên + khung tên đơn vị thiết kế ----------
def test_mac_dinh_la_thai_nguyen():
    from ldcad.core.models import ThongTin
    assert ThongTin().quy_cach == "Thái Nguyên" and set(DANH_SACH) == {"Thái Nguyên", "Thái Bình"}


def test_tn_net_va_ky_hieu(tmp_path):
    f, ty_le = xuat_dxf(du_an_mau(), tmp_path / "a.dxf")
    doc = ezdxf.readfile(f)
    msp = doc.modelspace()
    assert len(doc.audit().errors) == 0
    # dây hiện có nét liền; cải tạo + xây mới chung một lớp nét đứt (ngược bộ Thái Bình)
    assert doc.layers.get("DZ_DAY_HIEN_CO").dxf.linetype == "CONTINUOUS"
    assert doc.layers.get("DZ_DAY_CAI_TAO_XDM").dxf.linetype == "DZ_NET_DUT_TN"
    assert len(msp.query('LWPOLYLINE[layer=="DZ_DAY_HIEN_CO"]')) == 2
    assert len(msp.query('LWPOLYLINE[layer=="DZ_DAY_CAI_TAO_XDM"]')) == 7
    ten = [e.dxf.name for e in msp.query("INSERT") if e.dxf.layer == "DZ_COT"]
    assert ten.count("DZ_TN_COT_TRON_CU") == 3 and ten.count("DZ_TN_COT_VUONG_CU") == 1
    assert ten.count("DZ_TN_COT_TRON_MOI") == 6          # gồm cả cột "Thay mới" = trồng mới


def test_tn_nhan_cot_khoang_cot_ghi_chu_day(tmp_path):
    f, ty_le = xuat_dxf(du_an_mau(), tmp_path / "a.dxf")
    msp = ezdxf.readfile(f).modelspace()
    k = ty_le / 1000
    nhan = [e for e in msp.query("TEXT") if e.dxf.layer == "DZ_SO_HIEU_COT"]
    chu = {e.dxf.text for e in nhan}
    assert {"1", "5/1", "LT-12B", "H-8.5"} <= chu         # ô 2 tầng: số hiệu / loại cột, không tách phân số
    assert all(e.dxf.height == pytest.approx(1.45 * k) for e in nhan)
    o_nhan = [e for e in msp.query("LWPOLYLINE") if e.dxf.layer == "DZ_SO_HIEU_COT"]
    assert len(o_nhan) == 10 and all(e.closed for e in o_nhan)
    kc = [e for e in msp.query("TEXT") if e.dxf.layer == "DZ_KHOANG_COT"]
    assert {"95m", "135m"} <= {e.dxf.text for e in kc}
    assert any(abs(e.dxf.rotation) > 1 for e in kc)       # chữ khoảng cột xoay dọc theo dây
    gc = {e.dxf.text for e in msp.query("TEXT") if e.dxf.layer == "DZ_GHI_CHU_DAY"}
    assert gc == {"Từ 1-:-3", "AC-50", "Từ 3-:-10", "AC70/11-XLPE"}


CONG_TY_THU = {"ten_cong_ty": "CÔNG TY TƯ VẤN THIẾT KẾ MẪU", "don_vi_cap_tren": "",
               "chuc_danh": ["Giám đốc", "C.N.T.K", "C.T.T.K.Đ", "Kiểm tra"], "ho_ten": ["", "", "", ""]}


def test_tn_khung_ten_don_vi_thiet_ke(tmp_path):
    f, ty_le = xuat_dxf(du_an_mau(), tmp_path / "a.dxf", cong_ty=CONG_TY_THU)
    doc = ezdxf.readfile(f)
    psp = doc.paperspace("A3_MAT_BANG")
    kt = [e for e in psp.query("INSERT") if e.dxf.name == "KHUNG_TEN_TN_A3"]
    assert len(kt) == 1
    gt = {a.dxf.tag: a.dxf.text for a in kt[0].attribs}
    assert gt["DON_VI"] == "CÔNG TY TƯ VẤN THIẾT KẾ MẪU"
    assert "DON_VI_CAP_TREN" not in gt                    # không có cấp trên -> tên công ty 1 dòng, căn giữa
    assert gt["HANG_MUC"] == "PHẦN ĐƯỜNG DÂY TRUNG ÁP" and gt["TY_LE"] == f"1/{ty_le}"
    assert [gt[f"CHUC_DANH_{i}"] for i in range(1, 5)] == ["Giám đốc", "C.N.T.K", "C.T.T.K.Đ", "Kiểm tra"]
    for tag in ("HO_TEN_1", "HO_TEN_4", "GIAI_DOAN", "NAM", "KY_HIEU"):
        assert gt[tag] == ""                              # chưa nhập -> để trống
    assert len([e for e in psp.query("INSERT") if e.dxf.name == "KHUNG_GHI_CHU_TN_A3"]) == 1
    chu = {e.dxf.text for e in doc.blocks.get("KHUNG_GHI_CHU_TN_A3").query("TEXT")}
    assert {"Ghi Chú :", "TBA HIỆN CÓ", "CỘT BÊ TÔNG TẬN DỤNG / TRỒNG MỚI",
            "ĐƯỜNG DÂY TRUNG ÁP HIỆN CÓ", "ĐƯỜNG DÂY TRUNG ÁP XÂY DỰNG MỚI"} <= chu


def test_tn_ha_ap_ghi_chu_sat_khung_ten(tmp_path):
    da = du_an_mau()
    da.thong_tin.cap_dien_ap = "0,4 kV"
    f, _ = xuat_dxf(da, tmp_path / "a.dxf")
    doc = ezdxf.readfile(f)
    psp = doc.paperspace("A3_MAT_BANG")
    qc = lay_quy_cach("Thái Nguyên")
    gc = [e for e in psp.query("INSERT") if e.dxf.name == "KHUNG_GHI_CHU_TN_A3"][0]
    x1 = qc.vung_ve()[2]
    assert gc.dxf.insert.x == pytest.approx(x1 - qc.RONG_KT - qc.RONG_GC)
    chu = {e.dxf.text for e in doc.blocks.get("KHUNG_GHI_CHU_TN_A3").query("TEXT")}
    assert "ĐƯỜNG DÂY CẢI TẠO, XÂY DỰNG MỚI" in chu
    kt = [e for e in psp.query("INSERT") if e.dxf.name == "KHUNG_TEN_TN_A3"][0]
    assert {a.dxf.tag: a.dxf.text for a in kt.attribs}["HANG_MUC"] == "PHẦN ĐƯỜNG DÂY HẠ ÁP"


def test_quy_cach_la_bao_loi_va_excel_giu_truong_moi(tmp_path):
    from ldcad.core.checks import kiem_tra_thong_tin
    da = du_an_mau()
    da.thong_tin.giai_doan, da.thong_tin.ten_ban_ve = "B.C.K.T.K.T", "MẶT BẰNG THỬ"
    db = doc_excel(ghi_excel(da, tmp_path / "a.xlsx"))
    assert db.thong_tin == da.thong_tin and db.tuyen[0].cot[1].day == "AC-50"
    assert not kiem_tra_thong_tin(db.thong_tin)
    db.thong_tin.quy_cach = "Hà Nội"
    assert [c.muc for c in kiem_tra_thong_tin(db.thong_tin)] == ["Lỗi"]


def test_ho_so_cong_ty(tmp_path):
    from ldcad.core.config import doc_cong_ty, tao_file_cong_ty
    ct = doc_cong_ty(tao_file_cong_ty(tmp_path / "ct.xlsx"))
    assert ct["ten_cong_ty"] == ""                       # mặc định để trống, điền khi in
    assert ct["chuc_danh"][0] == "Giám đốc" and ct["ho_ten"] == ["", "", "", ""]
    ct = doc_cong_ty(tao_file_cong_ty(tmp_path / "ct2.xlsx", CONG_TY_THU))
    assert ct["ten_cong_ty"] == "CÔNG TY TƯ VẤN THIẾT KẾ MẪU"
    assert doc_cong_ty(tmp_path / "khong_co.xlsx") == {}


# ---------- các lỗi vòng soát code thứ hai ----------
def test_tieu_de_day_neo_khong_bi_doc_thanh_day(tmp_path):
    from openpyxl import Workbook
    wb = Workbook()
    wb.active.title = "Cot"
    ws = wb["Cot"]
    ws.append(["Tên cột", "Loại cột", "Chức năng", "Khoảng cột (m)", "Dây néo", "Loại dây"])
    ws.append(["1", "LT10", "Néo cuối", None, "DN-12", None])
    ws.append(["2", "LT10", "Néo cuối", 40, "DN-12", "VX-4x95"])
    f = tmp_path / "a.xlsx"
    wb.save(f)
    da = doc_excel(f)
    assert da.tuyen[0].cot[1].day == "VX-4x95"
    assert any("Dây néo" in s for s in da.canh_bao_nhap)        # cột lạ được báo, không âm thầm bỏ


def test_cap_dien_ap_don_vi_von():
    from ldcad.drawing.quy_cach.chung import nhom_dien_ap
    assert [nhom_dien_ap(t) for t in ("380V", "380/220 V", "0,4kV", "22 kV", "35", "110kV")] == \
        ["HẠ ÁP", "HẠ ÁP", "HẠ ÁP", "TRUNG ÁP", "TRUNG ÁP", "CAO ÁP"]


def test_quy_cach_trong_dung_mac_dinh():
    from ldcad.core.checks import kiem_tra_thong_tin
    from ldcad.core.models import ThongTin
    assert not kiem_tra_thong_tin(ThongTin(quy_cach=""))
    assert lay_quy_cach("").ten == "Thái Nguyên"


def test_ho_so_cong_ty_hong_khong_lam_sap(tmp_path):
    from openpyxl import Workbook
    from ldcad.core.config import doc_cong_ty
    wb = Workbook()
    wb.active.title = "SaiTen"
    f = tmp_path / "ct.xlsx"
    wb.save(f)
    ct = doc_cong_ty(f)
    assert "_loi" in ct
    xuat_dxf(du_an_mau(), tmp_path / "a.dxf", cong_ty=ct)      # vẫn xuất được, khung tên để trống


def test_chu_dai_duoc_ep_vua_o_khung_ten(tmp_path):
    from ldcad.drawing.quy_cach.chung import rong_chu
    qc = lay_quy_cach("Thái Nguyên")
    ct = {"ten_cong_ty": "CÔNG TY TƯ VẤN THIẾT KẾ MẪU", "chuc_danh": ["Giám đốc"] * 4,
          "ho_ten": ["Nguyễn Thị Phương Thảo Nguyên"] * 4}
    da = du_an_mau()
    da.thong_tin.ten_cong_trinh = "Xây dựng, cải tạo nâng cao năng lực vận hành lưới điện " * 4
    f, _ = xuat_dxf(da, tmp_path / "a.dxf", cong_ty=ct)
    kt = [e for e in ezdxf.readfile(f).paperspace("A3_MAT_BANG").query("INSERT")
          if e.dxf.name == "KHUNG_TEN_TN_A3"][0]
    for a in kt.attribs:
        if a.dxf.tag.startswith("HO_TEN"):
            dai = rong_chu(a.dxf.text, a.dxf.height, False, a.dxf.get("width", 1.0))
            assert dai <= qc.COT_TRAI[1] - 2 + 0.01              # không tràn sang ô chữ ký
    ct_dong = [a.dxf.text for a in kt.attribs if a.dxf.tag.startswith("CONG_TRINH")]
    assert all(ct_dong) and max(map(len, ct_dong)) < 1.5 * min(map(len, ct_dong))   # chia đều 3 dòng


def test_xuong_dong_trong_excel_duoc_giu(tmp_path):
    da = du_an_mau()
    da.thong_tin.ten_ban_ve = "MẶT BẰNG ĐZ TRUNG ÁP\nCẤP ĐIỆN CHO TBA THỬ"
    db = doc_excel(ghi_excel(da, tmp_path / "a.xlsx"))
    assert db.thong_tin.ten_ban_ve == da.thong_tin.ten_ban_ve
    gt = lay_quy_cach("Thái Nguyên").gia_tri_khung_ten(db, 2000, {})
    assert [gt["TEN_BAN_VE_1"], gt["TEN_BAN_VE_2"]] == ["MẶT BẰNG ĐZ TRUNG ÁP", "CẤP ĐIỆN CHO TBA THỬ"]


def _hinh_bao_giay(doc, qc):
    """Hình bao các đối tượng Model quy ra tọa độ giấy (mm) qua viewport."""
    from ezdxf import bbox
    psp = doc.paperspace("A3_MAT_BANG")
    vp = [v for v in psp.query("VIEWPORT") if v.dxf.id != 1][0]
    k = vp.dxf.view_height / vp.dxf.height
    e = bbox.extents(doc.modelspace(), fast=True)
    vc, pc = vp.dxf.view_center_point, vp.dxf.center

    def giay(x, y):
        return pc.x + (x - vc.x) / k, pc.y + (y - vc.y) / k
    return giay(e.extmin.x, e.extmin.y) + giay(e.extmax.x, e.extmax.y)


@pytest.mark.parametrize("huong", [0, 60, 120, 200, 300])
@pytest.mark.parametrize("ap", ["0,4 kV", "22 kV"])
def test_tuyen_va_ghi_chu_day_khong_de_khung_ten_ghi_chu(tmp_path, huong, ap):
    """Tuyến 14 cột, có ghi chú dây: không đối tượng nào ra ngoài khung hay đè khung tên / ô Ghi Chú."""
    from ldcad.core.models import DuAn, ThongTin
    qc = lay_quy_cach("Thái Nguyên")
    ds = [Cot("1", "LT10", "Néo cuối")] + [Cot(str(i), "LT10", "Đỡ", 40, 0) for i in range(2, 15)]
    ds[1].day = "VX-4x95"
    ds[-1].chuc_nang = "Néo cuối"
    da = DuAn(ThongTin(cap_dien_ap=ap, day_dan="VX-4x120", ty_le=2000), [Tuyen("T", huong, ds)])
    doc, _ = __import__("ldcad.drawing.plan", fromlist=["tao_ban_ve"]).tao_ban_ve(da, {})
    x0, y0, x1, y1 = _hinh_bao_giay(doc, qc)
    fx0, fy0, fx1, fy1 = qc.vung_ve()
    assert x0 >= fx0 and y0 >= fy0 and x1 <= fx1 and y1 <= fy1          # trong khung
    khung_ten = (fx1 - qc.RONG_KT, fy0, fx1, fy0 + qc.CAO_KT)
    x_gc = fx1 - qc.RONG_KT - qc.RONG_GC if ap.startswith("0") else fx0
    ghi_chu = (x_gc, fy0, x_gc + qc.RONG_GC, fy0 + qc.CAO_GC)
    for o in (khung_ten, ghi_chu):
        assert not (x0 < o[2] and o[0] < x1 and y0 < o[3] and o[1] < y1)


def test_ghi_chu_day_ne_day_va_nhan_khi_goc_gat(tmp_path):
    """Tuyến hạ áp 3 cột, lái 90°: ghi chú dây không được nằm vắt qua đoạn dây nào."""
    from ldcad.core.models import DuAn, ThongTin
    from ldcad.drawing.quy_cach.chung import doan_cat_hcn
    ds = [Cot("1", "LT10", "Néo cuối"), Cot("2", "LT10", "Néo góc", 40, 90), Cot("3", "LT10", "Néo cuối", 40, 0)]
    t = Tuyen("T", 0, ds)
    da = DuAn(ThongTin(cap_dien_ap="0,4 kV", day_dan="VX-4x120", ty_le=2000), [t])
    f, ty_le = xuat_dxf(da, tmp_path / "a.dxf", cong_ty={})
    msp = ezdxf.readfile(f).modelspace()
    k = ty_le / 1000
    pts = t.toa_do()
    for e in msp.query('TEXT[layer=="DZ_GHI_CHU_DAY"]'):
        p = e.dxf.align_point if e.dxf.hasattr("align_point") else e.dxf.insert
        w = len(e.dxf.text) * 1.2 * k
        hop = (p.x - w / 2, p.y - 2.2 * k, p.x + w / 2, p.y + 2.2 * k)
        assert not any(doan_cat_hcn(a, b, hop) for a, b in zip(pts, pts[1:]))


def test_nhan_cot_dat_phia_ngoai_goc_gat():
    from ldcad.drawing.quy_cach.chung import huong_nhan
    pts = [(0, 0), (100, 0), (100, 100)]             # rẽ trái 90° tại cột giữa
    n = huong_nhan(pts, 1)
    assert n[0] > 0 and n[1] < 0                      # nhãn ra phía ngoài góc (đông-nam), không kẹp trong góc
    assert huong_nhan([(0, 0), (100, 0), (200, 5)], 1)[1] > 0.9      # tuyến gần thẳng: bên trái như cũ


# ---------- các lỗi vòng soát code thứ ba (bảng vật liệu) ----------
def _du_an_don(cot, ap="0,4 kV", day_dan="AL/XLPE4x95", so_pha=3):
    from ldcad.core.models import DuAn, ThongTin
    return DuAn(ThongTin(cap_dien_ap=ap, day_dan=day_dan, so_pha=so_pha), [Tuyen("Lộ 1", 0, cot)])


def _vt(da):
    return {(n, t): sl for n, t, _, sl in lap_bang_vat_tu(da, CFG)}


def test_ma_day_co_dau_cong_va_cach_viet_loi_cap():
    # "3x95+1x50" là MỘT cáp; "4X120", "4 x 120", "4×120" đều là cáp nhiều lõi; "1x240" là cáp 1 lõi
    assert tach_day("Cu/XLPE/PVC 3x95+1x50") == [(1, "Cu/XLPE/PVC 3x95+1x50")]
    assert tach_day("VX4x35+VX2x35") == [(1, "VX4x35"), (1, "VX2x35")]
    for day, mong_doi in (("Cu/XLPE/PVC 3x95+1x50", 102), ("ABC 4X120", 102), ("ABC 4 x 120", 102),
                          ("ABC 4×120", 102), ("Cu/XLPE/PVC 1x240", 306), ("AC-70", 306)):
        da = _du_an_don([Cot("1", "LT10", "Néo cuối"), Cot("2", "LT10", "Néo cuối", 100, 0)], day_dan=day)
        vt = _vt(da)
        assert vt == {("Cột trồng mới", "LT10"): 2, ("Dây dẫn xây dựng mới", day): pytest.approx(mong_doi)}, day


def test_so_dung_dau_khong_phai_luc_nao_cung_la_so_luong():
    assert tach_ma("12B") == [(1, "12B")] and tach_ma("35KV-XNĐ") == [(1, "35KV-XNĐ")]
    assert tach_ma("2ÔN-70") == [(2, "ÔN-70")] and tach_ma("2LT10") == [(2, "LT10")]
    da = _du_an_don([Cot("1", "LT10", "Néo cuối", bien_bao="2"), Cot("2", "LT10", "Néo cuối", 40, 0, bien_bao="2")],
                    ap="22 kV")
    assert _vt(da)[("Biển báo", "(chưa ghi mã)")] == 4          # ô chỉ ghi số = số lượng


def test_cong_don_khop_voi_khoang_cot_da_ghi():
    for kc in ([42.5, 42.5], [38.6, 38.6, 38.6], [33.33, 33.33, 33.34]):
        ds = [Cot("0", "LT10", "Néo cuối")] + [Cot(str(i), "LT10", "Đỡ", d, 0) for i, d in enumerate(kc, 1)]
        r = lap_liet_ke(Tuyen("T", 0, ds), "AC-70")
        ghi = [x["khoang_cot"] for x in r[1:]]
        assert r[-1]["cong_don"] == pytest.approx(sum(ghi))     # cộng các số trong bảng ra đúng cộng dồn
        assert abs(r[-1]["cong_don"] - sum(kc)) <= 0.05 * len(kc) + 1e-9
    assert lap_liet_ke(Tuyen("T", 0, [Cot("0", "LT10"), Cot("1", "LT10", khoang_cot=40)]), "")[1]["khoang_cot"] == 40


def test_tong_hop_chi_gom_cot_co_trong_bang_liet_ke():
    cot = [Cot("1", "LT10", "Néo cuối", xa="XĐ", cau_dao="CD", kep="2KH4x95"),
           Cot("2", "LT10", "Néo cuối", 40, 0)]
    ha, trung = _du_an_don(cot), _du_an_don(cot, ap="22 kV", day_dan="AC-70")
    assert ("Kẹp / hãm cáp", "KH4x95") in _vt(ha) and not any(n in ("Xà", "Cầu dao cách ly") for n, _ in _vt(ha))
    assert ("Xà", "XĐ") in _vt(trung) and not any(n == "Kẹp / hãm cáp" for n, _ in _vt(trung))
    cb = " | ".join(canh_bao_vat_lieu(ha))
    assert "'Xà'" in cb and "'Cầu dao cách ly'" in cb           # có số liệu nhưng không vào bảng -> báo


def test_day_giu_nguyen_va_day_chua_ghi():
    cot = [Cot("1", "LT10", "Néo cuối"),
           Cot("2", "LT10", "Đỡ", 40, 0, trang_thai_day="Hiện có", day_cu="AC-50"),
           Cot("3", "LT10", "Néo cuối", 60, 0)]
    da = _du_an_don(cot, ap="22 kV", day_dan="")
    r = lap_liet_ke(da.tuyen[0], "")
    assert r[1]["day_cu"] == "AC-50 (giữ nguyên)" and r[1]["day_moi"] == ""
    assert _vt(da)[("Dây dẫn xây dựng mới", "(chưa ghi loại dây)")] == pytest.approx(60 * 3 * 1.02)
    assert any("chưa ghi loại dây" in x for x in canh_bao_vat_lieu(da))


def test_tieu_de_hien_trang_khong_bi_doc_thanh_xay_moi(tmp_path):
    from openpyxl import Workbook
    wb = Workbook()
    wb.active.title = "Cot"
    ws = wb["Cot"]
    ws.append(["Tên cột", "Loại cột (hiện trạng)", "Loại cột", "Khoảng cột (m)", "Loại dây (hiện trạng)",
               "Dây (thu hồi)", "Loại dây"])
    ws.append(["1", "H7,5", "LT10", None, None, None, None])
    ws.append(["2", "H7,5", "LT10", 40, "VX4x50", "VX4x35", "AL/XLPE4x95"])
    f = tmp_path / "a.xlsx"
    wb.save(f)
    da = doc_excel(f)
    c = da.tuyen[0].cot[1]
    assert (c.loai_cot, c.loai_cot_cu, c.day, c.day_cu) == ("LT10", "H7,5", "AL/XLPE4x95", "VX4x50")
    assert any("Dây (thu hồi)" in x for x in da.canh_bao_nhap)   # cột trùng ý nghĩa thứ hai được báo


def test_cot_hien_co_ghi_mong_duoc_canh_bao():
    da = _du_an_don([Cot("1", "LT10", "Néo cuối", trang_thai="Hiện có", mong="MT-4"),
                     Cot("2", "LT10", "Néo cuối", 40, 0)], ap="22 kV", day_dan="AC-70")
    assert any("cột hiện có nhưng có ghi móng" in x for x in canh_bao_vat_lieu(da))


def test_cap_dien_ap_co_chu_di_kem_va_tieu_de_bang(tmp_path):
    from ldcad.core.dien_ap import nhom_dien_ap
    assert nhom_dien_ap("3 pha 0,4kV") == "HẠ ÁP" and nhom_dien_ap("ĐZ 22kV 3 pha") == "TRUNG ÁP"
    cot = [Cot("1", "LT10", "Néo cuối"), Cot("2", "LT10", "Néo cuối", 40, 0)]
    for ap, co, khong in (("", "ĐƯỜNG DÂY", "TRUNG ÁP"), ("110 kV", "CAO ÁP", "TRUNG ÁP"), ("3 pha 0,4kV", "HẠ ÁP", "TRUNG")):
        da = _du_an_don(cot, ap=ap)
        da.tuyen[0].ten = "Lộ có tên rất dài để kiểm tra dòng nhóm không bị cắt khi in ra giấy"
        wb = load_workbook(ghi_bang_vat_lieu(da, CFG, tmp_path / "x.xlsx"))
        ws = wb["LietKeTungCot"]
        assert co in ws["A1"].value and khong not in ws["A1"].value
        assert not wb["TongHop"]["A1"].value.rstrip().endswith("–")        # không thừa dấu gạch khi thiếu tên
        gop = [str(m) for m in ws.merged_cells.ranges if m.min_row == 4]
        from openpyxl.utils import get_column_letter
        assert gop and gop[0].endswith(f"{get_column_letter(ws.max_column)}4")   # dòng nhóm gộp hết bề ngang


def test_khung_ten_mac_dinh_de_trong_ten_cong_ty(tmp_path):
    """Bản vẽ đứng tên công ty nào thì điền khi in: mặc định ô đơn vị thiết kế để trống."""
    from ldcad.core.config import CONG_TY_MAC_DINH
    f, _ = xuat_dxf(du_an_mau(), tmp_path / "a.dxf", cong_ty=CONG_TY_MAC_DINH)
    kt = [e for e in ezdxf.readfile(f).paperspace("A3_MAT_BANG").query("INSERT")
          if e.dxf.name == "KHUNG_TEN_TN_A3"][0]
    assert {a.dxf.tag: a.dxf.text for a in kt.attribs}["DON_VI"] == ""


# ---------- chữ Việt bảng mã cũ trong bản vẽ CAD ----------
def test_vni_sang_unicode():
    from ldcad.core.ma_cu import vni_sang_unicode as v
    assert v("Tyû leä") == "Tỷ lệ" and v("Kyù hieäu baûn veõ") == "Ký hiệu bản vẽ"
    assert v("CHUÛ ÑAÀU TÖ") == "CHỦ ĐẦU TƯ" and v("ÑÔN VÒ TÖ VAÁN THIEÁT KEÁ") == "ĐƠN VỊ TƯ VẤN THIẾT KẾ"
    assert v("VAØ XAÂY DÖÏNG ÑIEÄN") == "VÀ XÂY DỰNG ĐIỆN" and v("Ngaøy laäp") == "Ngày lập"
    assert v("Chuû trì thieát keá ñieän") == "Chủ trì thiết kế điện" and v("P.Giaùm Ñoác") == "P.Giám Đốc"
    assert v("ÑÒA ÑIEÅM XAÂY DÖÏNG") == "ĐỊA ĐIỂM XÂY DỰNG" and v("TÆNH") == "TỈNH"
    assert v("Xaø ñôõ 22kV, moùng MT-4") == "Xà đỡ 22kV, móng MT-4"
    assert v("ABC 123 x-4") == "ABC 123 x-4"                    # chữ không dấu giữ nguyên


def test_tcvn3_sang_unicode():
    from ldcad.core.ma_cu import tcvn3_sang_unicode as t
    assert t("§ÊU NèI XUÊT TUYÕN,", phong_hoa=True) == "ĐẤU NỐI XUẤT TUYẾN,"
    assert t("C¶I T¹O C¸C §¦êNG D¢Y TRUNG ¸p", phong_hoa=True) == "CẢI TẠO CÁC ĐƯỜNG DÂY TRUNG ÁP"
    assert t("THIÕT KÕ B¶N VÏ THI C¤NG", phong_hoa=True) == "THIẾT KẾ BẢN VẼ THI CÔNG"
    assert t("Xµ ®ì, mãng cét, tiÕp ®Þa") == "Xà đỡ, móng cột, tiếp địa"
    assert t("Kho¶ng cét 95m") == "Khoảng cột 95m"


def test_bang_ma_theo_ten_phong():
    from ldcad.core.ma_cu import bang_ma_cua_phong as b, sang_unicode
    assert b("VNI-Times") == ("vni", False) and b("VNI- HELVE CONDE") == ("vni", False)
    assert b("D:\\r13\\com\\fonts\\Vnitau.shx") == ("vni", False)
    assert b(".VnTime") == ("tcvn3", False) and b("VNARIALB.TTF") == ("tcvn3", False)
    assert b(".VnTimeH") == ("tcvn3", True) and b("VnAvantH") == ("tcvn3", True)
    assert b("VHARIALB.TTF") == ("tcvn3", True) and b("VHHELS.TTF") == ("tcvn3", True)
    assert b("arial.ttf") == ("unicode", False) and b("txt") == ("unicode", False) and b("") == ("unicode", False)
    assert sang_unicode("Tyû leä", "VNI-Times") == "Tỷ lệ" and sang_unicode("Tỷ lệ", "arial.ttf") == "Tỷ lệ"
