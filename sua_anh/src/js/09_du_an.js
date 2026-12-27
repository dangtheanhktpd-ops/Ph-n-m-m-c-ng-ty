'use strict';
/* =====================================================================
 * Lưu / mở lại "bản đang sửa" (đuôi .suaanh) giữ đủ các lớp, và mở file PSD.
 *
 * Cấu trúc file .suaanh:
 *   8 byte đánh dấu "SUAANH\x01\n" | 4 byte độ dài phần mô tả (little-endian)
 *   | phần mô tả JSON (UTF-8) | dữ liệu nhị phân nối nhau (file PDF gốc, ảnh PNG của các lớp)
 * Trong JSON, mỗi khối nhị phân ghi bằng {o: vị trí tính từ đầu phần dữ liệu, n: số byte}.
 * ===================================================================== */
var DAU_DU_AN = [0x53, 0x55, 0x41, 0x41, 0x4E, 0x48, 0x01, 0x0A];
function laDuAn(b) { for (var i = 0; i < 8; i++) if (b[i] !== DAU_DU_AN[i]) return false; return true; }
function laPsd(b) { return b[0] === 0x38 && b[1] === 0x42 && b[2] === 0x50 && b[3] === 0x53; }      // "8BPS"

A.luuDuAn = async function () {
  var doc = S.doc; if (!doc) return;
  var noi = await chonNoiLuu(String(doc.name || 'anh').replace(/\.[a-z0-9]{2,6}$/i, '') + '.suaanh', 'application/octet-stream', '.suaanh', 'Bản đang sửa của Sửa Ảnh (giữ các lớp)');
  if (!noi) return;
  await A.chay('Đang lưu bản đang sửa…', async function () {
    var khoi = [], vt = 0, daCo = new Map();
    function them(bytes) { khoi.push(bytes); var r = { o: vt, n: bytes.length }; vt += bytes.length; return r; }
    var nguon = [], mt = { v: 1, ten: doc.name, trang: S.pageIndex, nguon: [], pages: [] }, i, j;
    for (i = 0; i < doc.pages.length; i++) {
      var p = doc.pages[i], ng = -1;
      if (p.nguon) {
        ng = nguon.indexOf(p.nguon);
        if (ng < 0) { ng = nguon.length; nguon.push(p.nguon); mt.nguon.push(Object.assign({ ten: p.nguon.ten }, them(p.nguon.bytes))); }
      }
      var conNguyen = p.nguon && !p.baseModified, ds = [];
      for (j = 0; j < p.layers.length; j++) {
        var L = p.layers[j];
        if (L.isBase && conNguyen) continue;                   // ảnh nền của trang PDF còn nguyên: mở lại thì dựng từ file gốc
        var anh = L.anhId ? daCo.get(L.anhId) : null;
        if (!anh) { anh = them(await canvasToBytes(L.canvas, 'image/png')); if (L.anhId) daCo.set(L.anhId, anh); }
        ds.push({ ten: L.name, cx: L.cx, cy: L.cy, sx: L.sx, sy: L.sy, rot: L.rot, op: L.opacity, bl: L.blend, vis: L.visible, kh: L.locked,
          nen: L.isBase, kind: L.kind, text: L.text, mm: L.mm, aid: L.anhId, anh: anh });
      }
      mt.pages.push({ ng: ng, src: p.src, rot: p.rot, w: p.w, h: p.h, scale: p.scale, bm: p.baseModified, lop: ds });
      $('#chu-ban').textContent = 'Đang lưu trang ' + (i + 1) + '/' + doc.pages.length + '…';
    }
    var json = new TextEncoder().encode(JSON.stringify(mt)), dau = new Uint8Array(12);
    dau.set(DAU_DU_AN); new DataView(dau.buffer).setUint32(8, json.length, true);
    await noi.ghi(new Blob([dau, json].concat(khoi), { type: 'application/octet-stream' }));
    doc.dirty = false;
    A.capNhat();
  });
};

async function canvasTuPng(bytes) {
  var bm = await createImageBitmap(new Blob([bytes], { type: 'image/png' }));
  var c = mkCanvas(bm.width, bm.height); c.getContext('2d').drawImage(bm, 0, 0);
  if (bm.close) bm.close();
  return c;
}
A.moDuAn = async function (file) {
  var buf = new Uint8Array(await file.arrayBuffer());
  if (!laDuAn(buf)) throw new Error('File này không phải bản đang sửa của Sửa Ảnh.');
  var dai = new DataView(buf.buffer, buf.byteOffset).getUint32(8, true), goc = 12 + dai, mt;
  try { mt = JSON.parse(new TextDecoder().decode(buf.subarray(12, goc))); } catch (e) { throw new Error('File bản đang sửa bị hỏng.'); }
  if (mt.v !== 1) throw new Error('File này lưu bằng phiên bản Sửa Ảnh mới hơn, bản đang dùng chưa mở được.');
  function khoi(r) { return buf.slice(goc + r.o, goc + r.o + r.n); }
  var nguon = [], i, j;
  for (i = 0; i < mt.nguon.length; i++) nguon.push((await moNguonPdf(khoi(mt.nguon[i]), mt.nguon[i].ten)).nguon);
  var pages = [], daCo = new Map();
  for (i = 0; i < mt.pages.length; i++) {
    var q = mt.pages[i], p = mkPage({ nguon: q.ng >= 0 ? nguon[q.ng] : null, src: q.src, rot: q.rot || 0, scale: q.scale, baseModified: !!q.bm, touched: true });
    if (p.nguon) datKhung(p, await p.nguon.js.getPage(p.src + 1));
    if (!p.nguon || q.bm) { p.w = q.w; p.h = q.h; }
    for (j = 0; j < q.lop.length; j++) {
      var l = q.lop[j], khoa = l.anh.o + ':' + l.anh.n, c = daCo.get(khoa);
      c = c ? cloneCanvas(c) : await canvasTuPng(khoi(l.anh));
      if (!daCo.has(khoa)) daCo.set(khoa, c);
      var L = mkLayer(c, { name: l.ten, opacity: l.op, blend: l.bl, visible: l.vis, locked: l.kh, isBase: !!l.nen, kind: l.kind || 'bitmap', text: l.text || null, mm: l.mm || null, anhId: l.aid || null });
      L.cx = l.cx; L.cy = l.cy; L.sx = l.sx; L.sy = l.sy; L.rot = l.rot;
      p.layers.push(L);
    }
    p.loaded = !p.nguon || p.layers.some(function (x) { return x.isBase; });
    pages.push(p);
  }
  if (!pages.length) throw new Error('File bản đang sửa không có trang nào.');
  var doc = { name: mt.ten || file.name, kind: 'pdf', dirty: false, pages: pages, sources: nguon };
  capNhatLoai(doc);
  var tr = clamp(mt.trang | 0, 0, pages.length - 1);
  if (!pages[0].loaded) await taiTrang(doc, 0);
  datTaiLieu(doc);
  if (tr) await A.gotoPage(tr);
};

/* ---------- Mở file PSD (Photoshop) ---------- */
var HOA_TRON_PSD = { normal: 'normal', multiply: 'multiply', screen: 'screen', overlay: 'overlay', darken: 'darken', lighten: 'lighten',
  'color dodge': 'color-dodge', 'color burn': 'color-burn', 'hard light': 'hard-light', 'soft light': 'soft-light', difference: 'difference',
  exclusion: 'exclusion', hue: 'hue', saturation: 'saturation', color: 'color', luminosity: 'luminosity' };
/* Áp mặt nạ lớp của Photoshop thẳng vào độ trong suốt của lớp */
function apMatNaPsd(l, c) {
  var mk = l.mask;
  if (!mk || mk.disabled) return c;
  var mc = mk.canvas, df = mk.defaultColor == null ? 0 : mk.defaultColor;
  if (!mc && df === 255) return c;
  var w = c.width, hh = c.height, out = cloneCanvas(c), x = out.getContext('2d'), img = x.getImageData(0, 0, w, hh), d = img.data;
  var mw = mc ? mc.width : 0, mh = mc ? mc.height : 0, md = mc ? mc.getContext('2d').getImageData(0, 0, mw, mh).data : null;
  var dx = (mk.left || 0) - (mk.positionRelativeToLayer ? 0 : (l.left || 0)), dy = (mk.top || 0) - (mk.positionRelativeToLayer ? 0 : (l.top || 0));
  var px, py, mx, my, v, i = 3;
  for (py = 0; py < hh; py++) for (px = 0; px < w; px++, i += 4) {
    mx = px - dx; my = py - dy;
    v = (mx >= 0 && my >= 0 && mx < mw && my < mh) ? md[(my * mw + mx) * 4] : df;
    if (v < 255) d[i] = d[i] * v / 255;
  }
  x.putImageData(img, 0, 0);
  return out;
}
A.moPsd = async function (file) {
  var psd;
  try { psd = agPsd.readPsd(await file.arrayBuffer(), { skipThumbnail: true }); }
  catch (e) { throw new Error('Không đọc được file PSD này (' + ((e && e.message) || e) + ').'); }
  var W = psd.width, Hh = psd.height;
  if (!W || !Hh) throw new Error('File PSD không có kích thước hợp lệ.');
  if (W > MAX_CANH || Hh > MAX_CANH || W * Hh > MAX_DIEM) throw new Error('File PSD quá lớn (' + W + ' × ' + Hh + ' điểm ảnh). Phần mềm mở được tối đa cạnh ' + MAX_CANH + ' điểm ảnh.');
  var thieu = {}, lop = [];
  (function duyet(ds, an, doRo) {                     // thư viện trả danh sách lớp theo thứ tự từ dưới lên (đã đối chiếu với file do Photoshop tạo)
    for (var i = 0; i < ds.length; i++) {
      var l = ds[i], hid = an || !!l.hidden, op = doRo * (l.opacity == null ? 1 : l.opacity);
      if (l.children) { duyet(l.children, hid, op); continue; }
      if (l.adjustment) { thieu['lớp hiệu chỉnh màu'] = 1; continue; }
      if (l.clipping) thieu['mặt nạ cắt (clipping mask)'] = 1;
      if (l.effects && !l.effects.disabled) thieu['hiệu ứng lớp (bóng đổ, viền...)'] = 1;
      var c = l.canvas; if (!c || !c.width || !c.height) continue;
      var bl = HOA_TRON_PSD[l.blendMode || 'normal'];
      if (!bl) { thieu['kiểu hòa trộn "' + l.blendMode + '"'] = 1; bl = 'normal'; }
      var L = mkLayer(apMatNaPsd(l, c), { name: l.name || 'Lớp', opacity: clamp(op, 0, 1), visible: !hid, blend: bl });
      L.cx = (l.left || 0) + c.width / 2; L.cy = (l.top || 0) + c.height / 2;
      lop.push(L);
    }
  })(psd.children || [], false, 1);
  var dsThieu = Object.keys(thieu), ghep = psd.canvas || null;
  if (lop.length && dsThieu.length && ghep) {
    // có thứ chưa dựng được: cho người dùng chọn mở từng lớp hay mở ảnh ghép sẵn của Photoshop
    $('#ban-rong').hidden = true;
    var chon = await A.hopThoai({
      tieuDe: 'Mở file PSD', than: [
        h('p', { text: 'File này có thứ phần mềm chưa dựng được: ' + dsThieu.join('; ') + '.' }),
        h('p', { text: '"Mở các lớp": sửa được từng lớp nhưng hình có thể khác bản Photoshop đôi chút. "Mở ảnh ghép sẵn": giống hệt Photoshop nhưng chỉ còn một lớp.' })],
      nut: [{ ten: 'Hủy', huy: true, giaTri: 'huy' }, { ten: 'Mở ảnh ghép sẵn', giaTri: 'ghep' }, { ten: 'Mở các lớp', chinh: true, giaTri: 'lop' }],
    }).xong;
    $('#ban-rong').hidden = false;
    if (chon === 'huy' || chon === undefined) return;
    if (chon === 'ghep') lop = [];
  }
  if (!lop.length) {
    if (!ghep) throw new Error('File PSD này không có lớp ảnh nào mở được.');
    lop = [mkLayer(cloneCanvas(ghep), { name: 'Ảnh gốc', locked: true })];
  } else if (lop[0].canvas.width === W && lop[0].canvas.height === Hh && lop[0].cx === W / 2 && lop[0].cy === Hh / 2) lop[0].locked = true;
  var ri = psd.imageResources && psd.imageResources.resolutionInfo, dpi = 0;
  if (ri && ri.horizontalResolution) dpi = ri.horizontalResolutionUnit === 'PPCM' ? ri.horizontalResolution * 2.54 : ri.horizontalResolution;
  var tl = tyLeAnh(dpi, W, Hh);
  datTaiLieu({
    name: file.name || 'anh.psd', kind: 'image', dirty: false, sources: [], nguonCo: tl.nguon,
    pages: [mkPage({ w: W, h: Hh, scale: tl.scale, layers: lop, loaded: true, baseModified: true, touched: true })],
  });
  if (dsThieu.length && lop.length > 1) A.toast('Đã mở ' + lop.length + ' lớp. Chưa dựng được: ' + dsThieu.join('; ') + '.');
};
