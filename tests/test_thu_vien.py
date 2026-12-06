"""Nạp thư viện bản vẽ chi tiết: sửa DXF do bộ chuyển đổi tạo ra, chuyển chữ, lập danh mục."""
import os
from pathlib import Path

import ezdxf
import openpyxl

from ldcad.thu_vien import (ghi_danh_muc, mo_dxf, nap_file, nap_thu_muc, noi_dong_bi_cat, phien_ban_dwg,
                            tieu_de, tim_bo_chuyen, vung_chinh)


def test_noi_dong_bi_cat():
    # dwg2dxf ngắt chuỗi dài xuống dòng mà không ghi mã nhóm -> ghép lại, giữ nguyên phần còn lại
    hong = b"  0\r\nMTEXT\r\n  1\r\nphan dau \r\n phan sau}\r\n  7\r\nVNS\r\n  0\r\nEOF\r\n"
    sua, so = noi_dong_bi_cat(hong)
    assert so == 1
    assert sua == b"  0\r\nMTEXT\r\n  1\r\nphan dau  phan sau}\r\n  7\r\nVNS\r\n  0\r\nEOF\r\n"
    lanh = b"  0\nSECTION\n  2\nENTITIES\n 10\n-12.5\n  7\n\n  0\nENDSEC\n  0\nEOF\n"
    assert noi_dong_bi_cat(lanh) == (lanh, 0)          # số âm, giá trị trống: không đụng vào


def _dxf_cu(path, chu_dai=""):
    doc = ezdxf.new("R2010")
    doc.styles.add("TC", font="VNARIAL.TTF")
    doc.styles.add("HOA", font="VHARIALB.TTF")
    msp = doc.modelspace()
    msp.add_lwpolyline([(0, 0), (420, 0), (420, 297), (0, 297)], close=True)
    msp.add_text("xµ ®ì th¼ng x§T-22", dxfattribs={"style": "HOA", "height": 7, "insert": (200, 20)})
    msp.add_text("%%UGhi chó:", dxfattribs={"style": "TC", "height": 3, "insert": (20, 60)})
    msp.add_mtext(chu_dai or "TÊt c¶ chi tiÕt m¹ kÏm", dxfattribs={"style": "TC", "char_height": 2.5, "insert": (20, 50)})
    msp.add_line((5_000_000, 5_000_000), (5_000_010, 5_000_000))      # đối tượng lạc ở rất xa
    doc.saveas(path)
    return path


def test_nap_file_dxf(tmp_path):
    nguon = _dxf_cu(tmp_path / "vao" / "51. XDT-22.dxf") if (tmp_path / "vao").mkdir() is None else None
    kq = nap_file(nguon, tmp_path / "ra", None, ve=False)
    assert kq["loi"] == "" and kq["so_doi_tuong"] == 5
    assert kq["chu_da_chuyen"] == {"tcvn3": 3}
    assert kq["tieu_de"][0] == "XÀ ĐỠ THẲNG XĐT-22" and "Ghi chú:" in kq["tieu_de"]
    assert kq["kich_thuoc"] == (420.0, 297.0)                          # không tính đối tượng lạc
    doc = ezdxf.readfile(tmp_path / "ra" / "dxf" / "51. XDT-22.dxf")
    assert [e.dxf.text for e in doc.modelspace().query("TEXT")] == ["XÀ ĐỠ THẲNG XĐT-22", "%%UGhi chú:"]
    assert doc.modelspace().query("MTEXT")[0].text == "Tất cả chi tiết mạ kẽm"
    assert ezdxf.readfile(nguon).modelspace().query("TEXT")[0].dxf.text == "xµ ®ì th¼ng x§T-22"   # file gốc còn nguyên


def test_nap_file_ve_anh(tmp_path):
    nguon = _dxf_cu(tmp_path / "a.dxf")
    kq = nap_file(nguon, tmp_path / "ra", None, ve=True)
    assert kq["loi"] == "" and (tmp_path / "ra" / "anh" / "a.png").stat().st_size > 2000


def test_dwg_khi_chua_co_bo_chuyen(tmp_path):
    dwg = tmp_path / "x.dwg"
    dwg.write_bytes(b"AC1021" + b"\0" * 100)
    assert phien_ban_dwg(dwg) == "2007"
    kq = nap_file(dwg, tmp_path / "ra", None)
    assert "chưa có chương trình chuyển" in kq["loi"] and kq["phien_ban"] == "2007"
    assert tim_bo_chuyen(str(tmp_path / "khong_co.exe")) in (None, tim_bo_chuyen())


def test_thu_tu_tim_bo_chuyen(tmp_path, monkeypatch):
    # không chỉ định: ưu tiên dwg2dxf_acs (ACadSharp) hơn dwg2dxf (LibreDWG); chỉ định thì theo chỉ định
    duoi = ".exe" if os.name == "nt" else ""
    for ten in ("dwg2dxf", "dwg2dxf_acs"):
        f = tmp_path / (ten + duoi)
        f.write_bytes(b"")
        f.chmod(0o755)
    monkeypatch.setenv("PATH", str(tmp_path))
    monkeypatch.delenv("LDCAD_DWG2DXF", raising=False)
    assert Path(tim_bo_chuyen()).stem == "dwg2dxf_acs"
    monkeypatch.setenv("LDCAD_DWG2DXF", str(tmp_path / ("dwg2dxf" + duoi)))
    assert Path(tim_bo_chuyen()).stem == "dwg2dxf"
    assert Path(tim_bo_chuyen(str(tmp_path / ("dwg2dxf_acs" + duoi)))).stem == "dwg2dxf_acs"


def test_dxf_hong_khong_lam_dung_ca_thu_muc(tmp_path):
    vao = tmp_path / "vao"
    (vao / "con").mkdir(parents=True)
    _dxf_cu(vao / "con" / "tot.dxf")
    (vao / "hong.dxf").write_text("day khong phai DXF", encoding="utf-8")
    tin = []
    ds = nap_thu_muc(vao, tmp_path / "ra", None, ve=False, bao=tin.append)
    assert [k["file"] for k in ds] == ["tot.dxf", "hong.dxf"] and len(tin) == 2
    assert ds[0]["loi"] == "" and ds[0]["thu_muc"] == "con" and ds[1]["loi"]
    ws = openpyxl.load_workbook(tmp_path / "ra" / "danh_muc_thu_vien.xlsx").active
    assert ws.max_row == 3 and ws["K2"].value == "Đọc được" and ws["K3"].value.startswith("LỖI")
    assert (tmp_path / "ra" / "con" / "dxf" / "tot.dxf").exists()


def test_vung_chinh_trong(tmp_path):
    doc = ezdxf.new()
    assert vung_chinh(doc.modelspace()) is None and tieu_de(doc) == []
    kq = nap_file(_luu(doc, tmp_path / "trong.dxf"), tmp_path / "ra", None)
    assert "Model trống" in kq["loi"]


def _luu(doc, path):
    doc.saveas(path)
    return path


def test_vung_chinh_bo_vong_tron_trum_va_be_rong_mtext_ao():
    from ldcad.thu_vien import phan_tich_vung
    doc = ezdxf.new("R2010")
    msp = doc.modelspace()
    msp.add_lwpolyline([(0, 0), (420, 0), (420, 297), (0, 297)], close=True)
    for i in range(20):
        msp.add_line((20 + i * 10, 50), (20 + i * 10, 200))
    msp.add_circle((210, 150), 12)                       # vòng tròn bình thường nằm trong bản vẽ
    msp.add_circle((210, 150), 900)                      # vòng tròn lớn trùm ra ngoài
    msp.add_mtext("Ghi chú", dxfattribs={"insert": (300, 100), "char_height": 3, "width": 90000})
    msp.add_line((90_000, 40), (90_050, 40))             # đối tượng lạc
    vung, so_lac, so_tron = phan_tich_vung(msp)
    assert (so_lac, so_tron) == (1, 1)
    assert vung == (0.0, 0.0, 420.0, 297.0)
