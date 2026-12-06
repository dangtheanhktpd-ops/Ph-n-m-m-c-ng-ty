// dwg2dxf_acs – chuyển DWG sang DXF bằng thư viện ACadSharp (giấy phép MIT).
//
// Cách gọi giống dwg2dxf của LibreDWG, nên ldcad.thu_vien dùng thay được (tham số --dwg2dxf):
//     dwg2dxf_acs [-y] -o <ra.dxf> <vao.dwg>
//
// Thông báo ghi ra stderr, gộp theo loại:
//     ERROR  – lỗi khi giải mã / ghi (ldcad.thu_vien đếm các dòng này và ghi chú "phải đối chiếu")
//     BOQUA  – loại đối tượng thư viện chưa hỗ trợ, bị bỏ qua
//     WARN   – cảnh báo khác (tham chiếu thiếu, đối tượng lạ được giữ nguyên dạng "không rõ")
// Mã thoát: 0 = tạo được DXF, 1 = hỏng, 2 = gọi sai.
using System.Text;
using System.Text.RegularExpressions;
using ACadSharp;
using ACadSharp.IO;

Encoding.RegisterProvider(CodePagesEncodingProvider.Instance);
Console.OutputEncoding = Encoding.UTF8;

string? vao = null, ra = null;
for (int i = 0; i < args.Length; i++)
{
    if (args[i] == "-y") continue;
    if (args[i] == "-o" && i + 1 < args.Length) ra = args[++i];
    else vao = args[i];
}
if (vao is null || ra is null)
{
    Console.Error.WriteLine("Cách dùng: dwg2dxf_acs [-y] -o <ra.dxf> <vao.dwg>");
    return 2;
}

var dem = new Dictionary<(NotificationType, string), int>();
void Ghi(object? s, NotificationEventArgs e)
{
    var khoa = (e.NotificationType, Regex.Replace(e.Message ?? "", @"\d+", "#"));
    dem[khoa] = dem.GetValueOrDefault(khoa) + 1;
}
void InThongBao()
{
    foreach (var nhom in dem.GroupBy(k => k.Key.Item1).OrderByDescending(g => g.Key))
    {
        string nhan = nhom.Key switch
        {
            NotificationType.Error => "ERROR",
            NotificationType.Warning => "WARN",
            _ => "BOQUA",
        };
        foreach (var k in nhom.OrderByDescending(k => k.Value).Take(12))
            Console.Error.WriteLine($"{nhan} x{k.Value}: {k.Key.Item2}");
        if (nhom.Count() > 12)
            Console.Error.WriteLine($"{nhan} ... và {nhom.Count() - 12} loại thông báo khác");
    }
}

try
{
    CadDocument doc;
    using (var doc_ = new DwgReader(vao))
    {
        doc_.OnNotification += Ghi;
        doc = doc_.Read();
    }
    // DWG đời 2004 có file không ghi bảng mã: thư viện ghi DXF sẽ hỏng -> đặt bảng mã Tây Âu
    // (bảng mã mà chữ VNI / TCVN3 trong bản vẽ cũ vẫn dùng).
    if (string.IsNullOrEmpty(doc.Header.CodePage)) doc.Header.CodePage = "ANSI_1252";

    // Bộ ghi DXF của thư viện BỎ HẲN các mục bảng có tên chứa ký tự cấm: kiểu chữ "VNARIAL*" (chữ dùng
    // kiểu đó mất luôn thông tin phông -> không nhận ra bảng mã cũ), lớp / kiểu nét của bản vẽ tham chiếu
    // "KHUNG TEN|MARK". Đổi tên cho hợp lệ để giữ lại: '*' -> '_', '|' -> '$0$' (như lệnh Bind của AutoCAD).
    int soDoiTen = 0;
    void SuaTen<T>(IEnumerable<T> bang) where T : ACadSharp.Tables.TableEntry
    {
        var daCo = new HashSet<string>(bang.Select(e => e.Name), StringComparer.OrdinalIgnoreCase);
        foreach (T e in bang.ToList())
        {
            string ten = Regex.Replace(e.Name.Replace("|", "$0$"), "[<>/\\\":;?*,=`]", "_");
            if (ten == e.Name) continue;
            string goc = ten;
            for (int k = 2; daCo.Contains(ten); k++) ten = goc + "_" + k;
            daCo.Add(ten);
            e.Name = ten;
            e.Flags &= ~(ACadSharp.Tables.StandardFlags.XrefDependent | ACadSharp.Tables.StandardFlags.XrefResolved);
            soDoiTen++;
        }
    }
    SuaTen(doc.TextStyles);
    SuaTen(doc.Layers);
    SuaTen(doc.LineTypes);
    SuaTen(doc.DimensionStyles);
    if (soDoiTen > 0) Console.Error.WriteLine($"WARN x{soDoiTen}: đổi tên mục bảng có ký tự cấm (* |) để không bị bỏ khi ghi DXF");

    string? thuMuc = Path.GetDirectoryName(Path.GetFullPath(ra));
    if (!string.IsNullOrEmpty(thuMuc)) Directory.CreateDirectory(thuMuc);
    var ghi = new DxfWriter(ra, doc, false);
    ghi.OnNotification += Ghi;
    try { ghi.Write(); }
    finally { try { ghi.Dispose(); } catch (NullReferenceException) { } }   // Dispose hỏng sẽ che mất lỗi thật

    InThongBao();
    Console.WriteLine($"{Path.GetFileName(vao)}: {doc.Header.Version}, {doc.Entities.Count()} đối tượng model, " +
                      $"{doc.BlockRecords.Count()} block -> {new FileInfo(ra).Length / 1024} kB");
    return 0;
}
catch (Exception ex)
{
    InThongBao();
    Console.Error.WriteLine($"ERROR {ex.GetType().Name}: {ex.Message.Split('\n')[0]}");
    try { if (File.Exists(ra)) File.Delete(ra); } catch (IOException) { }
    return 1;
}
