import {dotnetProject} from './dotnet.mjs';
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import test from 'node:test';
import {sourcePath} from './source.mjs';

test('WPF file type icons retry a miss and share the frozen Shell bitmap', {
  skip: process.platform !== 'win32', timeout: 90000,
}, t => {
  const root = dotnetProject('wpf-file-icons-');
  t.after(() => fs.rmSync(root, {recursive: true, force: true}));
  fs.copyFileSync(sourcePath('ShellFileTypeIcons.cs'), path.join(root, 'ShellFileTypeIcons.cs'));
  fs.writeFileSync(path.join(root, 'Probe.csproj'), `<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup>
    <OutputType>Exe</OutputType><TargetFramework>net10.0-windows</TargetFramework><UseWPF>true</UseWPF>
    <Nullable>enable</Nullable></PropertyGroup></Project>`);
  fs.writeFileSync(path.join(root, 'Program.cs'), `
    using System;
    using System.Runtime.InteropServices;
    using System.Threading;
    using System.Windows.Media.Imaging;
    using DesktopShell;

    class Probe {
      [DllImport("ole32.dll")] static extern int OleInitialize(IntPtr reserved);
      [DllImport("ole32.dll")] static extern void OleUninitialize();

      static void Main() {
        BitmapSource? icon = null;
        var worker = new Thread(() => {
          Marshal.ThrowExceptionForHR(OleInitialize(IntPtr.Zero));
          try {
            var shell = new ShellFileTypeIcons();
            int calls = 0;
            var cache = new ShellFileTypeIcons(ext => ++calls == 1 ? null : shell.Get(ext));
            if (cache.Get(".txt") != null) throw new Exception("The first lookup should miss");
            icon = cache.Get(".txt") ?? throw new Exception("Shell lookup did not recover");
            if (!ReferenceEquals(cache.Get(".TXT"), icon) || calls != 2)
              throw new Exception("Successful lookup was not reused");
            if (shell.Get("") is null) throw new Exception("Extensionless icon missing");
          } finally { OleUninitialize(); }
        });
        worker.SetApartmentState(ApartmentState.STA);
        worker.Start();
        worker.Join();

        if (icon is null || !icon.IsFrozen || icon.PixelWidth <= 0 || icon.PixelHeight <= 0)
          throw new Exception("Invalid cross-thread bitmap");
        int stride = (icon.PixelWidth * icon.Format.BitsPerPixel + 7) / 8;
        icon.CopyPixels(new byte[stride * icon.PixelHeight], stride, 0);
      }
    }`);
  const result = spawnSync('dotnet', ['run', '-c', 'Release'], {cwd: root, encoding: 'utf8', timeout: 75000});
  assert.equal(result.status, 0, result.error?.message || result.stdout + result.stderr);
});
