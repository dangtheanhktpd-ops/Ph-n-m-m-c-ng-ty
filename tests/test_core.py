import math

import ezdxf
import pytest
from openpyxl import load_workbook

from ldcad.core.bom import ghi_bang_vat_tu, lap_bang_vat_tu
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
def test_vat_tu(tmp_path):
    da = du_an_mau()
    ds = {(n, t): sl for n, t, _, sl in lap_bang_vat_tu(da, CFG)}
    assert ds[("Cột", "LT-12B")] == 5 and ds[("Cột", "LT-12C")] == 4 and ds[("Cột", "H-8.5")] == 1
    assert ds[("Dây dẫn", da.thong_tin.day_dan)] == pytest.approx(915 * 3 * 1.02, abs=0.1)
    ghi_bang_vat_tu(da, CFG, tmp_path / "vt.xlsx")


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
    import subprocess
    f, _ = xuat_dxf(du_an_mau(), tmp_path / "a.dxf")
    pdf = xuat_pdf(f, tmp_path / "a.pdf")
    info = subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True).stdout
    w, h = [float(x) for x in info.split("Page size:")[1].split("pts")[0].split(" x ")]
    assert w == pytest.approx(1190.55, abs=1) and h == pytest.approx(841.89, abs=1)   # A3 ngang


def test_xuat_png_du_net(tmp_path):
    from PIL import Image
    f, _ = xuat_dxf(du_an_mau(), tmp_path / "a.dxf")
    png = xuat_png(f, tmp_path / "a.png")
    w, h = Image.open(png).size
    assert w > 3000 and abs(w / h - 420 / 297) < 0.01


# ---------- bộ quy cách Thái Nguyên + khung tên PTMC ----------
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


def test_tn_khung_ten_ptmc(tmp_path):
    from ldcad.core.config import CONG_TY_MAC_DINH
    f, ty_le = xuat_dxf(du_an_mau(), tmp_path / "a.dxf", cong_ty=CONG_TY_MAC_DINH)
    doc = ezdxf.readfile(f)
    psp = doc.paperspace("A3_MAT_BANG")
    kt = [e for e in psp.query("INSERT") if e.dxf.name == "KHUNG_TEN_TN_A3"]
    assert len(kt) == 1
    gt = {a.dxf.tag: a.dxf.text for a in kt[0].attribs}
    assert gt["DON_VI"] == "CÔNG TY CỔ PHẦN THIẾT BỊ PTM CARE"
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
    assert ct["ten_cong_ty"] == "CÔNG TY CỔ PHẦN THIẾT BỊ PTM CARE"
    assert ct["chuc_danh"][0] == "Giám đốc" and ct["ho_ten"] == ["", "", "", ""]
    assert doc_cong_ty(tmp_path / "khong_co.xlsx") == {}
