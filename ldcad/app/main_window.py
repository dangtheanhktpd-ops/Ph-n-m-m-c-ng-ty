"""Giao diện chính (PySide6).

Bố cục:  [Cây dự án + Thông tin] | [Bảng số liệu cột] | [Xem trước]
         [Cảnh báo]                                    [Nút lệnh]
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

from PySide6.QtCore import QPointF, Qt, QTimer
from PySide6.QtGui import QAction, QBrush, QColor, QFont, QPainter, QPen, QPolygonF
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QFileDialog, QFormLayout, QGraphicsScene, QGraphicsView,
    QGroupBox, QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem, QMainWindow,
    QMessageBox, QPushButton, QScrollArea, QSpinBox, QSplitter, QStyledItemDelegate, QTableWidget,
    QTableWidgetItem, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget,
)

from ..core.bom import canh_bao_vat_lieu, ghi_bang_vat_lieu
from ..core.checks import kiem_tra, kiem_tra_thong_tin
from ..core.config import doc_cau_hinh, doc_cong_ty
from ..core.excel_io import (COT_EXCEL, COT_VAT_TU, SO_HOC, LoiNhapLieu, chuan_hoa, doc_excel, doc_so,
                              ghi_excel)
from ..core.models import CHUC_NANG, TRANG_THAI_COT, TRANG_THAI_DAY, Cot, DuAn, ThongTin, Tuyen
from ..drawing.quy_cach import DANH_SACH, MAC_DINH, lay_quy_cach
from ..drawing.plan import xuat_dxf, xuat_pdf

COT_CHUC_NANG = [a for _, a, _ in COT_EXCEL].index("chuc_nang")
COT_GOC = [a for _, a, _ in COT_EXCEL].index("goc_lai")


def dinh_dang_so(v: float) -> str:
    """Hiện số đủ chính xác (tọa độ VN-2000 có 7 chữ số), bỏ số 0 thừa."""
    return f"{v:.3f}".rstrip("0").rstrip(".") if v == v else ""


class DanhSachDelegate(QStyledItemDelegate):
    """Ô chọn từ danh sách (chức năng, trạng thái cột, trạng thái dây)."""

    def __init__(self, ds, mac_dinh, parent=None):
        super().__init__(parent)
        self.ds, self.mac_dinh = ds, mac_dinh

    def createEditor(self, parent, option, index):
        cb = QComboBox(parent)
        cb.addItems(self.ds)
        return cb

    def setEditorData(self, editor, index):
        editor.setCurrentText(index.data() or self.mac_dinh)

    def setModelData(self, editor, model, index):
        model.setData(index, editor.currentText())


class XemTruoc(QGraphicsView):
    """Vẽ nhanh tuyến từ mô hình (không qua DXF) để cập nhật tức thì."""

    def __init__(self):
        super().__init__()
        self.setScene(QGraphicsScene(self))
        self.setRenderHint(QPainter.Antialiasing)
        self.setDragMode(QGraphicsView.ScrollHandDrag)
        self.setBackgroundBrush(QColor("white"))
        self._tu_khop = True

    def wheelEvent(self, e):
        f = 1.2 if e.angleDelta().y() > 0 else 1 / 1.2
        self.scale(f, f)
        self._tu_khop = False

    def ve(self, tuyen: Tuyen, chon: int = -1, loi_cot: set[str] = frozenset(), quy_cach: str = ""):
        qc = lay_quy_cach(quy_cach if quy_cach in DANH_SACH else MAC_DINH)
        sc = self.scene()
        sc.clear()
        if len(tuyen.cot) < 1:
            return
        try:
            pts = [QPointF(x, -y) for x, y in tuyen.toa_do()]
        except (TypeError, ValueError):
            return
        xs = [p.x() for p in pts]
        ys = [p.y() for p in pts]
        span = max(max(xs) - min(xs), max(ys) - min(ys), 50.0)
        r = span * 0.008
        h = span * 0.014
        sc.addPolygon(QPolygonF(pts), QPen(Qt.NoPen))  # để bbox
        for i in range(len(pts) - 1):
            _, lt, lw, _ = qc.net_day(tuyen.cot[i + 1].trang_thai_day)
            but = QPen(QColor("black"))
            but.setCosmetic(True)
            but.setWidthF(1 + lw * 4)               # dày theo độ dày nét in
            if lt != "CONTINUOUS":
                but.setStyle(Qt.DashLine)           # nét ẩn – đường dây sửa chữa
            sc.addLine(pts[i].x(), pts[i].y(), pts[i + 1].x(), pts[i + 1].y(), but)
            d = math.dist((pts[i].x(), pts[i].y()), (pts[i + 1].x(), pts[i + 1].y()))
            t = sc.addSimpleText(f"{d:.0f}")
            t.setFont(QFont("Arial", 1))
            t.setScale(h)
            t.setBrush(QColor("#00808f"))
            t.setPos((pts[i].x() + pts[i + 1].x()) / 2, (pts[i].y() + pts[i + 1].y()) / 2)
        for i, (c, p) in enumerate(zip(tuyen.cot, pts)):
            mau = QColor("#d00000") if c.ten in loi_cot else QColor("black")
            pen = QPen(mau, 0)
            if i == chon:
                sc.addEllipse(p.x() - r * 2.5, p.y() - r * 2.5, r * 5, r * 5,
                              QPen(QColor("#ff9900"), 0), QBrush(QColor(255, 153, 0, 80)))
            # ký hiệu theo bộ quy cách đang chọn (vuông/tròn, đặc/rỗng, kèm vòng cột mới)
            vuong, dac, kem_moi = qc.kieu_cot(c)
            to = QBrush(mau) if dac else QBrush(QColor("white"))
            if vuong:
                sc.addRect(p.x() - r, p.y() - r, 2 * r, 2 * r, pen, to)
            else:
                sc.addEllipse(p.x() - r, p.y() - r, 2 * r, 2 * r, pen, to)
            if kem_moi:
                sc.addEllipse(p.x() - r * .8, p.y() - r * 3, r * 1.6, r * 1.6, pen, QBrush(QColor("white")))
            t = sc.addSimpleText(c.ten)
            t.setFont(QFont("Arial", 1))
            t.setScale(h * 1.2)
            t.setBrush(mau)
            t.setPos(p.x() - r, p.y() - r * 2 - h * 1.6)
        if self._tu_khop:
            self.khop()

    def khop(self):
        rect = self.scene().itemsBoundingRect()
        m = max(rect.width(), rect.height()) * 0.05
        self.fitInView(rect.adjusted(-m, -m, m, m), Qt.KeepAspectRatio)
        self._tu_khop = True

    def resizeEvent(self, e):
        super().resizeEvent(e)
        if self._tu_khop:
            self.khop()


class CuaSoChinh(QMainWindow):
    def __init__(self, file_excel: str | None = None):
        super().__init__()
        self.setWindowTitle("LĐ-CAD – Thiết kế đường dây (mốc 1)")
        self.resize(1400, 820)
        self.cfg = doc_cau_hinh()
        self.file_hien_tai: Path | None = None
        self.thong_tin = ThongTin()
        self.huong_dau = 0.0
        self.ten_tuyen = "Tuyến 1"
        self._dang_nap = False
        self._hen_gio = QTimer(self, singleShot=True, interval=250)
        self._hen_gio.timeout.connect(self.cap_nhat)

        self._tao_giao_dien()
        self._tao_menu()
        if file_excel:
            self.mo_file(file_excel)
        else:
            self._nap(DuAn(tuyen=[Tuyen(cot=[Cot("1", chuc_nang="Néo cuối")])]))

    # ---------- dựng giao diện ----------
    def _tao_giao_dien(self):
        # trái: cây + thông tin
        self.cay = QTreeWidget()
        self.cay.setHeaderHidden(True)
        self.cay.itemClicked.connect(self._chon_tren_cay)

        self.o_tt: dict[str, QLineEdit] = {}
        form = QFormLayout()
        for nhan, attr in (("Công trình", "ten_cong_trinh"), ("Địa điểm", "dia_diem"),
                           ("Cấp điện áp", "cap_dien_ap"), ("Dây dẫn", "day_dan"),
                           ("Đơn vị cấp trên", "don_vi_cap_tren"), ("Đơn vị TK", "don_vi_thiet_ke"),
                           ("Thời gian / năm", "thoi_gian"), ("Ký hiệu bản vẽ", "so_ban_ve"),
                           ("Giai đoạn", "giai_doan"), ("Tên bản vẽ", "ten_ban_ve")):
            o = QLineEdit()
            o.textEdited.connect(self._hen_cap_nhat)
            self.o_tt[attr] = o
            form.addRow(nhan, o)
        self.o_so_pha = QSpinBox(minimum=1, maximum=4)
        self.o_ty_le = QSpinBox(minimum=100, maximum=50000, singleStep=500)
        self.o_quy_cach = QComboBox()
        self.o_quy_cach.addItems(DANH_SACH)
        self.o_quy_cach.setToolTip("Cách thể hiện bản vẽ (nét, ký hiệu, nhãn cột, khung tên) theo từng Điện lực")
        self.o_quy_cach.currentTextChanged.connect(self._hen_cap_nhat)
        self.o_huong = QLineEdit()
        for o in (self.o_so_pha, self.o_ty_le):
            o.valueChanged.connect(self._hen_cap_nhat)
        self.o_huong.textEdited.connect(self._hen_cap_nhat)
        form.addRow("Số pha", self.o_so_pha)
        form.addRow("Tỷ lệ 1:", self.o_ty_le)
        form.insertRow(0, "Quy cách ĐL", self.o_quy_cach)
        form.addRow("Hướng đầu (°)", self.o_huong)
        nhom_tt = QGroupBox("Thông tin dự án")
        nhom_tt.setLayout(form)

        # tên đơn vị để trống thì khung tên lấy theo hồ sơ công ty (templates/cong_ty.xlsx)
        ct = doc_cong_ty()
        self.o_tt["don_vi_thiet_ke"].setPlaceholderText(ct.get("ten_cong_ty", ""))
        self.o_tt["don_vi_cap_tren"].setPlaceholderText(ct.get("don_vi_cap_tren", ""))
        self.o_tt["ten_ban_ve"].setPlaceholderText("(tự đặt)")

        khung_cay = QWidget()
        lc = QVBoxLayout(khung_cay)
        lc.setContentsMargins(0, 0, 0, 0)
        lc.addWidget(QLabel("<b>Cây dự án</b>"))
        lc.addWidget(self.cay, 1)
        cuon = QScrollArea()                       # thông tin dài -> cuộn, không ép cây dự án
        cuon.setWidgetResizable(True)
        cuon.setFrameShape(QScrollArea.NoFrame)
        cuon.setWidget(nhom_tt)
        trai = QSplitter(Qt.Vertical)
        trai.addWidget(khung_cay)
        trai.addWidget(cuon)
        trai.setSizes([250, 330])

        # giữa: bảng
        self.bang = QTableWidget(0, len(COT_EXCEL))
        ngan = {"Góc lái (độ, + phải / - trái)": "Góc lái (°)",
                "Trạng thái dây (từ cột trước)": "Trạng thái dây", "Dây (từ cột trước)": "Loại dây",
                "Dây hiện trạng (thu hồi)": "Dây thu hồi", "Loại cột hiện trạng": "Loại cột cũ",
                "Số cột hiện trạng": "Số cột cũ"}
        self.bang.setHorizontalHeaderLabels([ngan.get(n, n) for n, _, _ in COT_EXCEL])
        self.bang.horizontalHeaderItem(COT_GOC).setToolTip("+ lái phải, - lái trái")
        self.bang.horizontalHeaderItem([a for _, a, _ in COT_EXCEL].index("trang_thai_day")).setToolTip(
            "Đoạn dây từ cột trước tới cột này: Hiện có / Sửa chữa / Xây mới")
        for i, (_, _, w) in enumerate(COT_EXCEL):
            self.bang.setColumnWidth(i, w * 7)
        thuoc_tinh = [a for _, a, _ in COT_EXCEL]
        for attr, ds, md in (("chuc_nang", CHUC_NANG, "Đỡ"), ("trang_thai", TRANG_THAI_COT, "Xây mới"),
                             ("trang_thai_day", TRANG_THAI_DAY, "Xây mới")):
            self.bang.setItemDelegateForColumn(thuoc_tinh.index(attr), DanhSachDelegate(ds, md, self.bang))
        self.bang.itemChanged.connect(self._hen_cap_nhat)
        self.bang.currentCellChanged.connect(lambda r, *_: self._ve(self._chi_so_cot(r)))
        nut_them = QPushButton("+ Thêm cột")
        nut_them.clicked.connect(self.them_cot)
        nut_xoa = QPushButton("– Xóa cột")
        nut_xoa.clicked.connect(self.xoa_cot)
        giua = QWidget()
        lg = QVBoxLayout(giua)
        hb = QHBoxLayout()
        hb.addWidget(QLabel("<b>Số liệu cột</b>"))
        hb.addStretch()
        self.o_hien_vat_tu = QCheckBox("Hiện cột vật tư")
        self.o_hien_vat_tu.setToolTip("Các ô phục vụ bảng vật liệu từng vị trí cột: xà, móng, cách điện, "
                                      "dây thu hồi... Ghi số lượng liền trước mã (2KH4x120), nhiều mã nối bằng +")
        self.o_hien_vat_tu.setChecked(True)
        self.o_hien_vat_tu.toggled.connect(self._an_hien_vat_tu)
        hb.addWidget(self.o_hien_vat_tu)
        hb.addWidget(nut_them)
        hb.addWidget(nut_xoa)
        lg.addLayout(hb)
        lg.addWidget(self.bang)

        # phải: xem trước
        self.xem = XemTruoc()
        nut_khop = QPushButton("Vừa màn hình")
        nut_khop.clicked.connect(self.xem.khop)
        phai = QWidget()
        lp = QVBoxLayout(phai)
        hp = QHBoxLayout()
        hp.addWidget(QLabel("<b>Xem trước mặt bằng</b>"))
        hp.addStretch()
        hp.addWidget(nut_khop)
        lp.addLayout(hp)
        lp.addWidget(self.xem)

        tren = QSplitter()
        tren.addWidget(trai)
        tren.addWidget(giua)
        tren.addWidget(phai)
        tren.setSizes([280, 640, 480])

        # dưới: cảnh báo + nút
        self.ds_canh_bao = QListWidget()
        self.ds_canh_bao.itemClicked.connect(self._chon_canh_bao)
        self.nhan_tong = QLabel()
        nut = {}
        for ten, ham in (("Kiểm tra", self.cap_nhat), ("Xuất DXF", self.xuat_dxf), ("Xuất PDF", self.xuat_pdf),
                         ("Xuất bảng vật liệu", self.xuat_vat_tu)):
            b = QPushButton(ten)
            b.setMinimumHeight(34)
            b.clicked.connect(ham)
            nut[ten] = b
        cot_nut = QVBoxLayout()
        cot_nut.addWidget(self.nhan_tong)
        for b in nut.values():
            cot_nut.addWidget(b)
        cot_nut.addStretch()
        duoi = QWidget()
        ld = QHBoxLayout(duoi)
        khung_cb = QVBoxLayout()
        khung_cb.addWidget(QLabel("<b>Cảnh báo / lỗi</b>"))
        khung_cb.addWidget(self.ds_canh_bao)
        ld.addLayout(khung_cb, 1)
        ld.addLayout(cot_nut)

        doc = QSplitter(Qt.Vertical)
        doc.addWidget(tren)
        doc.addWidget(duoi)
        doc.setSizes([620, 200])
        self.setCentralWidget(doc)

    def _an_hien_vat_tu(self, hien: bool):
        thuoc_tinh = [a for _, a, _ in COT_EXCEL]
        for attr in COT_VAT_TU:
            self.bang.setColumnHidden(thuoc_tinh.index(attr), not hien)

    def _tao_menu(self):
        m = self.menuBar().addMenu("&Tệp")
        for ten, phim, ham in (("Mở Excel…", "Ctrl+O", self.hoi_mo_file),
                               ("Lưu Excel", "Ctrl+S", self.luu),
                               ("Lưu Excel thành…", "Ctrl+Shift+S", self.luu_thanh),
                               ("Xuất DXF…", "Ctrl+E", self.xuat_dxf),
                               ("Xuất bảng vật liệu…", "", self.xuat_vat_tu)):
            a = QAction(ten, self)
            if phim:
                a.setShortcut(phim)
            a.triggered.connect(ham)
            m.addAction(a)

    # ---------- dữ liệu <-> giao diện ----------
    def _nap(self, du_an: DuAn):
        self._dang_nap = True
        tt = du_an.thong_tin
        self.thong_tin = tt
        for attr, o in self.o_tt.items():
            o.setText(str(getattr(tt, attr)))
        self.o_so_pha.setValue(tt.so_pha)
        self.o_ty_le.setValue(tt.ty_le)
        self._quy_cach_la = "" if tt.quy_cach in DANH_SACH else tt.quy_cach
        self.o_quy_cach.setCurrentText(tt.quy_cach if tt.quy_cach in DANH_SACH else MAC_DINH)
        self._hang_muc = tt.hang_muc
        t = du_an.tuyen[0] if du_an.tuyen else Tuyen()
        self.ten_tuyen = t.ten
        self.o_huong.setText(dinh_dang_so(t.huong_dau))
        self._canh_bao_nhap = list(du_an.canh_bao_nhap)
        self.bang.setRowCount(0)
        for c in t.cot:
            self._them_dong(c)
        self._dang_nap = False
        self.cap_nhat()

    def _them_dong(self, c: Cot, vi_tri: int | None = None):
        r = self.bang.rowCount() if vi_tri is None else vi_tri
        self.bang.insertRow(r)
        for j, (_, attr, _) in enumerate(COT_EXCEL):
            v = getattr(c, attr)
            s = "" if v is None else (dinh_dang_so(v) if isinstance(v, float) else str(v))
            self.bang.setItem(r, j, QTableWidgetItem(s))

    def du_an(self) -> tuple[DuAn, list[str]]:
        """Đọc bảng -> mô hình. Trả về (dự án, lỗi định dạng).
        Ghi lại self._dong_cot: dòng bảng -> chỉ số cột trong tuyến (-1 nếu bỏ qua)."""
        loi = []
        ds = []
        self._dong_cot = []
        for r in range(self.bang.rowCount()):
            d = {}
            for j, (nhan, attr, _) in enumerate(COT_EXCEL):
                it = self.bang.item(r, j)
                s = chuan_hoa(it.text()) if it else ""
                if attr in SO_HOC:
                    try:
                        d[attr] = doc_so(s, f"Dòng {r + 1}, '{nhan}'")
                    except LoiNhapLieu as e:
                        loi.append(f"[Lỗi] {e}")
                        d[attr] = None
                else:
                    d[attr] = s
            if not d["ten"]:
                self._dong_cot.append(-1)
                if any(v not in (None, "") for v in d.values()):
                    loi.append(f"[Lỗi] Dòng {r + 1} có số liệu nhưng thiếu tên cột")
                continue
            self._dong_cot.append(len(ds))
            d["goc_lai"] = d["goc_lai"] or 0.0
            d["chuc_nang"] = d["chuc_nang"] or "Đỡ"
            ds.append(Cot(**d))
        tt = ThongTin(**{a: o.text() for a, o in self.o_tt.items()},
                      so_pha=self.o_so_pha.value(), ty_le=self.o_ty_le.value(),
                      quy_cach=self.o_quy_cach.currentText(), hang_muc=getattr(self, "_hang_muc", ""))
        try:
            huong = doc_so(self.o_huong.text(), "Hướng đoạn đầu") or 0.0
        except LoiNhapLieu as e:
            huong = 0.0
            loi.append(f"[Lỗi] {e}")
        return DuAn(thong_tin=tt, tuyen=[Tuyen(self.ten_tuyen, huong, ds)]), loi

    # ---------- cập nhật ----------
    def _hen_cap_nhat(self, *_):
        if not self._dang_nap:
            self._hen_gio.start()

    def cap_nhat(self):
        du_an, loi = self.du_an()
        t = du_an.tuyen[0]
        cbs = kiem_tra_thong_tin(du_an.thong_tin) + kiem_tra(t, self.cfg)
        self.ds_canh_bao.clear()
        loi_ct = doc_cong_ty().get("_loi")
        if loi_ct:
            it = QListWidgetItem(f"[Cảnh báo] {loi_ct} – khung tên để trống tên đơn vị")
            it.setForeground(QColor("#b36b00"))
            self.ds_canh_bao.addItem(it)
        if getattr(self, "_quy_cach_la", ""):
            it = QListWidgetItem(f"[Khi đọc file] Quy cách '{self._quy_cach_la}' chưa có – "
                                 f"đang dùng '{self.o_quy_cach.currentText()}'")
            it.setForeground(QColor("#b36b00"))
            self.ds_canh_bao.addItem(it)
        self._loi_cot = {c.cot for c in cbs if c.cot}
        for s in getattr(self, "_canh_bao_nhap", []):
            it = QListWidgetItem(f"[Khi đọc file] {s}")
            it.setForeground(QColor("#b36b00"))
            self.ds_canh_bao.addItem(it)
        for s in loi:
            it = QListWidgetItem(s)
            it.setForeground(QColor("#c00000"))
            self.ds_canh_bao.addItem(it)
        for c in cbs:
            it = QListWidgetItem(str(c))
            it.setData(Qt.UserRole, c.cot)
            it.setForeground(QColor("#c00000") if c.muc == "Lỗi" else QColor("#b36b00"))
            self.ds_canh_bao.addItem(it)
        vl = canh_bao_vat_lieu(du_an)
        for s in vl:
            it = QListWidgetItem(f"[Vật liệu] {s}")
            it.setForeground(QColor("#b36b00"))
            self.ds_canh_bao.addItem(it)
        if not loi and not cbs and not vl:
            self.ds_canh_bao.addItem("✔ Không có cảnh báo")
        self.so_loi = len(loi) + sum(c.muc == "Lỗi" for c in cbs)
        self.nhan_tong.setText(f"{len(t.cot)} cột · {t.chieu_dai():,.0f} m\n"
                               f"{self.so_loi} lỗi · {len(cbs) - self.so_loi + len(loi)} cảnh báo")
        self._cap_nhat_cay(du_an)
        self._ve(self._chi_so_cot(self.bang.currentRow()), t)

    def _chi_so_cot(self, dong: int) -> int:
        m = getattr(self, "_dong_cot", [])
        return m[dong] if 0 <= dong < len(m) else -1

    def _ve(self, dong: int, tuyen: Tuyen | None = None):
        if tuyen is None:
            tuyen = self.du_an()[0].tuyen[0]
        self.xem.ve(tuyen, dong, getattr(self, "_loi_cot", set()), self.o_quy_cach.currentText())

    def _cap_nhat_cay(self, du_an: DuAn):
        self.cay.clear()
        goc = QTreeWidgetItem([du_an.thong_tin.ten_cong_trinh or "Dự án"])
        self.cay.addTopLevelItem(goc)
        t = du_an.tuyen[0]
        nut_t = QTreeWidgetItem([f"{t.ten} ({len(t.cot)} cột)"])
        goc.addChild(nut_t)
        for i, c in enumerate(t.cot):
            it = QTreeWidgetItem([f"C{c.ten}  {c.chuc_nang}  {c.loai_cot}"])
            it.setData(0, Qt.UserRole, c.ten)
            if c.ten in self._loi_cot:
                it.setForeground(0, QColor("#c00000"))
            nut_t.addChild(it)
        goc.addChild(QTreeWidgetItem(["Trạm biến áp (giai đoạn 2)"]))
        self.cay.expandAll()

    def _tim_dong(self, ten: str) -> int:
        for r in range(self.bang.rowCount()):
            it = self.bang.item(r, 0)
            if it and it.text().strip() == ten:
                return r
        return -1

    def _chon_tren_cay(self, item, _col):
        ten = item.data(0, Qt.UserRole)
        if ten:
            self.bang.selectRow(self._tim_dong(ten))

    def _chon_canh_bao(self, item):
        ten = item.data(Qt.UserRole)
        if ten:
            self.bang.selectRow(self._tim_dong(ten))

    # ---------- thao tác ----------
    def them_cot(self):
        r = self.bang.currentRow()
        vi_tri = r + 1 if r >= 0 else self.bang.rowCount()
        da_co = {self.bang.item(i, 0).text().strip() for i in range(self.bang.rowCount())
                 if self.bang.item(i, 0)}
        so = self.bang.rowCount() + 1
        while str(so) in da_co:
            so += 1
        self._them_dong(Cot(str(so), khoang_cot=100.0), vi_tri)
        self.bang.selectRow(vi_tri)
        self.cap_nhat()

    def xoa_cot(self):
        r = self.bang.currentRow()
        if r >= 0:
            self.bang.removeRow(r)
            self.cap_nhat()

    def hoi_mo_file(self):
        f, _ = QFileDialog.getOpenFileName(self, "Mở số liệu tuyến", "", "Excel (*.xlsx)")
        if f:
            self.mo_file(f)

    def mo_file(self, f: str):
        try:
            du_an = doc_excel(f)
        except Exception as e:  # noqa: BLE001 – báo mọi lỗi cho người dùng thay vì văng chương trình
            QMessageBox.critical(self, "Lỗi mở file", str(e) or type(e).__name__)
            return
        self._nap(du_an)
        self.file_hien_tai = Path(f)
        self.setWindowTitle(f"LĐ-CAD – {Path(f).name}")

    def luu(self):
        if not self.file_hien_tai:
            return self.luu_thanh()
        du_an, loi = self.du_an()
        if loi:
            QMessageBox.warning(self, "Chưa lưu", "Còn ô nhập sai định dạng, sửa trước khi lưu "
                                "để không mất số liệu:\n" + "\n".join(loi[:10]))
            return
        if self._thu(lambda: ghi_excel(du_an, self.file_hien_tai), "Lỗi lưu file"):
            self.statusBar().showMessage(f"Đã lưu {self.file_hien_tai}", 4000)

    def _thu(self, viec, tieu_de: str) -> bool:
        """Chạy việc ghi file; lỗi (vd file đang mở trong Excel) -> báo, không văng."""
        try:
            viec()
            return True
        except PermissionError:
            QMessageBox.critical(self, tieu_de, "Không ghi được file – có thể file đang mở trong "
                                 "Excel/AutoCAD. Đóng file rồi thử lại.")
        except Exception as e:  # noqa: BLE001
            QMessageBox.critical(self, tieu_de, str(e) or type(e).__name__)
        return False

    def luu_thanh(self):
        f, _ = QFileDialog.getSaveFileName(self, "Lưu số liệu", "", "Excel (*.xlsx)")
        if f:
            self.file_hien_tai = Path(f)
            self.luu()

    def _ten_goi_y(self, duoi: str) -> str:
        if self.file_hien_tai:
            return str(self.file_hien_tai.with_name(self.file_hien_tai.stem + duoi))
        return "ban_ve" + duoi

    def _cho_phep_xuat(self) -> bool:
        self.cap_nhat()
        if self.so_loi:
            QMessageBox.warning(self, "Chưa xuất được", f"Còn {self.so_loi} lỗi nhập liệu, xem danh sách cảnh báo.")
            return False
        return True

    def xuat_dxf(self):
        if not self._cho_phep_xuat():
            return
        f, _ = QFileDialog.getSaveFileName(self, "Xuất bản vẽ", self._ten_goi_y("_mat_bang.dxf"), "DXF (*.dxf)")
        if f:
            du_an = self.du_an()[0]
            kq = {}
            if self._thu(lambda: kq.setdefault("tl", xuat_dxf(du_an, f)[1]), "Lỗi xuất DXF"):
                tl = kq["tl"]
                them = (f" – tuyến không vừa A3 ở 1/{du_an.thong_tin.ty_le}, đã dùng 1/{tl}"
                        if tl != du_an.thong_tin.ty_le else "")
                self.statusBar().showMessage(f"Đã xuất {f}{them}", 10000)

    def xuat_pdf(self):
        """PDF khổ A3 để nộp; ghi kèm file DXF cùng tên để hồ sơ CAD và PDF luôn khớp nhau."""
        if not self._cho_phep_xuat():
            return
        f, _ = QFileDialog.getSaveFileName(self, "Xuất PDF", self._ten_goi_y("_mat_bang.pdf"), "PDF (*.pdf)")
        if not f:
            return
        du_an = self.du_an()[0]
        dxf = str(Path(f).with_suffix(".dxf"))
        if self._thu(lambda: (xuat_dxf(du_an, dxf), xuat_pdf(dxf, f)), "Lỗi xuất PDF"):
            self.statusBar().showMessage(f"Đã xuất {f} (kèm {Path(dxf).name})", 10000)

    def xuat_vat_tu(self):
        if not self._cho_phep_xuat():
            return
        f, _ = QFileDialog.getSaveFileName(self, "Xuất bảng vật liệu", self._ten_goi_y("_vat_lieu.xlsx"), "Excel (*.xlsx)")
        if f:
            du_an = self.du_an()[0]
            if self._thu(lambda: ghi_bang_vat_lieu(du_an, self.cfg, f), "Lỗi xuất bảng vật liệu"):
                self.statusBar().showMessage(f"Đã xuất {f}", 6000)


def tu_thu(thu_muc_ra: str, file_excel: str | None) -> int:
    """Tự kiểm tra bản đóng gói (.exe) – không cần người bấm: mở cửa sổ, nạp số liệu, xuất DXF + PDF
    + bảng vật liệu vào thu_muc_ra, ghi kết quả ra tu_thu.log. Trả về 0 nếu mọi bước đều được."""
    import traceback

    ra = Path(thu_muc_ra)
    ra.mkdir(parents=True, exist_ok=True)
    nhat_ky = [f"Python {sys.version.split()[0]} | đóng gói: {getattr(sys, 'frozen', False)} | file: {file_excel}"]
    ma = 1
    try:
        app = QApplication.instance() or QApplication(sys.argv[:1])
        w = CuaSoChinh(file_excel)
        w.show()
        app.processEvents()
        w.cap_nhat()
        du_an, loi = w.du_an()
        nhat_ky.append(f"số cột: {sum(len(t.cot) for t in du_an.tuyen)} | lỗi nhập: {w.so_loi} | ô sai định dạng: {len(loi)}")
        if w.so_loi or loi or not any(t.cot for t in du_an.tuyen):
            raise RuntimeError("số liệu thử không hợp lệ hoặc trống")
        dxf, ty_le = xuat_dxf(du_an, ra / "tu_thu_mat_bang.dxf")
        nhat_ky.append(f"DXF: {dxf.stat().st_size} byte, tỷ lệ 1/{ty_le}")
        pdf = xuat_pdf(dxf, ra / "tu_thu_mat_bang.pdf")
        nhat_ky.append(f"PDF: {pdf.stat().st_size} byte")
        vt = ghi_bang_vat_lieu(du_an, w.cfg, ra / "tu_thu_vat_lieu.xlsx")
        nhat_ky.append(f"Bảng vật liệu: {Path(vt).stat().st_size} byte")
        w.close()
        app.processEvents()
        nhat_ky.append("KẾT QUẢ: ĐẠT")
        ma = 0
    except Exception:  # noqa: BLE001 – ghi lại mọi lỗi để biết bản đóng gói hỏng ở đâu
        nhat_ky.append(traceback.format_exc())
        nhat_ky.append("KẾT QUẢ: KHÔNG ĐẠT")
    (ra / "tu_thu.log").write_text("\n".join(nhat_ky) + "\n", encoding="utf-8")
    return ma


def chay(argv=None) -> int:
    """python -m ldcad [file.xlsx]   |   LDCAD.exe --tu-thu <thư mục ra> [file.xlsx]"""
    argv = sys.argv if argv is None else argv
    if len(argv) > 2 and argv[1] == "--tu-thu":
        return tu_thu(argv[2], argv[3] if len(argv) > 3 else None)
    app = QApplication(argv)
    w = CuaSoChinh(argv[1] if len(argv) > 1 else None)
    w.show()
    return app.exec()
