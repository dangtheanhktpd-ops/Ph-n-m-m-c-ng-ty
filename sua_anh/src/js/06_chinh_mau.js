'use strict';
/* =====================================================================
 * Chỉnh màu (sáng, tương phản, làm trắng nền giấy, làm nét...) và
 * TÁCH NỀN NHANH: tách dấu / chữ ký khỏi nền giấy thành nền trong suốt.
 * ===================================================================== */

/* ---------- Xem thử trên lớp đang chọn ---------- */
var xem = null;
function moXemThu(L) {
  var c = L.canvas, w = c.width, hh = c.height;
  xem = { L: L, tam: mkCanvas(w, hh), mk: null, ngoai: null };
  if (S.sel) {
    xem.mk = matNaTrenLop(L, { x: 0, y: 0, w: w, h: hh });
    xem.ngoai = cloneCanvas(c);
    var x = xem.ngoai.getContext('2d');
    x.globalCompositeOperation = 'destination-out'; x.drawImage(xem.mk, 0, 0);
  }
  L._preview = xem.tam;
  A.dangXemThu = true;
}
/* buoc(ctx, nguon): vẽ ảnh đã xử lý của cả lớp vào ctx */
function veXemThu(buoc) {
  if (!xem) return;
  var c = xem.tam, x = c.getContext('2d');
  x.save();
  x.setTransform(1, 0, 0, 1, 0, 0); x.globalCompositeOperation = 'source-over'; x.filter = 'none';
  x.clearRect(0, 0, c.width, c.height);
  buoc(x, xem.L.canvas);
  x.restore();
  if (xem.mk) {
    x.save();
    x.globalCompositeOperation = 'destination-in'; x.drawImage(xem.mk, 0, 0);
    x.globalCompositeOperation = 'lighter'; x.drawImage(xem.ngoai, 0, 0);
    x.restore();
  }
  A.render();
}
function dongXemThu(apDung, ten) {
  if (!xem) return;
  var L = xem.L, tam = xem.tam;
  delete L._preview; A.dangXemThu = false;
  if (apDung) {
    group(ten, function () {
      rasterizeIfText(L);
      var r = S.sel ? khungChonTrenLop(L) : { x: 0, y: 0, w: L.canvas.width, h: L.canvas.height };
      pixelEdit(L, ten, function (ctx) {
        ctx.clearRect(r.x, r.y, r.w, r.h);
        ctx.drawImage(tam, r.x, r.y, r.w, r.h, r.x, r.y, r.w, r.h);
      }, r);
    });
  }
  xem = null;
  A.capNhat();
}
function locBoLoc(chuoi) { return function (x, nguon) { x.filter = chuoi; x.drawImage(nguon, 0, 0); }; }

/* Bộ lọc "điểm đen / điểm trắng": out = (c - den) / (trang - den) */
function locMucSang(den, trang, xam) {
  var b = den / 255, w = Math.max(b + 0.02, trang / 255), k = 1 / (w - b), k2 = 1 + 2 * b * k, m = k / k2;
  return (xam ? 'grayscale(1) ' : '') + 'brightness(' + m.toFixed(4) + ') contrast(' + k2.toFixed(4) + ')';
}
/* Đoán điểm đen/trắng của trang giấy scan: nền giấy là phần sáng chiếm đa số */
function doanMucSang(c) {
  var k = Math.min(1, 400 / Math.max(c.width, c.height)), t = mkCanvas(c.width * k, c.height * k), x = t.getContext('2d');
  x.drawImage(c, 0, 0, t.width, t.height);
  var d = x.getImageData(0, 0, t.width, t.height).data, hist = new Uint32Array(256), n = 0, i;
  for (i = 0; i < d.length; i += 4) if (d[i + 3] > 128) { hist[Math.round(d[i] * .299 + d[i + 1] * .587 + d[i + 2] * .114)]++; n++; }
  if (!n) return { den: 0, trang: 255 };
  function phanVi(q) { var s = 0, j; for (j = 0; j < 256; j++) { s += hist[j]; if (s >= n * q) return j; } return 255; }
  return { den: clamp(phanVi(0.01) + 12, 0, 110), trang: clamp(phanVi(0.5) - 10, 140, 255) };
}
/* Làm nét kiểu "unsharp mask": ảnh + mức * (ảnh - ảnh mờ) */
function lamNet(x, nguon, muc, banKinh) {
  var w = nguon.width, hh = nguon.height, mo = mkCanvas(w, hh), mc = mo.getContext('2d');
  mc.filter = 'blur(' + banKinh + 'px)'; mc.drawImage(nguon, 0, 0);
  var a = nguon.getContext('2d').getImageData(0, 0, w, hh), b = mc.getImageData(0, 0, w, hh).data, d = a.data, i, n = d.length;
  for (i = 0; i < n; i += 4) {
    d[i] += muc * (d[i] - b[i]); d[i + 1] += muc * (d[i + 1] - b[i + 1]); d[i + 2] += muc * (d[i + 2] - b[i + 2]);
  }
  x.putImageData(a, 0, 0);
}

var CHINH_MAU = {
  sang: {
    ten: 'Sáng / Tương phản',
    truot: [['Độ sáng', -100, 100, 0], ['Tương phản', -100, 100, 0]],
    buoc: function (v) { return locBoLoc('brightness(' + (1 + v[0] / 100) + ') contrast(' + (1 + v[1] / 100) + ')'); },
  },
  mau: {
    ten: 'Màu sắc',
    truot: [['Độ rực màu', -100, 100, 0], ['Xoay tông màu', -180, 180, 0]],
    buoc: function (v) { return locBoLoc('hue-rotate(' + v[1] + 'deg) saturate(' + (1 + v[0] / 100) + ')'); },
  },
  giay: {
    ten: 'Làm trắng nền giấy, đậm chữ',
    truot: [['Điểm trắng (nền giấy)', 130, 255, 225], ['Điểm đen (nét chữ)', 0, 120, 30]],
    tuDong: true, xam: true,
    buoc: function (v, o) { return locBoLoc(locMucSang(v[1], v[0], o.xam)); },
  },
  mo: {
    ten: 'Làm mờ',
    truot: [['Mức mờ', 0, 30, 4]],
    buoc: function (v) { return locBoLoc('blur(' + v[0] + 'px)'); },
  },
  net: {
    ten: 'Làm nét',
    truot: [['Mức làm nét', 0, 300, 80], ['Bán kính', 1, 6, 2]],
    buoc: function (v) { return function (x, nguon) { lamNet(x, nguon, v[0] / 100, v[1]); }; },
  },
};

A.moChinhMau = function (kieu) {
  var L = activeLayer(), cau = CHINH_MAU[kieu];
  if (!L) return A.toast('Mở một ảnh hoặc PDF trước.');
  if (!L.visible) return A.toast('Lớp đang chọn đang bị ẩn.');
  moXemThu(L);
  var o = { xam: false }, cho = 0;
  var ds = cau.truot.map(function (t) { return A.truot(t[0], t[1], t[2], t[3], 1, ve); });
  function gia() { return ds.map(function (t) { return t.gia(); }); }
  function ve() {
    cancelAnimationFrame(cho);
    cho = requestAnimationFrame(function () { try { veXemThu(cau.buoc(gia(), o)); } catch (e) { A.loi(e); } });
  }
  var than = [h('p', { class: 'ghi-chu', text: S.sel ? 'Chỉ áp dụng trong vùng đang chọn, trên lớp "' + L.name + '".' : 'Áp dụng cho cả lớp "' + L.name + '".' })].concat(ds);
  if (cau.xam) than.push(h('label', { class: 'hang' }, h('input', { type: 'checkbox', onchange: function (e) { o.xam = e.target.checked; ve(); } }), 'Chuyển thành đen trắng'));
  if (cau.tuDong) {
    than.push(h('div', { class: 'nut-day' }, h('button', {
      text: 'Tự động', onclick: function () { var m = doanMucSang(L.canvas); ds[0].dat(m.trang); ds[1].dat(m.den); ve(); },
    })));
  }
  A.hopThoai({
    tieuDe: cau.ten, than: than, benCanh: true,
    nut: [
      { ten: 'Hủy', huy: true, lam: function () { dongXemThu(false); } },
      { ten: 'Áp dụng', chinh: true, lam: function () { cancelAnimationFrame(cho); veXemThu(cau.buoc(gia(), o)); dongXemThu(true, cau.ten); } },
    ],
  });
  ve();
};
/* Chỉnh ngay không cần hộp thoại */
A.chinhNgay = function (ten, chuoi) {
  var L = activeLayer(); if (!L) return;
  moXemThu(L); veXemThu(locBoLoc(chuoi)); dongXemThu(true, ten);
};

/* =====================================================================
 * Tách mực khỏi nền giấy
 * ===================================================================== */
/* Ước lượng màu giấy: trung bình của 25% điểm sáng nhất */
function uocGiay(d) {
  var n = d.length / 4, buoc = Math.max(1, Math.floor(n / 150000)) * 4, i, l;
  var dem = new Uint32Array(256), sr = new Float64Array(256), sg = new Float64Array(256), sb = new Float64Array(256), tong = 0;
  for (i = 0; i < d.length; i += buoc) {
    if (d[i + 3] < 128) continue;
    l = Math.round(d[i] * .299 + d[i + 1] * .587 + d[i + 2] * .114);
    dem[l]++; sr[l] += d[i]; sg[l] += d[i + 1]; sb[l] += d[i + 2]; tong++;
  }
  if (!tong) return [255, 255, 255];
  var c = 0, r = 0, g = 0, b = 0;
  for (l = 255; l >= 0 && c < tong * 0.25; l--) { c += dem[l]; r += sr[l]; g += sg[l]; b += sb[l]; }
  return [Math.max(1, r / c), Math.max(1, g / c), Math.max(1, b / c)];
}
/* Đoán loại mực trong vùng: 'do' (dấu đỏ), 'xanh' (bút bi xanh), 'mau' (có cả hai) hay 'trang' (mực tối, chỉ cần xóa nền giấy) */
function doanKieuMuc(d) {
  var n = d.length / 4, buoc = Math.max(1, Math.floor(n / 150000)) * 4, i, tong = 0, nDo = 0, nXanh = 0, r, g, b;
  for (i = 0; i < d.length; i += buoc) {
    if (d[i + 3] < 128) continue;
    tong++; r = d[i]; g = d[i + 1]; b = d[i + 2];
    if (r - Math.max(g, b) > 50) nDo++;
    else if (b - Math.max(r, g) > 30) nXanh++;
  }
  var lon = Math.max(nDo, nXanh), nho = Math.min(nDo, nXanh);
  if (!tong || lon / tong < 0.002) return 'trang';
  if (nho / tong > 0.001 && nho > lon * 0.2) return 'mau';     // có đáng kể cả mực đỏ lẫn mực xanh
  return nDo >= nXanh ? 'do' : 'xanh';
}
/* Bỏ vết mờ lẻ: điểm mực nhạt chỉ được giữ khi nằm sát (2 điểm ảnh) một điểm mực đậm.
 * Nhờ vậy mép nét vẫn mịn, còn vệt ố, đường kẻ mờ, bụi của bản scan thì mất. */
var _al = null, _manh = null, _tam = null;
function locVetMo(al, w, hh) {
  var n = w * hh, m = _manh, t = _tam, R = 2, x, y, p, k, k0, k1, v, r0;
  for (p = 0; p < n; p++) m[p] = al[p] >= 0.5 ? 1 : 0;
  for (y = 0; y < hh; y++) {
    r0 = y * w;
    for (x = 0; x < w; x++) {
      k0 = x - R < 0 ? 0 : x - R; k1 = x + R >= w ? w - 1 : x + R; v = 0;
      for (k = k0; k <= k1; k++) if (m[r0 + k]) { v = 1; break; }
      t[r0 + x] = v;
    }
  }
  for (y = 0; y < hh; y++) {
    k0 = y - R < 0 ? 0 : y - R; k1 = y + R >= hh ? hh - 1 : y + R;
    for (x = 0; x < w; x++) {
      v = 0;
      for (k = k0; k <= k1; k++) if (t[k * w + x]) { v = 1; break; }
      if (!v) al[y * w + x] = 0;
    }
  }
}
/* Chỗ chữ ký đè lên dấu, hai màu mực chồng nhau thành điểm tối gần như đen. Điểm tối nào nằm lọt giữa
 * mực màu đậm (có mực ở cả hai phía đối nhau) thì giữ lại, để nét không bị khuyết lỗ chỗ. */
function lapDiemToi(al, s, w, hh) {
  var m = _manh, n = w * hh, x, y, p, i, dx, dy, v, tr, ph, tn, du;
  for (p = 0; p < n; p++) m[p] = al[p] >= 0.5 ? 1 : 0;
  for (y = 2; y < hh - 2; y++) for (x = 2; x < w - 2; x++) {
    p = y * w + x; if (m[p]) continue;
    i = p * 4; if (s[i + 3] < 8 || s[i] * 0.299 + s[i + 1] * 0.587 + s[i + 2] * 0.114 > 125) continue;
    tr = ph = tn = du = 0;
    for (dy = -2; dy <= 2; dy++) for (dx = -2; dx <= 2; dx++) {
      v = m[p + dy * w + dx]; if (!v) continue;
      if (dx < 0) tr++; else if (dx > 0) ph++;
      if (dy < 0) tn++; else if (dy > 0) du++;
    }
    if ((tr >= 3 && ph >= 3) || (tn >= 3 && du >= 3)) al[p] = 1;
  }
}
/* goc: ImageData gốc; o: {kieu, nhay 0..100, dam %, sach, dongNhat, mau:[r,g,b]}; P: màu giấy; out: ImageData kết quả;
 * raw (tùy chọn): Uint8Array nhận mức mực 0..255 của từng điểm. Trả về màu mực trung bình.
 * Mức mực tính trên màu đã "cân trắng" theo màu giấy, nên giấy ngả vàng vẫn tách được. */
function tachMuc(goc, o, P, out, raw) {
  var s = goc.data, d = out.data, w = goc.width, hh = goc.height, n = w * hh, i, p, r, g, b, a0, a, sat, ia, af, mx, mn;
  var Pr = P[0], Pg = P[1], Pb = P[2], wr = 255 / Pr, wg = 255 / Pg, wb = 255 / Pb;
  var k = o.nhay / 100, gain = o.dam / 100, t0, t1, kieu = o.kieu;
  if (kieu === 'do') { t1 = 0.55 - 0.5 * k; t0 = t1 * 0.2; }
  else if (kieu === 'xanh') { t1 = 0.33 - 0.3 * k; t0 = t1 * 0.2; }
  else if (kieu === 'mau') { t1 = 0.42 - 0.38 * k; t0 = t1 * 0.35; }
  else { t0 = 0.3 * (1 - k); t1 = 1; }
  if (!_al || _al.length < n) { _al = new Float32Array(n); _manh = new Uint8Array(n); _tam = new Uint8Array(n); }
  var al = _al, kd = 1 / (t1 - t0);
  // lượt 1: mức mực của từng điểm
  for (p = 0, i = 0; p < n; p++, i += 4) {
    if (s[i + 3] < 8) { al[p] = 0; continue; }
    r = s[i] * wr; g = s[i + 1] * wg; b = s[i + 2] * wb;
    if (r > 255) r = 255; if (g > 255) g = 255; if (b > 255) b = 255;
    mx = r > g ? (r > b ? r : b) : (g > b ? g : b); mn = r < g ? (r < b ? r : b) : (g < b ? g : b);
    if (kieu === 'do') sat = (r - (g > b ? g : b)) / 255;
    else if (kieu === 'xanh') sat = (b - (r > g ? r : g)) / 255;
    else if (kieu === 'mau') sat = (mx - mn) / 255 - 0.15 * (1 - mx / 255);     // trừ bớt ở điểm tối: mép chữ đen ám màu không bị giữ lại
    else sat = 1 - mn / 255;
    a = (sat - t0) * kd; al[p] = a < 0 ? 0 : a > 1 ? 1 : a;
  }
  if (kieu === 'mau') lapDiemToi(al, s, w, hh);
  if (o.sach) locVetMo(al, w, hh);
  // lượt 2: màu mực (gỡ phần màu giấy lẫn vào) và độ trong suốt
  var m = o.dongNhat ? o.mau : null, sR = 0, sG = 0, sB = 0, sA = 0, ur, ug, ub;
  for (p = 0, i = 0; p < n; p++, i += 4) {
    a = al[p];
    if (raw) raw[p] = a * 255;
    if (a <= 0) { d[i + 3] = 0; continue; }
    ia = 1 - a;
    ur = (s[i] - ia * Pr) / a; ug = (s[i + 1] - ia * Pg) / a; ub = (s[i + 2] - ia * Pb) / a;
    if (a > 0.7) { sR += ur < 0 ? 0 : ur; sG += ug < 0 ? 0 : ug; sB += ub < 0 ? 0 : ub; sA++; }
    if (m) { d[i] = m[0]; d[i + 1] = m[1]; d[i + 2] = m[2]; }
    else { d[i] = ur; d[i + 1] = ug; d[i + 2] = ub; }
    af = a * gain; d[i + 3] = (af > 1 ? 1 : af) * s[i + 3];
  }
  return sA ? [sR / sA, sG / sA, sB / sA] : null;
}
A.tachMuc = tachMuc; A.uocGiay = uocGiay; A.doanKieuMuc = doanKieuMuc;

/* Tách dấu / chữ ký trong vùng chọn (hoặc cả lớp) thành lớp mới nền trong suốt */
A.tachNhanh = function () {
  var p = curPage(), L = activeLayer();
  if (!p || !L) return A.toast('Mở ảnh hoặc file PDF có dấu, chữ ký trước.');
  if (!L.visible) return A.toast('Lớp đang chọn đang bị ẩn.');
  var selCu = S.sel, tamChon = false;
  if (!S.sel) { A.chonTatCa(); tamChon = true; }
  var b = Object.assign({}, S.sel.bbox), nguon = layVungChon(L);
  if (tamChon) S.sel = null;
  if (!alphaBBox(nguon)) { S.sel = selCu; A.capNhat(); return A.toast('Trong vùng chọn, lớp này không có gì để tách.'); }
  var goc = nguon.getContext('2d').getImageData(0, 0, b.w, b.h), out = new ImageData(b.w, b.h);
  var giay = uocGiay(goc.data);
  var o = { kieu: doanKieuMuc(goc.data), nhay: 50, dam: 100, sach: true, dongNhat: false, mau: [200, 30, 40] };

  // lớp tạm để xem thử (chưa ghi vào lịch sử)
  var N = mkLayer(mkCanvas(b.w, b.h), { name: 'Dấu / chữ ký' });
  N.cx = b.x + b.w / 2; N.cy = b.y + b.h / 2;
  p.layers.splice(p.layers.indexOf(L) + 1, 0, N);
  var activeCu = S.activeId;
  S.activeId = N.id; S.sel = null; A.xemRieng = N.id; A.dangXemThu = true;
  var nhinCu = { zoom: S.zoom, panX: S.panX, panY: S.panY };
  if (b.w * b.h < 0.6 * p.w * p.h) A.zoomVung(b, 440);
  var cho = 0, mauMuc = null;
  function tinh() {
    mauMuc = tachMuc(goc, o, giay, out, null);
    N.canvas.getContext('2d').putImageData(out, 0, 0);
    A.render();
  }
  function ve() { cancelAnimationFrame(cho); cho = requestAnimationFrame(tinh); }
  function bo() {
    cancelAnimationFrame(cho);
    var i = p.layers.indexOf(N); if (i >= 0) p.layers.splice(i, 1);
    A.xemRieng = null; A.dangXemThu = false;
  }

  var coTheXoaGoc = isIdentity(L) && L.kind !== 'text';
  var oKieu = h('select', { onchange: function () { o.kieu = oKieu.value; ve(); } },
    h('option', { value: 'do', text: 'Chỉ dấu đỏ' }),
    h('option', { value: 'xanh', text: 'Chỉ mực xanh (chữ ký bút bi)' }),
    h('option', { value: 'mau', text: 'Dấu + chữ ký (mọi mực màu, bỏ chữ đen)' }),
    h('option', { value: 'trang', text: 'Mọi nét mực, kể cả đen (chỉ xóa nền giấy)' }));
  oKieu.value = o.kieu;
  var oMau = h('input', { type: 'color', value: '#c81e28', oninput: function () { o.mau = hexToRgb(oMau.value); if (o.dongNhat) ve(); } });
  var oDongNhat = h('input', {
    type: 'checkbox', onchange: function () {
      o.dongNhat = oDongNhat.checked;
      if (o.dongNhat && mauMuc) { oMau.value = rgbToHex(mauMuc[0], mauMuc[1], mauMuc[2]); o.mau = hexToRgb(oMau.value); }
      ve();
    },
  });
  var oSach = h('input', { type: 'checkbox', checked: true, onchange: function () { o.sach = oSach.checked; ve(); } });
  var oRieng = h('input', { type: 'checkbox', checked: true, onchange: function () { A.xemRieng = oRieng.checked ? N.id : null; A.render(); } });
  var oXoaGoc = h('input', { type: 'checkbox', disabled: !coTheXoaGoc });
  var oLuuKho = h('input', { type: 'checkbox', checked: true });
  var TEN = { do: 'Dấu', xanh: 'Chữ ký', mau: 'Dấu và chữ ký', trang: 'Hình tách nền' };
  var oTen = h('input', { type: 'text', value: TEN[o.kieu], style: 'flex:1' });
  oKieu.addEventListener('change', function () { if (/^(Dấu|Chữ ký|Dấu và chữ ký|Hình tách nền)$/.test(oTen.value)) oTen.value = TEN[o.kieu]; });
  var than = [
    h('p', { class: 'ghi-chu', text: selCu ? 'Tách phần mực trong vùng đang chọn.' : 'Chưa chọn vùng nên đang tách trên cả lớp. Muốn gọn hơn: Hủy, kéo chọn quanh dấu / chữ ký rồi bấm lại.' }),
    h('div', { class: 'hang' }, h('label', { text: 'Loại mực' }), oKieu),
    A.truot('Độ nhạy (kéo lên nếu nét bị mất)', 0, 100, o.nhay, 1, function (v) { o.nhay = v; ve(); }),
    A.truot('Độ đậm', 50, 300, o.dam, 5, function (v) { o.dam = v; ve(); }, '%'),
    h('label', { class: 'hang', title: 'Bỏ vệt ố, đường kẻ mờ, bụi của bản scan. Dấu quá mờ bị mất nét thì bỏ chọn ô này hoặc kéo độ nhạy lên.' }, oSach, 'Bỏ vết mờ lẻ (làm sạch nền)'),
    h('label', { class: 'hang' }, oDongNhat, 'Tô đều một màu mực', oMau),
    h('label', { class: 'hang' }, oRieng, 'Chỉ xem phần tách ra (nền ca-rô = trong suốt)'),
    h('label', { class: 'hang', title: coTheXoaGoc ? '' : 'Chỉ dùng được khi lớp gốc chưa bị dời, xoay hay co giãn.' }, oXoaGoc, 'Xóa luôn phần này khỏi ảnh gốc'),
    h('label', { class: 'hang' }, oLuuKho, 'Lưu vào kho để dán sang file khác'),
    h('div', { class: 'hang' }, h('label', { text: 'Tên' }), oTen),
  ];
  A.hopThoai({
    tieuDe: 'Tách dấu / chữ ký', than: than, benCanh: true,
    nut: [
      { ten: 'Hủy', huy: true, lam: function () { bo(); S.activeId = activeCu; S.sel = selCu; S.zoom = nhinCu.zoom; S.panX = nhinCu.panX; S.panY = nhinCu.panY; A.capNhat(); } },
      {
        ten: 'Tách', chinh: true, lam: function () {
          cancelAnimationFrame(cho);
          var raw = oXoaGoc.checked ? new Uint8Array(b.w * b.h) : null;
          tachMuc(goc, o, giay, out, raw);
          N.canvas.getContext('2d').putImageData(out, 0, 0);
          var bb = alphaBBox(N.canvas, 6);
          if (!bb) { A.toast('Chưa tách được nét mực nào. Thử đổi loại mực hoặc kéo độ nhạy lên.', true); return false; }
          var c = copyRegion(N.canvas, bb), ten = oTen.value.trim() || 'Dấu', M;
          bo(); S.activeId = L.id;
          group('Tách dấu / chữ ký', function () {
            if (raw) {
              var sach = new ImageData(new Uint8ClampedArray(goc.data), b.w, b.h), d = sach.data, i, a;
              for (i = 0; i < raw.length; i++) {
                a = raw[i] / 255; if (!a) continue;
                d[i * 4] += (giay[0] - d[i * 4]) * a; d[i * 4 + 1] += (giay[1] - d[i * 4 + 1]) * a; d[i * 4 + 2] += (giay[2] - d[i * 4 + 2]) * a;
              }
              var t = mkCanvas(b.w, b.h); t.getContext('2d').putImageData(sach, 0, 0);
              pixelEdit(L, 'Xóa khỏi ảnh gốc', function (ctx) { ctx.drawImage(t, b.x, b.y); }, { x: b.x, y: b.y, w: b.w, h: b.h });
            }
            record('Lớp dấu', function () {
              M = mkLayer(c, { name: ten });
              M.cx = b.x + bb.x + bb.w / 2; M.cy = b.y + bb.y + bb.h / 2;
              if (p.scale) M.mm = c.width / (p.scale * 72) * 25.4;
              p.layers.splice(p.layers.indexOf(L) + 1, 0, M);
              S.activeId = M.id;
            });
          });
          A.chonCongCu('move');
          A.capNhat();
          if (oLuuKho.checked) {
            A.khoThem(ten, c, M.mm).then(function () {
              A.toast('Đã tách và lưu "' + ten + '" vào kho. Mở file khác rồi bấm vào hình trong kho để dán.');
            });
          } else A.toast('Đã tách thành lớp mới nền trong suốt.');
        },
      },
    ],
  });
  A.capNhat();
  tinh();
};
