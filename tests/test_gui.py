import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
QtWidgets = pytest.importorskip("PySide6.QtWidgets")

from ldcad.app.main_window import CuaSoChinh  # noqa: E402


@pytest.fixture(scope="module")
def app():
    return QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


def test_mo_mau_va_sua_o(app):
    w = CuaSoChinh("samples/mau_10_cot.xlsx")
    assert w.bang.rowCount() == 10
    assert w.so_loi == 0
    w.bang.item(1, 1).setText("")       # xóa loại cột C2
    w.cap_nhat()
    assert w.so_loi == 1
    w.bang.item(1, 3).setText("abc")    # khoảng cột sai định dạng
    w.cap_nhat()
    assert w.so_loi >= 2


def test_them_xoa_cot(app):
    w = CuaSoChinh("samples/mau_10_cot.xlsx")
    w.bang.selectRow(9)
    w.them_cot()
    assert w.bang.rowCount() == 11
    w.xoa_cot()
    assert w.bang.rowCount() == 10


def test_so_toa_do_khong_mat_chu_so(app):
    from ldcad.app.main_window import dinh_dang_so
    assert dinh_dang_so(2345678.12) == "2345678.12"
    assert dinh_dang_so(95.0) == "95"


def test_ten_cot_moi_khong_trung(app):
    w = CuaSoChinh("samples/mau_10_cot.xlsx")
    w.bang.selectRow(4)
    w.xoa_cot()
    w.them_cot()
    ten = [w.bang.item(r, 0).text() for r in range(w.bang.rowCount())]
    assert len(ten) == len(set(ten))


def test_chon_dong_khi_co_dong_trong_ten(app):
    w = CuaSoChinh("samples/mau_10_cot.xlsx")
    w.bang.item(2, 0).setText("")         # xóa tên C3
    w.cap_nhat()
    assert w._chi_so_cot(5) == 4          # dòng của C6 -> cột thứ 5 trong tuyến
    assert w._chi_so_cot(2) == -1


# ---------- nhập tọa độ, kéo cột, bộ hồ sơ ----------
def _diem_thu():
    from ldcad.core.toa_do import Diem
    return [Diem("A", 21.5936, 105.8442), Diem("B", 21.5936, 105.8452), Diem("C", 21.5927, 105.8452),
            Diem("D", 21.5927, 105.8462)]


def test_nhap_toa_do_thay_ca_tuyen(app):
    from ldcad.app.main_window import COT_X, COT_Y
    w = CuaSoChinh()
    tin = w.nhap_toa_do(_diem_thu(), 106.5, 3, "thay", "thu.kml")
    assert w.bang.rowCount() == 4 and [w.bang.item(r, 0).text() for r in range(4)] == ["A", "B", "C", "D"]
    assert w.bang.item(0, COT_X).text() == "2388814.65" and w.bang.item(0, COT_Y).text() == "431899.89"
    assert w.o_tt["he_toa_do"].text() == "VN-2000, kinh tuyến trục 106°30', múi chiếu 3°"
    assert "thu.kml" in tin[0] and any("thu.kml" in w.ds_canh_bao.item(i).text() for i in range(w.ds_canh_bao.count()))
    du_an, loi = w.du_an()
    assert not loi and du_an.tuyen[0].dung_xy() and du_an.thong_tin.he_toa_do.startswith("VN-2000")
    assert w.so_loi == 4                                   # 4 cột mới chưa có loại cột -> chưa cho xuất


def test_nhap_toa_do_theo_ten_giu_vat_tu(app):
    from ldcad.core.toa_do import Diem
    w = CuaSoChinh("samples/mau_10_cot.xlsx")
    ds = [Diem(w.bang.item(r, 0).text(), 21.5936 + r * 0.0002, 105.8442 + r * 0.0009) for r in range(10)]
    w.nhap_toa_do(ds, 106.5, 3, "ten", "gps.xlsx")
    du_an, _ = w.du_an()
    t = du_an.tuyen[0]
    assert w.so_loi == 0 and t.dung_xy() and t.cot[3].xa == "XNT-22" and t.cot[5].ten == "5/1"


def test_keo_cot_tren_khung_xem_truoc(app):
    from PySide6.QtCore import QPoint, QPointF
    from ldcad.app.main_window import COT_X, COT_Y
    w = CuaSoChinh()
    w.nhap_toa_do(_diem_thu(), 106.5, 3, "thay")
    w.resize(1400, 820)
    w.show()
    app.processEvents()
    w.xem.khop()
    cot = w.du_an()[0].tuyen[0].cot
    vi_tri = w.xem.mapFromScene(QPointF(cot[1].y, -cot[1].x))              # cột B trên màn hình
    assert w.xem.cot_gan(vi_tri) == 1
    assert w.xem.cot_gan(vi_tri + QPoint(60, 60)) == -1                    # bấm xa cột: không nắm cột nào
    truoc = (cot[1].x, cot[1].y)
    x_moi, y_moi = w.xem._dat_cot(1, vi_tri + QPoint(40, -25))             # kéo sang phải 40, lên 25 điểm ảnh
    assert y_moi > truoc[1] and x_moi > truoc[0]                           # sang Đông và lên Bắc
    w.xem.da_keo.emit(1, x_moi, y_moi)
    assert float(w.bang.item(1, COT_X).text()) == x_moi and float(w.bang.item(1, COT_Y).text()) == y_moi
    sau = w.du_an()[0].tuyen[0].cot
    assert (sau[1].x, sau[1].y) == (x_moi, y_moi) and (sau[0].x, sau[0].y) == (cot[0].x, cot[0].y)
    # tuyến nhập theo khoảng cột (không có X, Y) thì không kéo được
    w2 = CuaSoChinh("samples/mau_10_cot.xlsx")
    w2.show()
    app.processEvents()
    assert w2.xem.cot_gan(w2.xem.mapFromScene(QPointF(0, 0))) == -1
    w.close()
    w2.close()


def test_hop_nhap_toa_do(app):
    from ldcad.app.main_window import HopNhapToaDo
    hop = HopNhapToaDo(None, "t.kml", "3 điểm ghim", "thu_tu", "Thái Nguyên")
    assert hop.cach() == "thu_tu" and hop.mui() == 3
    assert hop.kinh_tuyen_truc() == 106.5                  # chọn sẵn theo tỉnh của bộ quy cách
    hop.o_kinh_tuyen.setText("105°45'")
    assert hop.kinh_tuyen_truc() == 105.75
    hop.o_kinh_tuyen.setText("abc")
    assert hop.kinh_tuyen_truc() is None
    hop.nut_cach["thay"].setChecked(True)
    assert hop.cach() == "thay"


def test_tu_thu_ban_dong_goi(app, tmp_path):
    from ldcad.app.main_window import tu_thu
    assert tu_thu(str(tmp_path), "samples/mau_10_cot.xlsx") == 0, (tmp_path / "tu_thu.log").read_text(encoding="utf-8")
    nhat_ky = (tmp_path / "tu_thu.log").read_text(encoding="utf-8")
    assert "Bộ hồ sơ: 5 tờ" in nhat_ky and "Nhập tọa độ KML: 4 điểm ghim" in nhat_ky and "KẾT QUẢ: ĐẠT" in nhat_ky
    assert (tmp_path / "tu_thu_ho_so.pdf").stat().st_size > 10000
