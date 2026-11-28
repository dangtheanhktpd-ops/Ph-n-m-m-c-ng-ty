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
