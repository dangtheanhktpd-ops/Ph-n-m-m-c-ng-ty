'use strict';
/* =====================================================================
 * Xuất file: PNG, JPG, PDF. Giữ đúng khổ trang / kích thước in của file gốc.
 *  - PDF: trang chỉ thêm lớp (dấu, chữ ký, chữ) thì GIỮ NGUYÊN nội dung gốc,
 *    lớp mới được vẽ đè lên. Trang đã sửa điểm ảnh thì thay bằng ảnh cùng khổ.
 *  - Ảnh: ghi lại độ phân giải (dpi) của file gốc để in ra đúng cỡ.
 * ===================================================================== */

/* ---------- Đọc / ghi độ phân giải (dpi) trong file ảnh ---------- */
function u16(b, i, le) { return le ? b[i] | (b[i + 1] << 8) : (b[i] << 8) | b[i + 1]; }
function u32(b, i, le) { return (le ? b[i] | (b[i + 1] << 8) | (b[i + 2] << 16) | (b[i + 3] << 24) : (b[i] << 24) | (b[i + 1] << 16) | (b[i + 2] << 8) | b[i + 3]) >>> 0; }
function dpiTuExif(b, i0, dai) {          // khối TIFF trong EXIF
  var le = b[i0] === 0x49, ifd = i0 + u32(b, i0 + 4, le), n = u16(b, ifd, le), k, xr = 0, dv = 2;
  for (k = 0; k < n; k++) {
    var e = ifd + 2 + k * 12; if (e + 12 > i0 + dai) break;
    var the = u16(b, e, le);
    if (the === 0x011A) { var o = i0 + u32(b, e + 8, le); if (o + 8 <= b.length) xr = u32(b, o, le) / (u32(b, o + 4, le) || 1); }
    else if (the === 0x0128) dv = u16(b, e + 8, le);
  }
  return xr ? (dv === 3 ? xr * 2.54 : xr) : 0;
}
/* Trả về dpi ghi trong file JPG/PNG, hoặc 0 nếu không có */
function docDpi(b) {
  try {
    if (b[0] === 0xFF && b[1] === 0xD8) {
      var i = 2, jfif = 0, exif = 0;
      while (i + 4 < b.length && b[i] === 0xFF) {
        var m = b[i + 1], dai = u16(b, i + 2);
        if (m === 0xE0 && b[i + 4] === 0x4A && b[i + 5] === 0x46 && b[i + 6] === 0x49 && b[i + 7] === 0x46) {
          var dv = b[i + 11], x = u16(b, i + 12);
          jfif = dv === 1 ? x : dv === 2 ? x * 2.54 : 0;
        } else if (m === 0xE1 && b[i + 4] === 0x45 && b[i + 5] === 0x78 && b[i + 6] === 0x69 && b[i + 7] === 0x66) {
          exif = dpiTuExif(b, i + 10, dai - 8);
        } else if (m === 0xDA || m === 0xC0 || m === 0xC2) break;
        i += 2 + dai;
      }
      return exif || jfif || 0;
    }
    if (b[0] === 0x89 && b[1] === 0x50) {
      var j = 8;
      while (j + 12 < b.length) {
        var n = u32(b, j), ten = String.fromCharCode(b[j + 4], b[j + 5], b[j + 6], b[j + 7]);
        if (ten === 'pHYs') return b[j + 16] === 1 ? u32(b, j + 8) * 0.0254 : 0;
        if (ten === 'IDAT') break;
        j += 12 + n;
      }
    }
  } catch (_) {}
  return 0;
}
/* Suy ra số điểm ảnh trên mỗi point (1/72 inch) của ảnh mở vào */
function tyLeAnh(dpi, w, hh) {
  if (dpi >= 100 && dpi <= 2400) return { scale: dpi / 72, nguon: 'file' };
  var tl = Math.max(w, hh) / Math.min(w, hh);
  if (Math.abs(tl - Math.SQRT2) < 0.03 && Math.min(w, hh) >= 800) return { scale: Math.min(w, hh) / 595.28, nguon: 'A4' };  // coi là trang A4 scan
  return { scale: null, nguon: null };
}
A.docDpi = docDpi; A.tyLeAnh = tyLeAnh;

function datDpiJpeg(b, dpi) {
  if (b[0] === 0xFF && b[1] === 0xD8 && b[2] === 0xFF && b[3] === 0xE0 && b[6] === 0x4A && b[7] === 0x46) {
    var d = clamp(Math.round(dpi), 1, 65535);
    b[13] = 1; b[14] = d >> 8; b[15] = d & 255; b[16] = d >> 8; b[17] = d & 255;
  }
  return b;
}
var _crc = null;
function crc32(b, i0, i1) {
  var c, n, k;
  if (!_crc) { _crc = new Uint32Array(256); for (n = 0; n < 256; n++) { c = n; for (k = 0; k < 8; k++) c = c & 1 ? 0xEDB88320 ^ (c >>> 1) : c >>> 1; _crc[n] = c >>> 0; } }
  c = 0xFFFFFFFF;
  for (n = i0; n < i1; n++) c = _crc[(c ^ b[n]) & 255] ^ (c >>> 8);
  return (c ^ 0xFFFFFFFF) >>> 0;
}
function datDpiPng(b, dpi) {
  if (!(b[0] === 0x89 && b[1] === 0x50) || u32(b, 8) !== 13) return b;
  var ppm = Math.round(dpi / 0.0254), kh = new Uint8Array(21), v = new DataView(kh.buffer);
  v.setUint32(0, 9); kh.set([0x70, 0x48, 0x59, 0x73], 4); v.setUint32(8, ppm); v.setUint32(12, ppm); kh[16] = 1;
  v.setUint32(17, crc32(kh, 4, 17));
  var out = new Uint8Array(b.length + 21);
  out.set(b.subarray(0, 33)); out.set(kh, 33); out.set(b.subarray(33), 54);
  return out;
}
A.datDpiPng = datDpiPng; A.datDpiJpeg = datDpiJpeg;

/* ---------- Lưu file ---------- */
function tenMoi(ten, duoi, them) {
  var goc = String(ten || 'anh').replace(/\.[a-z0-9]{2,5}$/i, '').replace(/_da-sua$/, '');
  return goc + (them || '') + '_da-sua' + duoi;
}
/* Hỏi nơi lưu NGAY khi bấm (trình duyệt chỉ cho hỏi lúc người dùng vừa bấm), ghi sau khi xử lý xong */
async function chonNoiLuu(ten, mime, duoi, moTa) {
  if (window.showSaveFilePicker && !A.luuKieuTai) {
    try {
      var acc = {}; acc[mime] = [duoi];
      var hd = await window.showSaveFilePicker({ suggestedName: ten, types: [{ description: moTa, accept: acc }] });
      return {
        ten: hd.name,
        ghi: async function (blob) { var w = await hd.createWritable(); await w.write(blob); await w.close(); A.toast('Đã lưu: ' + hd.name); },
      };
    } catch (e) { if (e && e.name === 'AbortError') return null; }
  }
  return {
    ten: ten,
    ghi: async function (blob) {
      var url = URL.createObjectURL(blob), a = h('a', { href: url, download: ten });
      document.body.append(a); a.click(); a.remove();
      setTimeout(function () { URL.revokeObjectURL(url); }, 60000);
      A.toast('Đã lưu "' + ten + '" vào thư mục Tải xuống (Downloads).');
    },
  };
}
A.chonNoiLuu = chonNoiLuu;

async function anhTrang(p, kieu, chatLuong) {
  var jpg = kieu === 'jpg', c = flatten(p, jpg ? '#ffffff' : null);
  var b = await canvasToBytes(c, jpg ? 'image/jpeg' : 'image/png', chatLuong);
  if (p.scale) b = jpg ? datDpiJpeg(b, p.scale * 72) : datDpiPng(b, p.scale * 72);
  return new Blob([b], { type: jpg ? 'image/jpeg' : 'image/png' });
}
A.luuAnh = async function (kieu) {
  var doc = S.doc, p = curPage(); if (!p) return;
  var jpg = kieu === 'jpg', q = 0.92;
  if (jpg) {
    var tr = A.truot('Chất lượng (cao = nét hơn, file nặng hơn)', 40, 100, 92, 1, null, '%');
    var ok = await A.hopThoai({
      tieuDe: 'Lưu ảnh JPG', than: [tr, h('p', { class: 'ghi-chu', text: 'JPG không giữ được nền trong suốt: chỗ trong suốt sẽ thành trắng. Cần nền trong suốt thì lưu PNG.' })],
      nut: [{ ten: 'Hủy', huy: true }, { ten: 'Lưu', chinh: true, giaTri: true }],
    }).xong;
    if (!ok) return;
    q = tr.gia() / 100;
  }
  var them = doc.pages.length > 1 ? '_trang-' + (S.pageIndex + 1) : '';
  var noi = await chonNoiLuu(tenMoi(doc.name, jpg ? '.jpg' : '.png', them), jpg ? 'image/jpeg' : 'image/png', jpg ? '.jpg' : '.png', jpg ? 'Ảnh JPG' : 'Ảnh PNG');
  if (!noi) return;
  await A.chay('Đang lưu ảnh…', async function () {
    await noi.ghi(await anhTrang(p, kieu, q));
    if (doc.kind === 'image') doc.dirty = false;
  });
};
/* Phần không trong suốt của lớp đang chọn, ở độ phân giải gốc của lớp */
function anhLop(L) {
  var bb = alphaBBox(L.canvas, 6); if (!bb) return null;
  return copyRegion(L.canvas, bb);
}
/* dpi thật của lớp trên trang (để chèn vào Word ra đúng cỡ) */
function dpiLop(L) { var p = curPage(); return p && p.scale ? p.scale * 72 / Math.abs(L.sx) : 0; }
A.luuLopPng = async function () {
  var L = activeLayer(); if (!L) return;
  var c = anhLop(L); if (!c) return A.toast('Lớp này đang trống.');
  var noi = await chonNoiLuu(String(L.name || 'lop').replace(/[\\/:*?"<>|]/g, '-') + '.png', 'image/png', '.png', 'Ảnh PNG nền trong suốt');
  if (!noi) return;
  var b = await canvasToBytes(c, 'image/png'), dpi = dpiLop(L);
  if (dpi) b = datDpiPng(b, dpi);
  await noi.ghi(new Blob([b], { type: 'image/png' }));
};
A.chepLop = async function () {
  var L = activeLayer(); if (!L) return;
  var p = curPage(), c = S.sel ? layVungChon(L) : anhLop(L), bb = c && alphaBBox(c, 6);
  if (!bb) return A.toast('Không có gì để chép.');
  if (S.sel) c = copyRegion(c, bb);
  // bề rộng thật (mm) của phần được chép, để dán sang file khác ra đúng cỡ
  var mm = p.scale ? c.width * (S.sel ? 1 : Math.abs(L.sx)) / (p.scale * 72) * 25.4 : null;
  A.boNho = { canvas: c, mm: mm, ten: L.name };
  try {
    var blob = await canvasToBlob(c, 'image/png');
    await navigator.clipboard.write([new ClipboardItem({ 'image/png': blob })]);
    A.toast('Đã chép. Dán bằng Ctrl+V vào file khác trong phần mềm này, hoặc vào Word.');
  } catch (_) {
    A.toast('Đã chép trong phần mềm (Ctrl+V để dán vào file khác). Trình duyệt không cho chép ra ngoài; muốn đưa vào Word thì dùng "Lưu lớp thành PNG".');
  }
};

/* ---------- Xuất PDF ---------- */
/* Vẽ một lớp đè lên trang PDF gốc, đúng vị trí / góc xoay / cỡ như trên màn hình.
 * khoHinh: các hình đã nhúng (lớp dán lên nhiều trang chỉ nhúng một lần cho nhẹ file) */
async function veLopLenTrang(out, trang, p, L, khoHinh) {
  var PL = PDFLib, c = L.canvas, png = L.anhId ? khoHinh.get(L.anhId) : null;
  if (!png) {
    png = await out.embedPng(await canvasToBytes(c, 'image/png'));
    if (L.anhId) khoHinh.set(L.anhId, png);
  }
  // ô vuông đơn vị của ảnh PDF -> điểm ảnh lớp -> điểm ảnh trang -> tọa độ PDF
  var m = new DOMMatrix(p.vt).inverse().multiply(layerMatrix(L)).multiply(new DOMMatrix([c.width, 0, 0, -c.height, 0, c.height]));
  var ten = trang.node.newXObject('SuaAnh', png.ref), ops = [PL.pushGraphicsState()];
  if (L.opacity < 1 || HOA_TRON[L.blend]) {
    var gs = out.context.obj({ Type: 'ExtGState', ca: L.opacity, CA: L.opacity, BM: HOA_TRON[L.blend] ? HOA_TRON[L.blend][1] : 'Normal' });
    ops.push(PL.setGraphicsState(trang.node.newExtGState('SuaAnhGS', gs)));
  }
  ops.push(PL.concatTransformationMatrix(m.a, m.b, m.c, m.d, m.e, m.f), PL.drawObject(ten), PL.popGraphicsState());
  trang.pushOperators.apply(trang, ops);
}
/* Trang PDF mà nội dung gốc chưa bị sửa điểm ảnh: khi xuất giữ nguyên nội dung gốc, chỉ vẽ thêm lớp */
function trangConNguyen(p) {
  if (!p.nguon || p.baseModified) return false;
  var nen = p.layers[0];
  if (!nen || !nen.isBase) return true;                       // chưa dựng ảnh nền: chắc chắn còn nguyên
  return nen.visible && nen.opacity === 1 && isIdentity(nen, p);
}
function lopPhu(p) { return p.layers.filter(function (L) { return !L.isBase && L.visible && L.opacity > 0; }); }
async function anhJpgTrang(out, p) {
  return out.embedJpg(await canvasToBytes(flatten(p, '#ffffff'), 'image/jpeg', 0.92));
}
/* khoAnh: khổ trang (point) cho trang ảnh không rõ kích thước thật: {w,h} hoặc null;
 * chiTrang: chỉ xuất các trang này (tách file); mặc định xuất cả tài liệu. */
async function taoPdf(doc, khoAnh, tienDo, chiTrang) {
  var PL = PDFLib, ds = chiTrang || doc.pages, n = ds.length, ghiChu = null, i, p;
  var nguonDung = [];
  ds.forEach(function (q) { if (q.nguon && nguonDung.indexOf(q.nguon) < 0) nguonDung.push(q.nguon); });
  var banMo = new Map();
  async function moNguon(ng) {                                 // mở file nguồn bằng pdf-lib; không mở được thì trả về null
    if (!banMo.has(ng)) {
      var d = null;
      try { d = await PL.PDFDocument.load(ng.bytes); if (d.getPageCount() !== ng.js.numPages) d = null; } catch (e) { d = null; }
      if (!d) ghiChu = 'File "' + ng.ten + '" có bảo vệ (mật khẩu / khóa sửa) hoặc cấu trúc lạ nên các trang của nó được xuất thành ảnh, chữ không còn bôi đen chọn được.';
      banMo.set(ng, d);
    }
    return banMo.get(ng);
  }
  // "Tại chỗ": tài liệu vẫn là đúng một file nguồn, đủ trang và đúng thứ tự -> sửa ngay trên bản gốc,
  // giữ được mục lục, biểu mẫu... Còn lại: tạo file mới rồi chép từng trang sang.
  var out = null, taiCho = !chiTrang && nguonDung.length === 1 && n === nguonDung[0].js.numPages &&
    ds.every(function (q, k) { return q.nguon === nguonDung[0] && q.src === k; });
  if (taiCho) { out = await moNguon(nguonDung[0]); if (!out) taiCho = false; }
  var banChep = new Map();
  if (!taiCho) {
    out = await PL.PDFDocument.create();
    for (i = 0; i < nguonDung.length; i++) {
      var d = await moNguon(nguonDung[i]); if (!d) continue;
      var can = ds.filter(function (q) { return q.nguon === nguonDung[i] && trangConNguyen(q); });
      var chep = await out.copyPages(d, can.map(function (q) { return q.src; }));
      can.forEach(function (q, k) { banChep.set(q, chep[k]); });
    }
  }
  var khoHinh = new Map();
  for (i = 0; i < n; i++) {
    p = ds[i];
    if (tienDo && (n > 1)) tienDo('Đang xuất trang ' + (i + 1) + '/' + n + '…');
    var tren = lopPhu(p), tr;
    if (trangConNguyen(p) && (taiCho || banChep.has(p))) {
      tr = taiCho ? out.getPage(i) : out.addPage(banChep.get(p));
      if (p.rot) tr.setRotation(PL.degrees((tr.getRotation().angle + p.rot) % 360));
      for (var j = 0; j < tren.length; j++) await veLopLenTrang(out, tr, p, tren[j], khoHinh);
    } else {
      var daCo = p.loaded;
      if (!daCo) await taiTrang(doc, doc.pages.indexOf(p));
      var anh = await anhJpgTrang(out, p), w, hh;
      if (p.scale) { w = p.w / p.scale; hh = p.h / p.scale; } else { w = khoAnh.w; hh = khoAnh.h; if ((p.w > p.h) !== (w > hh)) { var t = w; w = hh; hh = t; } }
      if (taiCho) { out.removePage(i); tr = out.insertPage(i, [w, hh]); } else tr = out.addPage([w, hh]);
      var k = Math.min(w / p.w, hh / p.h);
      tr.drawImage(anh, { x: (w - p.w * k) / 2, y: (hh - p.h * k) / 2, width: p.w * k, height: p.h * k });
      if (!daCo) nhaTrang(p);
    }
  }
  return { bytes: await out.save(), ghiChu: ghiChu };
}
A.taoPdf = taoPdf;

/* Trang ảnh không ghi kích thước in: hỏi khổ giấy. Trả về {w,h} (point), null nếu không cần, false nếu người dùng hủy */
async function hoiKhoGiay(ds) {
  var thieu = ds.filter(function (p) { return !p.scale; });
  if (!thieu.length) return null;
  var p = thieu[0];
  var oKho = h('select', null,
    h('option', { value: 'A4', text: 'A4 (210 × 297 mm)' }), h('option', { value: 'A3', text: 'A3 (297 × 420 mm)' }),
    h('option', { value: 'A5', text: 'A5 (148 × 210 mm)' }), h('option', { value: 'anh', text: 'Theo đúng cỡ ảnh ở 150 dpi' }));
  var ok = await A.hopThoai({
    tieuDe: 'Xuất PDF', than: [
      h('p', { text: 'Ảnh này không ghi kích thước in. Chọn khổ giấy cho trang PDF (ảnh được đặt vừa khít, giữ nguyên tỉ lệ, tự chọn trang dọc hay ngang):' }),
      h('div', { class: 'hang' }, h('label', { text: 'Khổ giấy' }), oKho)],
    nut: [{ ten: 'Hủy', huy: true }, { ten: 'Xuất', chinh: true, giaTri: true }],
  }).xong;
  if (!ok) return false;
  var mm = { A4: [210, 297], A3: [297, 420], A5: [148, 210] }[oKho.value];
  if (mm) return { w: mm[0] / 25.4 * 72, h: mm[1] / 25.4 * 72 };
  return { w: Math.min(p.w, p.h) / 150 * 72, h: Math.max(p.w, p.h) / 150 * 72 };
}
/* ds: chỉ xuất các trang này (tách file); themTen: phần thêm vào tên file */
A.xuatPdf = async function (ds, themTen) {
  var doc = S.doc; if (!doc) return;
  var kho = await hoiKhoGiay(ds || doc.pages);
  if (kho === false) return;
  var noi = await chonNoiLuu(tenMoi(doc.name, '.pdf', themTen), 'application/pdf', '.pdf', 'Tài liệu PDF');
  if (!noi) return;
  await A.chay('Đang xuất PDF…', async function () {
    var kq = await taoPdf(doc, kho, function (chu) { $('#chu-ban').textContent = chu; }, ds || null);
    await noi.ghi(new Blob([kq.bytes], { type: 'application/pdf' }));
    if (!ds) doc.dirty = false;
    if (kq.ghiChu) A.thongBaoHop('Lưu ý khi xuất', kq.ghiChu);
  });
};
