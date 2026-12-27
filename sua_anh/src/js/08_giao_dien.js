'use strict';
/* =====================================================================
 * Giao diện: hộp thoại, menu, hộp công cụ, bảng tùy chọn, bảng lớp,
 * dải trang PDF, kho dấu / chữ ký, mở file, kéo thả, dán, phím tắt.
 * ===================================================================== */

/* ---------- Hộp thoại ---------- */
var hopMo = null;
A.hopThoai = function (o) {
  if (hopMo && !hopMo.dangLam) A.huyTam();
  var nen = $('#nen-hop-thoai'), bao, xong = new Promise(function (r) { bao = r; });
  var chan = h('div', { class: 'chan' });
  var hop = h('div', { class: 'hop-thoai' + (o.rong ? ' rong' : ''), role: 'dialog' },
    h('h3', { text: o.tieuDe }), h('div', { class: 'noi-dung' }, o.than), chan);
  var api = {
    nut: o.nut, xong: xong,
    dong: function (kq) {
      if (hopMo === api) { hopMo = null; nen.hidden = true; nen.replaceChildren(); nen.className = ''; }
      bao(kq);
    },
    bam: function (b) {
      if (api.dangLam) return;
      var kq;
      if (b.lam) {
        api.dangLam = true;            // trong lúc nút đang chạy, không để việc khác tự "hủy" hộp thoại này
        try { kq = b.lam(); } catch (e) { api.dangLam = false; A.loi(e); return; }
        api.dangLam = false;
        if (kq === false) return;
      }
      api.dong(b.giaTri !== undefined ? b.giaTri : kq);
    },
  };
  var nutChinh = null;
  o.nut.forEach(function (b) {
    var e = h('button', { text: b.ten, class: b.chinh ? 'nut-chinh' : '', onclick: function () { api.bam(b); } });
    if (b.chinh) nutChinh = e;
    chan.append(e);
  });
  nen.className = o.benCanh ? 'ben-canh' : '';
  nen.replaceChildren(hop); nen.hidden = false; hopMo = api;
  var o1 = hop.querySelector('.noi-dung input[type=text], .noi-dung input[type=password], .noi-dung input[type=number]');
  if (o.tieuDiem !== false && o1 && !o.benCanh) { o1.focus(); o1.select && o1.select(); } else if (nutChinh) nutChinh.focus();
  return api;
};
/* Hủy mọi trạng thái tạm (hộp thoại đang mở, xem thử) */
A.huyTam = function () {
  if (!hopMo || hopMo.dangLam) return;
  var b = hopMo.nut.filter(function (x) { return x.huy; })[0];
  if (b) hopMo.bam(b); else hopMo.dong();
};
A.thongBaoHop = function (tieuDe, chu) {
  return A.hopThoai({ tieuDe: tieuDe, than: [h('p', { text: chu })], nut: [{ ten: 'Đã hiểu', chinh: true, huy: true }] }).xong;
};
A.hoiCoKhong = function (chu, tenDongY) {
  return A.hopThoai({ tieuDe: 'Xác nhận', than: [h('p', { text: chu })], nut: [{ ten: 'Hủy', huy: true }, { ten: tenDongY || 'Đồng ý', chinh: true, giaTri: true }] }).xong;
};
A.hoiChu = function (chu, macDinh, matKhau) {
  var o = h('input', { type: matKhau ? 'password' : 'text', value: macDinh || '', style: 'width:100%' });
  return A.hopThoai({
    tieuDe: 'Nhập', than: [h('p', { text: chu }), o],
    nut: [{ ten: 'Hủy', huy: true, giaTri: null }, { ten: 'Đồng ý', chinh: true, lam: function () { return o.value; } }],
  }).xong.then(function (v) { return v === undefined ? null : v; });
};
A.truot = function (nhan, min, max, gt, buoc, khiDoi, donVi) {
  var dv = donVi || '', so = h('b', { text: gt + dv });
  var r = h('input', { type: 'range', min: min, max: max, step: buoc || 1, value: gt });
  r.addEventListener('input', function () { so.textContent = r.value + dv; if (khiDoi) khiDoi(+r.value); });
  var e = h('div', { class: 'hang-truot' }, h('div', { class: 'dau' }, h('span', { text: nhan }), so), r);
  e.gia = function () { return +r.value; };
  e.dat = function (v) { r.value = v; so.textContent = r.value + dv; };
  return e;
};
function nut(ten, lam, tieuDe, lop) { return h('button', { text: ten, onclick: lam, title: tieuDe || '', class: lop || '' }); }

/* ---------- Mở file ---------- */
function chonFile(loai, nhieu, khiCo) {
  var o = $('#chon-file');
  o.value = ''; o.accept = loai; o.multiple = !!nhieu;
  o.onchange = function () { if (o.files && o.files.length) khiCo(Array.from(o.files)); };
  o.click();
}
function boDuoi(ten) { return String(ten || 'Ảnh').replace(/\.[a-z0-9]{2,5}$/i, ''); }
async function moFileMoi(file) {
  if (S.doc && S.doc.dirty) {
    var ok = await A.hoiCoKhong('File đang mở có thay đổi chưa lưu. Mở file mới thì các thay đổi đó sẽ mất.', 'Vẫn mở file mới');
    if (!ok) return;
  }
  await A.chay('Đang mở file…', function () { return A.openFile(file); });
}
A.moFileMoi = moFileMoi;
async function chenAnh(files) {
  for (var i = 0; i < files.length; i++) {
    try {
      var c = await A.decodeImage(files[i]);
      A.addLayer(c, boDuoi(files[i].name), { label: 'Chèn ảnh', toiDa: 0.5 });
    } catch (e) { A.loi(e); }
  }
}
A.lenhMo = function () { chonFile('image/*,application/pdf,.pdf,.psd,.suaanh', false, function (f) { moFileMoi(f[0]); }); };
A.lenhChen = function () {
  if (!S.doc) return A.lenhMo();
  chonFile('image/*', true, chenAnh);
};
A.lenhDong = async function () {
  if (!S.doc) return;
  if (S.doc.dirty && !(await A.hoiCoKhong('File có thay đổi chưa lưu. Đóng thì các thay đổi đó sẽ mất.', 'Vẫn đóng'))) return;
  datTaiLieu(null);
};
A.lenhLuu = function () {
  var d = S.doc; if (!d) return;
  if (d.kind === 'pdf') return A.xuatPdf();
  return A.luuAnh(/\.jpe?g$/i.test(d.name) ? 'jpg' : 'png');
};
A.lenhDpi = function () {
  var o = h('select', null, [150, 200, 300].map(function (v) {
    return h('option', { value: v, text: v + ' dpi' + (v === 150 ? ' – nhẹ máy' : v === 200 ? ' – cân bằng (nên dùng)' : ' – nét nhất, nặng máy') });
  }));
  o.value = S.pdfDpi;
  A.hopThoai({
    tieuDe: 'Độ nét khi mở PDF', than: [
      h('p', { text: 'Áp dụng cho lần mở PDF tiếp theo. Chỉ ảnh hưởng tới trang nào anh/chị sửa trực tiếp trên ảnh (tẩy, vẽ, cắt). Trang chỉ dán thêm dấu, chữ ký, chữ thì luôn giữ nguyên chất lượng gốc.' }),
      h('div', { class: 'hang' }, h('label', { text: 'Độ nét' }), o)],
    nut: [{ ten: 'Hủy', huy: true }, { ten: 'Đồng ý', chinh: true, lam: function () { S.pdfDpi = +o.value; try { localStorage.setItem('sua-anh.dpi', S.pdfDpi); } catch (_) {} dungMenu(); } }],
  });
};
A.lenhDoiCo = function () {
  var p = curPage(); if (!p) return;
  var tl = p.w / p.h;
  var oW = h('input', { type: 'number', min: 1, value: p.w }), oH = h('input', { type: 'number', min: 1, value: p.h });
  var oPt = h('input', { type: 'number', min: 1, max: 800, value: 100 }), oKhoa = h('input', { type: 'checkbox', checked: true });
  oW.oninput = function () { if (oKhoa.checked) oH.value = Math.max(1, Math.round(oW.value / tl)); oPt.value = Math.round(oW.value / p.w * 100); };
  oH.oninput = function () { if (oKhoa.checked) oW.value = Math.max(1, Math.round(oH.value * tl)); oPt.value = Math.round(oW.value / p.w * 100); };
  oPt.oninput = function () { oW.value = Math.max(1, Math.round(p.w * oPt.value / 100)); oH.value = Math.max(1, Math.round(p.h * oPt.value / 100)); };
  A.hopThoai({
    tieuDe: 'Đổi kích thước ảnh', than: [
      h('p', { class: 'ghi-chu', text: 'Hiện tại: ' + p.w + ' × ' + p.h + ' điểm ảnh.' + (p.scale ? ' Kích thước khi in không đổi, chỉ đổi độ nét.' : '') }),
      h('div', { class: 'hang' }, h('label', { text: 'Rộng' }), oW, h('label', { text: 'Cao' }), oH, h('span', { text: 'điểm ảnh' })),
      h('div', { class: 'hang' }, h('label', { text: 'Tỉ lệ' }), oPt, h('span', { text: '%' })),
      h('label', { class: 'hang' }, oKhoa, 'Giữ tỉ lệ rộng / cao')],
    nut: [{ ten: 'Hủy', huy: true }, { ten: 'Đổi', chinh: true, lam: function () { A.doiCoAnh(+oW.value, +oH.value); } }],
  });
};
/* Hộp hỏi "các trang nào": trả về danh sách trang hoặc null nếu hủy. them: các dòng thêm vào hộp; kiemTra(ds) trả về chuỗi lỗi nếu có */
function hoiTrang(tieuDe, loiDan, macDinh, tenNut, them) {
  var n = S.doc.pages.length;
  var o = h('input', { type: 'text', value: macDinh || String(S.pageIndex + 1), style: 'flex:1' }), ds = null;
  return A.hopThoai({
    tieuDe: tieuDe, than: [h('p', { text: loiDan }),
      h('div', { class: 'hang' }, h('label', { text: 'Các trang' }), o),
      h('p', { class: 'ghi-chu', text: 'Ví dụ: 1-3, 5, 8-' + n + '. Tài liệu có ' + n + ' trang, đang xem trang ' + (S.pageIndex + 1) + '.' })].concat(them || []),
    nut: [{ ten: 'Hủy', huy: true, giaTri: null }, {
      ten: tenNut, chinh: true, lam: function () {
        ds = docKhoang(o.value, n);
        if (!ds) { A.toast('Chưa đọc được danh sách trang. Viết kiểu: 1-3, 5', true); return false; }
        return ds;
      },
    }],
  }).xong.then(function (v) { return v || null; });
}
A.lenhXoaTrang = async function () {
  if (!S.doc) return;
  if (S.doc.pages.length < 2) return A.toast('Tài liệu chỉ có một trang.');
  var ds = await hoiTrang('Xóa trang', 'Xóa các trang sau khỏi tài liệu (file gốc không bị ảnh hưởng, hoàn tác được bằng Ctrl+Z):', null, 'Xóa');
  if (ds) await A.chay('Đang xóa trang…', function () { return A.xoaTrang(ds); });
};
A.lenhXoayNhieu = async function () {
  if (!S.doc) return;
  var oGoc = h('select', null, h('option', { value: 90, text: 'Sang phải 90°' }), h('option', { value: 270, text: 'Sang trái 90°' }), h('option', { value: 180, text: '180°' }));
  var ds = await hoiTrang('Xoay nhiều trang', 'Xoay các trang sau:', '1-' + S.doc.pages.length, 'Xoay', [h('div', { class: 'hang' }, h('label', { text: 'Góc xoay' }), oGoc)]);
  if (ds) await A.chay('Đang xoay trang…', function () { return A.xoayTrang(+oGoc.value, ds); });
};
A.lenhTachTrang = async function () {
  if (!S.doc) return;
  var ds = await hoiTrang('Tách trang ra file PDF riêng', 'Lưu các trang sau thành một file PDF mới (tài liệu đang mở giữ nguyên):', null, 'Tách và lưu…');
  if (!ds) return;
  var so = ds.map(function (p) { return S.doc.pages.indexOf(p) + 1; });
  await A.xuatPdf(ds, '_trang-' + (so.length > 3 ? so[0] + '-' + so[so.length - 1] : so.join('-')));
};
A.lenhChenTrang = function () {
  if (!S.doc) return A.lenhMo();
  chonFile('image/*,application/pdf,.pdf', true, function (files) { A.chay('Đang chèn trang…', function () { return A.chenTrang(files); }); });
};
A.lenhDanNhieuTrang = async function () {
  var L = activeLayer(); if (!L) return;
  if (L.isBase) return A.toast('Hãy chọn lớp dấu / chữ ký cần dán (ở bảng Lớp), không phải trang gốc.', true);
  if (S.doc.pages.length < 2) return A.toast('Tài liệu chỉ có một trang.');
  var ds = await hoiTrang('Dán lớp lên nhiều trang', 'Dán lớp "' + L.name + '" lên các trang sau, cùng vị trí và cùng cỡ như ở trang đang xem:', '1-' + S.doc.pages.length, 'Dán');
  if (!ds) return;
  var n = A.danNhieuTrang(ds);
  if (n) A.toast('Đã dán lên ' + n + ' trang. Muốn chỉnh riêng trang nào thì mở trang đó.');
};
A.lenhGiapLai = async function () {
  var L = activeLayer(); if (!L) return;
  if (L.isBase) return A.toast('Hãy đặt con dấu lên trang (bấm hình trong kho) rồi chọn lớp dấu đó trước.', true);
  if (S.doc.pages.length < 2) return A.toast('Dấu giáp lai cần tài liệu từ 2 trang trở lên.');
  var oToiDa = h('input', { type: 'number', min: 2, max: 50, value: 5 });
  var oViTri = h('input', { type: 'number', min: 0, max: 100, value: 50 });
  var oBo = h('input', { type: 'checkbox', checked: true });
  var ds = await hoiTrang('Đóng dấu giáp lai', 'Chia hình con dấu "' + L.name + '" thành các dải dọc, mỗi trang một dải áp sát mép phải:', '1-' + S.doc.pages.length, 'Đóng dấu', [
    h('div', { class: 'hang' }, h('label', { text: 'Mỗi con dấu chia cho tối đa' }), oToiDa, h('span', { text: 'trang' })),
    h('div', { class: 'hang' }, h('label', { text: 'Vị trí theo chiều cao trang' }), oViTri, h('span', { text: '% (50 = giữa mép phải)' })),
    h('label', { class: 'hang' }, oBo, 'Bỏ hình con dấu nguyên khỏi trang đang xem sau khi chia'),
    h('p', { class: 'ghi-chu', text: 'Mặc định theo cách đóng trên giấy: giữa mép phải, mỗi dấu tối đa 5 tờ. Cỡ dấu lấy đúng theo lớp đang chọn.' })]);
  if (!ds) return;
  var nhom = A.giapLai(ds, +oToiDa.value, clamp(+oViTri.value || 50, 0, 100) / 100, oBo.checked);
  if (nhom) A.toast('Đã đóng dấu giáp lai cho ' + ds.length + ' trang (' + nhom + ' con dấu).');
};

A.lenhHuongDan = function () {
  function buoc(td, ds) { return [h('p', null, h('b', { text: td })), h('ol', { style: 'margin:4px 0 10px;padding-left:20px' }, ds.map(function (d) { return h('li', { text: d }); }))]; }
  A.hopThoai({
    tieuDe: 'Hướng dẫn nhanh', rong: true, than: [].concat(
      buoc('Tách dấu hoặc chữ ký ra nền trong suốt', [
        'Mở file có dấu / chữ ký (ảnh scan hoặc PDF).',
        'Chọn công cụ "Chọn vùng" (phím M), kéo một khung quanh dấu hoặc chữ ký.',
        'Bấm nút xanh "Tách dấu / chữ ký". Xem thử, chỉnh độ nhạy nếu cần, bấm "Tách".',
        'Hình đã tách nằm trong "Kho dấu, chữ ký" ở góc dưới bên phải, dùng lại được cho các lần sau.']),
      buoc('Dán dấu / chữ ký vào file PDF khác', [
        'Mở file PDF cần dán (kho vẫn giữ nguyên).',
        'Bấm vào hình trong kho: hình hiện giữa trang, đúng cỡ thật. Kéo tới chỗ cần đặt; kéo góc để đổi cỡ, kéo chấm tròn để xoay.',
        'Muốn dấu trông như đóng đè lên chữ ký: ở bảng Lớp chọn kiểu hòa trộn "Nhân (đóng đè)".',
        'Bấm "Lưu…" để xuất PDF. Khổ trang và nội dung gốc giữ nguyên, file gốc không bị ghi đè.']),
      buoc('Tài liệu nhiều trang (menu Trang)', [
        'Dán một dấu / chữ ký lên nhiều trang: đặt nó ở một trang cho đúng chỗ, chọn lớp đó, rồi Trang → "Dán lớp đang chọn lên nhiều trang".',
        'Dấu giáp lai: bấm hình con dấu trong kho để đặt lên trang, rồi Trang → "Đóng dấu giáp lai bằng lớp đang chọn". Con dấu được chia thành các dải, mỗi trang một dải sát mép phải.',
        'Xoay, xóa, đổi thứ tự trang, chèn trang từ file PDF / ảnh khác, tách vài trang ra file riêng: đều ở menu Trang. Trang chỉ xoay hoặc dán thêm lớp thì nội dung gốc giữ nguyên chất lượng.']),
      buoc('Làm dở, hôm sau làm tiếp', [
        'Tệp → "Lưu bản đang sửa, giữ đủ các lớp (.suaanh)" (Ctrl+Shift+S). Hôm sau mở file .suaanh đó là có lại đủ các trang và các lớp.',
        'File Photoshop (.psd) mở được như ảnh thường, mỗi lớp của Photoshop thành một lớp ở đây.']),
      buoc('Đưa vào Word', [
        'Chọn lớp dấu / chữ ký, vào Tệp → "Lưu lớp đang chọn thành PNG". Trong Word: Insert → Pictures, đặt kiểu bao chữ "In Front of Text".']),
      buoc('Sửa ảnh thường', [
        'Cắt xén (C), đổi kích thước, xoay, chỉnh sáng / tương phản trong menu Ảnh và Chỉnh màu.',
        'Xóa nền một màu: công cụ "Chọn theo màu" (W), bấm vào nền rồi nhấn Delete.',
        'Che vết bẩn: công cụ "Sao chép vùng" (S), giữ Alt bấm vào chỗ sạch rồi tô lên vết bẩn.',
        'Làm sai thì Ctrl+Z để quay lại.']),
      [h('p', { class: 'ghi-chu', text: 'Phím tắt: V di chuyển · M chọn vùng · W chọn theo màu · C cắt · B bút · E tẩy · S sao chép vùng · T chữ · I hút màu · H kéo trang · Ctrl+lăn chuột phóng to · Space+kéo để dời · Ctrl+Z hoàn tác · Ctrl+S lưu · Ctrl+J tách vùng chọn thành lớp · Delete xóa.' }),
        h('p', { class: 'ghi-chu', text: 'Sửa Ảnh phiên bản ' + A.PHIEN_BAN + '. File chỉ xử lý trên máy này. Dùng thư viện mã nguồn mở pdf.js (Apache-2.0) và pdf-lib (MIT).' })]),
    nut: [{ ten: 'Đóng', chinh: true, huy: true }],
  });
};

/* ---------- Menu ---------- */
function dungMenu() {
  var c = function (k) { return function () { A.moChinhMau(k); }; };
  var x = function (k) { return function () { A.xoayLat(k); }; };
  var M = [
    ['Tệp', [
      ['Mở ảnh hoặc PDF…', 'Ctrl+O', A.lenhMo, 1],
      ['Chèn ảnh thành lớp mới…', '', A.lenhChen],
      null,
      ['Lưu (cùng loại với file gốc)…', 'Ctrl+S', A.lenhLuu],
      ['Lưu ảnh PNG…', '', function () { A.luuAnh('png'); }],
      ['Lưu ảnh JPG…', '', function () { A.luuAnh('jpg'); }],
      ['Xuất PDF…', '', function () { return A.xuatPdf(); }],
      ['Lưu bản đang sửa, giữ đủ các lớp (.suaanh)…', 'Ctrl+Shift+S', A.luuDuAn],
      null,
      ['Lưu lớp đang chọn thành PNG nền trong suốt…', '', A.luuLopPng],
      ['Chép lớp / vùng chọn', 'Ctrl+C', A.chepLop],
      null,
      ['Độ nét khi mở PDF: ' + S.pdfDpi + ' dpi…', '', A.lenhDpi, 1],
      ['Đóng file', '', A.lenhDong],
    ]],
    ['Sửa', [
      ['Hoàn tác', 'Ctrl+Z', A.undo], ['Làm lại', 'Ctrl+Y', A.redo],
      null,
      ['Chọn tất cả', 'Ctrl+A', A.chonTatCa], ['Bỏ chọn', 'Ctrl+D', A.boChon], ['Đảo vùng chọn', 'Ctrl+Shift+I', A.daoVungChon],
      null,
      ['Xóa trong vùng chọn', 'Delete', A.xoaVungChon],
      ['Tô màu vùng chọn', '', function () { A.toVungChon(S.fg); }],
      ['Sao chép vùng chọn thành lớp mới', 'Ctrl+J', function () { A.tachVungChon(false); }],
      ['Cắt vùng chọn thành lớp mới', 'Ctrl+Shift+J', function () { A.tachVungChon(true); }],
    ]],
    ['Ảnh', [
      ['Cắt xén theo vùng chọn', '', A.catTheoVungChon],
      ['Đổi kích thước ảnh…', '', A.lenhDoiCo],
      null,
      ['Xoay phải 90°', '', x('phai')], ['Xoay trái 90°', '', x('trai')], ['Xoay 180°', '', x('180')],
      ['Lật ngang', '', x('ngang')], ['Lật dọc', '', x('doc')],
      null,
      ['Ép phẳng các lớp thành một', '', A.epPhang],
    ]],
    ['Trang', [
      ['Xoay trang này sang phải 90°', '', function () { return A.chay('Đang xoay trang…', function () { return A.xoayTrang(90); }); }],
      ['Xoay trang này sang trái 90°', '', function () { return A.chay('Đang xoay trang…', function () { return A.xoayTrang(270); }); }],
      ['Xoay nhiều trang…', '', A.lenhXoayNhieu],
      null,
      ['Đưa trang này lên trước', '', function () { return A.chuyenTrang(-1); }],
      ['Đưa trang này ra sau', '', function () { return A.chuyenTrang(1); }],
      ['Xóa trang…', '', A.lenhXoaTrang],
      null,
      ['Chèn trang từ file PDF / ảnh khác…', '', A.lenhChenTrang],
      ['Thêm trang trắng', '', A.themTrangTrang],
      ['Tách trang ra file PDF riêng…', '', A.lenhTachTrang],
      null,
      ['Dán lớp đang chọn lên nhiều trang…', '', A.lenhDanNhieuTrang],
      ['Đóng dấu giáp lai bằng lớp đang chọn…', '', A.lenhGiapLai],
    ]],
    ['Chỉnh màu', [
      ['Sáng / Tương phản…', '', c('sang')],
      ['Làm trắng nền giấy, đậm chữ…', '', c('giay')],
      ['Màu sắc…', '', c('mau')],
      ['Đen trắng', '', function () { A.chinhNgay('Đen trắng', 'grayscale(1)'); }],
      ['Âm bản', '', function () { A.chinhNgay('Âm bản', 'invert(1)'); }],
      null,
      ['Làm nét…', '', c('net')], ['Làm mờ…', '', c('mo')],
    ]],
    ['Dấu & chữ ký', [
      ['Tách dấu / chữ ký ra nền trong suốt…', '', A.tachNhanh],
      ['Lưu lớp đang chọn vào kho', '', A.khoLuuLop],
      ['Thêm vào kho từ file ảnh…', '', A.khoTuFile, 1],
      null,
      ['Dán lớp đang chọn lên nhiều trang…', '', A.lenhDanNhieuTrang],
      ['Đóng dấu giáp lai bằng lớp đang chọn…', '', A.lenhGiapLai],
      null,
      ['Lưu lớp đang chọn thành PNG nền trong suốt…', '', A.luuLopPng],
    ]],
    ['Trợ giúp', [['Hướng dẫn nhanh', 'F1', A.lenhHuongDan, 1]]],
  ];
  var thanh = $('#menu'); thanh.replaceChildren();
  M.forEach(function (m) {
    var bang = h('div', { class: 'bang-menu' });
    m[1].forEach(function (it) {
      if (!it) return bang.append(h('hr'));
      bang.append(h('button', {
        'data-can-file': it[3] ? null : '1',
        onclick: function () { dongMenu(); Promise.resolve().then(it[2]).catch(A.loi); },
      }, h('span', { text: it[0] }), h('span', { class: 'phim', text: it[1] })));
    });
    var muc = h('div', { class: 'muc-menu' }, h('button', {
      text: m[0],
      onclick: function (e) { e.stopPropagation(); var mo = muc.classList.contains('mo'); dongMenu(); if (!mo) moMenu(muc); },
      onmouseenter: function () { if ($('.muc-menu.mo') && !muc.classList.contains('mo')) { dongMenu(); moMenu(muc); } },
    }), bang);
    thanh.append(muc);
  });
}
function moMenu(muc) {
  muc.classList.add('mo');
  muc.querySelectorAll('[data-can-file]').forEach(function (b) { b.disabled = !S.doc; });
}
function dongMenu() { document.querySelectorAll('.muc-menu.mo').forEach(function (m) { m.classList.remove('mo'); }); }

/* ---------- Hộp công cụ ---------- */
function dungHopCongCu() {
  var hop = $('#hop-cong-cu'); hop.replaceChildren();
  CONG_CU.forEach(function (t) {
    if (!t) return hop.append(h('div', { class: 'ngan' }));
    hop.append(h('button', {
      'data-cc': t.id, title: t.ten + ' (' + t.phim + ')', 'aria-label': t.ten,
      html: '<svg viewBox="0 0 24 24">' + t.icon + '</svg>', onclick: function () { A.chonCongCu(t.id); },
    }));
  });
  hop.append(h('div', { class: 'ngan' }),
    h('input', { type: 'color', id: 'o-mau-chinh', title: 'Màu vẽ', value: S.fg, oninput: function (e) { A.datMau(e.target.value); } }));
}
A.datMau = function (hex) {
  S.fg = hex;
  document.querySelectorAll('.o-mau-ve, #o-mau-chinh').forEach(function (o) { if (o.value !== hex) o.value = hex; });
};

/* ---------- Bảng tùy chọn của công cụ ---------- */
var _oLop = null;       // các ô số của lớp đang chọn (để cập nhật khi đang kéo)
var _oCat = null;
function soLop(L) {
  var p = curPage(), w = L.canvas.width * Math.abs(L.sx), hh = L.canvas.height * Math.abs(L.sy);
  if (p.scale) { var k = 25.4 / (72 * p.scale); return { w: w * k, h: hh * k, dv: 'mm', le: 1 }; }
  return { w: w, h: hh, dv: 'px', le: 0 };
}
A.capNhatSoLop = function () {
  var L = activeLayer(); if (!_oLop || !L) return;
  var s = soLop(L);
  _oLop.w.value = s.w.toFixed(s.le); _oLop.h.value = s.h.toFixed(s.le);
  var g = L.rot * 180 / Math.PI; g = ((g + 180) % 360 + 360) % 360 - 180;
  _oLop.g.value = (Math.round(g * 10) / 10).toString();
};
A.capNhatSoCat = function () {
  if (_oCat) _oCat.textContent = S.crop ? Math.round(S.crop.w) + ' × ' + Math.round(S.crop.h) + ' điểm ảnh' : 'Chưa đặt khung cắt';
};
function nutVungChon() {
  return h('div', { class: 'nut-day' },
    nut('Xóa (Delete)', A.xoaVungChon, 'Xóa phần đã chọn trên lớp đang chọn thành trong suốt'),
    nut('Tô màu', function () { A.toVungChon(S.fg); }, 'Tô phần đã chọn bằng màu vẽ'),
    nut('Đảo vùng chọn', A.daoVungChon), nut('Bỏ chọn', A.boChon),
    nut('Tách thành lớp mới', function () { A.tachVungChon(false); }, 'Sao chép phần đã chọn ra một lớp riêng (Ctrl+J)'),
    nut('Cắt xén theo vùng chọn', A.catTheoVungChon),
    nut('Tách dấu / chữ ký…', A.tachNhanh, 'Tách phần mực trong vùng chọn ra nền trong suốt', 'nut-chinh'));
}
function oMauVe() {
  return h('div', { class: 'hang' }, h('label', { text: 'Màu' }),
    h('input', { type: 'color', class: 'o-mau-ve', value: S.fg, oninput: function (e) { A.datMau(e.target.value); } }));
}
function tuyChonBut(coMau, ghiChu) {
  return [
    A.truot('Cỡ', 1, 400, S.brush.size, 1, function (v) { S.brush.size = v; A.renderPhu(); }, ' px'),
    A.truot('Độ mềm của mép', 0, 100, S.brush.soft, 5, function (v) { S.brush.soft = v; }, '%'),
    coMau ? oMauVe() : null,
    ghiChu ? h('p', { class: 'ghi-chu', text: ghiChu }) : null,
  ];
}
var PHONG = ['Times New Roman', 'Arial', 'Tahoma', 'Calibri', 'Cambria', 'Verdana', 'Courier New'];
function tuyChonChu() {
  var p = curPage(), L = activeLayer(), laLop = !!(L && L.kind === 'text'), t = laLop ? L.text : S.text, snap = null;
  function doi(fn, chotLuon) {
    if (laLop) {
      if (!snap) snap = snapPage(p);
      fn(L.text); capNhatLopChu(L); A.render();
      if (chotLuon) chot();
    }
    var cu = S.text.content; fn(S.text); delete S.text.content; if (cu !== undefined) S.text.content = cu;
  }
  function chot() { if (snap) { pushSnap('Sửa chữ', snap); snap = null; A.capNhatLop(); A.henThumb(); } }
  var ta = h('textarea', { id: 'o-chu', placeholder: 'Bấm vào trang để đặt chữ, rồi gõ nội dung ở đây', disabled: !laLop });
  ta.value = laLop ? t.content : '';
  ta.addEventListener('input', function () { doi(function (x) { x.content = ta.value; }); });
  ta.addEventListener('blur', chot);
  var oPhong = h('select', { onchange: function () { doi(function (x) { x.font = oPhong.value; }, true); } }, PHONG.map(function (f) { return h('option', { value: f, text: f }); }));
  oPhong.value = t.font;
  var oCo = h('input', { type: 'number', min: 1, max: 2000, step: 0.5, value: t.size, onchange: function () { var v = clamp(+oCo.value || 12, 1, 2000); doi(function (x) { x.size = v; }, true); } });
  var oMau = h('input', { type: 'color', value: t.color, oninput: function () { doi(function (x) { x.color = oMau.value; }); }, onchange: chot });
  var oDam = h('input', { type: 'checkbox', checked: t.bold, onchange: function () { doi(function (x) { x.bold = oDam.checked; }, true); } });
  var oNghieng = h('input', { type: 'checkbox', checked: t.italic, onchange: function () { doi(function (x) { x.italic = oNghieng.checked; }, true); } });
  var oCan = h('select', { onchange: function () { doi(function (x) { x.align = oCan.value; }, true); } },
    h('option', { value: 'left', text: 'Căn trái' }), h('option', { value: 'center', text: 'Căn giữa' }), h('option', { value: 'right', text: 'Căn phải' }));
  oCan.value = t.align;
  return [ta,
    h('div', { class: 'hang' }, h('label', { text: 'Phông' }), oPhong),
    h('div', { class: 'hang' }, h('label', { text: 'Cỡ' }), oCo, h('span', { text: p && p.scale ? 'pt' : 'px' }), h('label', { text: 'Màu' }), oMau),
    h('div', { class: 'hang' }, h('label', null, oDam, ' Đậm'), h('label', null, oNghieng, ' Nghiêng'), oCan),
    h('p', { class: 'ghi-chu', text: laLop ? 'Đang sửa lớp chữ đã chọn. Dùng công cụ Di chuyển (V) để dời chữ.' : 'Bấm vào trang để thêm chữ mới, hoặc bấm vào chữ có sẵn để sửa.' })];
}
A.vaoOChu = function (chonHet) {
  var ta = $('#o-chu'); if (!ta) return;
  setTimeout(function () { ta.focus(); if (chonHet) ta.select(); }, 0);
};
function tuyChonDiChuyen() {
  var L = activeLayer(), p = curPage();
  if (!L) return [h('p', { class: 'ghi-chu', text: 'Chưa chọn lớp nào.' })];
  var s = soLop(L), khoa = L.locked;
  var oW = h('input', { type: 'number', step: s.le ? 0.1 : 1, min: 0.1, disabled: khoa, onchange: function () { var v = +oW.value, f = v / soLop(L).w; if (v > 0 && isFinite(f)) A.suaLop('Đổi cỡ lớp', function (l) { l.sx *= f; l.sy *= f; }); } });
  var oH = h('input', { type: 'number', step: s.le ? 0.1 : 1, min: 0.1, disabled: khoa, onchange: function () { var v = +oH.value, f = v / soLop(L).h; if (v > 0 && isFinite(f)) A.suaLop('Đổi cỡ lớp', function (l) { l.sx *= f; l.sy *= f; }); } });
  var oG = h('input', { type: 'number', step: 0.1, disabled: khoa, onchange: function () { var v = +oG.value || 0; A.suaLop('Xoay lớp', function (l) { l.rot = v * Math.PI / 180; }); } });
  _oLop = { w: oW, h: oH, g: oG };
  var kq = [
    h('div', { class: 'hang' }, h('label', { text: 'Rộng' }), oW, h('label', { text: 'Cao' }), oH, h('span', { text: s.dv })),
    h('div', { class: 'hang' }, h('label', { text: 'Góc xoay' }), oG, h('span', { text: '°' })),
  ];
  if (khoa) kq.push(h('p', { class: 'ghi-chu', text: L.isBase ? 'Đây là trang gốc của PDF, vị trí luôn cố định. Dán dấu, chữ ký, ảnh, chữ lên trên nó.' : 'Lớp này đang khóa vị trí. Bấm ổ khóa ở bảng Lớp nếu muốn dời.' }));
  else kq.push(h('div', { class: 'nut-day' },
    nut('Lật ngang', function () { A.suaLop('Lật lớp', function (l) { l.sx = -l.sx; }); }),
    nut('Lật dọc', function () { A.suaLop('Lật lớp', function (l) { l.sy = -l.sy; }); }),
    nut('Xoay 90°', function () { A.suaLop('Xoay lớp', function (l) { l.rot += Math.PI / 2; }); }),
    nut('Ra giữa trang', function () { A.suaLop('Di chuyển lớp', function (l) { l.cx = p.w / 2; l.cy = p.h / 2; }); })));
  A.capNhatSoLop();
  return kq;
}
function tuyChonCat() {
  var o = h('select', { onchange: function () { S.cropRatio = +o.value; S.crop = null; A.renderPhu(); A.capNhatSoCat(); } },
    [['0', 'Tự do'], ['1', 'Vuông 1 : 1'], ['0.75', 'Ảnh thẻ 3 × 4'], ['0.6667', 'Ảnh thẻ 4 × 6'], ['0.7071', 'A4 dọc'], ['1.4142', 'A4 ngang'], ['1.3333', '4 : 3'], ['1.7778', '16 : 9']]
      .map(function (v) { return h('option', { value: v[0], text: v[1] }); }));
  o.value = String(S.cropRatio);
  _oCat = h('span');
  A.capNhatSoCat();
  return [h('div', { class: 'hang' }, h('label', { text: 'Tỉ lệ khung' }), o), h('div', { class: 'hang' }, _oCat),
    h('div', { class: 'nut-day' }, nut('Cắt (Enter)', A.apDungCat, '', 'nut-chinh'), nut('Bỏ (Esc)', function () { S.crop = null; A.renderPhu(); A.capNhatSoCat(); }))];
}
A.capNhatCongCu = function () {
  var t = CONG_CU.filter(function (x) { return x && x.id === S.tool; })[0];
  document.querySelectorAll('#hop-cong-cu button[data-cc]').forEach(function (b) { b.classList.toggle('chon', b.getAttribute('data-cc') === S.tool); });
  $('#td-tuy-chon').textContent = t.ten;
  $('#goi-y').textContent = S.doc ? t.goiY : 'Mở một ảnh hoặc file PDF để bắt đầu.';
  var hop = $('#tuy-chon'), ds;
  _oLop = null; _oCat = null;
  if (!S.doc) ds = [h('p', { class: 'ghi-chu', text: 'Chưa mở file nào.' })];
  else if (S.tool === 'move') ds = tuyChonDiChuyen();
  else if (S.tool === 'select') ds = [h('p', { class: 'ghi-chu', text: S.sel ? 'Đang có vùng chọn ' + S.sel.bbox.w + ' × ' + S.sel.bbox.h + ' điểm ảnh.' : 'Kéo trên ảnh để chọn một vùng.' }), nutVungChon()];
  else if (S.tool === 'wand') ds = [
    A.truot('Dung sai màu (cao = chọn rộng hơn)', 0, 120, S.wand.tol, 1, function (v) { S.wand.tol = v; }),
    h('label', { class: 'hang' }, h('input', { type: 'checkbox', checked: S.wand.contiguous, onchange: function (e) { S.wand.contiguous = e.target.checked; } }), 'Chỉ chọn vùng liền nhau'),
    A.truot('Nới rộng vùng chọn', 0, 6, S.wand.expand, 1, function (v) { S.wand.expand = v; }, ' px'),
    A.truot('Làm mềm mép', 0, 6, S.wand.feather, 1, function (v) { S.wand.feather = v; }, ' px'),
    nutVungChon()];
  else if (S.tool === 'crop') ds = tuyChonCat();
  else if (S.tool === 'brush') ds = tuyChonBut(true);
  else if (S.tool === 'eraser') ds = tuyChonBut(false);
  else if (S.tool === 'clone') ds = tuyChonBut(false, S.clone.src ? 'Đã có điểm lấy mẫu (dấu cộng trắng). Giữ Alt bấm chỗ khác để lấy lại.' : 'Giữ Alt và bấm vào chỗ sạch để lấy mẫu trước.');
  else if (S.tool === 'text') ds = tuyChonChu();
  else if (S.tool === 'picker') ds = [oMauVe(), h('p', { class: 'ghi-chu', text: 'Bấm vào ảnh để lấy màu.' })];
  else ds = [h('p', { class: 'ghi-chu', text: 'Kéo để dời vùng nhìn.' })];
  hop.replaceChildren.apply(hop, ds.filter(Boolean));
};

/* ---------- Bảng lớp ---------- */
var SVG_MAT = '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M2 12s3.6-6.5 10-6.5S22 12 22 12s-3.6 6.5-10 6.5S2 12 2 12z"/><circle cx="12" cy="12" r="2.8"/></svg>';
var SVG_KHOA = '<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.8"><rect x="5" y="11" width="14" height="9" rx="1.5"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/></svg>';
function veThumbLop(cv, L) {
  var x = cv.getContext('2d'), c = L.canvas, k = Math.min(cv.width / c.width, cv.height / c.height);
  x.clearRect(0, 0, cv.width, cv.height);
  x.imageSmoothingQuality = 'high';
  x.drawImage(c, (cv.width - c.width * k) / 2, (cv.height - c.height * k) / 2, c.width * k, c.height * k);
}
A.capNhatLop = function () {
  var p = curPage(), ds = $('#ds-lop'), tt = $('#tt-lop'), thanh = $('#thanh-lop');
  ds.replaceChildren(); tt.replaceChildren();
  thanh.replaceChildren(
    nut('＋Ảnh', A.lenhChen, 'Chèn ảnh thành lớp mới'), nut('＋Trống', A.themLopTrong, 'Thêm lớp trống để vẽ'),
    nut('⧉', A.nhanDoiLop, 'Nhân đôi lớp'), nut('▲', function () { A.doiThuTuLop(1); }, 'Đưa lớp lên trên'),
    nut('▼', function () { A.doiThuTuLop(-1); }, 'Đưa lớp xuống dưới'), nut('⤓', A.gopXuong, 'Gộp xuống lớp bên dưới'),
    nut('✕', A.xoaLop, 'Xóa lớp'));
  thanh.querySelectorAll('button').forEach(function (b) { b.disabled = !p; });
  if (!p) return;
  for (var i = p.layers.length - 1; i >= 0; i--) (function (L) {
    var th = h('canvas', { width: 68, height: 68 }); veThumbLop(th, L);
    var ten = h('span', { class: 'ten', text: L.name, title: L.name + ' – bấm đúp để đổi tên' });
    ten.addEventListener('dblclick', function (e) {
      e.stopPropagation();
      A.hoiChu('Tên lớp:', L.name).then(function (v) { if (v && v.trim()) { record('Đổi tên lớp', function () { layerById(p, L.id).name = v.trim(); }); A.capNhat(); } });
    });
    ds.append(h('div', { class: 'dong-lop' + (L.id === S.activeId ? ' chon' : ''), onclick: function () { A.setActive(L.id); } },
      h('button', { class: 'mat' + (L.visible ? '' : ' tat'), title: 'Hiện / ẩn lớp', html: SVG_MAT, onclick: function (e) { e.stopPropagation(); record('Hiện / ẩn lớp', function () { L.visible = !L.visible; }); A.capNhat(); } }),
      th, ten,
      h('button', { class: 'khoa' + (L.locked ? '' : ' tat'), title: L.isBase ? 'Trang gốc luôn cố định' : 'Khóa / mở khóa vị trí lớp', html: SVG_KHOA, disabled: L.isBase, onclick: function (e) { e.stopPropagation(); record('Khóa lớp', function () { L.locked = !L.locked; }); A.capNhat(); } })));
  })(p.layers[i]);
  var L = activeLayer(); if (!L) return;
  var snap = null;
  var tr = A.truot('Độ rõ của lớp', 0, 100, Math.round(L.opacity * 100), 1, function (v) {
    if (!snap) snap = snapPage(p);
    L.opacity = v / 100; A.render();
  }, '%');
  tr.querySelector('input').addEventListener('change', function () { if (snap) { pushSnap('Độ rõ của lớp', snap); snap = null; A.henThumb(); } });
  var oTron = h('select', { onchange: function () { record('Kiểu hòa trộn', function () { L.blend = oTron.value; }); A.capNhat(); } },
    [h('option', { value: 'normal', text: 'Thường' })].concat(Object.keys(HOA_TRON).map(function (k) { return h('option', { value: k, text: HOA_TRON[k][0] }); })));
  oTron.value = L.blend;
  tt.append(tr, h('div', { class: 'hang' }, h('label', { text: 'Hòa trộn' }), oTron));
};

/* ---------- Dải trang PDF ---------- */
var _quanSat = null, _hangThumb = Promise.resolve(), _henThumb = 0;
function veThumbTrang(o) {
  var doc = S.doc, i = o._i, p = doc.pages[i], cv = o._cv, x = cv.getContext('2d');
  function veLop() {
    x.save(); x.scale(cv.width / p.w, cv.height / p.h);
    p.layers.forEach(function (L) { drawLayer(x, L); });
    x.restore();
  }
  if (p.loaded) {
    x.fillStyle = '#fff'; x.fillRect(0, 0, cv.width, cv.height);
    veLop(); o._ve = true;
    return;
  }
  _hangThumb = _hangThumb.then(async function () {
    if (S.doc !== doc || o._ve || doc.pages[i] !== p) return;
    try {
      var pg = await p.nguon.js.getPage(p.src + 1), goc = (pg.rotate + p.rot) % 360, v1 = pg.getViewport({ scale: 1, rotation: goc });
      var vp = pg.getViewport({ scale: cv.width / v1.width, rotation: goc });
      x.fillStyle = '#fff'; x.fillRect(0, 0, cv.width, cv.height);
      await pg.render({ canvasContext: x, viewport: vp }).promise;
      x.setTransform(1, 0, 0, 1, 0, 0);
      if (!p.loaded) veLop();                      // lớp đã dán lên trang chưa dựng ảnh nền
      o._ve = true;
    } catch (_) {}
  });
}
A.dungDaiTrang = function () {
  var d = $('#dai-trang'), doc = S.doc;
  d.replaceChildren();
  if (_quanSat) _quanSat.disconnect();
  if (!doc || doc.pages.length < 2) { d.hidden = true; return; }
  d.hidden = false;
  _quanSat = new IntersectionObserver(function (ds) {
    ds.forEach(function (e) { if (e.isIntersecting && !e.target._ve) veThumbTrang(e.target); });
  }, { root: d, rootMargin: '300px' });
  doc.pages.forEach(function (p, i) {
    var cv = h('canvas', { width: 208, height: Math.max(8, Math.round(208 * p.h / p.w)) });
    var o = h('div', { class: 'o-trang', onclick: function () { A.gotoPage(i); } }, cv, h('span', { text: 'Trang ' + (i + 1) }));
    o._cv = cv; o._i = i; o._ve = false;
    d.append(o); _quanSat.observe(o);
  });
  A.chonODaiTrang();
};
A.chonODaiTrang = function () {
  var ds = document.querySelectorAll('#dai-trang .o-trang');
  ds.forEach(function (o) {
    var p = S.doc.pages[o._i], sua = p.nguon ? (p.baseModified || p.rot || p.layers.some(function (l) { return !l.isBase; })) : false;
    o.classList.toggle('chon', o._i === S.pageIndex);
    var nhan = o.querySelector('span');
    nhan.textContent = 'Trang ' + (o._i + 1) + (sua ? ' • đã sửa' : '');
    nhan.classList.toggle('da-sua', !!sua);
  });
  var ch = $('#dai-trang .o-trang.chon');
  if (ch && ch.scrollIntoView) ch.scrollIntoView({ block: 'nearest' });
};
/* Vẽ lại ảnh nhỏ của trang đang sửa (gom lại, không vẽ liên tục) */
A.henThumb = function () {
  clearTimeout(_henThumb);
  _henThumb = setTimeout(function () {
    if (!S.doc || S.doc.pages.length < 2) return;
    var o = document.querySelectorAll('#dai-trang .o-trang')[S.pageIndex];
    if (o) { veThumbTrang(o); A.chonODaiTrang(); }
  }, 350);
};

/* ---------- Kho dấu, chữ ký (lưu trong trình duyệt của máy này) ---------- */
var kho = { db: null, ds: [] };
function moKho() {
  return new Promise(function (res) {
    try {
      var rq = indexedDB.open('sua-anh', 1);
      rq.onupgradeneeded = function () { rq.result.createObjectStore('dau', { keyPath: 'id', autoIncrement: true }); };
      rq.onsuccess = function () { res(rq.result); };
      rq.onerror = rq.onblocked = function () { res(null); };
    } catch (_) { res(null); }
  });
}
function khoGoi(che, fn) {
  return new Promise(function (res) {
    if (!kho.db) return res(null);
    try {
      var rq = fn(kho.db.transaction('dau', che).objectStore('dau'));
      rq.onsuccess = function () { res(rq.result); }; rq.onerror = function () { res(null); };
    } catch (_) { res(null); }
  });
}
A.khoNap = async function () {
  kho.db = await moKho();
  kho.ds = (await khoGoi('readonly', function (s) { return s.getAll(); })) || [];
  A.khoVe();
};
A.khoThem = async function (ten, canvas, mm) {
  var it = { ten: ten, mm: mm || null, w: canvas.width, h: canvas.height, url: canvas.toDataURL('image/png'), luc: Date.now() };
  var id = await khoGoi('readwrite', function (s) { return s.add(it); });
  it.id = id != null ? id : 'tam-' + it.luc;
  if (id == null && !kho.canhBao) { kho.canhBao = true; A.toast('Trình duyệt không cho lưu kho lâu dài: kho chỉ giữ tới khi đóng trang. Hãy lưu thêm bản PNG.'); }
  kho.ds.push(it); A.khoVe();
  return it;
};
A.khoXoa = async function (it) {
  if (!(await A.hoiCoKhong('Xóa "' + it.ten + '" khỏi kho?', 'Xóa'))) return;
  await khoGoi('readwrite', function (s) { return s.delete(it.id); });
  kho.ds = kho.ds.filter(function (x) { return x !== it; });
  A.khoVe();
};
function anhTuUrl(url) {
  return new Promise(function (ok, loi) {
    var img = new Image();
    img.onload = function () { var c = mkCanvas(img.naturalWidth, img.naturalHeight); c.getContext('2d').drawImage(img, 0, 0); ok(c); };
    img.onerror = function () { loi(new Error('Hình trong kho bị hỏng.')); };
    img.src = url;
  });
}
A.khoChen = async function (it) {
  if (!curPage()) return A.toast('Mở file cần dán dấu / chữ ký trước.');
  try {
    var c = await anhTuUrl(it.url);
    A.addLayer(c, it.ten, { mm: it.mm, toiDa: 0.3, label: 'Dán từ kho' });
  } catch (e) { A.loi(e); }
};
A.khoLuuLop = async function () {
  var L = activeLayer(); if (!L) return A.toast('Chưa chọn lớp nào.');
  var bb = alphaBBox(L.canvas, 6); if (!bb) return A.toast('Lớp này đang trống.');
  if (bb.w === L.canvas.width && bb.h === L.canvas.height && (L.isBase || L.locked)) {
    if (!(await A.hoiCoKhong('Lớp này chưa tách nền (vẫn còn nền giấy). Nên bấm "Tách dấu / chữ ký" trước. Vẫn lưu cả lớp vào kho?', 'Vẫn lưu'))) return;
  }
  var ten = await A.hoiChu('Tên trong kho:', L.name); if (ten == null) return;
  var p = curPage(), c = copyRegion(L.canvas, bb);
  var mm = p.scale ? c.width * Math.abs(L.sx) / (p.scale * 72) * 25.4 : null;
  await A.khoThem(ten.trim() || L.name, c, mm);
  A.toast('Đã lưu vào kho.');
};
A.khoTuFile = function () {
  chonFile('image/*', true, async function (files) {
    for (var i = 0; i < files.length; i++) {
      try { var c = await A.decodeImage(files[i]); await A.khoThem(boDuoi(files[i].name), c, null); } catch (e) { A.loi(e); }
    }
  });
};
A.khoVe = function () {
  var hop = $('#kho-dau'), luoi = h('div', { class: 'luoi' });
  kho.ds.forEach(function (it) {
    luoi.append(h('div', { class: 'o-dau', title: it.ten + (it.mm ? ' – rộng ' + it.mm.toFixed(1) + ' mm' : '') + '. Bấm để dán vào trang đang mở.', onclick: function () { A.khoChen(it); } },
      h('img', { src: it.url, alt: it.ten }),
      h('button', { class: 'xoa', text: '×', title: 'Xóa khỏi kho', onclick: function (e) { e.stopPropagation(); A.khoXoa(it); } })));
  });
  hop.replaceChildren(
    kho.ds.length ? luoi : h('p', { class: 'ghi-chu', text: 'Kho đang trống. Tách dấu / chữ ký xong, hình sẽ nằm ở đây để dán sang file khác.' }),
    h('div', { class: 'nut-day' }, nut('Lưu lớp đang chọn', A.khoLuuLop, 'Lưu lớp đang chọn vào kho'), nut('Thêm từ file…', A.khoTuFile, 'Thêm ảnh PNG nền trong suốt có sẵn')),
    h('p', { class: 'ghi-chu', text: 'Kho lưu trong trình duyệt của máy này, không gửi đi đâu. Ai dùng chung máy và trình duyệt này cũng thấy kho.' }));
};

/* ---------- Cập nhật chung ---------- */
A.capNhat = function () {
  var doc = S.doc, p = curPage();
  $('#man-chao').hidden = !!doc;
  A.capNhatLop(); A.capNhatCongCu();
  $('#ten-file').textContent = doc ? doc.name + (doc.dirty ? '  • chưa lưu' : '') : '';
  document.title = (doc ? doc.name + ' – ' : '') + 'Sửa Ảnh';
  $('#nut-hoan-tac').disabled = !H.undo.length; $('#nut-lam-lai').disabled = !H.redo.length;
  $('#nut-hoan-tac').title = 'Hoàn tác' + (H.undo.length ? ': ' + H.undo[H.undo.length - 1].label : '') + ' (Ctrl+Z)';
  ['nut-luu', 'nut-tach', 'nut-thu-nho', 'nut-phong-to', 'nut-ti-le', 'nut-vua'].forEach(function (id) { $('#' + id).disabled = !doc; });
  var kt = '';
  if (p) {
    kt = p.w + ' × ' + p.h + ' px';
    if (p.scale) kt += '  ·  ' + (p.w / p.scale / 72 * 25.4).toFixed(0) + ' × ' + (p.h / p.scale / 72 * 25.4).toFixed(0) + ' mm';
    if (doc.pages.length > 1) kt += '  ·  trang ' + (S.pageIndex + 1) + '/' + doc.pages.length;
  }
  $('#tt-kich-thuoc').textContent = kt;
  A.capNhatTiLe(); A.render(); A.henThumb();
};

/* ---------- Kéo thả, dán, phím tắt ---------- */
function khoiDongKeoTha() {
  var dem = 0, lop = $('#lop-keo-tha');
  function coFile(e) { return e.dataTransfer && Array.prototype.indexOf.call(e.dataTransfer.types || [], 'Files') >= 0; }
  window.addEventListener('dragenter', function (e) { if (coFile(e)) { e.preventDefault(); dem++; lop.hidden = false; } });
  window.addEventListener('dragover', function (e) { if (coFile(e)) { e.preventDefault(); e.dataTransfer.dropEffect = 'copy'; } });
  window.addEventListener('dragleave', function (e) { if (coFile(e)) { dem = Math.max(0, dem - 1); if (!dem) lop.hidden = true; } });
  window.addEventListener('drop', async function (e) {
    if (!coFile(e)) return;
    e.preventDefault(); dem = 0; lop.hidden = true;
    var files = Array.from(e.dataTransfer.files || []); if (!files.length) return;
    var pdf = files.filter(function (f) { return /\.pdf$/i.test(f.name) || f.type === 'application/pdf'; });
    if (!S.doc || pdf.length) return moFileMoi(pdf[0] || files[0]);
    await A.chay('Đang chèn ảnh…', function () { return chenAnh(files); });   // đang mở file: ảnh thả vào thành lớp mới
  });
}
function khoiDongDan() {
  document.addEventListener('paste', async function (e) {
    if (/^(INPUT|TEXTAREA)$/.test(e.target.tagName) || hopMo) return;
    var its = (e.clipboardData && e.clipboardData.items) || [], f = null, i;
    for (i = 0; i < its.length; i++) if (its[i].kind === 'file' && /^image\//.test(its[i].type)) { f = its[i].getAsFile(); break; }
    if (!f) {
      if (A.boNho && curPage()) { e.preventDefault(); A.addLayer(cloneCanvas(A.boNho.canvas), A.boNho.ten, { mm: A.boNho.mm, toiDa: 0.4, label: 'Dán' }); }
      return;
    }
    e.preventDefault();
    try {
      var c = await A.decodeImage(f);
      if (!S.doc) return A.newDoc(c, 'anh-dan.png', null);
      var bn = A.boNho, cung = bn && bn.canvas.width === c.width && bn.canvas.height === c.height;
      A.addLayer(c, cung ? bn.ten : 'Ảnh dán', { mm: cung ? bn.mm : null, toiDa: 0.5, label: 'Dán' });
    } catch (err) { A.loi(err); }
  });
}
function khoiDongPhim() {
  document.addEventListener('keydown', function (e) {
    var tag = e.target.tagName, loai = e.target.type;
    var trongO = (tag === 'TEXTAREA' || tag === 'SELECT' || (tag === 'INPUT' && !/^(range|checkbox|color|button)$/.test(loai)));
    var ctrl = e.ctrlKey || e.metaKey, k = (e.key || '').toLowerCase();
    if (hopMo) {
      if (e.key === 'Escape') { e.preventDefault(); A.huyTam(); }
      else if (e.key === 'Enter' && !/^(TEXTAREA|BUTTON|SELECT)$/.test(tag)) {
        var b = hopMo.nut.filter(function (x) { return x.chinh; })[0]; if (b) { e.preventDefault(); hopMo.bam(b); }
      }
      return;
    }
    if (e.key === 'F1') { e.preventDefault(); return A.lenhHuongDan(); }
    if (ctrl && k === 'o') { e.preventDefault(); return A.lenhMo(); }
    if (!S.doc) return;
    if (ctrl && k === 's') { e.preventDefault(); return e.shiftKey ? A.luuDuAn() : A.lenhLuu(); }
    if (trongO) { if (e.key === 'Escape') e.target.blur(); return; }
    if (A.dangKeo()) return;
    if (ctrl) {
      var xl = true;
      if (k === 'z') e.shiftKey ? A.redo() : A.undo();
      else if (k === 'y') A.redo();
      else if (k === 'a') A.chonTatCa();
      else if (k === 'd') A.boChon();
      else if (k === 'i' && e.shiftKey) A.daoVungChon();
      else if (k === 'j') A.tachVungChon(e.shiftKey);
      else if (k === 'c') A.chepLop();
      else if (k === '0') A.vuaManHinh();
      else if (k === '1') A.zoom100();
      else if (k === '=' || k === '+') A.zoomTai(1.25);
      else if (k === '-') A.zoomTai(0.8);
      else xl = false;
      if (xl) e.preventDefault();
      return;
    }
    var buoc = e.shiftKey ? 10 : 1, cc;
    switch (e.key) {
      case ' ': S.spaceDown = true; cvPhu.style.cursor = 'grab'; A.renderPhu(); e.preventDefault(); return;
      case 'Delete': case 'Backspace':
        e.preventDefault();
        if (S.sel) A.xoaVungChon(); else if (S.tool === 'move') A.xoaLop();
        return;
      case 'Escape':
        if (S.crop) { S.crop = null; A.renderPhu(); A.capNhatSoCat(); } else if (S.sel) A.boChon();
        return;
      case 'Enter': if (S.tool === 'crop') A.apDungCat(); return;
      case 'PageDown': e.preventDefault(); return A.gotoPage(S.pageIndex + 1);
      case 'PageUp': e.preventDefault(); return A.gotoPage(S.pageIndex - 1);
      case 'ArrowLeft': e.preventDefault(); return A.dichLop(-buoc, 0);
      case 'ArrowRight': e.preventDefault(); return A.dichLop(buoc, 0);
      case 'ArrowUp': e.preventDefault(); return A.dichLop(0, -buoc);
      case 'ArrowDown': e.preventDefault(); return A.dichLop(0, buoc);
      case '[': S.brush.size = clamp(Math.round(S.brush.size / 1.2) || 1, 1, 400); A.capNhatCongCu(); A.renderPhu(); return;
      case ']': S.brush.size = clamp(Math.max(S.brush.size + 1, Math.round(S.brush.size * 1.2)), 1, 400); A.capNhatCongCu(); A.renderPhu(); return;
    }
    cc = CONG_CU.filter(function (t) { return t && t.phim.toLowerCase() === k; })[0];
    if (cc && !e.altKey) A.chonCongCu(cc.id);
  });
  document.addEventListener('keyup', function (e) { if (e.key === ' ') { S.spaceDown = false; A.renderPhu(); } });
  window.addEventListener('blur', function () { S.spaceDown = false; });
}

/* ---------- Khởi động ---------- */
A.khoiDong = function () {
  try { var d = +localStorage.getItem('sua-anh.dpi'); if (d === 150 || d === 200 || d === 300) S.pdfDpi = d; } catch (_) {}
  A.khoiDongVe();
  dungMenu(); dungHopCongCu();
  A.khoiDongChuot(); khoiDongKeoTha(); khoiDongDan(); khoiDongPhim();
  $('#nut-mo').onclick = $('#nut-mo-lon').onclick = A.lenhMo;
  $('#nut-luu').onclick = A.lenhLuu;
  $('#nut-tach').onclick = A.tachNhanh;
  $('#nut-hoan-tac').onclick = A.undo; $('#nut-lam-lai').onclick = A.redo;
  $('#nut-thu-nho').onclick = function () { A.zoomTai(0.8); };
  $('#nut-phong-to').onclick = function () { A.zoomTai(1.25); };
  $('#nut-ti-le').onclick = A.zoom100; $('#nut-vua').onclick = A.vuaManHinh;
  document.addEventListener('click', function (e) { if (!e.target.closest || !e.target.closest('.muc-menu')) dongMenu(); });
  $('#nen-hop-thoai').addEventListener('wheel', function (e) { if (e.target === e.currentTarget && e.currentTarget.classList.contains('ben-canh')) A.lanChuot(e); }, { passive: false });
  window.addEventListener('beforeunload', function (e) { if (S.doc && S.doc.dirty) { e.preventDefault(); e.returnValue = ''; } });
  window.addEventListener('resize', function () { A.render(); });
  window.addEventListener('error', function (e) { if (e && e.message) console.error('Lỗi:', e.message); });
  A.capNhat();
  A.khoNap();
};
