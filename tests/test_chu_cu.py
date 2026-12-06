"""Chuyển chữ bảng mã cũ (VNI, TCVN3) trong bản vẽ DXF sang Unicode."""
import ezdxf

from ldcad.core.ma_cu import bang_ma_cua_phong, doan_bang_ma, giai_ma_thoat, sang_unicode
from ldcad.drawing.chu_cu import chuyen_ban_ve, chuyen_mtext


def test_doan_bang_ma_theo_noi_dung():
    assert doan_bang_ma("Tû lÖ") == "tcvn3"            # dấu đứng sau phụ âm: không thể là VNI
    assert doan_bang_ma("Hµn ®iÖn c¶ 2 bªn") == "tcvn3"
    assert doan_bang_ma("ÑÖÔØNG DAÂY") == "vni"
    assert doan_bang_ma("Tyû leä") == ""               # hợp lệ ở cả hai bảng mã -> theo tên phông
    assert doan_bang_ma("XA 22kV") == ""


def test_noi_dung_thang_ten_phong_khi_ro_rang():
    # kiểu chữ gán nhầm: phông VNI nhưng chữ gõ TCVN3 và ngược lại
    assert sang_unicode("tiÕp ®Þa", "VNI-Times") == "tiếp địa"
    assert sang_unicode("ÑÖÔØNG DAÂY", "VHARIALB.TTF") == "ĐƯỜNG DÂY"
    assert sang_unicode("Tû lÖ", "VHARIALB.TTF") == "TỶ LỆ"      # phông chữ hoa: viết hoa
    assert sang_unicode("L63×63×6", "arial.ttf") == "L63×63×6"    # phông Unicode: không đụng vào


def test_ten_file_phong():
    b = bang_ma_cua_phong
    assert b("VHELVCN.TTF") == ("vni", False) and b("VHELVCB_0.TTF") == ("vni", False)   # VNI-Helve-Condense
    assert b("Vnariali_1.ttf") == ("tcvn3", False) and b("Vhariali_1.ttf") == ("tcvn3", True)
    assert b("vntimeh.shx") == ("tcvn3", True) and b("romans.shx") == ("unicode", False)


def test_giai_ma_thoat_dong_a():
    # AutoCAD bản Đông Á đổi "§" -> \M+18198, "×" -> \M+1817E, "¶" -> \M+181F7
    assert giai_ma_thoat(r"\M+18198\M+1817Enh") == "§×nh"
    assert sang_unicode(giai_ma_thoat(r"\M+18198\M+1817Enh"), "VNARIAL.TTF") == "Đình"
    assert giai_ma_thoat(r"\U+00D8 20") == "Ø 20"
    assert giai_ma_thoat(r"\M+1ZZZZ \U+005C") == r"\M+1ZZZZ \U+005C"    # không giải được / dấu điều khiển
    assert giai_ma_thoat("XA 22kV") == "XA 22kV"


def test_mtext_doi_phong_giua_dong():
    # phông ghi lẫn trong đoạn văn quyết định bảng mã; mã định dạng giữ nguyên
    assert chuyen_mtext(r"\f.VnArialH|b0|i0|c0|p34;b¶n nèi ®Êt", "VNI-Times") == r"\fArial|b0|i0|c0|p34;BẢN NỐI ĐẤT"
    assert chuyen_mtext(r"\A1;Hµn ®iÖn c¶ 2 bªn", ".VnArial") == r"\A1;Hàn điện cả 2 bên"
    assert chuyen_mtext(r"{\f.VnTimeH|b1;\H0.6x;\Pxµ phô\PXP-1} mãng", ".VnArial") \
        == r"{\fTimes New Roman|b1;\H0.6x;\PXÀ PHỤ\PXP-1} móng"       # hết ngoặc: về phông của kiểu chữ
    assert chuyen_mtext(r"Lç {\fSymbol|b0|i0|c2|p18;F}18", "VNARIAL.TTF") == r"Lỗ {\fArial|b0|i0|c2|p18;Φ}18"
    # dấu của phông Symbol: "$" là "∃" (que hàn loại ∃42); ra khỏi đoạn Symbol thì "$" giữ nguyên
    assert chuyen_mtext(r"lo¹i \fSymbol|b0|i0|c2|p18;$\f.VnArial|b0|i0|c0|p34;42 gi¸ 5$", "VNARIAL.TTF") \
        == r"loại \fArial|b0|i0|c2|p18;∃\fArial|b0|i0|c0|p34;42 giá 5$"
    assert chuyen_mtext(r"A\\B \{x\} Tû lÖ", ".VnTime") == r"A\\B \{x\} Tỷ lệ"
    assert chuyen_mtext(r"\fArial|b0;Tỷ lệ 1/50", "arial.ttf") == r"\fArial|b0;Tỷ lệ 1/50"


def _ban_ve_cu():
    doc = ezdxf.new("R2010")
    doc.styles.add("TC", font="VNARIAL.TTF")
    doc.styles.add("HOA", font="VHARIALB_1.TTF")
    doc.styles.add("VNI", font="VHELVCN.TTF")
    doc.styles.add("VNI-TIMES", font="txt")             # phông không rõ, tên kiểu chữ là VNI
    doc.styles.add("KH", font="SYMBOL.TTF")
    doc.styles.add("MOI", font="arial.ttf")
    msp = doc.modelspace()
    msp.add_text("Xµ ®ì th¼ng", dxfattribs={"style": "TC"})
    msp.add_text("mãng cét", dxfattribs={"style": "HOA"})
    msp.add_text("Tyû leä", dxfattribs={"style": "VNI"})
    msp.add_text("Kyù hieäu baûn veõ", dxfattribs={"style": "VNI-TIMES"})
    msp.add_text("F", dxfattribs={"style": "KH"})
    msp.add_text("Cột L63×63×6", dxfattribs={"style": "MOI"})
    msp.add_mtext(r"\f.VnTimeH|b0;chi tiÕt a", dxfattribs={"style": "VNI"})
    blk = doc.blocks.new("KHUNG")
    blk.add_attdef("TEN", (0, 0), text="tªn b¶n vÏ", dxfattribs={"style": "TC"})
    blk.add_text("ThiÕt kÕ", dxfattribs={"style": "TC"})
    ref = msp.add_blockref("KHUNG", (0, 0))
    ref.add_attrib("TEN", "s¬ ®å mãng", (0, 0), dxfattribs={"style": "TC"})
    return doc


def test_chuyen_ca_ban_ve(tmp_path):
    doc = _ban_ve_cu()
    dem = chuyen_ban_ve(doc)
    msp = doc.modelspace()
    chu = [e.dxf.text for e in msp.query("TEXT")]
    assert chu == ["Xà đỡ thẳng", "MÓNG CỘT", "Tỷ lệ", "Ký hiệu bản vẽ", "Φ", "Cột L63×63×6"]
    assert msp.query("MTEXT")[0].text == r"\fTimes New Roman|b0;CHI TIẾT A"
    assert [e.dxf.text for e in doc.blocks["KHUNG"]] == ["tên bản vẽ", "Thiết kế"]
    assert msp.query("INSERT")[0].attribs[0].dxf.text == "sơ đồ móng"
    assert dem == {"tcvn3": 5, "vni": 3, "symbol": 1}
    phong = {s.dxf.name: s.dxf.font for s in doc.styles}
    assert phong["TC"] == "arial.ttf" and phong["HOA"] == "arialbd.ttf" and phong["VNI"] == "arial.ttf"
    assert phong["VNI-TIMES"] == "times.ttf" and phong["KH"] == "arial.ttf" and phong["MOI"] == "arial.ttf"
    # chuyển lần hai không được làm hỏng chữ, kể cả sau khi lưu và mở lại
    assert chuyen_ban_ve(doc) == {}
    p = tmp_path / "moi.dxf"
    doc.saveas(p)
    doc2 = ezdxf.readfile(p)
    assert chuyen_ban_ve(doc2) == {}
    assert [e.dxf.text for e in doc2.modelspace().query("TEXT")][:3] == ["Xà đỡ thẳng", "MÓNG CỘT", "Tỷ lệ"]
