// Select from a trusted release plan. Verify the downloaded bytes separately.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Runtime.InteropServices;
using System.Text.Json;
using System.Text.RegularExpressions;

namespace DesktopDelivery;

public static class UpdatePackage
{
    public static string Cpu(Architecture? architecture = null) => (architecture ?? RuntimeInformation.ProcessArchitecture) switch
    {
        Architecture.X86 => "x86",
        Architecture.X64 => "x64",
        Architecture.Arm64 => "arm64",
        _ => throw new PlatformNotSupportedException("Unsupported Windows architecture")
    };

    // Conventional names also work without a JSON plan.
    public static string? SelectZip(IEnumerable<string> assets, string appName, string version,
        Architecture? architecture = null, string variant = "")
    {
        if (!Regex.IsMatch(appName, @"\A[\p{L}\p{N}_][\p{L}\p{N} ._+-]*\z") ||
            !Regex.IsMatch(version, @"\A[\p{L}\p{N}_][\p{L}\p{N}._+-]*\z") ||
            !Regex.IsMatch(variant, @"\A(?:[A-Za-z0-9][A-Za-z0-9._-]*)?\z")) return null;
        var target = Cpu(architecture) + (variant.Length == 0 ? "" : "-" + variant);
        var exact = $"{appName}-{version}-win-{target}.zip";
        var prefixed = char.IsAsciiDigit(version[0]) ? $"{appName}-v{version}-win-{target}.zip" : exact;
        return assets.SingleOrDefault(asset => asset == exact || asset == prefixed);
    }

    public static string? SelectZip(IEnumerable<string> assets, JsonElement plan, string tag,
        Architecture? architecture = null, string variant = "")
    {
        if (string.IsNullOrWhiteSpace(tag) || plan.GetProperty("tag").GetString() != tag) return null;
        var cpu = Cpu(architecture);
        var packages = plan.GetProperty("packages");
        var name = packages.EnumerateArray()
            .Where(p => p.GetProperty("arch").GetString() == cpu &&
                (p.TryGetProperty("variant", out var v) ? v.GetString() : "") == variant)
            .Select(p => p.GetProperty("name").GetString()).SingleOrDefault();
        if (name == null || !Regex.IsMatch(name, @"\A[\p{L}\p{N}_][\p{L}\p{N} ._+-]*\.[zZ][iI][pP]\z")) return null;
        if (packages.EnumerateArray().Count(p => string.Equals(p.GetProperty("name").GetString(), name,
            StringComparison.OrdinalIgnoreCase)) != 1) return null;
        return assets.SingleOrDefault(asset => string.Equals(asset, name, StringComparison.Ordinal));
    }

    // Existing stable channels can retain the original cache layout and strict version checks.
    private const string StablePattern = @"\Av?(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}\z";

    public static string StableVersion(string version)
    {
        ArgumentException.ThrowIfNullOrWhiteSpace(version);
        if (!Regex.IsMatch(version, StablePattern))
            throw new ArgumentException("Expected a stable version", nameof(version));
        return version.StartsWith('v') ? version[1..] : version;
    }

    public static string StableCacheDirectory(string root, string version, Architecture? architecture = null)
        => Path.Combine(root, Cpu(architecture), StableVersion(version));

    public static string CacheDirectory(string root, string tag, Architecture? architecture = null, string variant = "")
    {
        ArgumentException.ThrowIfNullOrWhiteSpace(tag);
        if (variant.Length == 0 && Regex.IsMatch(tag, StablePattern))
            return StableCacheDirectory(root, tag, architecture);
        // A tag can contain slashes or differ only by case on a case-insensitive volume.
        var key = System.Security.Cryptography.SHA256.HashData(JsonSerializer.SerializeToUtf8Bytes(new[] { tag, variant }));
        return Path.Combine(root, Cpu(architecture), Convert.ToHexString(key));
    }
}
