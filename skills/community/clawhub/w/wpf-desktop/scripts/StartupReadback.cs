using DesktopStartup;
using System.Text.Json;
using System.Security.Principal;
using System.Xml.Linq;

static Readback Collect(string source, string exe, string mode)
{
    using var identity = WindowsIdentity.GetCurrent();
    var sid = identity.User!.Value;
    var options = JsonSerializer.Deserialize<StartupOptions>(File.ReadAllText(source))!;
    var target = ElevatedStartup.Target(options, exe, sid);
    var store = new WindowsStartupStore();
    var xml = store.ReadTask(target.TaskName);
    var legacy = options.LegacyRunValueName;
    return new(options, exe, sid, mode, xml is null ? null : target.TaskName, xml,
        store.ReadRun(options.AppId),
        legacy is null || legacy.Equals(options.AppId, StringComparison.OrdinalIgnoreCase) ? null : store.ReadRun(legacy),
        store.ReadShortcut(options.AppId),
        mode == "plain" ? store.ReadApproval(options.AppId, options.UseStartupShortcut) : null);
}

Readback[]? records = args is ["--live", var file, var exe, var mode]
    ? [Collect(file, exe, mode)]
    : JsonSerializer.Deserialize<Readback[]>(File.ReadAllText(args.Single()),
    new JsonSerializerOptions { RespectRequiredConstructorParameters = true, RespectNullableAnnotations = true });
if (records is not {Length: > 0}) throw new InvalidDataException("Expected startup records");
foreach (var entry in records)
{
    if (!Path.IsPathFullyQualified(entry.Executable) || !File.Exists(entry.Executable) ||
        new SecurityIdentifier(entry.Sid).IsWellKnown(WellKnownSidType.LocalSystemSid))
        throw new InvalidDataException("Expected an existing published user executable and interactive user SID");
    var target = ElevatedStartup.Target(entry.Options, entry.Executable, entry.Sid);
    switch (entry.Mode)
    {
        case "admin":
            if (entry.TaskXml is null || entry.TaskName != target.TaskName ||
                !ElevatedStartup.Matches(entry.TaskXml, target))
                throw new InvalidDataException("Task identity, settings, trigger or action mismatch");
            var root = XElement.Parse(entry.TaskXml);
            XNamespace ns = "http://schemas.microsoft.com/windows/2004/02/mit/task";
            if (root.Name != ns + "Task" ||
                root.DescendantsAndSelf().Any(e => e.Elements().GroupBy(c => c.Name).Any(g => g.Count() > 1)))
                throw new InvalidDataException("Unexpected task schema or duplicate fields");
            break;
        case "plain":
        case "off":
            if (entry.TaskXml != null || entry.TaskName != null)
                throw new InvalidDataException("Unexpected elevated task");
            break;
        default: throw new InvalidDataException("Unknown startup mode");
    }
    var plain = entry.Mode == "plain";
    string? run = plain && !entry.Options.UseStartupShortcut ? ElevatedStartup.PlainCommand(target) : null;
    var link = plain && entry.Options.UseStartupShortcut ? ElevatedStartup.PlainShortcut(target) : null;
    if (plain && !ElevatedStartup.ApprovalEnabled(entry.Approval))
        throw new InvalidDataException("Plain startup disabled by StartupApproved");
    if (entry.Run != run || entry.LegacyRun != null || !ElevatedStartup.MatchesShortcut(entry.Shortcut, link))
        throw new InvalidDataException("Run, legacy Run or shortcut mismatch");
    Console.WriteLine($"{entry.Mode} readback OK");
}

record Readback(StartupOptions Options, string Executable, string Sid, string Mode,
    string? TaskName, string? TaskXml, string? Run, string? LegacyRun, StartupShortcut? Shortcut, byte[]? Approval = null);
