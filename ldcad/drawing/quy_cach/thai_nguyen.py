"""Quy cách mặt bằng theo bộ bản vẽ mẫu khu vực Thái Nguyên ("Tập II – Các bản vẽ",
công trình trung áp 22/35 kV + TBA + hạ áp, anh gửi 28/11/2026).

Số đo lấy từ bản scan A3 300 dpi (1 điểm ảnh = 0,085 mm), sai số ~±0,1 mm (chữ),
~0,5 mm (khung). Có file DWG/DXF gốc thì chỉnh lại tại đây.

Đặc điểm:
- Dây HIỆN CÓ nét liền; dây CẢI TẠO / XÂY DỰNG MỚI nét đứt (ngược với bộ Thái Bình).
- Cột bê tông tận dụng ● ■, trồng mới ○ □ (vuông/tròn theo loại cột).
- Nhãn cột là ô bo góc hai tầng: số hiệu cột / loại cột.
- Khoảng cột ghi "29m" dọc theo dây.
- Ghi chú dây theo đoạn: "Từ 3.6-:-3.18" / "VX-4x120" có mũi tên chỉ vào dây.
- Ô "Ghi Chú" ở góc dưới trái khung (trung áp) hoặc sát bên trái khung tên (hạ áp).
- Khung tên là của ĐƠN VỊ THIẾT KẾ: tên công ty, hạng mục, công trình, tên bản vẽ,
  4 chức danh, giai đoạn – năm – tỷ lệ – ký hiệu bản vẽ.
"""
from __future__ import annotations

import math

from ezdxf.enums import TextEntityAlignment as CL

from .chung import (QuyCach, chia_dong, doan_cat_hcn, goc_doc_duoc, hcn_giao, hinh_bo_goc, hop_xoay,
                    la_cot_vuong, nhom_dien_ap, rong_chu, vi_tri_hop)

DAY_MOI = ("DZ_DAY_CAI_TAO_XDM", "DZ_NET_DUT_TN", 0.30, 1)


class ThaiNguyen(QuyCach):
    ten = "Thái Nguyên"
    LE = (15.0, 10.0, 10.0, 7.0)
    KICH_THUOC_COT = 2.2
    NET_COT_MOI = 0.25

    CHU = {
        "nhan_cot": ("VN_ARIAL", 1.45),          # trong ô nhãn: "3.14" / "LT10"
        "khoang_cot": ("VN_ARIAL", 1.45),        # "29m"
        "ghi_chu_day": ("VN_ARIAL", 1.9),        # "Từ 3.6-:-3.18" / "VX-4x120"
        "gc_tieu_de": ("VN_ARIAL", 2.2),         # "Ghi Chú :"
        "gc_dong": ("VN_ARIAL", 1.45),
        "kt_cong_ty": ("VN_ARIAL_DAM", 2.6),
        "kt_hang_muc": ("VN_ARIAL_DAM", 2.5),
        "kt_cong_trinh": ("VN_ARIAL", 1.8),
        "kt_ten_ban_ve": ("VN_ARIAL", 2.8),
        "kt_chuc_danh": ("VN_ARIAL", 2.8),
        "kt_ho_ten": ("VN_ARIAL", 2.8),
        "kt_o_nho": ("VN_ARIAL", 2.8),           # giai đoạn, năm, "Tỷ lệ", 1/2000
        "kt_ky_hieu": ("VN_ARIAL", 2.2),
    }
    NET_DAY = {
        "Hiện có": ("DZ_DAY_HIEN_CO", "CONTINUOUS", 0.30, 7),
        "Sửa chữa": DAY_MOI,                     # cải tạo
        "Xây mới": DAY_MOI,
    }
    # Nét đứt đo trên mặt bằng mẫu: gạch 2,5 mm – hở 1,2 mm (in ra giấy)
    NET_DUT = [("DZ_NET_DUT_TN", [3.7, 2.5, -1.2], "Đường dây cải tạo, xây dựng mới _ _ _")]

    # ---- nhãn cột (mm) ----
    NHAN_RONG, NHAN_CAO, NHAN_BO = 7.3, 5.8, 1.0
    CACH_NHAN = 1.6               # từ mép ký hiệu cột tới mép ô nhãn
    CACH_CHU_KC = 0.7             # từ đường dây tới chữ khoảng cột

    # ---- khung tên (mm) ----
    RONG_KT, CAO_KT = 175.0, 58.5
    X_GIUA = 87.5                                  # ranh giới nửa trái / nửa phải
    RONG_LOGO = 15.5
    COT_TRAI = [24.0, 37.0, 26.5]                  # chức danh | họ tên | chữ ký
    COT_PHAI = [30.0, 16.0, 41.5]                  # giai đoạn/tỷ lệ | năm/giá trị | ký hiệu bản vẽ
    CAO_A, CAO_B, CAO_HANG = 13.5, 15.0, 7.5       # hàng công ty | hàng công trình | hàng chức danh
    SO_CHUC_DANH = 4
    CHUC_DANH_MAC_DINH = ["Giám đốc", "C.N.T.K", "C.T.T.K.Đ", "Kiểm tra"]

    # ---- ô ghi chú (mm) ----
    RONG_GC, CAO_GC = 62.0, 37.6

    # ================= ký hiệu =================
    def tao_block_ky_hieu(self, doc) -> None:
        r = self.KICH_THUOC_COT / 2
        c = 1.0                                   # nửa cạnh ký hiệu vuông
        lw = int(self.NET_COT_MOI * 100)
        vuong = [(-c, -c), (c, -c), (c, c), (-c, c)]

        b = doc.blocks.new("DZ_TN_COT_TRON_CU")
        b.add_circle((0, 0), r)
        b.add_hatch(color=256).paths.add_edge_path().add_arc((0, 0), r, 0, 360)
        b = doc.blocks.new("DZ_TN_COT_VUONG_CU")
        b.add_lwpolyline(vuong, close=True)
        b.add_hatch(color=256).paths.add_polyline_path(vuong, is_closed=True)
        doc.blocks.new("DZ_TN_COT_TRON_MOI").add_circle((0, 0), r, dxfattribs={"lineweight": lw})
        doc.blocks.new("DZ_TN_COT_VUONG_MOI").add_lwpolyline(vuong, close=True,
                                                             dxfattribs={"lineweight": lw})
        # Trạm biến áp (cho chú giải; vẽ TBA trên tuyến thuộc giai đoạn trạm)
        for ten, dac in (("DZ_TN_TBA_CU", True), ("DZ_TN_TBA_MOI", False)):
            b = doc.blocks.new(ten)
            w, h, rc = 2.6, 1.9, 0.9             # nửa rộng, nửa cao hộp; bán kính 2 cột trạm
            b.add_lwpolyline([(-w, -h), (w, -h), (w, h), (-w, h)], close=True,
                             dxfattribs={"lineweight": lw})
            tam_giac = [(-w, -h), (w, -h), (0, h)]
            b.add_lwpolyline(tam_giac, close=True, dxfattribs={"lineweight": lw})
            for cx in (-w - rc, w + rc):
                b.add_circle((cx, 0), rc, dxfattribs={"lineweight": lw})
                if dac:
                    b.add_hatch(color=256).paths.add_edge_path().add_arc((cx, 0), rc, 0, 360)
            if dac:
                b.add_hatch(color=256).paths.add_polyline_path(tam_giac, is_closed=True)

    def ten_block_cot(self, cot) -> str:
        hinh = "VUONG" if la_cot_vuong(cot.loai_cot) else "TRON"
        tt = "CU" if cot.trang_thai == "Hiện có" else "MOI"     # tận dụng / trồng mới
        return f"DZ_TN_COT_{hinh}_{tt}"

    def kieu_cot(self, cot):
        return (la_cot_vuong(cot.loai_cot), cot.trang_thai == "Hiện có", False)

    # ================= tuyến =================
    def _kich_thuoc_nhan(self, cot) -> tuple[float, float]:
        h_chu = self.CHU["nhan_cot"][1]
        dai = max(rong_chu(cot.ten, h_chu), rong_chu(cot.loai_cot, h_chu))
        w = max(self.NHAN_RONG, dai + 1.6)
        return w, (self.NHAN_CAO if cot.loai_cot else self.NHAN_CAO / 2 + 0.3)

    def ve_nhan_cot(self, msp, cot, p, n, k: float, vat_can: list) -> None:
        """Ô bo góc hai tầng: số hiệu cột (trên) / loại cột (dưới)."""
        layer = "DZ_SO_HIEU_COT"
        w, h = self._kich_thuoc_nhan(cot)
        tam = vi_tri_hop(p, n, self.KICH_THUOC_COT / 2 + self.CACH_NHAN, w, h, k)
        x0, y0 = tam[0] - w / 2 * k, tam[1] - h / 2 * k
        x1, y1 = tam[0] + w / 2 * k, tam[1] + h / 2 * k
        vat_can.append((x0, y0, x1, y1))
        msp.add_lwpolyline(hinh_bo_goc(x0, y0, x1, y1, self.NHAN_BO * k), format="xyb", close=True,
                           dxfattribs={"layer": layer, "lineweight": self.LW_MANH})
        if cot.loai_cot:
            msp.add_line((x0, tam[1]), (x1, tam[1]),
                         dxfattribs={"layer": layer, "lineweight": self.LW_MANH})
            self.chu(msp, cot.ten, (tam[0], tam[1] + h / 4 * k), "nhan_cot", k, layer)
            self.chu(msp, cot.loai_cot, (tam[0], tam[1] - h / 4 * k), "nhan_cot", k, layer)
        else:
            self.chu(msp, cot.ten, tam, "nhan_cot", k, layer)

    def ve_khoang_cot(self, msp, L, a, b, n_trai, k: float, vat_can: list) -> None:
        """'29m' dọc theo dây, sát dây, cùng phía với nhãn cột."""
        h = self.CHU["khoang_cot"][1]
        s = f"{L:.0f}m"
        goc = goc_doc_duoc(math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])))
        d = (self.CACH_CHU_KC + h / 2) * k
        mid = ((a[0] + b[0]) / 2 + n_trai[0] * d, (a[1] + b[1]) / 2 + n_trai[1] * d)
        vat_can.append(hop_xoay(mid, rong_chu(s, h) * k, h * k, goc))
        self.chu(msp, s, mid, "khoang_cot", k, "DZ_KHOANG_COT", rot=goc)

    def _dat_ghi_chu_day(self, pts, cac_khoang, rong, k, vat_can):
        """Chọn chỗ đặt ghi chú dây không đè lên dây, nhãn cột, chữ khoảng cột, ghi chú khác.
        Thử lần lượt: khoảng cột gần giữa đoạn trước; bên phải rồi bên trái tuyến; 3 vị trí mũi tên;
        chữ kéo ngang về hai phía. Trả về (mũi, khuỷu, cuối, hình bao) ít va chạm nhất."""
        h = self.CHU["ghi_chu_day"][1]
        nua_cao = (h + 1.3) * k
        day_tuyen = list(zip(pts, pts[1:]))
        tot = None
        for s_i in cac_khoang:
            a, b = pts[s_i - 1], pts[s_i]
            L = math.dist(a, b)
            if L < 1e-9:
                continue
            ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
            for t in (0.3, 0.6, 0.45):
                mui = (a[0] + ux * L * t, a[1] + uy * L * t)
                for ben in (1.0, -1.0):                          # phải / trái tuyến
                    nx, ny = uy * ben, -ux * ben
                    uu_tien = (1.0 if nx > 0 else -1.0) if abs(nx) > 0.15 else 1.0
                    for sx in (uu_tien, -uu_tien):
                        khuyu = (mui[0] + (nx * 9 + sx * 3) * k, mui[1] + ny * 9 * k)
                        cuoi = (khuyu[0] + sx * rong * k, khuyu[1])
                        bao = (min(khuyu[0], cuoi[0]) - 0.5 * k, khuyu[1] - nua_cao,
                               max(khuyu[0], cuoi[0]) + 0.5 * k, khuyu[1] + nua_cao)
                        va = sum(hcn_giao(bao, r) for r in vat_can)
                        va += sum(doan_cat_hcn(p, q, bao) for p, q in day_tuyen)
                        va += sum(doan_cat_hcn(mui, khuyu, r) for r in vat_can)
                        if va == 0:
                            return mui, khuyu, cuoi, bao
                        if tot is None or va < tot[0]:
                            tot = (va, mui, khuyu, cuoi, bao)
        return tot[1:] if tot else None

    def ve_ghi_chu_day(self, msp, tuyen, pts, k: float, day_mac_dinh: str, vat_can: list) -> None:
        """Mỗi đoạn liên tiếp cùng loại dây: mũi tên chỉ vào dây + 'Từ a-:-b' / loại dây."""
        layer = "DZ_GHI_CHU_DAY"
        cot = tuyen.cot
        # loai[i] = dây của khoảng cột (i-1 -> i); gom các khoảng liên tiếp cùng loại dây
        loai = [None] + [(c.day or day_mac_dinh) for c in cot[1:]]
        nhom, i = [], 1
        while i < len(cot):
            j = i
            while j + 1 < len(cot) and loai[j + 1] == loai[i]:
                j += 1
            if loai[i]:
                nhom.append((i - 1, j, loai[i]))                 # từ cột i-1 đến cột j
            i = j + 1
        h = self.CHU["ghi_chu_day"][1]
        for ia, ib, day in nhom:
            dong1, dong2 = f"Từ {cot[ia].ten}-:-{cot[ib].ten}", day
            rong = max(rong_chu(dong1, h), rong_chu(dong2, h)) + 2
            giua_doan = (ia + 1 + ib) / 2
            cac_khoang = sorted(range(ia + 1, ib + 1), key=lambda s_i: abs(s_i - giua_doan))
            cho = self._dat_ghi_chu_day(pts, cac_khoang, rong, k, vat_can)
            if cho is None:
                continue
            mui, khuyu, cuoi, bao = cho
            vat_can.append(bao)
            msp.add_lwpolyline([mui, khuyu, cuoi], dxfattribs={"layer": layer, "lineweight": self.LW_MANH})
            # đầu mũi tên đặc
            dx, dy = khuyu[0] - mui[0], khuyu[1] - mui[1]
            d = math.hypot(dx, dy)
            dx, dy = dx / d, dy / d
            dai, nua = 2.4 * k, 0.45 * k
            goc_mt = (mui[0] + dx * dai, mui[1] + dy * dai)
            msp.add_solid([mui, (goc_mt[0] - dy * nua, goc_mt[1] + dx * nua),
                           (goc_mt[0] + dy * nua, goc_mt[1] - dx * nua)], dxfattribs={"layer": layer})
            giua = ((khuyu[0] + cuoi[0]) / 2, khuyu[1])
            self.chu(msp, dong1, (giua[0], giua[1] + 0.7 * k), "ghi_chu_day", k, layer, CL.BOTTOM_CENTER)
            self.chu(msp, dong2, (giua[0], giua[1] - 0.7 * k), "ghi_chu_day", k, layer, CL.TOP_CENTER)

    # ================= khung tên & ghi chú =================
    def _gc_sat_khung_ten(self, du_an) -> bool:
        """Hạ áp: ô ghi chú sát bên trái khung tên; trung áp: góc dưới trái khung."""
        return nhom_dien_ap(du_an.thong_tin.cap_dien_ap) == "HẠ ÁP"

    def cac_vung_tuyen(self, du_an):
        x0, y0, x1, y1 = self.vung_ve()
        tren = (x0 + 5, y0 + self.CAO_KT + 5, x1 - 5, y1 - 5)                 # trên dải khung tên
        if self._gc_sat_khung_ten(du_an):
            trai = (x0 + 5, y0 + 5, x1 - self.RONG_KT - self.RONG_GC - 5, y1 - 5)
        else:
            trai = (x0 + 5, y0 + self.CAO_GC + 5, x1 - self.RONG_KT - 5, y1 - 5)
        return [tren, trai]

    def _block_khung_ten(self, doc, hai_dong_cong_ty: bool) -> str:
        """Gốc = góc dưới phải. hai_dong_cong_ty: có dòng đơn vị cấp trên hay không."""
        ten = "KHUNG_TEN_TN_A3"
        if ten in doc.blocks:
            return ten
        b = doc.blocks.new(ten)
        W, H = self.RONG_KT, self.CAO_KT
        x0, xg = -W, -W + self.X_GIUA
        y_a = H - self.CAO_A                        # đáy hàng công ty / hạng mục
        y_b = y_a - self.CAO_B                      # đáy hàng công trình
        ys = [y_b - i * self.CAO_HANG for i in range(self.SO_CHUC_DANH + 1)]   # ys[-1] = 0

        def ln(p, q):
            b.add_line(p, q, dxfattribs={"lineweight": self.LW_MANH, "layer": "0"})

        b.add_lwpolyline([(x0, 0), (0, 0), (0, H), (x0, H)], close=True,
                         dxfattribs={"lineweight": self.LW_KHUNG, "layer": "0"})
        ln((xg, 0), (xg, H))
        ln((x0, y_a), (0, y_a))
        # nửa trái: logo | công ty ; công trình ; chức danh | họ tên | chữ ký
        ln((x0 + self.RONG_LOGO, y_a), (x0 + self.RONG_LOGO, H))
        ln((x0, y_b), (xg, y_b))
        for y in ys[1:-1]:
            ln((x0, y), (xg, y))
        x_ht = x0 + self.COT_TRAI[0]
        x_ck = x_ht + self.COT_TRAI[1]
        ln((x_ht, 0), (x_ht, y_b))
        ln((x_ck, 0), (x_ck, y_b))
        # nửa phải: hạng mục ; tên bản vẽ ; giai đoạn | năm | ký hiệu ; tỷ lệ | giá trị
        y_tbv = ys[2]                               # tên bản vẽ tới hết hàng chức danh thứ 2
        x_p1 = xg + self.COT_PHAI[0]
        x_p2 = x_p1 + self.COT_PHAI[1]
        ln((xg, y_tbv), (0, y_tbv))
        ln((xg, ys[3]), (x_p2, ys[3]))
        ln((x_p1, 0), (x_p1, y_tbv))
        ln((x_p2, 0), (x_p2, y_tbv))

        # --- chữ ---
        xm_ct = (x0 + self.RONG_LOGO + xg) / 2
        if hai_dong_cong_ty:
            self.attdef(b, "DON_VI_CAP_TREN", (xm_ct, y_a + self.CAO_A * 0.70), "kt_cong_ty",
                        CL.MIDDLE_CENTER, nhac="Đơn vị cấp trên", he_so_rong=0.8)
            self.attdef(b, "DON_VI", (xm_ct, y_a + self.CAO_A * 0.30), "kt_cong_ty",
                        CL.MIDDLE_CENTER, nhac="Đơn vị thiết kế", he_so_rong=0.8)
        else:
            self.attdef(b, "DON_VI", (xm_ct, y_a + self.CAO_A * 0.50), "kt_cong_ty",
                        CL.MIDDLE_CENTER, nhac="Đơn vị thiết kế", he_so_rong=0.8)
        self.attdef(b, "HANG_MUC", ((xg + 0) / 2, y_a + self.CAO_A / 2), "kt_hang_muc",
                    CL.MIDDLE_CENTER, nhac="Hạng mục (vd PHẦN ĐƯỜNG DÂY TRUNG ÁP)")
        xm_trai = (x0 + xg) / 2
        for j in range(3):
            self.attdef(b, f"CONG_TRINH_{j + 1}", (xm_trai, y_b + self.CAO_B * (0.78 - j * 0.28)),
                        "kt_cong_trinh", CL.MIDDLE_CENTER, nhac=f"Công trình (dòng {j + 1})")
        for i in range(self.SO_CHUC_DANH):
            yc = (ys[i] + ys[i + 1]) / 2
            self.attdef(b, f"CHUC_DANH_{i + 1}", (x0 + 1.0, yc), "kt_chuc_danh",
                        nhac=f"Chức danh {i + 1}", he_so_rong=0.9)
            self.attdef(b, f"HO_TEN_{i + 1}", (x_ht + 1.0, yc), "kt_ho_ten",
                        nhac=f"Họ tên {i + 1}", he_so_rong=0.9)
        xm_phai = xg / 2
        for j in range(3):
            yy = y_a - (j + 0.5) * (y_a - y_tbv) / 3
            self.attdef(b, f"TEN_BAN_VE_{j + 1}", (xm_phai, yy), "kt_ten_ban_ve", CL.MIDDLE_CENTER,
                        nhac=f"Tên bản vẽ (dòng {j + 1})")
        y_r1, y_r2 = (ys[2] + ys[3]) / 2, (ys[3] + ys[4]) / 2
        self.attdef(b, "GIAI_DOAN", ((xg + x_p1) / 2, y_r1), "kt_o_nho", CL.MIDDLE_CENTER,
                    nhac="Giai đoạn (vd B.C.K.T.K.T)", he_so_rong=0.85)
        self.attdef(b, "NAM", ((x_p1 + x_p2) / 2, y_r1), "kt_o_nho", CL.MIDDLE_CENTER, nhac="Năm")
        self.chu(b, "Tỷ lệ", ((xg + x_p1) / 2, y_r2), "kt_o_nho")
        self.attdef(b, "TY_LE", ((x_p1 + x_p2) / 2, y_r2), "kt_o_nho", CL.MIDDLE_CENTER,
                    nhac="Tỷ lệ", he_so_rong=0.85)
        self.attdef(b, "KY_HIEU", ((x_p2 + 0) / 2, ys[3]), "kt_ky_hieu", CL.MIDDLE_CENTER,
                    nhac="Ký hiệu bản vẽ", he_so_rong=0.85)
        return ten

    def _block_ghi_chu(self, doc, du_an) -> str:
        """Ô 'Ghi Chú' theo bản mẫu. Gốc = góc dưới trái."""
        ten = "KHUNG_GHI_CHU_TN_A3"
        if ten in doc.blocks:
            return ten
        b = doc.blocks.new(ten)
        W, H = self.RONG_GC, self.CAO_GC
        b.add_lwpolyline([(0, 0), (W, 0), (W, H), (0, H)], close=True,
                         dxfattribs={"lineweight": self.LW_MANH, "layer": "0"})
        self.chu(b, "Ghi Chú :", (4.6, H - 4.0), "gc_tieu_de", align=CL.MIDDLE_LEFT)
        rong = rong_chu("Ghi Chú", self.CHU["gc_tieu_de"][1])
        b.add_line((4.6, H - 5.6), (4.6 + rong, H - 5.6), dxfattribs={"layer": "0", "lineweight": 13})

        nhom = nhom_dien_ap(du_an.thong_tin.cap_dien_ap)
        if nhom == "HẠ ÁP":
            day_cu, day_moi = "ĐƯỜNG DÂY HIỆN CÓ", "ĐƯỜNG DÂY CẢI TẠO, XÂY DỰNG MỚI"
        else:
            ten_nhom = f" {nhom}" if nhom else ""
            day_cu = f"ĐƯỜNG DÂY{ten_nhom} HIỆN CÓ"
            day_moi = f"ĐƯỜNG DÂY{ten_nhom} XÂY DỰNG MỚI"
        x_kh, x_chu = 10.4, 23.0                    # tâm cột ký hiệu, mép trái cột chữ
        y = [H - 10.5, H - 17.5, H - 22.2, H - 27.7, H - 33.2]

        def dong(i, text):                          # chữ hẹp như bản mẫu để vừa ô 62 mm
            self.chu(b, text, (x_chu, y[i]), "gc_dong", align=CL.MIDDLE_LEFT, he_so_rong=0.8)

        b.add_blockref("DZ_TN_TBA_CU", (x_kh, y[0]), dxfattribs={"layer": "0"})
        dong(0, "TBA HIỆN CÓ")
        b.add_blockref("DZ_TN_TBA_MOI", (x_kh, y[1]), dxfattribs={"layer": "0"})
        dong(1, "TBA XÂY DỰNG MỚI")
        for blk, x in (("DZ_TN_COT_TRON_CU", 4.6), ("DZ_TN_COT_VUONG_CU", 8.6),
                       ("DZ_TN_COT_TRON_MOI", 14.0), ("DZ_TN_COT_VUONG_MOI", 16.9)):
            b.add_blockref(blk, (x, y[2]), dxfattribs={"layer": "0", "xscale": 0.8, "yscale": 0.8})
        b.add_line((10.4, y[2] - 1.5), (12.4, y[2] + 1.5), dxfattribs={"layer": "0", "lineweight": 13})
        dong(2, "CỘT BÊ TÔNG TẬN DỤNG / TRỒNG MỚI")
        for i, (tt, text) in ((3, ("Hiện có", day_cu)), (4, ("Xây mới", day_moi))):
            _, lt, lw, _ = self.NET_DAY[tt]
            b.add_line((3.0, y[i]), (17.2, y[i]), dxfattribs={
                "layer": "0", "linetype": lt, "ltscale": 0.6, "lineweight": int(round(lw * 100))})
            dong(i, text)
        return ten

    def ten_mat_bang(self, du_an) -> str:
        nhom = nhom_dien_ap(du_an.thong_tin.cap_dien_ap)
        return f"MẶT BẰNG ĐƯỜNG DÂY {nhom}" if nhom else "MẶT BẰNG TUYẾN ĐƯỜNG DÂY"

    def gia_tri_khung_ten(self, du_an, ty_le: int, cong_ty: dict, to=None) -> dict[str, str]:
        """Giá trị điền vào thuộc tính. Ô không có số liệu -> để trống.
        to: tờ của bộ hồ sơ – tên bản vẽ, ký hiệu, tỷ lệ lấy theo tờ."""
        tt = du_an.thong_tin
        nhom = nhom_dien_ap(tt.cap_dien_ap)
        gt = {
            "DON_VI_CAP_TREN": tt.don_vi_cap_tren or cong_ty.get("don_vi_cap_tren", ""),
            "DON_VI": tt.don_vi_thiet_ke or cong_ty.get("ten_cong_ty", ""),
            "HANG_MUC": tt.hang_muc or (f"PHẦN ĐƯỜNG DÂY {nhom}" if nhom else ""),
            "GIAI_DOAN": tt.giai_doan,
            "NAM": tt.thoi_gian,
            "TY_LE": to.ty_le if to else f"1/{ty_le}",
            "KY_HIEU": to.ky_hieu if to else tt.so_ban_ve,
        }
        for i, s in enumerate(chia_dong(tt.ten_cong_trinh.upper(), 3, 52, can_giua=True), start=1):
            gt[f"CONG_TRINH_{i}"] = s
        ten_bv = to.ten if to else (tt.ten_ban_ve or self.ten_mat_bang(du_an))
        for i, s in enumerate(chia_dong(ten_bv.upper(), 3, 30, can_giua=True), start=1):
            gt[f"TEN_BAN_VE_{i}"] = s
        chuc_danh = cong_ty.get("chuc_danh") or self.CHUC_DANH_MAC_DINH
        ho_ten = cong_ty.get("ho_ten") or []
        for i in range(self.SO_CHUC_DANH):
            gt[f"CHUC_DANH_{i + 1}"] = chuc_danh[i] if i < len(chuc_danh) else ""
            gt[f"HO_TEN_{i + 1}"] = ho_ten[i] if i < len(ho_ten) else ""
        return {k: ("" if v is None else str(v)) for k, v in gt.items()}

    def ve_khung(self, doc, lay, du_an, ty_le: int, cong_ty: dict, to=None) -> None:
        gt = self.gia_tri_khung_ten(du_an, ty_le, cong_ty, to)
        blk_kt = self._block_khung_ten(doc, hai_dong_cong_ty=bool(gt["DON_VI_CAP_TREN"]))
        x0, y0, x1, _ = self.vung_ve()
        ref = lay.add_blockref(blk_kt, (x1, y0), dxfattribs={"layer": "KHUNG_TEN"})
        ref.add_auto_attribs(gt)
        nua = self.X_GIUA - 4
        self.ep_vua_o(ref, {                       # chữ dài hơn ô thì thu hẹp cho vừa (mm)
            "DON_VI_CAP_TREN": self.X_GIUA - self.RONG_LOGO - 3, "DON_VI": self.X_GIUA - self.RONG_LOGO - 3,
            "HANG_MUC": nua, "CONG_TRINH": nua, "TEN_BAN_VE": nua,
            "CHUC_DANH": self.COT_TRAI[0] - 2, "HO_TEN": self.COT_TRAI[1] - 2,
            "GIAI_DOAN": self.COT_PHAI[0] - 2, "NAM": self.COT_PHAI[1] - 1.5,
            "TY_LE": self.COT_PHAI[1] - 1.5, "KY_HIEU": self.COT_PHAI[2] - 2})
        if to is None or to.chu_giai:              # ô ghi chú ký hiệu chỉ có ở tờ mặt bằng
            blk_gc = self._block_ghi_chu(doc, du_an)
            x_gc = x1 - self.RONG_KT - self.RONG_GC if self._gc_sat_khung_ten(du_an) else x0
            lay.add_blockref(blk_gc, (x_gc, y0), dxfattribs={"layer": "KHUNG_TEN"})
