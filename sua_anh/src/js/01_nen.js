'use strict';
/* =====================================================================
 * Sửa Ảnh – phần nền: trạng thái chung, tiện ích, lớp ảnh, hoàn tác.
 *
 * Quy ước tọa độ:
 *   - "trang" (page): điểm ảnh của trang đang sửa, gốc ở góc trên trái.
 *   - "lớp"  (local): điểm ảnh của riêng một lớp, trước khi dời/xoay/co giãn.
 *   - "màn hình": điểm CSS trên khung vẽ = trang * zoom + pan.
 * ===================================================================== */
var A = window.SuaAnh = {};
A.PHIEN_BAN = '0.1';

var S = A.S = {
  doc: null,            // tài liệu đang mở
  pageIndex: 0,
  activeId: null,       // id lớp đang chọn
  tool: 'move',
  zoom: 1, panX: 0, panY: 0,
  sel: null,            // vùng chọn: {mask, bbox, rect|null}
  crop: null,           // khung cắt đang đặt: {x,y,w,h}
  fg: '#d81e2c',        // màu vẽ
  brush: { size: 30, soft: 0 },
  wand: { tol: 30, contiguous: true, expand: 0, feather: 0 },
  text: { font: 'Times New Roman', size: 14, bold: false, italic: false, color: '#000000', align: 'left' },
  clone: { src: null, off: null },
  cropRatio: 0,
  pdfDpi: 200,
  spaceDown: false,
  mouse: null,          // vị trí chuột trên màn hình (để vẽ vòng bút)
};

/* ---------- Tiện ích DOM ---------- */
function $(s, r) { return (r || document).querySelector(s); }
function h(tag, attrs) {
  var e = document.createElement(tag), i, k;
  if (attrs) for (k in attrs) {
    var v = attrs[k];
    if (v == null || v === false) continue;
    if (k === 'class') e.className = v;
    else if (k === 'text') e.textContent = v;
    else if (k === 'html') e.innerHTML = v;
    else if (k.slice(0, 2) === 'on') e.addEventListener(k.slice(2), v);
    else if (k in e && k !== 'list') { try { e[k] = v; } catch (_) { e.setAttribute(k, v); } }
    else e.setAttribute(k, v === true ? '' : v);
  }
  for (i = 2; i < arguments.length; i++) {
    var c = arguments[i];
    if (c == null || c === false) continue;
    if (Array.isArray(c)) c.forEach(function (x) { if (x != null && x !== false) e.append(x); });
    else e.append(c);
  }
  return e;
}
function clamp(v, a, b) { return Math.min(b, Math.max(a, v)); }

/* ---------- Tiện ích canvas ---------- */
function mkCanvas(w, hh) {
  var c = document.createElement('canvas');
  c.width = Math.max(1, Math.round(w)); c.height = Math.max(1, Math.round(hh));
  return c;
}
function cloneCanvas(c) { var n = mkCanvas(c.width, c.height); n.getContext('2d').drawImage(c, 0, 0); return n; }
function copyRegion(c, r) {
  var n = mkCanvas(r.w, r.h);
  n.getContext('2d').drawImage(c, r.x, r.y, r.w, r.h, 0, 0, r.w, r.h);
  return n;
}
/* Ngữ cảnh vẽ của một canvas ở trạng thái mặc định (đã save; vẽ xong phải gọi restore) */
function ctxSach(c) {
  var x = c.getContext('2d');
  x.save();
  x.setTransform(1, 0, 0, 1, 0, 0); x.globalAlpha = 1; x.globalCompositeOperation = 'source-over'; x.filter = 'none';
  return x;
}
function clampRect(r, w, hh) {
  var x0 = clamp(Math.floor(r.x), 0, w), y0 = clamp(Math.floor(r.y), 0, hh);
  var x1 = clamp(Math.ceil(r.x + r.w), 0, w), y1 = clamp(Math.ceil(r.y + r.h), 0, hh);
  return { x: x0, y: y0, w: x1 - x0, h: y1 - y0 };
}
function canvasToBlob(c, type, q) {
  return new Promise(function (ok, loi) {
    c.toBlob(function (b) { b ? ok(b) : loi(new Error('Không tạo được ảnh (ảnh quá lớn?).')); }, type || 'image/png', q);
  });
}
async function canvasToBytes(c, type, q) { return new Uint8Array(await (await canvasToBlob(c, type, q)).arrayBuffer()); }
function hexToRgb(hex) {
  var m = /^#?([0-9a-f]{2})([0-9a-f]{2})([0-9a-f]{2})$/i.exec(hex) || ['', 'ff', 'ff', 'ff'];
  return [parseInt(m[1], 16), parseInt(m[2], 16), parseInt(m[3], 16)];
}
function rgbToHex(r, g, b) {
  return '#' + [r, g, b].map(function (v) { return clamp(Math.round(v), 0, 255).toString(16).padStart(2, '0'); }).join('');
}

/* Kiểu hòa trộn: tên trên canvas -> [tên hiển thị, tên trong PDF] */
var HOA_TRON = {
  multiply: ['Nhân (đóng đè, như dấu thật)', 'Multiply'], screen: ['Màn chiếu (làm sáng)', 'Screen'], overlay: ['Phủ', 'Overlay'],
  darken: ['Lấy phần tối hơn', 'Darken'], lighten: ['Lấy phần sáng hơn', 'Lighten'], 'color-dodge': ['Làm sáng màu', 'ColorDodge'],
  'color-burn': ['Làm cháy màu', 'ColorBurn'], 'hard-light': ['Ánh sáng gắt', 'HardLight'], 'soft-light': ['Ánh sáng dịu', 'SoftLight'],
  difference: ['Hiệu', 'Difference'], exclusion: ['Loại trừ', 'Exclusion'], hue: ['Tông màu', 'Hue'], saturation: ['Độ rực', 'Saturation'],
  color: ['Màu', 'Color'], luminosity: ['Độ sáng', 'Luminosity'],
};

/* ---------- Trang ---------- */
var _demTrang = 1;
/* nguon: file PDF mà trang lấy từ đó (null = trang ảnh); src: số thứ tự trang trong file đó;
 * rot: góc xoay thêm so với file gốc (0, 90, 180, 270) */
function mkPage(props) {
  var p = { id: 'P' + (_demTrang++), nguon: null, src: null, rot: 0, w: 1, h: 1, scale: null, vt: null, layers: [], loaded: false, baseModified: false, touched: false };
  return Object.assign(p, props);
}

/* ---------- Lớp ảnh ---------- */
var _dem = 1;
function mkLayer(canvas, props) {
  var L = {
    id: 'L' + (_dem++), name: 'Lớp', canvas: canvas,
    cx: canvas.width / 2, cy: canvas.height / 2, sx: 1, sy: 1, rot: 0,
    opacity: 1, blend: 'normal', visible: true, locked: false, isBase: false,
    kind: 'bitmap', text: null, mm: null, anhId: null,
  };
  if (props) Object.assign(L, props);
  return L;
}
function cloneLayer(L) {
  var n = Object.assign({}, L);
  if (L.text) n.text = Object.assign({}, L.text);
  delete n._preview;
  return n;
}
/* Ma trận lớp -> trang:  T(cx,cy) · R(rot) · S(sx,sy) · T(-w/2,-h/2) */
function layerMatrix(L) {
  var c = Math.cos(L.rot), s = Math.sin(L.rot);
  if (Math.abs(c) < 1e-9) c = 0; if (Math.abs(s) < 1e-9) s = 0;
  if (Math.abs(Math.abs(c) - 1) < 1e-9) c = Math.sign(c); if (Math.abs(Math.abs(s) - 1) < 1e-9) s = Math.sign(s);
  var w = L.canvas.width, hh = L.canvas.height;
  var a = c * L.sx, b = s * L.sx, cc = -s * L.sy, d = c * L.sy;
  return new DOMMatrix([a, b, cc, d, L.cx - (a * w / 2 + cc * hh / 2), L.cy - (b * w / 2 + d * hh / 2)]);
}
function toLocal(L, x, y) { var p = layerMatrix(L).inverse().transformPoint({ x: x, y: y }); return { x: p.x, y: p.y }; }
function toPage(L, x, y) { var p = layerMatrix(L).transformPoint({ x: x, y: y }); return { x: p.x, y: p.y }; }
/* Lớp nằm đúng vị trí gốc: không dời, không xoay, không co giãn, phủ đúng trang */
function isIdentity(L, page) {
  return L.sx === 1 && L.sy === 1 && L.rot === 0 &&
    Math.abs(L.cx - L.canvas.width / 2) < 1e-6 && Math.abs(L.cy - L.canvas.height / 2) < 1e-6 &&
    (!page || (L.canvas.width === page.w && L.canvas.height === page.h));
}
function drawLayer(ctx, L, smooth) {
  if (!L.visible || L.opacity <= 0) return;
  var m = layerMatrix(L);
  ctx.save();
  ctx.globalAlpha = L.opacity;
  ctx.globalCompositeOperation = HOA_TRON[L.blend] ? L.blend : 'source-over';
  ctx.transform(m.a, m.b, m.c, m.d, m.e, m.f);
  ctx.imageSmoothingEnabled = smooth !== false;
  ctx.imageSmoothingQuality = 'high';
  ctx.drawImage(L._preview || L.canvas, 0, 0);
  ctx.restore();
}
/* Gộp mọi lớp đang hiện của một trang thành một ảnh. bg = màu nền hoặc null (trong suốt). */
function flatten(page, bg, tyLe) {
  var k = tyLe || 1;
  var c = mkCanvas(page.w * k, page.h * k), ctx = c.getContext('2d');
  if (bg) { ctx.fillStyle = bg; ctx.fillRect(0, 0, c.width, c.height); }
  ctx.scale(c.width / page.w, c.height / page.h);
  page.layers.forEach(function (L) { drawLayer(ctx, L); });
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  return c;
}
/* Vẽ lại một lớp cho phủ đúng trang (dùng cho lớp nền sau khi xoay, lật, đổi cỡ) */
function bakeToPage(L, page) {
  var c = mkCanvas(page.w, page.h), ctx = c.getContext('2d'), m = layerMatrix(L);
  ctx.setTransform(m.a, m.b, m.c, m.d, m.e, m.f);
  ctx.imageSmoothingQuality = 'high';
  ctx.drawImage(L.canvas, 0, 0);
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  L.canvas = c; L.cx = page.w / 2; L.cy = page.h / 2; L.sx = 1; L.sy = 1; L.rot = 0;
}
/* Khung bao phần không trong suốt của một canvas */
function alphaBBox(c, nguong) {
  var w = c.width, hh = c.height, d = c.getContext('2d').getImageData(0, 0, w, hh).data;
  var x0 = w, y0 = hh, x1 = -1, y1 = -1, t = nguong == null ? 8 : nguong, x, y, i;
  for (y = 0, i = 3; y < hh; y++) for (x = 0; x < w; x++, i += 4) {
    if (d[i] > t) { if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; }
  }
  return x1 < 0 ? null : { x: x0, y: y0, w: x1 - x0 + 1, h: y1 - y0 + 1 };
}

function curPage() { return S.doc ? S.doc.pages[S.pageIndex] : null; }
function activeLayer() {
  var p = curPage(); if (!p) return null;
  for (var i = 0; i < p.layers.length; i++) if (p.layers[i].id === S.activeId) return p.layers[i];
  return null;
}
function layerById(page, id) {
  for (var i = 0; i < page.layers.length; i++) if (page.layers[i].id === id) return page.layers[i];
  return null;
}

/* ---------- Hoàn tác / làm lại ---------- */
var H = A.H = { undo: [], redo: [], group: null, MAX: 40, MAX_BYTES: 700e6 };

function pushEntry(en) {
  if (H.group) { H.group.items.push(en); return; }
  H.undo.push(en); H.redo.length = 0;
  var tong = 0, i;
  for (i = H.undo.length - 1; i >= 0; i--) {
    tong += H.undo[i].bytes || 0;
    if (H.undo.length - i > H.MAX || tong > H.MAX_BYTES) { H.undo.splice(0, i + 1); break; }
  }
  var p = en.trang || curPage(); if (p) p.touched = true;
  if (S.doc) S.doc.dirty = true;
}
/* Gom nhiều bước thành một bước hoàn tác */
function group(label, fn) {
  if (H.group) return fn();
  var g = { label: label, trang: curPage(), items: [] };
  H.group = g;
  try { fn(); } finally { H.group = null; }
  if (!g.items.length) return;
  pushEntry({
    label: label, trang: g.trang,
    bytes: g.items.reduce(function (a, b) { return a + (b.bytes || 0); }, 0),
    undo: function () { for (var i = g.items.length - 1; i >= 0; i--) g.items[i].undo(); },
    redo: function () { for (var i = 0; i < g.items.length; i++) g.items[i].redo(); },
  });
}
/* Ảnh chụp trạng thái một trang (các lớp dùng chung canvas với trang, không chép điểm ảnh) */
function snapPage(p) {
  return { w: p.w, h: p.h, scale: p.scale, rot: p.rot, vt: p.vt, baseModified: p.baseModified, activeId: S.activeId, layers: p.layers.map(cloneLayer) };
}
function restorePage(p, s) {
  p.w = s.w; p.h = s.h; p.scale = s.scale; p.rot = s.rot; p.vt = s.vt; p.baseModified = s.baseModified;
  p.layers = s.layers.map(cloneLayer);
  p.loaded = p.nguon ? p.layers.some(function (l) { return l.isBase; }) : true;
  if (p !== curPage()) return;
  S.activeId = layerById(p, s.activeId) ? s.activeId : (p.layers.length ? p.layers[p.layers.length - 1].id : null);
}
/* Ghi một bước thay đổi cấu trúc (thêm/xóa/dời lớp, đổi cỡ trang...) đã có ảnh chụp trước đó */
function pushSnap(label, before, trang) {
  var p = trang || curPage(), after = snapPage(p);
  pushEntry({
    label: label, trang: p,
    undo: function () { restorePage(p, before); },
    redo: function () { restorePage(p, after); },
  });
}
function record(label, fn) {
  var p = curPage(), before = snapPage(p);
  fn(p);
  pushSnap(label, before);
}
/* Ghi một bước sửa điểm ảnh: patch = phần ảnh cũ trong khung r của lớp L */
function pushPatch(L, label, r, patch) {
  var p = curPage(), truoc = p.baseModified, laNen = L.isBase, id = L.id;
  if (laNen) p.baseModified = true;
  L.anhId = null;                       // điểm ảnh đã khác: không còn dùng chung hình với các bản sao ở trang khác
  var en = {
    label: label, trang: p, bytes: r.w * r.h * 4, patch: patch,
    doi: function () {
      var l = layerById(p, id); if (!l) return;
      var gio = copyRegion(l.canvas, r), cx = ctxSach(l.canvas);
      cx.clearRect(r.x, r.y, r.w, r.h); cx.drawImage(en.patch, r.x, r.y);
      cx.restore();
      en.patch = gio; l.anhId = null;
    },
    undo: function () { en.doi(); if (laNen) p.baseModified = truoc; },
    redo: function () { en.doi(); if (laNen) p.baseModified = true; },
  };
  pushEntry(en);
}
/* Sửa điểm ảnh của lớp L trong khung rect (mặc định cả lớp) và ghi vào lịch sử */
function pixelEdit(L, label, fn, rect) {
  var c = L.canvas, r = clampRect(rect || { x: 0, y: 0, w: c.width, h: c.height }, c.width, c.height);
  if (r.w <= 0 || r.h <= 0) return false;
  var patch = copyRegion(c, r), ctx = ctxSach(c);
  try { fn(ctx, r); } finally { ctx.restore(); }
  pushPatch(L, label, r, patch);
  return true;
}
/* Lớp chữ mà bị vẽ đè thì chuyển thành lớp ảnh thường */
function rasterizeIfText(L) {
  if (L.kind !== 'text') return;
  record('Chuyển lớp chữ thành ảnh', function () { L.kind = 'bitmap'; L.text = null; });
  A.toast('Lớp chữ đã chuyển thành lớp ảnh, không sửa nội dung chữ được nữa.');
}

A.flatten = flatten;

/* Hoàn tác / làm lại: nếu bước đó thuộc trang khác thì chuyển sang trang ấy trước */
async function chayLichSu(tu, sang, lam) {
  if (A.huyTam) A.huyTam();
  var en = tu.pop(); if (!en) return;
  if (en.trang) {
    var i = S.doc.pages.indexOf(en.trang);
    if (i >= 0 && i !== S.pageIndex) await A.gotoPage(i);
  }
  var p0 = curPage(), w0 = p0 && p0.w, h0 = p0 && p0.h;
  await en[lam]();
  sang.push(en);
  A.sauLichSu();
  var p1 = curPage();
  if (p1 && (p1 !== p0 || p1.w !== w0 || p1.h !== h0)) A.vuaManHinh();
}
A.undo = function () { return chayLichSu(H.undo, H.redo, 'undo'); };
A.redo = function () { return chayLichSu(H.redo, H.undo, 'redo'); };
A.sauLichSu = function () {
  var p = curPage();
  if (S.sel && (!p || S.sel.mask.width !== p.w || S.sel.mask.height !== p.h)) S.sel = null;
  S.crop = null;
  if (S.doc) S.doc.dirty = true;
  A.capNhat();
};

/* ---------- Thông báo, chờ ---------- */
A.toast = function (msg, loi) {
  var e = h('div', { class: 'tb' + (loi ? ' loi' : ''), text: msg });
  $('#thong-bao').append(e);
  setTimeout(function () { e.remove(); }, loi ? 7000 : 3800);
};
A.loi = function (e) {
  console.error(e);
  A.toast((e && e.message) || String(e), true);
};
var _ban = 0;
A.ban = function (chu) { _ban++; $('#chu-ban').textContent = chu || 'Đang xử lý…'; $('#ban-rong').hidden = false; };
A.het = function () { _ban = Math.max(0, _ban - 1); if (!_ban) $('#ban-rong').hidden = true; };
/* Chạy một việc nặng có hiện vòng chờ; lỗi thì báo, không làm treo giao diện */
A.chay = async function (chu, fn) {
  A.ban(chu);
  await new Promise(function (r) { requestAnimationFrame(function () { setTimeout(r, 0); }); });
  try { return await fn(); } catch (e) { A.loi(e); } finally { A.het(); }
};
