import {dotnetProject} from './dotnet.mjs';
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import {spawnSync} from 'node:child_process';
import {sourcePath} from './source.mjs';

const skill = path.resolve(import.meta.dirname, '..');

test('the disappearing-panel troubleshooting section covers animation and focus-triggered hiding', () => {
  const guide = fs.readFileSync(path.join(skill, 'references/window-lifecycle.md'), 'utf8');
  const section = guide.split(/^## 失焦时自动隐藏的浮窗刚显示就消失\r?$/m)[1]?.split(/^## /m)[0] ?? '';
  for (const signal of ['Opacity', 'IsVisibleChanged', 'Deactivated', 'Hide()', 'GetForegroundWindow()'])
    assert.ok(section.includes(signal), 'Missing diagnostic in the linked section: ' + signal);
});

test('WPF guide measures the initial content and restores a minimized tool window to its prior state', {
  skip: process.platform !== 'win32', timeout: 90000,
}, t => {
  const guide = fs.readFileSync(path.join(skill, 'references/window-lifecycle.md'), 'utf8');
  const blocks = [...guide.matchAll(/^```csharp\r?\n([\s\S]*?)^```/gm)].map(match => match[1]);
  const example = signature => {
    const code = blocks.find(block => block.startsWith(signature));
    assert.ok(code, signature);
    return code;
  };
  const root = dotnetProject('wpf-tool-window-');
  t.after(() => fs.rmSync(root, {recursive: true, force: true}));
  fs.writeFileSync(path.join(root, 'Probe.csproj'), `<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup>
    <OutputType>Exe</OutputType><TargetFramework>net10.0-windows</TargetFramework><UseWPF>true</UseWPF>
    </PropertyGroup></Project>`);
  fs.writeFileSync(path.join(root, 'Program.cs'), `
    using System;
    using System.Windows;
    using System.Windows.Controls;
    using System.Windows.Interop;
    using System.Windows.Threading;

    class MeasuredContent : Border {
      public int Measures, Arranges;
      protected override Size MeasureOverride(Size available) { Measures++; return base.MeasureOverride(available); }
      protected override Size ArrangeOverride(Size final) { Arranges++; return base.ArrangeOverride(final); }
    }
    class Probe {
      ${example('static void PrelayoutInitialContent(')}
      ${example('private static void ShowRequestedWindow(')}
      static void Pump(Window w) => w.Dispatcher.Invoke(() => {}, DispatcherPriority.ApplicationIdle);

      [STAThread] static void Main() {
        var dispatcher = Dispatcher.CurrentDispatcher;
        string BuildTraySnapshot() => "dark";
        string snapshot = dispatcher.Invoke(BuildTraySnapshot, DispatcherPriority.Send,
          System.Threading.CancellationToken.None, TimeSpan.FromSeconds(2));
        if (snapshot != "dark") throw new Exception("Expected typed tray snapshot");
        var content = new MeasuredContent();
        var w = new Window { Content=content, Width=240, Height=160, Opacity=0,
          ShowActivated=false, ShowInTaskbar=false, WindowStyle=WindowStyle.ToolWindow };
        try {
          PrelayoutInitialContent(w, new Size(double.PositiveInfinity, 100));
          if (content.Measures != 0) throw new Exception("Invalid viewport reached layout");
          PrelayoutInitialContent(w, new Size(200, 100));
          if (content.Measures == 0 || content.Arranges == 0 || w.IsVisible || new WindowInteropHelper(w).Handle != 0)
            throw new Exception("Expected content layout without opening the window");
          w.Show();
          Pump(w);
          var measuresAfterShow = content.Measures;
          PrelayoutInitialContent(w, new Size(20, 10));
          if (content.Measures != measuresAfterShow) throw new Exception("Late prelayout changed a visible window");
          foreach (var prior in new[] { WindowState.Normal, WindowState.Maximized }) {
            w.WindowState = prior;
            Pump(w);
            w.WindowState = WindowState.Minimized;
            Pump(w);
            if (w.WindowState != WindowState.Minimized || !w.IsVisible)
              throw new Exception("Fixture did not reach the visible, minimized state");
            ShowRequestedWindow(w);
            Pump(w);
            if (!w.IsVisible || w.WindowState != prior) throw new Exception("Prior window state was lost: " + prior);
          }
        } finally { w.Close(); }
      }
    }`);
  const result = spawnSync('dotnet', ['run', '-c', 'Release'], {cwd: root, encoding: 'utf8', timeout: 75000});
  assert.equal(result.status, 0, result.error?.message || result.stdout + result.stderr);
});

test('portable WPF startup template passes isolated transaction and UAC regressions', {
  skip: process.platform !== 'win32', timeout: 120000,
}, () => {
  const artifacts = dotnetProject('wpf-startup-tests-');
  try {
    const script = path.join(artifacts, 'Test-ElevatedStartup.ps1');
    fs.copyFileSync(path.join(skill, 'templates/test-startup.ps1.txt'), script);
    const result = spawnSync('pwsh', ['-NoProfile', '-File', script, '-TemplateDirectory',
      path.join(skill, 'templates')], {cwd: artifacts, encoding: 'utf8', timeout: 90000});
    assert.equal(result.status, 0, result.error?.message || result.stdout + result.stderr);
    assert.match(result.stdout, /isolated startup checks passed; no OS startup state accessed/);
  } finally {
    fs.rmSync(artifacts, {recursive: true, force: true});
  }
});

test('WPF startup examples isolate smoke and forward duplicate launches before normal initialization', {
  skip: process.platform !== 'win32', timeout: 90000,
}, () => {
  const root = dotnetProject('wpf-instance-');
  try {
    function snippet(file, firstLine) {
      const guide = fs.readFileSync(path.join(skill, 'references', file), 'utf8');
      const blocks = [...guide.matchAll(/^```csharp\r?\n([\s\S]*?)^```/gm)];
      return blocks.find(([, code]) => code.startsWith(firstLine))[1];
    }
    const startup = fs.readFileSync(sourcePath('SmokeStartup.cs'), 'utf8');
    const mutex = snippet('window-lifecycle.md', 'private Mutex?').replace('Xxx.App', path.basename(root));
    fs.writeFileSync(path.join(root, 'Probe.csproj'), `<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup>
      <OutputType>WinExe</OutputType><TargetFramework>net10.0-windows</TargetFramework><UseWPF>true</UseWPF>
      <ImplicitUsings>enable</ImplicitUsings><Nullable>enable</Nullable></PropertyGroup></Project>`);
    fs.writeFileSync(path.join(root, 'Probe.cs'), `
      using System.Diagnostics;
      using System.IO;
      using System.Windows;
      using System.Windows.Threading;
      class Probe : Application {
        bool InSmoke;
        static void Record(string value) => File.AppendAllText("events.txt", value + Environment.NewLine);
        void InitializeSmokeServices(string data, string backups) {
          if (!InSmoke || !Directory.Exists(data) || backups != Path.Combine(data, "backups") ||
              !Directory.Exists(backups)) throw new InvalidOperationException();
          File.WriteAllText(Path.Combine(backups, "probe.txt"), "isolated");
        }
        void RunSmoke() { Record("smoke"); Shutdown(0); }
        bool ForwardToRunningInstance(string[] args) { Record("forward " + args[0]); return args[0] == "--show"; }
        ${startup}
        ${mutex}
        static void RunChild(string arg, int expected) {
          using var child = Process.Start(new ProcessStartInfo(Environment.ProcessPath!, arg) { UseShellExecute = false })!;
          if (!child.WaitForExit(10000)) { child.Kill(); child.WaitForExit(); throw new TimeoutException(arg); }
          if (child.ExitCode != expected) throw new InvalidOperationException(arg + " exit " + child.ExitCode);
        }
        [STAThread] static int Main() {
          var app = new Probe();
          app.Startup += (_, e) => {
            Record("normal " + e.Args[0]);
            if (e.Args[0] == "--primary") {
              RunChild("--show", 0);
              RunChild("--reject", 1);
              RunChild("--smoke", 0);
            }
            app.Shutdown(0);
          };
          return app.Run();
        }
      }`);
    const run = (exe, args) => {
      const result = spawnSync(exe, args, {cwd: root, encoding: 'utf8', timeout: 60000,
        env: {...process.env, TEMP: root, TMP: root}});
      assert.equal(result.status, 0, result.error?.message || result.stdout + result.stderr);
    };
    run('dotnet', ['build', '-c', 'Release', '-o', 'out', '--nologo']);
    const exe = path.join(root, 'out/Probe.exe');
    run(exe, ['--primary']);
    run(exe, ['--show']);
    assert.deepEqual(fs.readFileSync(path.join(root, 'events.txt'), 'utf8').trim().split(/\r?\n/),
      ['normal --primary', 'forward --show', 'forward --reject', 'smoke', 'normal --show']);
  } finally { fs.rmSync(root, {recursive: true, force: true}); }
});

test('content-sized WPF dialogs restore design limits and keep actions visible with long text', {
  skip: process.platform !== 'win32', timeout: 90000,
}, () => {
  const root = dotnetProject('wpf-dialog-');
  try {
    const guide = fs.readFileSync(path.join(skill, 'references/window-layout.md'), 'utf8');
    const dialog = guide.match(/^```xml\r?\n(<Grid xmlns=[\s\S]*?<\/Grid>)\r?\n```/m);
    assert.ok(dialog, 'dialog layout example is missing');
    fs.writeFileSync(path.join(root, 'dialog.xaml.txt'), dialog[1]);
    fs.copyFileSync(sourcePath('DialogWorkArea.cs'), path.join(root, 'DialogWorkArea.cs'));
    fs.copyFileSync(path.join(skill, 'templates/app.manifest.xml'), path.join(root, 'app.manifest'));
    fs.writeFileSync(path.join(root, 'Probe.csproj'), `<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup>
      <OutputType>Exe</OutputType><TargetFramework>net10.0-windows</TargetFramework><UseWPF>true</UseWPF>
      <ApplicationManifest>app.manifest</ApplicationManifest></PropertyGroup></Project>`);
    fs.writeFileSync(path.join(root, 'Program.cs'), `
      using System;
      using System.IO;
      using System.Windows;
      using System.Windows.Controls;
      using System.Windows.Markup;
      using System.Windows.Threading;
      using DesktopLayout;
      class Probe {
        static void Layout(Window w) {
          w.Dispatcher.Invoke(() => {}, DispatcherPriority.ApplicationIdle);
          w.UpdateLayout();
        }
        [STAThread] static void Main() {
          foreach (bool transparent in new[] {false, true}) {
            var w = new Window { Width=360, MinHeight=125, MaxHeight=250, SizeToContent=SizeToContent.Height,
              ResizeMode=ResizeMode.NoResize, ShowActivated=false, ShowInTaskbar=false,
              WindowStyle=transparent ? WindowStyle.None : WindowStyle.SingleBorderWindow, AllowsTransparency=transparent };
            var grid = (Grid)XamlReader.Parse(File.ReadAllText("dialog.xaml.txt"));
            var body = (ScrollViewer)grid.FindName("Body");
            var button = (Button)grid.FindName("Confirm");
            w.Content = grid;
            w.DataContext = new { Message="Short", ConfirmText="OK" };
            DialogWorkArea.Attach(w, 95);
            if (DialogWorkArea.GetHeightInDips(w) != null || w.MinHeight != 95 || w.MaxHeight != 95)
              throw new Exception("Expected the smaller fallback before HWND creation");
            w.Show();
            try {
              Layout(w);
              var area = DialogWorkArea.GetHeightInDips(w) ?? throw new Exception("No monitor work area");
              double cap = Math.Min(250, area), shortHeight = w.ActualHeight;
              if (w.MaxHeight != cap || w.MinHeight != Math.Min(125, cap)) throw new Exception("Design bounds lost");
              w.DataContext = new { Message=new string('W', 12000), ConfirmText="OK" };
              Layout(w);
              var bottom = button.TranslatePoint(new Point(0, button.ActualHeight), grid).Y;
              if (w.ActualHeight <= shortHeight || w.ActualHeight > cap + 1 || body.ScrollableHeight <= 0 ||
                  button.ActualHeight <= 0 || bottom > grid.ActualHeight + 1 || grid.ActualHeight > w.ActualHeight + 1)
                throw new Exception("Long text displaced the action row");
              body.ScrollToEnd();
              Layout(w);
              if (body.VerticalOffset < body.ScrollableHeight - 1 ||
                  Math.Abs(button.TranslatePoint(new Point(0, button.ActualHeight), grid).Y - bottom) > 1)
                throw new Exception("Scrolling moved the footer or could not reach the last line");
            } finally { w.Close(); }
          }
        }
      }`);
    const result = spawnSync('dotnet', ['run', '-c', 'Release'], {cwd: root, encoding: 'utf8', timeout: 60000});
    assert.equal(result.status, 0, result.error?.message || result.stdout + result.stderr);
  } finally { fs.rmSync(root, {recursive: true, force: true}); }
});

test('WindowBounds clamps into multi-monitor work areas and preserves pre-maximize bounds across minimize', {
  skip: process.platform !== 'win32', timeout: 90000,
}, t => {
  const root = dotnetProject('wpf-bounds-');
  t.after(() => fs.rmSync(root, {recursive: true, force: true}));
  fs.copyFileSync(sourcePath('WindowBounds.cs'), path.join(root, 'WindowBounds.cs'));
  fs.writeFileSync(path.join(root, 'Probe.csproj'), `<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup>
    <OutputType>Exe</OutputType><TargetFramework>net10.0-windows</TargetFramework><UseWPF>true</UseWPF>
    <Nullable>enable</Nullable></PropertyGroup></Project>`);
  fs.writeFileSync(path.join(root, 'Program.cs'), `
    using System;
    using System.Windows;
    using System.Windows.Threading;
    using DesktopLayout;

    class Probe {
      static void Pump(Window w) => w.Dispatcher.Invoke(() => {}, DispatcherPriority.ApplicationIdle);

      [STAThread] static void Main() {
        var areas = new[] { new Rect(-1920, 0, 1920, 1040), new Rect(0, 0, 1920, 1040) };
        var neg = WindowBounds.Clamp(new Rect(-1800, 120, 900, 700), areas, new Size(400, 300));
        if (neg != new Rect(-1800, 120, 900, 700)) throw new Exception("Lost negative secondary monitor coords: " + neg);

        var partial = WindowBounds.Clamp(new Rect(-2100, -50, 900, 700), areas, new Size(400, 300));
        if (partial != new Rect(-1920, 0, 900, 700)) throw new Exception("Failed edge pull-in: " + partial);

        var disconnected = WindowBounds.Clamp(new Rect(-4000, 100, 2400, 1500), new[] { areas[1] }, new Size(400, 300));
        if (disconnected != new Rect(0, 0, 1920, 1040)) throw new Exception("Failed disconnected monitor fallback: " + disconnected);

        var small = WindowBounds.Clamp(new Rect(50, 50, 800, 600), new[] { new Rect(0, 0, 640, 480) }, new Size(900, 700));
        if (small != new Rect(0, 0, 640, 480)) throw new Exception("Failed small work area clamp: " + small);

        // At 150% DPI, adding and subtracting the full width can round below Left.
        var fractional = new Rect(1366 / 1.5, 0, 1920 / 1.5, 720);
        var full = WindowBounds.Clamp(new Rect(950, 10, 1600, 900), new[] { fractional });
        if (full != fractional) throw new Exception("Failed fractional work area clamp: " + full);

        foreach (var invalid in new[] {
          new SavedWindowBounds(0, 0, -1, 400, true), new SavedWindowBounds(0, 0, 400, -1, true),
          new SavedWindowBounds(double.NaN, 0, 400, 300, true), new SavedWindowBounds(0, 0, double.PositiveInfinity, 300, true)
        }) {
          var fallback = new Window { Width = 320, Height = 240, WindowStartupLocation = WindowStartupLocation.CenterScreen };
          WindowBounds.Track(fallback, invalid, areas, _ => {});
          if (fallback.WindowStartupLocation != WindowStartupLocation.CenterScreen || fallback.Width != 320 ||
              fallback.Height != 240 || fallback.WindowState != WindowState.Normal)
            throw new Exception("Invalid saved bounds changed startup layout");
          fallback.Close();
        }

        var constrained = new Window { MinWidth = 900, MinHeight = 700, ShowActivated = false, ShowInTaskbar = false };
        SavedWindowBounds? resized = null;
        WindowBounds.Track(constrained, new SavedWindowBounds(50, 50, 800, 600, false),
          new[] { new Rect(0, 0, 640, 480) }, b => resized = b);
        constrained.Show();
        Pump(constrained);
        if (Math.Abs(constrained.ActualWidth - 640) > 1 || Math.Abs(constrained.ActualHeight - 480) > 1)
          throw new Exception("Window exceeds its work area after layout");
        constrained.Close();
        if (resized is not SavedWindowBounds fit || Math.Abs(fit.Width - 640) > 1 || Math.Abs(fit.Height - 480) > 1)
          throw new Exception("Saved bounds exceed work area: " + resized);

        var moving = new Window { MinWidth = 900, MinHeight = 700, ShowActivated = false, ShowInTaskbar = false };
        var screens = new[] { new Rect(0, 0, 640, 480), new Rect(640, 0, 1920, 1080) };
        SavedWindowBounds? moved = null;
        WindowBounds.Track(moving, new SavedWindowBounds(10, 10, 600, 450, false), screens, b => moved = b);
        moving.Show();
        Pump(moving);
        moving.Left = 700;
        moving.Top = 100;
        Pump(moving);
        moving.Width = 650;
        moving.Height = 500;
        Pump(moving);
        if (moving.MinWidth != 900 || moving.MinHeight != 700 || moving.ActualWidth < 899 || moving.ActualHeight < 699)
          throw new Exception("Design minimum did not return on the larger monitor");
        moving.Close();
        if (moved is not SavedWindowBounds actual || actual.Width < 899 || actual.Height < 699)
          throw new Exception("Persisted requested size instead of the displayed size: " + moved);

        SavedWindowBounds? persisted = null;
        var w1 = new Window { MinWidth = 200, MinHeight = 150, ShowActivated = false, ShowInTaskbar = false };
        WindowBounds.Track(w1, new SavedWindowBounds(120, 90, 480, 360, true), areas, b => persisted = b);
        if (w1.Left != 120 || w1.Top != 90 || w1.Width != 480 || w1.Height != 360)
          throw new Exception("Initial normal bounds were not applied");
        w1.Show();
        Pump(w1);
        if (w1.WindowState != WindowState.Maximized) throw new Exception("Maximized state was not restored");
        w1.WindowState = WindowState.Minimized;
        Pump(w1);
        w1.Close();
        if (persisted is not SavedWindowBounds s1 || !s1.Maximized ||
            Math.Abs(s1.Width - 480) > 1 || Math.Abs(s1.Height - 360) > 1)
          throw new Exception("Lost normal bounds or Maximized flag on minimize close: " + persisted);

        SavedWindowBounds? persisted2 = null;
        var w2 = new Window { ShowActivated = false, ShowInTaskbar = false };
        WindowBounds.Track(w2, s1, areas, b => persisted2 = b);
        w2.Show();
        Pump(w2);
        w2.WindowState = WindowState.Normal;
        Pump(w2);
        w2.Left = 210; w2.Top = 140; w2.Width = 520; w2.Height = 380;
        Pump(w2);
        w2.Close();
        if (persisted2 is not SavedWindowBounds s2 || s2.Maximized || s2.Left != 210 || s2.Top != 140 || s2.Width != 520 || s2.Height != 380)
          throw new Exception("Normal bounds update failed: " + persisted2);
      }
    }`);
  const result = spawnSync('dotnet', ['run', '-c', 'Release'], {cwd: root, encoding: 'utf8', timeout: 75000});
  assert.equal(result.status, 0, result.error?.message || result.stdout + result.stderr);
});

test('EnableAntiFlash handles initial show, Hide reuse, re-show, and rapid hide before ContextIdle', {
  skip: process.platform !== 'win32', timeout: 90000,
}, t => {
  const guide = fs.readFileSync(path.join(skill, 'references/window-lifecycle.md'), 'utf8');
  const blocks = [...guide.matchAll(/^```csharp\r?\n([\s\S]*?)^```/gm)].map(m => m[1]);
  const antiFlash = blocks.find(b => b.includes('static void EnableAntiFlash('));
  const cloakQuery = blocks.find(b => b.includes('DwmGetWindowAttribute('));
  assert.ok(antiFlash && cloakQuery, 'EnableAntiFlash and DwmGetWindowAttribute snippets are required');
  const root = dotnetProject('wpf-antiflash-');
  t.after(() => fs.rmSync(root, {recursive: true, force: true}));
  fs.writeFileSync(path.join(root, 'Probe.csproj'), `<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup>
    <OutputType>Exe</OutputType><TargetFramework>net10.0-windows</TargetFramework><UseWPF>true</UseWPF>
    </PropertyGroup></Project>`);
  fs.writeFileSync(path.join(root, 'Program.cs'), `
    using System;
    using System.Runtime.InteropServices;
    using System.Windows;
    using System.Windows.Interop;
    using System.Windows.Threading;

    class Probe {
      ${antiFlash}
      [DllImport("dwmapi.dll")]
      static extern int DwmGetWindowAttribute(IntPtr hwnd, int attr, out int value, int size);

      static int Cloaked(Window w) {
        var hwnd = new WindowInteropHelper(w).Handle;
        if (hwnd == IntPtr.Zero) throw new Exception("No HWND");
        int hr = DwmGetWindowAttribute(hwnd, DWMWA_CLOAKED, out int cloaked, sizeof(int));
        if (hr != 0) throw new Exception("DwmGetWindowAttribute failed: " + hr);
        return cloaked;
      }

      static void Pump(Window w) => w.Dispatcher.Invoke(() => {}, DispatcherPriority.ApplicationIdle);

      [STAThread] static void Main() {
        var w = new Window { Width = 200, Height = 120, Left = -32000, Top = -32000,
          ShowActivated = false, ShowInTaskbar = false, WindowStyle = WindowStyle.ToolWindow };
        EnableAntiFlash(w);
        try {
          w.Show();
          Pump(w);
          if (Cloaked(w) != 0) throw new Exception("Initial show stayed cloaked");
          w.Hide();
          Pump(w);
          if (Cloaked(w) == 0) throw new Exception("Hide did not recloak window");
          w.Show();
          Pump(w);
          if (Cloaked(w) != 0) throw new Exception("Re-show stayed cloaked");
          w.Hide();
          Pump(w);
          w.Show();
          w.Hide();
          Pump(w);
          if (Cloaked(w) == 0) throw new Exception("Rapid Show+Hide uncloaked a hidden window");
        } finally { w.Close(); }
      }
    }`);
  const result = spawnSync('dotnet', ['run', '-c', 'Release'], {cwd: root, encoding: 'utf8', timeout: 75000});
  assert.equal(result.status, 0, result.error?.message || result.stdout + result.stderr);
});

test('settings preserve unreadable or unsupported files until reload and round-trip extension fields', {
  skip: process.platform !== 'win32', timeout: 90000,
}, () => {
  const cwd = dotnetProject('settings-');
  try {
    fs.copyFileSync(sourcePath('SettingsFile.cs'), path.join(cwd, 'SettingsFile.cs'));
    fs.writeFileSync(path.join(cwd, 'Settings.csproj'), `<Project Sdk="Microsoft.NET.Sdk">
      <PropertyGroup><OutputType>Exe</OutputType><TargetFramework>net10.0</TargetFramework></PropertyGroup></Project>`);
    fs.writeFileSync(path.join(cwd, 'Program.cs'), `
      using System;
      using System.IO;
      using System.Text.Json;
      const string file = "settings.json";
      var store = new SettingsFile<Settings>(file, value => {
        if (value.Version > 1) throw new JsonException("Unsupported settings version");
      });
      void CheckProtected(byte[] original) {
        foreach (var draft in new[] { new Settings(), new Settings { Language = "fr" }, new Settings() }) {
          try { store.Save(draft); throw new Exception("autosaved without a successful load"); }
          catch (InvalidOperationException) {}
          if (!File.ReadAllBytes(file).AsSpan().SequenceEqual(original)) throw new Exception("changed original file");
        }
      }
      var prefs = store.Load();
      prefs.Language = "中文";
      store.Save(prefs);
      using (File.OpenRead(file)) {
        try { store.Save(new Settings()); throw new Exception("lock ignored"); }
        catch (Exception ex) when (ex is IOException or UnauthorizedAccessException) {}
      }
      if (new SettingsFile<Settings>(file).Load().Language != "中文" ||
          Directory.GetFiles(".", "*.tmp").Length != 0) throw new Exception("replace failed");
      var saved = File.ReadAllBytes(file);
      using (File.Open(file, FileMode.Open, FileAccess.Read, FileShare.None)) {
        try { store.Load(); throw new Exception("read failure treated as missing file"); }
        catch (IOException) {}
      }
      CheckProtected(saved);
      File.WriteAllText(file, """{"Language":"en"}""");
      var legacy = store.Load();
      if (legacy.Language != "en") throw new Exception("legacy setting lost");
      store.Save(legacy);
      try { store.Save(new Settings { Version = 2 }); throw new Exception("invalid write"); }
      catch (JsonException) {}
      if (new SettingsFile<Settings>(file).Load().Language != "en") throw new Exception("legacy round trip failed");
      // A newer app may add fields that the old model would silently discard.
      foreach (var broken in new[] { "{", "null", """{"Language":"zh","FutureSetting":true}""", """{"Version":2}""" }) {
        File.WriteAllText(file, broken);
        var original = File.ReadAllBytes(file);
        try { store.Load(); throw new Exception("accepted invalid data"); }
        catch (JsonException) {}
        CheckProtected(original);
        File.WriteAllText(file, """{"Language":"de"}""");
        var repaired = store.Load();
        repaired.Language = "es";
        store.Save(repaired);
        if (store.Load().Language != "es") throw new Exception("repair did not restore writes");
      }
      File.WriteAllText(file, """{"Language":"de","Panel":{"Width":420}}""");
      var extensible = new SettingsFile<ExtensibleSettings>(file);
      var edited = extensible.Load();
      edited.Language = "";
      extensible.Save(edited);
      var reopened = new SettingsFile<ExtensibleSettings>(file).Load();
      if (reopened.Language != "" || reopened.Extra["Panel"].GetProperty("Width").GetInt32() != 420)
        throw new Exception("explicit clear or extension field lost");
      class Settings { public int Version {get; set;} = 1; public string Language {get; set;} }
      class ExtensibleSettings : Settings {
        [System.Text.Json.Serialization.JsonExtensionData]
        public System.Collections.Generic.Dictionary<string, JsonElement> Extra {get; set;}
      }
    `);
    const result = spawnSync('dotnet', ['run'], {cwd, encoding: 'utf8', timeout: 85000});
    assert.equal(result.status, 0, result.error?.message || result.stdout + result.stderr);
  } finally {
    fs.rmSync(cwd, {recursive: true, force: true});
  }
});
