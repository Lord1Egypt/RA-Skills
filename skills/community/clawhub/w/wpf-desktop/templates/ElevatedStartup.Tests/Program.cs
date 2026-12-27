// No test-framework dependency. Ordinary checks use task/registry substitutes; only
// --validate-xml connects to Task Scheduler, without registering or deleting tasks.
using DesktopStartup;
using System.Runtime.InteropServices;
using System.ComponentModel;
using System.Xml.Linq;
using System.Security.Principal;

var options = new StartupOptions("Example.Tests." + Guid.NewGuid().ToString("N"), "Example.exe");
var target = ElevatedStartup.Target(options, @"D:\便携 & apps\Example.exe", "S-1-5-21-1-2-3-1001");
string originalRun = ElevatedStartup.PlainCommand(target);
string desired = ElevatedStartup.TaskXml(target);
if (args.SequenceEqual(["--validate-xml"]))
{
    using (var service = new Microsoft.Win32.TaskScheduler.TaskService())
    {
        foreach (int seconds in new[] { 0, 3, 17, 300 })
        {
            var configured = target with { Options = target.Options with { LogonDelaySeconds = seconds } };
            using var definition = service.NewTask();
            definition.XmlText = ElevatedStartup.TaskXml(configured);
            if (definition.Settings.Priority != System.Diagnostics.ProcessPriorityClass.Normal ||
                !ElevatedStartup.Matches(definition.XmlText, configured))
                throw new Exception("Native XML readback mismatch at delay " + seconds);
            Console.WriteLine("Task Scheduler parsed/read back Normal priority and delay " + seconds + "; no task registered.");
        }
    }
    if (new WindowsStartupStore().ReadTask(options.AppId + ".Missing." + Guid.NewGuid().ToString("N")) is not null)
        throw new Exception("A random missing task was reported as present.");
    Console.WriteLine("TaskScheduler strict named lookup recognized a missing task; no task registered.");
    return;
}
int passed = 0;
void Check(bool condition, string message = "Assertion failed")
{ if (!condition) throw new Exception(message); }
void Test(string name, Action test)
{
    try { test(); passed++; Console.WriteLine("PASS " + name); }
    catch (Exception ex) { Console.Error.WriteLine("FAIL " + name + ": " + ex); Environment.Exit(1); }
}
Exception Error(Action action)
{
    try { action(); } catch (Exception ex) { return ex; }
    throw new Exception("Expected a failure");
}
string Changed(string xml, string name, string value)
{
    var document = XDocument.Parse(xml);
    document.Descendants().Single(e => e.Name.LocalName == name).Value = value;
    return document.ToString();
}

void WithShortcutFiles(Action<string, MemoryStore> test)
{
    Exception? failure = null;
    var thread = new Thread(() =>
    {
        try
        {
            var directory = Directory.CreateTempSubdirectory("wpf-shortcut-files-");
            try { test(directory.FullName, new MemoryStore { ShortcutFiles = new(directory.FullName) }); }
            finally { directory.Delete(true); }
        }
        catch (Exception ex) { failure = ex; }
    });
    thread.SetApartmentState(ApartmentState.STA);
    thread.Start();
    thread.Join();
    if (failure is not null) System.Runtime.ExceptionServices.ExceptionDispatchInfo.Capture(failure).Throw();
}

Test("foreign ordinary entries are protected regardless of approval", () =>
{
    foreach (var operation in Enum.GetValues<StartupOperation>())
    foreach (bool link in new[] {false,true})
    foreach (int flag in new[] {0,2,3})
    {
        var mem = new MemoryStore();
        if (link) mem.Shortcut = new(@"C:\Other\Unrelated.exe", "--tray", @"C:\Other");
        else mem.Run = @"""C:\Other\Unrelated.exe"" --whatever";
        if (flag != 0) mem.Approvals[link] = [(byte)flag,0,0,0,0,0,0,0,0,0,0,0];
        var error = Error(() => ElevatedStartup.Apply(operation, target, mem));
        Check(ElevatedStartup.Classify(error) == StartupFailure.OwnershipConflict && mem.Writes == 0);
    }
    var wrong = new MemoryStore {Run = ElevatedStartup.PlainCommand(target) + " --extra"};
    Error(() => ElevatedStartup.Apply(StartupOperation.Plain, target, wrong));
    Check(wrong.Writes == 0);
});
Test("task failure does not touch unattempted ordinary writes", () =>
{
    var mem = new MemoryStore {FailWriteOnce=true};
    Error(() => ElevatedStartup.Apply(StartupOperation.Install,target,mem));
    Check(!mem.Trace.Any(x => x.StartsWith("WriteRun:")));
});
Test("link path casing is unchanged", () =>
{
    var plain = target with {Options=options with {UseStartupShortcut=true}};
    var link = ElevatedStartup.PlainShortcut(plain);
    var mem = new MemoryStore {Shortcut=link with {Executable=link.Executable.ToUpperInvariant(),
        WorkingDirectory=link.WorkingDirectory.ToUpperInvariant()}};
    Check(ElevatedStartup.Apply(StartupOperation.Plain,plain,mem).Outcome==StartupOutcome.Unchanged && mem.Writes==0);
});
Test("TaskScheduler task lookup preserves query failures and recognizes only missing task HRESULTs", () =>
{
    foreach (Exception missing in new Exception[] { new FileNotFoundException(), new DirectoryNotFoundException(),
        new COMException("missing task", unchecked((int)0x80070002)), new COMException("missing task", unchecked((int)0x80070003)) })
        Check(WindowsStartupStore.ReadTaskXml(() => throw missing) is null);
    foreach (Exception failure in new Exception[] { new UnauthorizedAccessException(), new IOException("query failed"),
        new COMException("access denied", unchecked((int)0x80070005)), new COMException("service unavailable", unchecked((int)0x800706BA)) })
        Check(ReferenceEquals(Error(() => WindowsStartupStore.ReadTaskXml(() => throw failure)), failure));
    Check(WindowsStartupStore.ReadTaskXml(() => desired) == desired);
});
Test("Chinese, spaces and XML metacharacters survive task XML", () =>
{
    var xml = XDocument.Parse(desired);
    Check(xml.Descendants().Single(e => e.Name.LocalName == "Command").Value == target.Executable);
    Check(ElevatedStartup.Matches(desired, target));
    Check(!desired.Contains("cmd /c", StringComparison.OrdinalIgnoreCase));
});
Test("the current apphost path works independently of bundle extraction", () =>
{
    var current = ElevatedStartup.Target(new(options.AppId, "ElevatedStartup.Tests.exe"),
        Environment.ProcessPath!, target.UserSid);
    Check(current.Executable == Environment.ProcessPath);
    Check(ElevatedStartup.Matches(ElevatedStartup.TaskXml(current), current));
});
Test("legacy outer quotes normalize; appended command arguments do not", () =>
{
    Check(ElevatedStartup.Matches(Changed(desired, "Command", "\"" + target.Executable + "\""), target));
    Check(!ElevatedStartup.Matches(Changed(desired, "Command", "\"" + target.Executable + "\" --tray"), target));
    Check(!ElevatedStartup.Matches(Changed(desired, "Command", @"D:\Other\Example.exe"), target));
});
Test("relative paths and development hosts are rejected", () =>
{
    Error(() => ElevatedStartup.NormalizePath("Example.exe"));
    Error(() => ElevatedStartup.Target(options, @"C:\dotnet\dotnet.exe", target.UserSid));
    Error(() => ElevatedStartup.Target(new("../other", "Example.exe"), target.Executable, target.UserSid));
});
Test("installed cleanup preserves portable entries and refuses mixed ownership", () =>
{
    var store = new MemoryStore { Run = @"""C:\portable\Example.exe"" --tray" };
    var original = store.Run;
    var op = StartupOperation.UninstallInstalled;
    Check(ElevatedStartup.Request(op, target, _ => throw new Exception("Unexpected UAC"), store).Outcome == StartupOutcome.Unchanged);
    store.Shortcut = ElevatedStartup.PlainShortcut(target);
    var mixed = ElevatedStartup.Request(op, target, _ => throw new Exception("Unexpected UAC"), store);
    Check(mixed.Failure == StartupFailure.OwnershipConflict && store.Writes == 0 && store.Run == original && store.Shortcut is not null);
});
Test("ordinary startup setup and installed cleanup run without elevation", () =>
{
    var store = new MemoryStore();
    int? NoUac(System.Diagnostics.ProcessStartInfo _) => throw new Exception("Unexpected UAC");
    Check(ElevatedStartup.Request(StartupOperation.Plain, target, NoUac, store).Outcome == StartupOutcome.Applied);
    Check(store.Run == ElevatedStartup.PlainCommand(target));
    Check(ElevatedStartup.Request(StartupOperation.UninstallInstalled, target, NoUac, store).Outcome == StartupOutcome.Applied);
    Check(store.Run is null && store.Task is null);
});
Test("installed task cleanup requires consent and validates removal", () =>
{
    var store = new MemoryStore { Task = desired };
    var op = StartupOperation.UninstallInstalled;
    Check(ElevatedStartup.Request(op, target, _ => throw new Win32Exception(1223), store).Outcome == StartupOutcome.Cancelled);
    Check(store.Task == desired && store.Writes == 0);
    var result = ElevatedStartup.Request(op, target, info => {
        Check(info.Verb == "runas" && info.ArgumentList.Contains("uninstallinstalled"));
        ElevatedStartup.Apply(op, target, store);
        return 0;
    }, store);
    Check(result.Outcome == StartupOutcome.Applied && store.Task is null);
});
Test("helper accepts only fixed startup operations for the original account", () =>
{
    foreach (var operation in new[] { "install", "repair", "uninstall", "plain", "uninstallinstalled" })
        ElevatedStartup.ParseHelper([ElevatedStartup.HelperSwitch, operation, target.UserSid], target.UserSid);
    Error(() => ElevatedStartup.ParseHelper([ElevatedStartup.HelperSwitch, "install", "S-1-5-18"], target.UserSid));
    Error(() => ElevatedStartup.ParseHelper([ElevatedStartup.HelperSwitch, "run", target.UserSid], target.UserSid));
    Error(() => ElevatedStartup.ParseHelper([ElevatedStartup.HelperSwitch, "install", target.UserSid, "10", "extra"], target.UserSid));
    Error(() => ElevatedStartup.ParseHelper([ElevatedStartup.HelperSwitch, "install", target.UserSid, "arbitrary.exe"], target.UserSid));
});
Test("task names isolate users", () =>
{
    var other = ElevatedStartup.Target(options, target.Executable, "S-1-5-21-1-2-3-1002");
    Check(other.TaskName != target.TaskName);
    Check(!ElevatedStartup.Matches(ElevatedStartup.TaskXml(other), target));
});
Test("UAC cancellation changes no startup state", () =>
{
    var store = new MemoryStore { Run = originalRun, FailRead = true };
    var result = ElevatedStartup.Request(StartupOperation.Install, target, _ => throw new Win32Exception(1223), store);
    Check(result.Outcome == StartupOutcome.Cancelled && store.Writes == 0 && store.Run == originalRun);
});
Test("the launch request fixes the exe, runas verb, operation and requester SID", () =>
{
    var store = new MemoryStore { Task = desired };
    var result = ElevatedStartup.Request(StartupOperation.Install, target, info =>
    {
        Check(info.FileName == target.Executable && info.Verb == "runas" && info.UseShellExecute);
        Check(info.ArgumentList.SequenceEqual([ElevatedStartup.HelperSwitch, "install", target.UserSid, "3"]));
        return 0;
    }, store);
    Check(result.Outcome == StartupOutcome.Applied && store.Writes == 0);
});
Test("timeout is uncertainty and never replays the helper", () =>
{
    int launches = 0;
    var store = new MemoryStore { Run = originalRun, FailRead = true };
    var result = ElevatedStartup.Request(StartupOperation.Repair, target, _ => { launches++; return null; }, store);
    Check(result.Outcome == StartupOutcome.Uncertain && launches == 1 && store.Writes == 0);
});
Test("post-helper access denial is uncertainty, not a claimed rollback", () =>
{
    var result = ElevatedStartup.Request(StartupOperation.Install, target, _ => 0, new MemoryStore { FailRead = true });
    Check(result.Outcome == StartupOutcome.Uncertain);
});
Test("helper account mismatch and registration failure are distinct", () =>
{
    var store = new MemoryStore { FailRead = true };
    var mismatch = ElevatedStartup.Request(StartupOperation.Install, target, _ => 5, store);
    var failure = ElevatedStartup.Request(StartupOperation.Install, target, _ => 4, store);
    Check(mismatch.Outcome == StartupOutcome.Failed && mismatch.Detail!.Contains("account"));
    Check(failure.Outcome == StartupOutcome.Failed && failure.Detail!.Contains("exited 4"));
    Check(store.Writes == 0);
});
Test("privilege, logon, battery and lifetime changes fail readback", () =>
{
    foreach (var (name, value) in new[] { ("RunLevel", "LeastPrivilege"), ("LogonType", "Password"),
        ("DisallowStartIfOnBatteries", "true"), ("StopIfGoingOnBatteries", "true"),
        ("ExecutionTimeLimit", "PT72H"), ("MultipleInstancesPolicy", "Parallel"), ("Arguments", "--help"),
        ("RunOnlyIfIdle", "true"), ("RunOnlyIfNetworkAvailable", "true") })
        Check(!ElevatedStartup.Matches(Changed(desired, name, value), target), name);
});
Test("registered XML may leave out default enabled, network and idle flags", () =>
{
    var xml = XDocument.Parse(desired);
    string[] defaults = ["Enabled", "RunOnlyIfNetworkAvailable", "RunOnlyIfIdle"];
    xml.Descendants().Where(e => defaults.Contains(e.Name.LocalName)).Remove();
    Check(ElevatedStartup.Matches(xml.ToString(), target));
    foreach (var (parent, field, value) in new[] {
        ("Settings", "Enabled", "false"), ("LogonTrigger", "Enabled", "false"),
        ("Settings", "RunOnlyIfNetworkAvailable", "true"), ("Settings", "RunOnlyIfIdle", "true"),
        ("Settings", "Enabled", ""), ("LogonTrigger", "Enabled", "invalid") })
    {
        var changed = XDocument.Parse(xml.ToString());
        var node = changed.Descendants().Single(e => e.Name.LocalName == parent);
        node.Add(new XElement(node.Name.Namespace + field, value));
        Check(!ElevatedStartup.Matches(changed.ToString(), target), parent + "/" + field + "=" + value);
    }
});
Test("registered account names and omitted defaults preserve SID isolation", () =>
{
    using var identity = WindowsIdentity.GetCurrent();
    var current = target with { UserSid = identity.User!.Value };
    XNamespace ns = "http://schemas.microsoft.com/windows/2004/02/mit/task";
    foreach (var (principalName, triggerName) in new[] { (true, false), (false, true), (true, true) })
    {
        var xml = XDocument.Parse(ElevatedStartup.TaskXml(current));
        var principal = xml.Descendants(ns + "Principal").Single().Element(ns + "UserId")!;
        var trigger = xml.Descendants(ns + "LogonTrigger").Single().Element(ns + "UserId")!;
        if (principalName) principal.Value = identity.Name;
        if (triggerName) trigger.Value = identity.Name;
        xml.Descendants().Where(e => e.Name.LocalName is
            "Enabled" or "RunOnlyIfNetworkAvailable" or "RunOnlyIfIdle").Remove();
        xml.Root!.Element(ns + "RegistrationInfo")!.Add(new XElement(ns + "URI", "\\" + current.TaskName));
        Check(ElevatedStartup.Matches(xml.ToString(), current));

        var otherSid = new SecurityIdentifier(identity.User.Value == "S-1-5-18" ? "S-1-5-19" : "S-1-5-18");
        string otherAccount = ((NTAccount)otherSid.Translate(typeof(NTAccount))).Value;
        principal.Value = otherAccount;
        Check(!ElevatedStartup.Matches(xml.ToString(), current));
        principal.Value = current.UserSid;
        trigger.Value = otherAccount;
        Check(!ElevatedStartup.Matches(xml.ToString(), current));
        trigger.Value = "";
        Check(!ElevatedStartup.Matches(xml.ToString(), current));
    }
});
Test("install verifies the task before clearing plain startup", () =>
{
    var store = new MemoryStore { Run = originalRun };
    var result = ElevatedStartup.Apply(StartupOperation.Install, target, store);
    Check(result.Outcome == StartupOutcome.Applied && store.Run is null);
    Check(ElevatedStartup.Matches(store.Task, target));
    Check(store.Trace.IndexOf("ReadTask:verified") < store.Trace.IndexOf("WriteRun:clear"));
});
Test("repair repoints a moved portable exe", () =>
{
    var store = new MemoryStore { Task = Changed(desired, "Command", @"C:\Old\Example.exe") };
    ElevatedStartup.Apply(StartupOperation.Repair, target, store);
    Check(ElevatedStartup.Matches(store.Task, target));
});
Test("repair re-enables a disabled task", () =>
{
    var xml = XDocument.Parse(desired);
    xml.Descendants().Where(e => e.Name.LocalName == "Enabled").Last().Value = "false";
    var store = new MemoryStore { Task = xml.ToString() };
    ElevatedStartup.Apply(StartupOperation.Repair, target, store);
    Check(ElevatedStartup.Matches(store.Task, target));
});
Test("repair removes unconfigured trigger expiration, start bounds and delays", () =>
{
    foreach (var (name, value) in new[] { ("StartBoundary", "2099-01-01T00:00:00"),
        ("EndBoundary", "2000-01-01T00:00:00"), ("Delay", "PT24H") })
    {
        var xml = XDocument.Parse(desired);
        var trigger = xml.Descendants().Single(e => e.Name.LocalName == "LogonTrigger");
        trigger.AddFirst(new XElement(trigger.Name.Namespace + name, value));
        var store = new MemoryStore { Task = xml.ToString() };
        Check(!ElevatedStartup.Matches(store.Task, target));
        Check(ElevatedStartup.Apply(StartupOperation.Repair, target, store).Outcome == StartupOutcome.Applied);
        Check(ElevatedStartup.Matches(store.Task, target));
    }
});
Test("concurrent helper cannot overwrite a transaction or its rollback snapshot", () =>
{
    using var entered = new ManualResetEventSlim();
    using var release = new ManualResetEventSlim();
    var store = new MemoryStore { BeforeWrite = () => {
        entered.Set();
        if (!release.Wait(TimeSpan.FromSeconds(10))) throw new TimeoutException("test coordination");
    } };
    var first = Task.Run(() => ElevatedStartup.Apply(StartupOperation.Install, target, store));
    try
    {
        Check(entered.Wait(TimeSpan.FromSeconds(10)), "first helper did not acquire its lock");
        int reads = store.Trace.Count;
        var error = Error(() => ElevatedStartup.Apply(StartupOperation.Uninstall, target, store));
        Check(error.Message.Contains("in progress") && store.Trace.Count == reads);
    }
    finally { release.Set(); }
    Check(first.GetAwaiter().GetResult().Outcome == StartupOutcome.Applied);
    Check(ElevatedStartup.Matches(store.Task, target));
});
Test("install, repair and uninstall are idempotent", () =>
{
    var store = new MemoryStore { Task = desired };
    Check(ElevatedStartup.Apply(StartupOperation.Install, target, store).Outcome == StartupOutcome.Unchanged);
    Check(ElevatedStartup.Apply(StartupOperation.Repair, target, store).Outcome == StartupOutcome.Unchanged);
    Check(store.Writes == 0);
    ElevatedStartup.Apply(StartupOperation.Uninstall, target, store);
    int writes = store.Writes;
    Check(store.Task is null && store.Run is null);
    Check(ElevatedStartup.Apply(StartupOperation.Uninstall, target, store).Outcome == StartupOutcome.Unchanged);
    Check(store.Writes == writes);
});
Test("uninstall clears both startup mechanisms", () =>
{
    var store = new MemoryStore { Task = desired, Run = originalRun };
    ElevatedStartup.Apply(StartupOperation.Uninstall, target, store);
    Check(store.Task is null && store.Run is null);
});
Test("a foreign task is never overwritten or removed", () =>
{
    foreach (var operation in Enum.GetValues<StartupOperation>())
    {
        var store = new MemoryStore { Task = Changed(desired, "Source", "another-app"), Run = originalRun };
        Error(() => ElevatedStartup.Apply(operation, target, store));
        Check(store.Writes == 0 && store.Run == originalRun);
    }
});
Test("permission-denied queries preserve uncertainty and make no writes", () =>
{
    var store = new MemoryStore { FailRead = true, Run = originalRun };
    var error = Error(() => ElevatedStartup.Apply(StartupOperation.Install, target, store));
    Check(error.ToString().Contains("80070005") && error.Message.Contains("preflight"));
    Check(store.Writes == 0 && store.Run == originalRun);
});
Test("partial registration failure restores the old task and Run entry", () =>
{
    string old = Changed(desired, "Command", @"D:\Old\Example.exe");
    var store = new MemoryStore { Task = old, Run = originalRun, FailWriteOnce = true };
    var error = Error(() => ElevatedStartup.Apply(StartupOperation.Repair, target, store));
    Check(store.Task == old && store.Run == originalRun);
    Check(error.Message.Contains("previous startup restored"));
});
Test("bad registration readback removes the partial new task", () =>
{
    var store = new MemoryStore { Run = originalRun, CorruptWriteOnce = true };
    var error = Error(() => ElevatedStartup.Apply(StartupOperation.Install, target, store));
    Check(store.Task is null && store.Run == originalRun);
    Check(error.Message.Contains("verify task"));
});
Test("Run cleanup failure rolls back an already registered task", () =>
{
    var store = new MemoryStore { Run = originalRun, FailRunOnce = true };
    Error(() => ElevatedStartup.Apply(StartupOperation.Install, target, store));
    Check(store.Task is null && store.Run == originalRun);
});
Test("partial uninstall failure restores both old entries", () =>
{
    var store = new MemoryStore { Task = desired, Run = originalRun, FailDeleteOnce = true };
    Error(() => ElevatedStartup.Apply(StartupOperation.Uninstall, target, store));
    Check(store.Task == desired && store.Run == originalRun);
});
Test("failed task rollback leaves an untouched Run entry alone", () =>
{
    var store = new MemoryStore { Run = originalRun, CorruptWriteOnce = true, FailDeleteAlways = true };
    var error = Error(() => ElevatedStartup.Apply(StartupOperation.Install, target, store));
    Check(error.Message.Contains("rollback incomplete"));
    Check(!store.Trace.Any(x => x.StartsWith("WriteRun:")) && store.Run == originalRun);
});


Test("independent Run rollback proceeds after a failed task restore", () =>
{
    var store = new MemoryStore { Run = originalRun, FailRunOnce = true, FailDeleteAlways = true };
    var error = Error(() => ElevatedStartup.Apply(StartupOperation.Install, target, store));
    Check(error is StartupRollbackException && store.Trace.Contains("WriteRun:" + originalRun) && store.Run == originalRun);
});

Test("configured delay and Normal priority survive generation and readback", () =>
{
    foreach (int seconds in new[] { 0, 3, 17, 300 })
    {
        var configured = target with { Options = target.Options with { LogonDelaySeconds = seconds } };
        string xml = ElevatedStartup.TaskXml(configured);
        Check(ElevatedStartup.Matches(xml, configured));
        Check(XDocument.Parse(xml).Descendants().Single(e => e.Name.LocalName == "Priority").Value == "4");
        Check(!ElevatedStartup.Matches(Changed(xml, "Priority", "7"), configured));
        if (seconds != 0)
        {
            Check(!ElevatedStartup.Matches(Changed(xml, "Delay", "PT1H"), configured));
            Check(!ElevatedStartup.Matches(Changed(xml, "Delay", "bad-duration"), configured));
        }
        var store = new MemoryStore { Task = desired };
        ElevatedStartup.Apply(StartupOperation.Repair, configured, store);
        Check(ElevatedStartup.Matches(store.Task, configured));
    }
});
Test("helper accepts only bounded numeric delay and forwards the configured value", () =>
{
    foreach (string invalid in new[] { "-1", "301", "1.5", "arbitrary.exe", "--show" })
        Error(() => ElevatedStartup.ParseHelper([ElevatedStartup.HelperSwitch, "install", target.UserSid, invalid], target.UserSid));
    var configured = target with { Options = target.Options with { LogonDelaySeconds = 17 } };
    var store = new MemoryStore { Task = ElevatedStartup.TaskXml(configured) };
    var result = ElevatedStartup.Request(StartupOperation.Install, configured, info => {
        Check(info.ArgumentList.SequenceEqual([ElevatedStartup.HelperSwitch, "install", target.UserSid, "17"]));
        Check(ElevatedStartup.HelperDelay(info.ArgumentList.ToArray()) == 17);
        return 0;
    }, store);
    Check(result.Outcome == StartupOutcome.Applied);
    foreach (int invalid in new[] { -1, 301 })
        Error(() => ElevatedStartup.Target(options with { LogonDelaySeconds = invalid }, target.Executable, target.UserSid));
});
Test("normal switch rolls back the task and both Run names together", () =>
{
    var configured = target with { Options = target.Options with { LegacyRunValueName = "Legacy.Tests" } };
    var store = new MemoryStore { Task = desired, Run = originalRun, Legacy = originalRun, FailLegacyOnce = true };
    Error(() => ElevatedStartup.Apply(StartupOperation.Plain, configured, store));
    Check(store.Task == desired && store.Run == originalRun && store.Legacy == originalRun);
    ElevatedStartup.Apply(StartupOperation.Plain, configured, store);
    Check(store.Task is null && store.Run == ElevatedStartup.PlainCommand(configured) && store.Legacy is null);
});
Test("overlong Run commands fail before changing either startup mechanism", () =>
{
    var longTarget = ElevatedStartup.Target(options, @"D:\" + new string('a', 260) + @"\Example.exe", target.UserSid);
    var store = new MemoryStore { Task = desired, Run = originalRun };
    Error(() => ElevatedStartup.Apply(StartupOperation.Plain, longTarget, store));
    Check(store.Task == desired && store.Run == originalRun && store.Writes == 0);
});
Test("portable plain autostart creates shortcut and cleans up Run entry", () =>
{
    var portableTarget = target with { Options = target.Options with { UseStartupShortcut = true } };
    var store = new MemoryStore { Run = originalRun };
    var result = ElevatedStartup.Apply(StartupOperation.Plain, portableTarget, store);
    Check(result.Outcome == StartupOutcome.Applied);
    Check(store.Shortcut == ElevatedStartup.PlainShortcut(portableTarget));
    Check(store.Run is null);
    Check(store.Task is null);
});
Test("portable plain autostart rollback restores previous shortcut and Run entry", () =>
{
    var portableTarget = target with { Options = target.Options with { UseStartupShortcut = true } };
    var previous = new StartupShortcut(target.Executable, "--tray", @"C:\old-data");
    var store = new MemoryStore { Run = originalRun, Shortcut = previous, FailShortcutOnce = true };
    Error(() => ElevatedStartup.Apply(StartupOperation.Plain, portableTarget, store));
    Check(store.Run == originalRun && store.Shortcut == previous);
});
Test("installing elevated task cleans up both Run entry and portable shortcut", () =>
{
    var portableTarget = target with { Options = target.Options with { UseStartupShortcut = true } };
    var store = new MemoryStore { Run = originalRun, Shortcut = ElevatedStartup.PlainShortcut(portableTarget) };
    var result = ElevatedStartup.Apply(StartupOperation.Install, portableTarget, store);
    Check(result.Outcome == StartupOutcome.Applied);
    Check(ElevatedStartup.Matches(store.Task, portableTarget));
    Check(store.Run is null && store.Shortcut is null);
});
Test("uninstalling clears task, Run entry, and portable shortcut", () =>
{
    var portableTarget = target with { Options = target.Options with { UseStartupShortcut = true } };
    var store = new MemoryStore { Task = desired, Run = originalRun, Shortcut = ElevatedStartup.PlainShortcut(portableTarget) };
    var result = ElevatedStartup.Apply(StartupOperation.Uninstall, portableTarget, store);
    Check(result.Outcome == StartupOutcome.Applied);
    Check(store.Task is null && store.Run is null && store.Shortcut is null);
});
Test("shortcut read failures stop every operation before any writes", () =>
{
    foreach (var operation in Enum.GetValues<StartupOperation>())
    {
        var store = new MemoryStore { Task = desired, Run = originalRun, FailShortcutRead = true };
        var error = Error(() => ElevatedStartup.Apply(operation, target, store));
        Check(error.Message.Contains("preflight") && ElevatedStartup.Classify(error) == StartupFailure.AccessDenied);
        Check(store.Writes == 0 && store.Task == desired && store.Run == originalRun);
    }
});
Test("post-helper shortcut read failures preserve uncertainty", () =>
{
    var store = new MemoryStore { Task = desired, FailShortcutRead = true };
    var result = ElevatedStartup.Request(StartupOperation.Install, target, _ => 0, store);
    Check(result.Outcome == StartupOutcome.Uncertain && result.Failure == StartupFailure.AccessDenied && store.Writes == 0);
});
Test("a stale shortcut working directory is repaired instead of reported unchanged", () =>
{
    var portableTarget = target with { Options = options with { UseStartupShortcut = true } };
    var expected = ElevatedStartup.PlainShortcut(portableTarget);
    var store = new MemoryStore { Shortcut = expected with { WorkingDirectory = @"C:\old-data" } };
    Check(ElevatedStartup.Apply(StartupOperation.Plain, portableTarget, store).Outcome == StartupOutcome.Applied);
    Check(store.Shortcut == expected);
});
Test("post-helper readback checks the shortcut working directory", () =>
{
    var portableTarget = target with { Options = options with { UseStartupShortcut = true } };
    var store = new MemoryStore { Shortcut = ElevatedStartup.PlainShortcut(portableTarget) with { WorkingDirectory = @"C:\old-data" } };
    store.Task = desired;
    Check(ElevatedStartup.Request(StartupOperation.Plain, portableTarget, _ => { store.Task = null; return 0; }, store).Outcome == StartupOutcome.Uncertain);
});
Test("rollback reports an incorrectly restored shortcut working directory", () =>
{
    var portableTarget = target with { Options = options with { UseStartupShortcut = true } };
    var previous = new StartupShortcut(target.Executable, "--tray", @"C:\old-data");
    var store = new MemoryStore { Shortcut = previous, FailShortcutOnce = true, CorruptShortcutWorkingDirectoryAtWrite = 2 };
    var error = Error(() => ElevatedStartup.Apply(StartupOperation.Plain, portableTarget, store));
    Check(error is StartupRollbackException && ElevatedStartup.Classify(error) == StartupFailure.RollbackIncomplete);
    Check(store.Shortcut?.WorkingDirectory != previous.WorkingDirectory);
});
Test("shortcut startup supports arguments beyond the Run command limit", () =>
{
    var portableTarget = target with { Options = options with { UseStartupShortcut = true, PlainArguments = new string('x', 300) } };
    var store = new MemoryStore();
    Check(ElevatedStartup.Apply(StartupOperation.Plain, portableTarget, store).Outcome == StartupOutcome.Applied);
    Check(store.Shortcut == ElevatedStartup.PlainShortcut(portableTarget) && store.Run is null);
    Check(ElevatedStartup.Request(StartupOperation.Plain, portableTarget, _ => throw new Exception("Unexpected UAC"), store).Outcome == StartupOutcome.Unchanged);
});
Test("case-only legacy Run names are the same registry value", () =>
{
    var sameName = target with { Options = options with { LegacyRunValueName = options.AppId.ToUpperInvariant() } };
    var store = new MemoryStore();
    Check(ElevatedStartup.Apply(StartupOperation.Plain, sameName, store).Outcome == StartupOutcome.Applied);
    Check(store.Run == ElevatedStartup.PlainCommand(sameName));
    Check(ElevatedStartup.Request(StartupOperation.Plain, sameName, _ => throw new Exception("Unexpected UAC"), store).Outcome == StartupOutcome.Unchanged);
});
Test("a fresh profile can read or remove an absent Startup folder and create it on demand", () => WithShortcutFiles((directory, _) =>
{
    string startup = Path.Combine(directory, "Startup");
    var shortcuts = new StartupShortcutStore(startup);
    Check(shortcuts.Read(options.AppId) is null);
    shortcuts.Write(options.AppId, null);
    Check(!Directory.Exists(startup));

    var intended = new StartupShortcut(Environment.ProcessPath!, "--tray", directory);
    shortcuts.Write(options.AppId, intended);
    var actual = shortcuts.Read(options.AppId);
    Check(actual is not null && (actual with { FileContentsBase64 = null }) == intended);
}));

Test("native shortcut retains a missing target for moved-copy repair", () => WithShortcutFiles((directory, store) =>
{
    string old = Path.Combine(directory, "old", "Example.exe");
    var moved = target with {Options=options with {UseStartupShortcut=true, PreviousExecutable=old}};
    store.WriteShortcut(options.AppId, new(old, "--tray", Path.GetDirectoryName(old)!));
    Check(store.ReadShortcut(options.AppId)?.Executable == old && !File.Exists(old));
    Check(ElevatedStartup.ReadState(moved,store).NeedsRepair);
}));

Test("native shortcut absence is distinct from a corrupt or locked file", () => WithShortcutFiles((directory, store) =>
{
    string path = Path.Combine(directory, options.AppId + ".lnk");
    Check(store.ReadShortcut(options.AppId) is null);
    Check(ElevatedStartup.Apply(StartupOperation.Uninstall, target, store).Outcome == StartupOutcome.Unchanged);
    byte[] corrupt = System.Text.Encoding.UTF8.GetBytes("invalid shortcut");
    File.WriteAllBytes(path, corrupt);
    Error(() => store.ReadShortcut(options.AppId));
    var error = Error(() => ElevatedStartup.Apply(StartupOperation.Uninstall, target, store));
    Check(error.Message.Contains("preflight") && store.Writes == 0 && File.ReadAllBytes(path).SequenceEqual(corrupt));
    var previous = new StartupShortcut(Environment.ProcessPath!, "--old", Environment.GetFolderPath(Environment.SpecialFolder.Windows));
    store.ShortcutFiles!.Write(options.AppId, previous);
    using (var locked = new FileStream(path, FileMode.Open, FileAccess.ReadWrite, FileShare.None))
    {
        Error(() => store.ReadShortcut(options.AppId));
        error = Error(() => ElevatedStartup.Apply(StartupOperation.Uninstall, target, store));
        Check(error.Message.Contains("preflight") && store.Writes == 0);
    }
    Check(store.ReadShortcut(options.AppId) is { } snapshot && snapshot with { FileContentsBase64 = null } == previous);
}));
Test("native shortcut replacement waits for a transient file lock and preserves a locked destination", () => WithShortcutFiles((directory, store) =>
{
    var entry = new StartupShortcut(Environment.ProcessPath!, "--first", directory);
    var shortcuts = store.ShortcutFiles!;
    shortcuts.Write(options.AppId, entry);
    var path = Path.Combine(directory, options.AppId + ".lnk");
    var replacement = entry with { Arguments = "--second" };
    using (var locked = File.Open(path, FileMode.Open, FileAccess.Read, FileShare.Read))
    {
        var release = Task.Run(async () => { await Task.Delay(75); locked.Dispose(); });
        shortcuts.Write(options.AppId, replacement);
        release.GetAwaiter().GetResult();
    }
    using (File.Open(path, FileMode.Open, FileAccess.Read, FileShare.Read))
        Error(() => shortcuts.Write(options.AppId, entry));
    Check(shortcuts.Read(options.AppId)?.Arguments == replacement.Arguments);
}));
Test("native shortcut reads preserve long Unicode arguments and whitespace", () => WithShortcutFiles((_, store) =>
{
    foreach (int length in new[] { 258, 259, 260, 300, 4096 })
    {
        var previous = new StartupShortcut(Environment.ProcessPath!, "  --name=\"中文 路径\" " + new string('x', length) + "  ",
            Environment.GetFolderPath(Environment.SpecialFolder.Windows));
        store.ShortcutFiles!.Write(options.AppId, previous);
        Check(store.ReadShortcut(options.AppId) is { } snapshot && snapshot with { FileContentsBase64 = null } == previous,
            "Shortcut data truncated at argument length " + length);
    }
}));
Test("native shortcut rollback restores original bytes and launch fields after a partial write", () => WithShortcutFiles((directory, store) =>
{
    var portableTarget = ElevatedStartup.Target(options with { UseStartupShortcut = true, ExecutableName = Path.GetFileName(Environment.ProcessPath!) },
        Environment.ProcessPath!, target.UserSid);
    var previous = new StartupShortcut(Environment.ProcessPath!, "--old=\"中文 路径\" " + new string('x', 300) + "  ",
        Environment.GetFolderPath(Environment.SpecialFolder.Windows));
    store.ShortcutFiles!.Write(options.AppId, previous);
    string path = Path.Combine(directory, options.AppId + ".lnk");
    var link = (IShellLinkW)new ShellLink();
    try
    {
        var file = (System.Runtime.InteropServices.ComTypes.IPersistFile)link;
        file.Load(path, 0);
        link.SetDescription("Keep my original description");
        file.Save(path, false);
    }
    finally { Marshal.FinalReleaseComObject(link); }
    var original = store.ReadShortcut(options.AppId);
    Check(original is not null && original with { FileContentsBase64 = null } == previous);
    byte[] originalBytes = File.ReadAllBytes(path);
    portableTarget = portableTarget with {Options=portableTarget.Options with {PlainArguments=previous.Arguments}};
    store.FailShortcutOnce = true;
    var error = Error(() => ElevatedStartup.Apply(StartupOperation.Plain, portableTarget, store));
    Check(error is not StartupRollbackException && error.Message.Contains("previous startup restored"));
    Check(store.ReadShortcut(options.AppId) == original && store.Run is null && store.Task is null);
    Check(File.ReadAllBytes(path).SequenceEqual(originalBytes));
}));

foreach (bool shortcut in new[] { false, true })
{
    var plain = target with { Options = options with { UseStartupShortcut = shortcut } };
    Test("disabled approval repair and rollback, shortcut=" + shortcut, () =>
    {
        var store = new MemoryStore();
        ElevatedStartup.Apply(StartupOperation.Plain, plain, store);
        byte[] disabled = [3,0,0,0,1,2,3,4,5,6,7,8];
        store.Approvals[shortcut] = disabled;
        int writes = store.Writes;
        Check(!ElevatedStartup.ApprovalEnabled(store.ReadApproval(options.AppId, shortcut)) && store.Writes == writes);
        store.FailApprovalOnce = true;
        var error = Error(() => ElevatedStartup.Apply(StartupOperation.Plain, plain, store));
        Check(error is not StartupRollbackException && store.Approvals[shortcut]!.SequenceEqual(disabled));
        Check(ElevatedStartup.Apply(StartupOperation.Plain, plain, store).Outcome == StartupOutcome.Applied);
        Check(store.Approvals[shortcut] == null);
        Check(ElevatedStartup.Apply(StartupOperation.Plain, plain, store).Outcome == StartupOutcome.Unchanged);
        store.Approvals[shortcut] = [3];
        writes = store.Writes;
        Error(() => ElevatedStartup.Apply(StartupOperation.Plain, plain, store));
        Check(store.Writes == writes);
    });
}
Test("state readback and explicit moved-copy repair", () =>
{
    foreach (bool shortcut in new[] {false,true})
    {
        var mem = new MemoryStore();
        var moved = target with {Options=options with {UseStartupShortcut=shortcut, PreviousExecutable=@"C:\Old\Example.exe"}};
        var old = moved with {Executable=moved.Options.PreviousExecutable!};
        Check(ElevatedStartup.ReadState(moved,mem).Mode == StartupMode.Off);
        if (shortcut) mem.Shortcut = ElevatedStartup.PlainShortcut(old);
        else mem.Run = ElevatedStartup.PlainCommand(old);
        mem.Approvals[shortcut] = [3,0,0,0,0,0,0,0,0,0,0,0];
        Check(ElevatedStartup.ReadState(moved,mem) == new StartupState(StartupMode.Plain,true,false) && mem.Writes==0);
        ElevatedStartup.Apply(StartupOperation.Plain,moved,mem);
        Check(ElevatedStartup.ReadState(moved,mem) == new StartupState(StartupMode.Plain,false,false));
        mem.Task = desired;
        Check(ElevatedStartup.ReadState(moved,mem) == new StartupState(StartupMode.Administrator,true,true));
        ElevatedStartup.Apply(StartupOperation.Repair,moved,mem);
        Check(ElevatedStartup.ReadState(moved,mem) == new StartupState(StartupMode.Administrator,false,true));
    }
});
Test("another copy keeps its approval and startup command", () =>
{
    var store = new MemoryStore { Run = "\"C:\\Other\\Example.exe\" --tray" };
    store.Approvals[false] = [3,0,0,0,1,2,3,4,5,6,7,8];
    var error = Error(() => ElevatedStartup.Apply(StartupOperation.Plain, target, store));
    Check(ElevatedStartup.Classify(error) == StartupFailure.OwnershipConflict && store.Writes == 0);
});
Test("task DACL snapshot and verified rollback", () =>
{
    var store = new MemoryStore { Task = desired, Dacl = "", FailRunOnce = true };
    Error(() => ElevatedStartup.Apply(StartupOperation.Plain, target, store));
    Check(store.Writes == 0);
    store.Dacl = "custom";
    var error = Error(() => ElevatedStartup.Apply(StartupOperation.Plain, target, store));
    Check(error is not StartupRollbackException && store.Task == desired && store.Dacl == "custom");
    store.FailRunOnce = store.BadRestore = true;
    Check(Error(() => ElevatedStartup.Apply(StartupOperation.Plain, target, store)) is StartupRollbackException);
});

Console.WriteLine($"{passed} isolated startup checks passed; no OS startup state accessed.");

sealed class MemoryStore : IStartupStore
{
    public string? Task, Run, Legacy;
    public string Dacl = "default";
    public bool BadRestore, FailApprovalOnce;
    public Dictionary<bool, byte[]?> Approvals = new();
    public string ReadTaskDacl(string name) => Dacl;
    public void RestoreTask(string name, string xml, string userSid, string dacl)
    {
        WriteTask(name, xml, userSid);
        Dacl = BadRestore ? "wrong" : dacl;
    }
    public byte[]? ReadApproval(string id, bool shortcut) => Approvals.GetValueOrDefault(shortcut)?.ToArray();
    public void WriteApproval(string id, bool shortcut, byte[]? data)
    {
        Writes++;
        Approvals[shortcut] = data;
        if (FailApprovalOnce) { FailApprovalOnce = false; throw new IOException("approval mutation failed"); }
    }
    public StartupShortcut? Shortcut;
    public StartupShortcutStore? ShortcutFiles;
    public bool FailLegacyOnce, FailShortcutOnce, FailShortcutRead;
    public int ShortcutWrites, CorruptShortcutWorkingDirectoryAtWrite;
    public bool FailRead, FailWriteOnce, CorruptWriteOnce, FailRunOnce, FailDeleteOnce, FailDeleteAlways;
    public int Writes;
    public Action? BeforeWrite;
    public List<string> Trace { get; } = [];
    public string? ReadTask(string name)
    {
        if (FailRead) throw new COMException("access denied", unchecked((int)0x80070005));
        Trace.Add(Task is null ? "ReadTask:missing" : "ReadTask:verified");
        return Task;
    }
    public void WriteTask(string name, string xml, string userSid)
    {
        BeforeWrite?.Invoke();
        Writes++;
        Task = xml;
        if (FailWriteOnce) { FailWriteOnce = false; throw new IOException("write failed after mutation"); }
        if (CorruptWriteOnce) { CorruptWriteOnce = false; Task = xml.Replace("HighestAvailable", "LeastPrivilege"); }
    }
    public void DeleteTask(string name)
    {
        Writes++;
        if (FailDeleteAlways) throw new IOException("delete denied");
        Dacl = "removed";
        Task = null;
        if (FailDeleteOnce) { FailDeleteOnce = false; throw new IOException("delete failed after mutation"); }
    }
    public string? ReadRun(string valueName) => valueName == "Legacy.Tests" ? Legacy : Run;
    public void WriteRun(string valueName, string? command)
    {
        Writes++;
        Trace.Add("WriteRun:" + (command ?? "clear"));
        if (valueName == "Legacy.Tests")
        {
            Legacy = command;
            if (FailLegacyOnce) { FailLegacyOnce = false; throw new IOException("legacy write failed after mutation"); }
            return;
        }
        Run = command;
        if (FailRunOnce) { FailRunOnce = false; throw new IOException("registry write failed after mutation"); }
    }
    public StartupShortcut? ReadShortcut(string name)
    {
        if (FailShortcutRead) throw new UnauthorizedAccessException("shortcut read denied");
        return ShortcutFiles is not null ? ShortcutFiles.Read(name) : Shortcut;
    }
    public void WriteShortcut(string name, StartupShortcut? shortcut)
    {
        Writes++;
        ShortcutWrites++;
        Trace.Add("WriteShortcut:" + (shortcut is not null ? "create" : "clear"));
        if (ShortcutWrites == CorruptShortcutWorkingDirectoryAtWrite && shortcut is not null)
            shortcut = shortcut with { WorkingDirectory = @"C:\wrong-directory" };
        if (ShortcutFiles is not null) ShortcutFiles.Write(name, shortcut);
        else Shortcut = shortcut;
        if (FailShortcutOnce) { FailShortcutOnce = false; throw new IOException("shortcut write failed after mutation"); }
    }
}
