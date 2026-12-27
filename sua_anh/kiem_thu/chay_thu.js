/* Kiểm thử tự động cho SuaAnh.html bằng trình duyệt thật (Playwright + Chromium).
 *
 * Chạy:  node sua_anh/kiem_thu/chay_thu.js [thư mục ghi kết quả]
 *
 * Mở file SuaAnh.html theo kiểu file:// (đúng như khi bấm đúp trên máy), tự tạo
 * ảnh scan giả và file PDF giả (không dùng tài liệu thật), rồi thao tác bằng chuột,
 * bàn phím như người dùng và đối chiếu kết quả.
 */
'use strict';
const fs = require('fs');
const path = require('path');
const os = require('os');
let chromium;
try { ({ chromium } = require('playwright')); }
catch (_) { ({ chromium } = require('/opt/node-tools/node_modules/playwright')); }

const GOC = path.resolve(__dirname, '..');
const RA = path.resolve(process.argv[2] || fs.mkdtempSync(path.join(os.tmpdir(), 'sua-anh-thu-')));
fs.mkdirSync(RA, { recursive: true });

let dat = 0, hong = 0;
const loiTrang = [];
function kiem(dk, ten, them) {
  if (dk) { dat++; console.log('  ✓ ' + ten); }
  else { hong++; console.log('  ✗ ' + ten + (them !== undefined ? '  →  ' + JSON.stringify(them) : '')); }
}
function gan(a, b, saiSo) { return Math.abs(a - b) <= saiSo; }

/* ---------- Tạo dữ liệu thử ngay trong trang ---------- */
async function taoDuLieu(page) {
  return page.evaluate(async () => {
    function b64(u8) { let s = ''; for (let i = 0; i < u8.length; i += 0x8000) s += String.fromCharCode.apply(null, u8.subarray(i, i + 0x8000)); return btoa(s); }
    async function bytes(c, type, q) { const b = await new Promise(r => c.toBlob(r, type, q)); return new Uint8Array(await b.arrayBuffer()); }
    // Trang A4 "scan" 150 dpi: nền giấy hơi ngà, chữ đen, chữ ký xanh, dấu tròn đỏ đè lên chữ ký
    const W = 1240, H = 1754, c = document.createElement('canvas'); c.width = W; c.height = H;
    const x = c.getContext('2d');
    x.fillStyle = '#f6f4ee'; x.fillRect(0, 0, W, H);
    x.fillStyle = '#1a1a1a'; x.font = '28px "Times New Roman", serif';
    for (let i = 0; i < 26; i++) x.fillText('Dòng chữ mẫu số ' + (i + 1) + ' của văn bản thử nghiệm, không phải tài liệu thật.', 120, 200 + i * 44);
    x.font = 'bold 30px "Times New Roman", serif'; x.fillText('GIÁM ĐỐC', 820, 1400);
    x.fillText('Nguyễn Văn Mẫu', 780, 1640);
    // chữ ký xanh
    x.strokeStyle = '#2b3a9c'; x.lineWidth = 4; x.lineCap = 'round'; x.beginPath(); x.moveTo(760, 1560);
    x.bezierCurveTo(820, 1440, 860, 1620, 900, 1500); x.bezierCurveTo(930, 1430, 960, 1600, 1040, 1470); x.stroke();
    // dấu tròn đỏ, tâm (760,1500), bán kính 106 (~36 mm ở 150 dpi)
    x.strokeStyle = '#d2232a'; x.fillStyle = '#d2232a';
    x.lineWidth = 6; x.beginPath(); x.arc(760, 1500, 106, 0, 7); x.stroke();
    x.lineWidth = 2; x.beginPath(); x.arc(760, 1500, 72, 0, 7); x.stroke();
    x.font = 'bold 22px Arial'; x.textAlign = 'center'; x.fillText('MẪU THỬ', 760, 1508);
    x.beginPath(); x.moveTo(760, 1425); for (let i = 1; i < 10; i++) { const r = i % 2 ? 9 : 22, a = -Math.PI / 2 + i * Math.PI / 5; x.lineTo(760 + r * Math.cos(a), 1447 + r * Math.sin(a)); } x.fill();
    const scanPng = await bytes(c, 'image/png');
    const scanJpg = await bytes(c, 'image/jpeg', 0.9);

    // Ảnh "chụp" thường: dải màu + hình tròn, 1600×1000
    const a = document.createElement('canvas'); a.width = 1600; a.height = 1000; const y = a.getContext('2d');
    const g = y.createLinearGradient(0, 0, 1600, 1000); g.addColorStop(0, '#3a7bd5'); g.addColorStop(1, '#f2c94c'); y.fillStyle = g; y.fillRect(0, 0, 1600, 1000);
    y.fillStyle = '#ffffff'; y.fillRect(0, 0, 400, 300);            // góc trắng để thử chọn theo màu
    y.fillStyle = '#c0392b'; y.beginPath(); y.arc(1100, 600, 180, 0, 7); y.fill();
    const anhJpg = await bytes(a, 'image/jpeg', 0.92);

    // PDF 3 trang: 1) A4 có chữ thật + ảnh scan  2) A4 đặt /Rotate 90  3) A5 có CropBox lệch gốc
    const { PDFDocument, StandardFonts, rgb, degrees } = PDFLib;
    const pdf = await PDFDocument.create(), font = await pdf.embedFont(StandardFonts.Helvetica);
    const p1 = pdf.addPage([595.28, 841.89]);
    p1.drawImage(await pdf.embedJpg(scanJpg), { x: 0, y: 0, width: 595.28, height: 841.89 });
    p1.drawText('Trang 1 - chu vector', { x: 60, y: 800, size: 14, font, color: rgb(0, 0, 0) });
    const p2 = pdf.addPage([595.28, 841.89]); p2.setRotation(degrees(90));
    p2.drawText('Trang 2 - xoay 90', { x: 60, y: 780, size: 20, font });
    p2.drawRectangle({ x: 50, y: 50, width: 100, height: 60, color: rgb(0, 0.5, 0) });
    const p3 = pdf.addPage([500, 700]); p3.setCropBox(40, 60, 419.53, 595.28);
    p3.drawText('Trang 3 - A5 cropbox', { x: 80, y: 600, size: 16, font });
    const pdfBytes = await pdf.save();
    return { scanPng: b64(scanPng), scanJpg: b64(scanJpg), anhJpg: b64(anhJpg), pdf: b64(pdfBytes) };
  });
}

(async () => {
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1500, height: 900 }, acceptDownloads: true });
  const page = await ctx.newPage();
  page.on('pageerror', e => loiTrang.push('pageerror: ' + e.message));
  page.on('console', m => { if (m.type() === 'error') loiTrang.push('console: ' + m.text()); });
  await page.goto('file://' + path.join(GOC, 'SuaAnh.html'));
  await page.waitForFunction(() => window.SuaAnh && document.querySelector('#hop-cong-cu button'));
  const A = fn => page.evaluate(fn);
  const cho = ms => page.waitForTimeout(ms);
  async function taiVe(lam) { const [d] = await Promise.all([page.waitForEvent('download'), lam()]); const f = path.join(RA, d.suggestedFilename()); await d.saveAs(f); return f; }
  async function moFile(f) {
    await page.setInputFiles('#chon-file', []);
    const [fc] = await Promise.all([page.waitForEvent('filechooser'), page.keyboard.press('Control+o')]);
    await fc.setFiles(f);
  }
  async function choXong() { await page.waitForFunction(() => document.querySelector('#ban-rong').hidden); await cho(60); }
  // điểm trên trang -> tọa độ màn hình
  const mh = (x, y) => page.evaluate(([x, y]) => { const S = SuaAnh.S, r = document.querySelector('#khung-phu').getBoundingClientRect(); return [r.left + x * S.zoom + S.panX, r.top + y * S.zoom + S.panY]; }, [x, y]);
  async function keo(x0, y0, x1, y1, o) {
    const a = await mh(x0, y0), b = await mh(x1, y1);
    await page.mouse.move(a[0], a[1]); await page.mouse.down();
    await page.mouse.move((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, { steps: 4 });
    await page.mouse.move(b[0], b[1], { steps: 4 });
    if (o && o.giu) await cho(o.giu);
    await page.mouse.up();
  }
  async function bam(x, y, o) { const a = await mh(x, y); await page.mouse.click(a[0], a[1], o); }
  const nutHop = ten => page.locator('#nen-hop-thoai button', { hasText: ten }).last();

  console.log('1. Khởi động');
  await A(() => { SuaAnh.luuKieuTai = true; });
  kiem(await page.isVisible('#man-chao'), 'hiện màn hình chào');
  kiem(await page.locator('#hop-cong-cu button[data-cc]').count() === 10, 'đủ 10 công cụ');
  kiem(await page.locator('#nut-tach').isDisabled(), 'chưa mở file thì nút Tách bị mờ');

  const dl = await taoDuLieu(page);
  const F = {};
  for (const [k, ten] of [['scanPng', 'van-ban-scan.png'], ['scanJpg', 'van-ban-scan.jpg'], ['anhJpg', 'anh-chup.jpg'], ['pdf', 'tai-lieu.pdf']]) {
    F[k] = path.join(RA, ten); fs.writeFileSync(F[k], Buffer.from(dl[k], 'base64'));
  }

  console.log('2. Mở ảnh scan, tách dấu');
  await moFile(F.scanPng); await choXong();
  let t = await A(() => { const p = SuaAnh.S.doc.pages[0]; return { w: p.w, h: p.h, scale: p.scale, lop: p.layers.length, nguon: SuaAnh.S.doc.nguonCo }; });
  kiem(t.w === 1240 && t.h === 1754 && t.lop === 1, 'mở đúng kích thước 1240×1754', t);
  kiem(t.nguon === 'A4' && gan(t.scale * 72, 150, 0.5), 'nhận ra trang A4 scan 150 dpi', t);
  await page.keyboard.press('m');
  await keo(630, 1370, 890, 1630);
  t = await A(() => SuaAnh.S.sel && SuaAnh.S.sel.bbox);
  kiem(t && gan(t.x, 630, 3) && gan(t.w, 260, 5) && gan(t.h, 260, 5), 'kéo chuột chọn được vùng quanh dấu', t);
  await page.click('#nut-tach');
  await cho(250);
  kiem(await page.locator('#nen-hop-thoai select').first().inputValue() === 'do', 'tự nhận ra là dấu đỏ');
  await page.screenshot({ path: path.join(RA, 'man-hinh-1-tach-dau.png') });
  await nutHop('Tách').click();
  await cho(400);
  t = await A(() => {
    const S = SuaAnh.S, p = S.doc.pages[0], L = p.layers.find(l => l.id === S.activeId), c = L.canvas, d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data;
    let trong = 0, doDac = 0, xanh = 0, den = 0, n = c.width * c.height;
    for (let i = 0; i < d.length; i += 4) {
      if (d[i + 3] < 10) trong++;
      else if (d[i + 3] > 200) { if (d[i] > 150 && d[i + 1] < 110) doDac++; else if (d[i + 2] > d[i] + 40) xanh++; else if (d[i] < 80 && d[i + 1] < 80 && d[i + 2] < 80) den++; }
    }
    return { lop: p.layers.length, ten: L.name, w: c.width, h: c.height, trong: trong / n, doDac: doDac / n, xanh, den, mm: L.mm, cx: L.cx, cy: L.cy, kho: document.querySelectorAll('.o-dau').length };
  });
  kiem(t.lop === 2 && gan(t.w, 218, 6) && gan(t.h, 218, 6), 'ra lớp mới ôm sát dấu (~218 px)', t);
  kiem(t.trong > 0.6 && t.doDac > 0.05, 'nền trong suốt, mực đỏ giữ nguyên', t);
  kiem(t.xanh === 0 && t.den === 0, 'không dính chữ ký xanh và chữ đen', t);
  kiem(gan(t.mm, 36.9, 1.2), 'ghi nhớ cỡ thật của dấu ~37 mm', t.mm);
  kiem(gan(t.cx, 760, 3) && gan(t.cy, 1500, 3), 'lớp dấu nằm đúng chỗ dấu gốc', t);
  kiem(t.kho === 1, 'dấu đã vào kho');

  // Tách cả dấu + chữ ký trong một vùng có lẫn chữ đen, rồi tách riêng chữ ký; xóa khỏi ảnh gốc
  const demMau = () => A(() => {
    const S = SuaAnh.S, p = S.doc.pages[0], L = p.layers.find(l => l.id === S.activeId), c = L.canvas, d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data;
    let dO = 0, xanh = 0, den = 0;
    for (let i = 0; i < d.length; i += 4) if (d[i + 3] > 128) { if (d[i] > d[i + 2] + 60 && d[i] > d[i + 1] + 60) dO++; else if (d[i + 2] > d[i] + 40) xanh++; else if (d[i] < 70 && d[i + 1] < 70 && d[i + 2] < 70) den++; }
    return { ten: L.name, w: c.width, h: c.height, dO, xanh, den };
  });
  await A(() => SuaAnh.setActive(SuaAnh.S.doc.pages[0].layers[0].id));
  await page.keyboard.press('m'); await keo(630, 1360, 1070, 1660);
  await page.click('#nut-tach'); await cho(250);
  kiem(await page.locator('#nen-hop-thoai select').first().inputValue() === 'mau', 'vùng có cả dấu và chữ ký: tự chọn chế độ lấy cả hai');
  await nutHop('Tách').click(); await cho(400);
  t = await demMau();
  kiem(t.dO > 3000 && t.xanh > 800 && t.den < 30, 'lấy được cả dấu đỏ và chữ ký xanh, bỏ chữ đen', t);
  await A(() => SuaAnh.setActive(SuaAnh.S.doc.pages[0].layers[0].id));
  await page.keyboard.press('m'); await keo(630, 1360, 1070, 1660);
  await page.click('#nut-tach'); await cho(250);
  await page.locator('#nen-hop-thoai select').first().selectOption('xanh');
  await page.locator('#nen-hop-thoai label', { hasText: 'Xóa luôn phần này khỏi ảnh gốc' }).locator('input').check();
  await cho(200);
  await nutHop('Tách').click(); await cho(400);
  t = await demMau();
  kiem(t.xanh > 800 && t.dO === 0 && t.den < 30, 'tách riêng chữ ký xanh, không dính dấu đỏ', t);
  t = await A(() => { const c = SuaAnh.S.doc.pages[0].layers[0].canvas.getContext('2d'); return [Array.from(c.getImageData(947, 1503, 9, 9).data), Array.from(c.getImageData(760, 1394, 1, 1).data)]; });
  { let xanhCon = 0; for (let i = 0; i < t[0].length; i += 4) if (t[0][i + 2] > t[0][i] + 40) xanhCon++;
    kiem(xanhCon === 0 && t[1][0] > 180 && t[1][1] < 90, 'chọn "xóa khỏi ảnh gốc": nét chữ ký trên ảnh gốc đã mất, dấu đỏ còn nguyên', { xanhCon, dau: t[1] }); }
  await page.keyboard.press('Control+z'); await cho(120);
  t = await A(() => { const p = SuaAnh.S.doc.pages[0], c = p.layers[0].canvas.getContext('2d'), d = c.getImageData(947, 1503, 9, 9).data; let n = 0; for (let i = 0; i < d.length; i += 4) if (d[i + 2] > d[i] + 40) n++; return { lop: p.layers.length, n }; });
  kiem(t.lop === 3 && t.n > 0, 'một lần hoàn tác trả lại cả lớp lẫn nét chữ ký trên ảnh gốc', t);
  await A(() => { const p = SuaAnh.S.doc.pages[0]; SuaAnh.setActive(p.layers[1].id); });

  console.log('3. Lưu lớp dấu thành PNG nền trong suốt');
  await A(() => { document.querySelector('#menu').children[4].querySelector(':scope > button').click(); });
  let f = await taiVe(() => page.locator('.muc-menu.mo .bang-menu button', { hasText: 'Lưu lớp đang chọn thành PNG' }).click());
  let b = fs.readFileSync(f);
  kiem(b.slice(1, 4).toString() === 'PNG' && b.indexOf('pHYs') === 37, 'file PNG có ghi độ phân giải (pHYs)');
  kiem(gan(b.readUInt32BE(41) * 0.0254, 150, 1), 'độ phân giải ghi trong PNG = 150 dpi', b.readUInt32BE(41) * 0.0254);

  console.log('4. Mở PDF, dán dấu từ kho, xuất PDF');
  await moFile(F.pdf);
  await nutHop('Vẫn mở file mới').click();
  await choXong();
  t = await A(() => { const d = SuaAnh.S.doc; return { n: d.pages.length, w: d.pages[0].w, h: d.pages[0].h, scale: d.pages[0].scale, dai: !document.querySelector('#dai-trang').hidden, kho: document.querySelectorAll('.o-dau').length }; });
  kiem(t.n === 3 && t.dai, 'PDF 3 trang, có dải trang', t);
  kiem(gan(t.w, 1654, 1) && gan(t.h, 2339, 1), 'trang A4 dựng ở 200 dpi', t);
  kiem(t.kho === 3, 'kho vẫn còn đủ 3 hình đã tách sau khi mở file khác', t.kho);
  await page.click('.o-dau');
  await cho(300);
  t = await A(() => { const S = SuaAnh.S, p = S.doc.pages[0], L = p.layers.find(l => l.id === S.activeId); return { lop: p.layers.length, mm: L.canvas.width * L.sx / (p.scale * 72) * 25.4, cx: L.cx, cy: L.cy, tool: S.tool }; });
  kiem(t.lop === 2 && gan(t.mm, 36.9, 1.2), 'dán ra đúng cỡ thật ~37 mm', t);
  // kéo dấu tới vị trí (1200, 1900) trên trang
  await keo(t.cx, t.cy, 1200, 1900);
  t = await A(() => { const S = SuaAnh.S, L = S.doc.pages[0].layers[1]; return { cx: L.cx, cy: L.cy, undo: SuaAnh.H.undo.length }; });
  kiem(gan(t.cx, 1200, 3) && gan(t.cy, 1900, 3), 'kéo chuột dời được dấu tới chỗ mới', t);
  // đổi sang hòa trộn "Nhân" và xoay 20° bằng ô số
  await page.selectOption('#tt-lop select', 'multiply');
  await page.fill('#tuy-chon input[type=number] >> nth=2', '20'); await page.keyboard.press('Tab');
  await cho(100);
  t = await A(() => { const L = SuaAnh.S.doc.pages[0].layers[1]; return { rot: L.rot * 180 / Math.PI, blend: L.blend }; });
  kiem(gan(t.rot, 20, 0.01) && t.blend === 'multiply', 'đặt góc xoay 20° và hòa trộn Nhân', t);

  // Trang 2 (xoay 90°): dán dấu rồi kéo tới (600, 400)
  await page.click('#dai-trang .o-trang >> nth=1'); await choXong(); await cho(200);
  t = await A(() => { const p = SuaAnh.S.doc.pages[1]; return { w: p.w, h: p.h, i: SuaAnh.S.pageIndex }; });
  kiem(t.i === 1 && t.w > t.h, 'sang trang 2, trang xoay ngang', t);
  await page.click('.o-dau'); await cho(300);
  t = await A(() => { const S = SuaAnh.S, L = S.doc.pages[1].layers[1]; return { cx: L.cx, cy: L.cy }; });
  await keo(t.cx, t.cy, 600, 400);
  // Trang 3 (A5, CropBox lệch): dán dấu, kéo tới (300, 300)
  await page.click('#dai-trang .o-trang >> nth=2'); await choXong(); await cho(200);
  await page.click('.o-dau'); await cho(300);
  t = await A(() => { const S = SuaAnh.S, L = S.doc.pages[2].layers[1]; return { cx: L.cx, cy: L.cy, w: S.doc.pages[2].w, h: S.doc.pages[2].h }; });
  kiem(gan(t.w / t.h, 419.53 / 595.28, 0.01), 'trang 3 theo đúng CropBox (A5)', t);
  await keo(t.cx, t.cy, 300, 300);
  await page.screenshot({ path: path.join(RA, 'man-hinh-2-dan-dau-pdf.png') });

  f = await taiVe(() => page.click('#nut-luu'));
  await choXong();
  kiem(/tai-lieu_da-sua\.pdf$/.test(f), 'tên file xuất có đuôi _da-sua, không trùng file gốc', path.basename(f));
  const pdfXuat = fs.readFileSync(f);
  // So khổ trang bằng pdf-lib; dựng lại file xuất bằng pdf.js rồi so vị trí dấu với trang trên màn hình
  t = await page.evaluate(async ([goc, moi]) => {
    const u = s => Uint8Array.from(atob(s), c => c.charCodeAt(0)), S = SuaAnh.S;
    const a = await PDFLib.PDFDocument.load(u(goc)), b = await PDFLib.PDFDocument.load(u(moi));
    const kho = d => d.getPages().map(p => { const m = p.getMediaBox(), c = p.getCropBox(); return [m.width, m.height, c.x, c.y, c.width, c.height, p.getRotation().angle].map(v => Math.round(v * 100) / 100).join(','); });
    const js = await SuaAnh.docPdfThu(u(moi));
    // trọng tâm và số điểm "đỏ dấu" trong ô vuông quanh lớp dấu
    function doTrong(c, L) {
      const r = Math.max(L.canvas.width, L.canvas.height) * Math.abs(L.sx) * 0.8, x0 = Math.max(0, Math.round(L.cx - r)), y0 = Math.max(0, Math.round(L.cy - r));
      const w = Math.min(c.width - x0, Math.round(2 * r)), h = Math.min(c.height - y0, Math.round(2 * r)), d = c.getContext('2d').getImageData(x0, y0, w, h).data;
      let n = 0, sx = 0, sy = 0;
      for (let y = 0, i = 0; y < h; y++) for (let x = 0; x < w; x++, i += 4) if (d[i] > 150 && d[i + 1] < 120 && d[i + 2] < 120) { n++; sx += x; sy += y; }
      return { n, x: x0 + sx / n, y: y0 + sy / n };
    }
    const dau = [], chu = [];
    for (let i = 0; i < js.numPages; i++) {
      const p = S.doc.pages[i], pg = await js.getPage(i + 1), vp = pg.getViewport({ scale: p.scale });
      const c = document.createElement('canvas'); c.width = p.w; c.height = p.h; const x = c.getContext('2d'); x.fillStyle = '#fff'; x.fillRect(0, 0, c.width, c.height);
      await pg.render({ canvasContext: x, viewport: vp }).promise;
      const m = doTrong(SuaAnh.flatten(p, '#ffffff'), p.layers[1]), f = doTrong(c, p.layers[1]);
      dau.push({ lechX: +(f.x - m.x).toFixed(2), lechY: +(f.y - m.y).toFixed(2), tiLe: +(f.n / m.n).toFixed(3), n: m.n });
      chu.push((await pg.getTextContent()).items.map(it => it.str).join(' '));
    }
    return { khoGoc: kho(a), khoMoi: kho(b), dau, chu };
  }, [dl.pdf, pdfXuat.toString('base64')]);
  kiem(JSON.stringify(t.khoGoc) === JSON.stringify(t.khoMoi), 'khổ trang, CropBox, góc xoay của file xuất giống hệt file gốc', t.khoMoi);
  kiem(/Trang 1 - chu vector/.test(t.chu[0]) && /Trang 2/.test(t.chu[1]) && /Trang 3/.test(t.chu[2]), 'chữ gốc trong PDF vẫn là chữ thật (bôi đen, tìm kiếm được)');
  kiem(t.dau.every(d => d.n > 2000 && Math.abs(d.lechX) < 1.5 && Math.abs(d.lechY) < 1.5 && Math.abs(d.tiLe - 1) < 0.12), 'dấu trong file xuất nằm đúng chỗ, đúng cỡ như trên màn hình (trang thường, trang xoay 90°, trang CropBox)', t.dau);

  console.log('5. Hoàn tác / làm lại, sửa điểm ảnh trên trang PDF');
  await page.click('#dai-trang .o-trang >> nth=0'); await choXong(); await cho(150);
  for (let i = 0; i < 4; i++) { await page.keyboard.press('Control+z'); await cho(60); }
  t = await A(() => ({ lop: SuaAnh.S.doc.pages[0].layers.length, i: SuaAnh.S.pageIndex, redo: SuaAnh.H.redo.length }));
  kiem(t.lop === 2 && t.i === 1 && t.redo === 4, 'hoàn tác tự chuyển về đúng trang có bước cần hoàn tác', t);
  for (let i = 0; i < 4; i++) { await page.keyboard.press('Control+y'); await cho(60); }
  t = await A(() => SuaAnh.S.doc.pages.map(p => p.layers.length).join(','));
  kiem(t === '2,2,2', 'làm lại khôi phục đủ các lớp', t);
  await page.click('#dai-trang .o-trang >> nth=2'); await choXong(); await cho(150);
  await A(() => { SuaAnh.setActive(SuaAnh.S.doc.pages[2].layers[0].id); });
  await page.keyboard.press('b');
  await keo(100, 900, 500, 900);
  t = await A(() => { const p = SuaAnh.S.doc.pages[2], d = p.layers[0].canvas.getContext('2d').getImageData(300, 900, 1, 1).data; return { mod: p.baseModified, d: Array.from(d) }; });
  kiem(t.mod && t.d[0] > 180 && t.d[1] < 80, 'vẽ bút đỏ lên trang gốc', t);
  f = await taiVe(() => page.click('#nut-luu')); await choXong();
  t = await page.evaluate(async (moi) => {
    const b = await PDFLib.PDFDocument.load(Uint8Array.from(atob(moi), c => c.charCodeAt(0))), p = b.getPage(2), s = p.getSize();
    return { n: b.getPageCount(), w: s.width, h: s.height };
  }, fs.readFileSync(f).toString('base64'));
  kiem(t.n === 3 && gan(t.w, 419.53, 0.6) && gan(t.h, 595.28, 0.6), 'trang đã sửa điểm ảnh vẫn giữ đúng khổ A5 khi xuất', t);
  await page.keyboard.press('Control+z'); await cho(80);
  t = await A(() => SuaAnh.S.doc.pages[2].baseModified);
  kiem(t === false, 'hoàn tác nét vẽ thì trang trở lại nguyên gốc');

  console.log('6. Sửa ảnh thường');
  await moFile(F.anhJpg);
  if (await page.locator('#nen-hop-thoai button', { hasText: 'Vẫn mở file mới' }).count()) await nutHop('Vẫn mở file mới').click();
  await choXong();
  t = await A(() => { const p = SuaAnh.S.doc.pages[0]; return { w: p.w, h: p.h, scale: p.scale, kind: SuaAnh.S.doc.kind }; });
  kiem(t.w === 1600 && t.h === 1000 && t.scale === null, 'mở ảnh JPG 1600×1000', t);
  // chọn theo màu góc trắng rồi xóa -> trong suốt
  await page.keyboard.press('w'); await bam(100, 100); await choXong();
  t = await A(() => SuaAnh.S.sel && SuaAnh.S.sel.bbox);
  kiem(t && gan(t.w, 400, 4) && gan(t.h, 300, 4), 'đũa thần chọn đúng mảng trắng 400×300', t);
  await page.keyboard.press('Delete'); await cho(80);
  t = await A(() => { const c = SuaAnh.S.doc.pages[0].layers[0].canvas.getContext('2d'); return [c.getImageData(200, 150, 1, 1).data[3], c.getImageData(800, 500, 1, 1).data[3]]; });
  kiem(t[0] === 0 && t[1] === 255, 'xóa nền trắng thành trong suốt, phần khác giữ nguyên', t);
  await page.keyboard.press('Control+d');
  // cắt xén bằng chuột + Enter
  await page.keyboard.press('c'); await keo(200, 100, 1400, 900); await page.keyboard.press('Enter'); await cho(150);
  t = await A(() => { const p = SuaAnh.S.doc.pages[0]; return { w: p.w, h: p.h, cw: p.layers[0].canvas.width }; });
  kiem(gan(t.w, 1200, 3) && gan(t.h, 800, 3) && t.cw === t.w, 'cắt xén còn 1200×800', t);
  // xoay phải 90°
  await A(() => SuaAnh.xoayLat('phai')); await cho(100);
  t = await A(() => { const p = SuaAnh.S.doc.pages[0]; return { w: p.w, h: p.h }; });
  kiem(gan(t.w, 800, 3) && gan(t.h, 1200, 3), 'xoay 90° thành 800×1200', t);
  // đổi kích thước 50%
  await A(() => { const p = SuaAnh.S.doc.pages[0]; SuaAnh.doiCoAnh(p.w / 2, p.h / 2); }); await cho(100);
  t = await A(() => { const p = SuaAnh.S.doc.pages[0]; return { w: p.w, h: p.h, cw: p.layers[0].canvas.width }; });
  kiem(gan(t.w, 400, 2) && gan(t.h, 600, 2) && t.cw === t.w, 'đổi kích thước còn một nửa', t);
  // sáng / tương phản qua hộp thoại
  const truoc = await A(() => Array.from(SuaAnh.S.doc.pages[0].layers[0].canvas.getContext('2d').getImageData(200, 300, 1, 1).data));
  await A(() => SuaAnh.moChinhMau('sang')); await cho(150);
  await page.locator('#nen-hop-thoai input[type=range]').first().fill('40'); await cho(200);
  await nutHop('Áp dụng').click(); await cho(150);
  const sau = await A(() => Array.from(SuaAnh.S.doc.pages[0].layers[0].canvas.getContext('2d').getImageData(200, 300, 1, 1).data));
  kiem(sau[0] + sau[1] + sau[2] > truoc[0] + truoc[1] + truoc[2] + 30, 'tăng độ sáng có tác dụng', { truoc, sau });
  await page.keyboard.press('Control+z'); await cho(100);
  t = await A(() => Array.from(SuaAnh.S.doc.pages[0].layers[0].canvas.getContext('2d').getImageData(200, 300, 1, 1).data));
  kiem(JSON.stringify(t) === JSON.stringify(truoc), 'hoàn tác trả lại đúng điểm ảnh cũ', { t, truoc });
  // chữ
  await page.keyboard.press('t'); await bam(60, 80); await cho(200);
  await page.keyboard.type('Xin chào');
  await cho(150);
  await page.keyboard.press('Escape');
  t = await A(() => { const p = SuaAnh.S.doc.pages[0], L = p.layers[p.layers.length - 1]; return { kind: L.kind, nd: L.text && L.text.content, w: L.canvas.width }; });
  kiem(t.kind === 'text' && t.nd === 'Xin chào' && t.w > 40, 'thêm lớp chữ "Xin chào"', t);
  // tẩy, sao chép vùng trên lớp ảnh
  await A(() => SuaAnh.setActive(SuaAnh.S.doc.pages[0].layers[0].id));
  await page.keyboard.press('e'); await keo(100, 500, 300, 500);
  t = await A(() => SuaAnh.S.doc.pages[0].layers[0].canvas.getContext('2d').getImageData(200, 500, 1, 1).data[3]);
  kiem(t === 0, 'tẩy thành trong suốt', t);
  await page.keyboard.press('Control+z'); await cho(80);
  await page.keyboard.press('s');
  { const a = await mh(300, 150); await page.keyboard.down('Alt'); await page.mouse.click(a[0], a[1]); await page.keyboard.up('Alt'); }
  const mauNguon = await A(() => Array.from(SuaAnh.S.doc.pages[0].layers[0].canvas.getContext('2d').getImageData(300, 150, 1, 1).data));
  await keo(300, 450, 301, 451);
  t = await A(() => Array.from(SuaAnh.S.doc.pages[0].layers[0].canvas.getContext('2d').getImageData(300, 450, 1, 1).data));
  kiem(Math.abs(t[0] - mauNguon[0]) + Math.abs(t[1] - mauNguon[1]) + Math.abs(t[2] - mauNguon[2]) < 12, 'sao chép vùng lấy đúng màu ở điểm mẫu', { t, mauNguon });
  await page.screenshot({ path: path.join(RA, 'man-hinh-3-sua-anh.png') });
  // lưu JPG và PNG
  f = await taiVe(async () => { await page.keyboard.press('Control+s'); await nutHop('Lưu').click(); }); await choXong();
  b = fs.readFileSync(f);
  kiem(/anh-chup_da-sua\.jpg$/.test(f) && b[0] === 0xFF && b[1] === 0xD8, 'Ctrl+S lưu JPG với tên mới', path.basename(f));
  await A(() => { document.querySelector('#menu').children[0].querySelector(':scope > button').click(); });
  f = await taiVe(() => page.locator('.muc-menu.mo .bang-menu button', { hasText: 'Lưu ảnh PNG' }).click()); await choXong();
  t = await page.evaluate(async (s) => { const bm = await createImageBitmap(new Blob([Uint8Array.from(atob(s), c => c.charCodeAt(0))])); return [bm.width, bm.height]; }, fs.readFileSync(f).toString('base64'));
  kiem(t[0] === 400 && t[1] === 600, 'file PNG lưu ra đúng 400×600', t);

  console.log('7. Ảnh scan JPG -> giữ cỡ in khi lưu lại và khi xuất PDF');
  await moFile(F.scanJpg);
  if (await page.locator('#nen-hop-thoai button', { hasText: 'Vẫn mở file mới' }).count()) await nutHop('Vẫn mở file mới').click();
  await choXong();
  await page.click('.o-dau'); await cho(300);
  t = await A(() => { const S = SuaAnh.S, p = S.doc.pages[0], L = p.layers[1]; return { wpx: L.canvas.width * L.sx, scale: p.scale }; });
  kiem(gan(t.wpx, 218, 6), 'dán dấu vào ảnh scan khác ra đúng cỡ điểm ảnh (cùng 150 dpi)', t);
  f = await taiVe(async () => { await page.keyboard.press('Control+s'); await nutHop('Lưu').click(); }); await choXong();
  b = fs.readFileSync(f);
  kiem(b[13] === 1 && b.readUInt16BE(14) === 150, 'JPG lưu ra có ghi 150 dpi (in ra đúng khổ A4)', [b[13], b.readUInt16BE(14)]);
  await A(() => { document.querySelector('#menu').children[0].querySelector(':scope > button').click(); });
  f = await taiVe(() => page.locator('.muc-menu.mo .bang-menu button', { hasText: 'Xuất PDF' }).click()); await choXong();
  t = await page.evaluate(async (s) => { const d = await PDFLib.PDFDocument.load(Uint8Array.from(atob(s), c => c.charCodeAt(0))), z = d.getPage(0).getSize(); return [d.getPageCount(), z.width, z.height]; }, fs.readFileSync(f).toString('base64'));
  kiem(t[0] === 1 && gan(t[1], 595.28, 0.5) && gan(t[2], 841.89, 0.8), 'ảnh scan A4 xuất PDF ra đúng khổ A4', t);

  console.log('8. Lỗi trong trang');
  kiem(loiTrang.length === 0, 'không có lỗi JavaScript nào trong suốt quá trình thử', loiTrang.slice(0, 5));

  await browser.close();
  console.log('\nKết quả: ' + dat + ' đạt, ' + hong + ' hỏng. Ảnh chụp màn hình và file xuất thử ở: ' + RA);
  process.exit(hong ? 1 : 0);
})().catch(e => { console.error('Kiểm thử dừng giữa chừng:', e); process.exit(2); });
