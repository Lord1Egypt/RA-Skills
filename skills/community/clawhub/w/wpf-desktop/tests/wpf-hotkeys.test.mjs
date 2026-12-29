import {dotnetProject} from './dotnet.mjs';
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import test from 'node:test';
import {sourcePath} from './source.mjs';

test('WPF hotkey capture and picker share key identity and policy', {
  skip: process.platform !== 'win32', timeout: 165000,
}, t => {
  const root = dotnetProject('wpf-hotkeys-');
  t.after(() => fs.rmSync(root, {recursive: true, force: true}));
  for (const file of ['HotkeyCapture.cs', 'HotkeyPickerWindow.xaml', 'HotkeyPickerWindow.xaml.cs'])
    fs.copyFileSync(sourcePath(file), path.join(root, file));
  fs.writeFileSync(path.join(root, 'Probe.csproj'), `<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup>
    <OutputType>Exe</OutputType><TargetFramework>net10.0-windows</TargetFramework><UseWPF>true</UseWPF>
    <UseWindowsForms>true</UseWindowsForms><ImplicitUsings>enable</ImplicitUsings><Nullable>enable</Nullable></PropertyGroup></Project>`);
  fs.writeFileSync(path.join(root, 'Program.cs'), `
    using System;
    using System.Linq;
    using System.Windows.Input;
    using DesktopInput;
    using static DesktopInput.HotkeyCapture;
    using static DesktopInput.CaptureMode;
    using static DesktopInput.Decision;
    using static System.Windows.Input.ModifierKeys;

    sealed class Lease(Action release) : IDisposable { public void Dispose() => release(); }
    class Probe {
    [STAThread] static void Main() {
    void Check(bool ok, [System.Runtime.CompilerServices.CallerLineNumber] int line = 0) {
      if (!ok) throw new Exception($"Failed at line {line}");
    }
    Check(Resolve(Key.System, Key.F5, default, default) == Key.F5);
    Check(Resolve(Key.ImeProcessed, default, Key.Oem3, default) == Key.Oem3);
    Check(Resolve(Key.DeadCharProcessed, default, default, Key.Oem3) == Key.Oem3);
    Check(Decide(Key.LeftAlt, Alt, Global, out _) == Wait);
    Check(Decide(Key.Tab, Shift, Global, out _) == Pass);
    Check(Decide(Key.Escape, None, MainKey, out _) == Cancel);
    Check(Decide(Key.Delete, None, Global, out _) == Clear);
    Check(Decide(Key.Delete, ModifierKeys.Control, Global, out _) == Select);
    Check(Decide(Key.Enter, None, Global, out _) == Pass);
    Check(Decide(Key.Enter, None, Send, out _) == Select);
    Check(Decide(Key.F4, Alt, Global, out _) == Reject);
    Check(Decide(Key.F4, Alt, Send, out _) == Select);
    Check(Decide(Key.A, None, Global, out _) == Reject);
    Check(Decide(Key.A, None, AllowBare, out _) == Select);
    Check(Decide(Key.D1, ModifierKeys.Control | ModifierKeys.Windows, Global, out var b) == Select && b.ToString() == "Ctrl+Win+1");
    Check(Decide(Key.NumPad1, ModifierKeys.Control, MainKey, out var main) == Select && main.ToString() == "NumPad1");
    var keys = Choices(k => k != Key.A).ToArray();
    Check(keys[0] == Key.D0 && keys.Contains(Key.NumPad1) && keys.Contains(Key.Tab) && keys.Contains(Key.Escape));
    Check(!keys.Contains(Key.A) && !keys.Contains(Key.RWin) && keys.Distinct().Count() == keys.Length);
    Check(!ValidGlobal(new(ModifierKeys.Control | Shift, Key.Escape)));
    Check(!ValidGlobal(new(None, Key.F2, Key.F2), prefixKeys:[Key.F2, Key.CapsLock]));
    Check(!ValidGlobal(new(None, Key.A, Key.F2)));
    Check(ValidGlobal(new(None, Key.A, Key.F2), prefixKeys:[Key.F2, Key.CapsLock]));
    var legacy = new HotkeyPickerWindow(new(None, Key.A, Key.F2), allowPrefix:true);
    Check(legacy.Prefix.Items.Contains(Key.CapsLock) && legacy.Prefix.Items.Contains(Key.F24));
    Check(ValidGlobal(new(None, Key.A, Key.F2), allowPrefix:true) && !ValidGlobal(new(None, Key.A, Key.Space), false, true));
    legacy.Close();
    Check(CanHold(Key.CapsLock) && CanHold(Key.F24) && !CanHold(Key.Space));
    using (var preset = new HotkeySession([], true, true, false, false, null)) {
      Check(preset.Receive(Key.F24,true) && preset.Receive(Key.K,true) && preset.Result?.Prefix == Key.F24);
    }
    using (var plain = new HotkeySession([], true, false, false, true, null)) {
      Check(plain.Receive(Key.F2,true) && plain.Result?.Main == Key.F2 && plain.Result?.Prefix == Key.None);
    }
    var custom = new HotkeyPickerWindow(new(None, Key.K, Key.Space), prefixKeys:[Key.Space, Key.Tab]);
    Check(custom.ReadDraft()?.Prefix == Key.Space && !custom.Prefix.Items.Contains(Key.CapsLock));
    Check(!custom.Prefix.Items.Contains(Key.Tab) && !ValidGlobal(new(None, Key.K, Key.F2), prefixKeys:[Key.Space]));
    custom.Close();
    using (var capture = new HotkeySession([], true, [Key.Space], false, false, null)) {
      Check(capture.Receive(Key.Space,true) && capture.Receive(Key.K,true) && capture.Result?.Prefix == Key.Space);
    }
    var picker = new HotkeyPickerWindow(b);
    Check(picker.ReadDraft() == b && picker.Capture.Text == "1" && picker.Result == null);
    picker.Main.SelectedItem = Key.NumPad1;
    Check(picker.Capture.Text == "NumPad1" && picker.ReadDraft()?.ToString() == "Ctrl+Win+NumPad1");
    picker.Ctrl.IsChecked = picker.Win.IsChecked = false;
    Check(picker.ReadDraft() == null && picker.Error.Text.Length > 0);
    var prefix = new HotkeyPickerWindow(new(None, Key.A, Key.F2), prefixKeys:[Key.F2, Key.CapsLock],
        supported:k => k != Key.B, validate:d => d.Main == Key.C ? "occupied" : null);
    Check(prefix.ReadDraft()?.ToString() == "F2+A" && !prefix.Main.Items.Contains(Key.B));
    prefix.Main.SelectedItem = Key.C;
    Check(prefix.ReadDraft() == null && prefix.Error.Text == "occupied");
    prefix.Main.SelectedItem = Key.F2;
    Check(prefix.ReadDraft() == null);
    Check(Label(Key.Oem3).Contains(Token(Key.Oem3)) && Label(Key.D1) == "1");
    Check(Wheel(ModifierKeys.Control, -120, false, _ => true) == "Ctrl+WheelDown");
    Check(Wheel(None, 1, true, _ => true) == "WheelRight");
    Check(Wheel(None, -1, true, _ => false) == null && Wheel(None, 0, false, _ => true) == null);
    Check(Decide(Key.A, None, Send, out _, _ => false) == Reject);
    Check(Decide(Key.Delete, None, Send, out _, t => t == "Delete") == Select);
    int pauses = 0;
    IDisposable Pause() { pauses++; return new Lease(() => pauses--); }
    var session = new HotkeySession([], true, [Key.F2, Key.CapsLock], true, false, Pause);
    Check(pauses == 1 && session.Receive(Key.F2,true) && session.Prefix == Key.F2);
    Check(session.Receive(Key.F2,true) && session.Result == null);
    Check(session.Receive(Key.RightCtrl,true) && session.Receive(Key.A,true));
    Check(session.Result?.ToString() == "F2+RCtrl+A" && !session.Finished);
    Check(session.Receive(Key.A,true) && session.Receive(Key.A,false) && !session.Finished);
    Check(session.Receive(Key.RightCtrl,false) && session.Receive(Key.F2,false) && session.Finished);
    Check(!session.Receive(Key.A,true));
    session.Dispose();
    session.Dispose();
    Check(pauses == 0);
    var sided = new HotkeyPickerWindow(session.Result, prefixKeys:[Key.F2, Key.CapsLock], allowSides:true);
    Check(sided.ReadDraft() == session.Result);
    sided.Close();
    using (var lost = new HotkeySession([], true, [Key.F2, Key.CapsLock], false, false, Pause)) {
      Check(lost.Receive(Key.F2,true) && lost.Receive(Key.F2,false) && lost.Prefix == Key.None);
      Check(lost.Receive(Key.A,true) && lost.Result == null);
      lost.Dispose();
      Check(!lost.Receive(Key.A,false) && pauses == 0);
    }
    using (var seeded = new HotkeySession([Key.LeftShift], true, [], false, false, Pause)) {
      Check(!seeded.Receive(Key.Tab,true) && !seeded.Receive(Key.Tab,false));
      Check(!seeded.Receive(Key.LeftShift,false));
      Check(seeded.Receive(Key.Escape,true) && !seeded.Finished);
      Check(seeded.Receive(Key.Escape,false) && seeded.Finished && seeded.Result == null);
    }
    Check(pauses == 0);
    using (var invalid = new HotkeySession([], true, [Key.F2, Key.CapsLock], false, false, Pause)) {
      Check(invalid.Receive(Key.LeftAlt,true) && invalid.Receive(Key.F4,true) && invalid.Rejected);
      Check(invalid.Receive(Key.F4,false) && invalid.Receive(Key.LeftAlt,false) && invalid.Finished);
    }
    var ui = new HotkeyPickerWindow(b, prefixKeys:[Key.F2, Key.CapsLock], suspend:Pause);
    ui.Full.IsChecked = true;
    using (var source = new System.Windows.Interop.HwndSource(new System.Windows.Interop.HwndSourceParameters("Probe") {
        WindowStyle = 0, Width = 1, Height = 1 })) {
      void Focus(bool begin) {
        ui.Capture.RaiseEvent(new KeyboardFocusChangedEventArgs(Keyboard.PrimaryDevice, 0,
            begin ? null : ui.Capture, begin ? ui.Capture : null) {
            RoutedEvent = begin ? Keyboard.GotKeyboardFocusEvent : Keyboard.LostKeyboardFocusEvent });
      }
      void Press(Key k, bool down) {
        var ev = new System.Windows.Input.KeyEventArgs(Keyboard.PrimaryDevice, source, 0, k) {
          RoutedEvent = down ? Keyboard.PreviewKeyDownEvent : Keyboard.PreviewKeyUpEvent };
        ui.Capture.RaiseEvent(ev);
        Check(ev.Handled);
      }
      Focus(true);
      Check(pauses == 1);
      Press(Key.F2,true);
      Focus(false);
      Check(pauses == 0 && ui.ReadDraft() == b);
      Focus(true);
      Press(Key.F2,true);
      Press(Key.A,true);
      Press(Key.A,false);
      Check(pauses == 1 && ui.ReadDraft() == b);
      Press(Key.F2,false);
      Check(pauses == 0 && ui.ReadDraft()?.ToString() == "F2+A");
      Focus(true);
      ui.Close();
      Check(pauses == 0);
      // A nested focus loss while resuming must invalidate even a completed draft.
      ui = new HotkeyPickerWindow(b, suspend:() => new Lease(() => Focus(false)));
      Focus(true);
      Press(Key.A,true);
      Press(Key.A,false);
      Check(ui.ReadDraft() == b);
      ui.Close();
      ui = new HotkeyPickerWindow(b, suspend:() => new Lease(() => throw new Exception("resume failed")));
      Focus(true);
      Focus(false);
      Check(ui.Error.Text.Contains("resume failed") && ui.ReadDraft() == null);
      ui.Close();
    }
#if WITH_HOOK
    PickerHookProbe.Run();
    Console.WriteLine("Hook simulation passed");
#endif
    picker.Close();
    prefix.Close();
    }}`);
  for (const [forms, hookEnabled] of [['true', false], ['false', false], ['false', true], ['true', true]]) {
    if (hookEnabled && !fs.existsSync(path.join(root, 'PickerHookProbe.cs'))) {
      const hook = 'HotkeyPickerWindow.Hook.cs';
      fs.copyFileSync(sourcePath(hook), path.join(root, hook));
      fs.copyFileSync(path.join(import.meta.dirname, 'PickerHookProbe.cs'), path.join(root, 'PickerHookProbe.cs'));
    }
    const result = spawnSync('dotnet', ['run', '-c', 'Release', '-p:UseWindowsForms=' + forms,
      ...(hookEnabled ? ['-p:DefineConstants=WITH_HOOK'] : [])],
      {cwd: root, encoding: 'utf8', timeout: 40000});
    assert.equal(result.status, 0, result.error?.message || result.stdout + result.stderr);
    assert.equal(result.stdout.includes("Hook simulation passed"), hookEnabled);
  }
});
