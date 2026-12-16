#nullable enable
using System;
using System.IO;
using System.Text.Json;
using System.Text.Json.Serialization;

// Keep one instance per settings file. Serialize writes on the owning thread.
public sealed class SettingsFile<T>(string path, Action<T>? validate = null) where T : class, new()
{
    // Refuse a newer schema instead of dropping fields on the next autosave.
    private static readonly JsonSerializerOptions Options = new()
    {
        UnmappedMemberHandling = JsonUnmappedMemberHandling.Disallow
    };
    private bool writable;

    public T Load()
    {
        writable = false;
        byte[]? bytes;
        try { bytes = File.ReadAllBytes(path); }
        catch (FileNotFoundException) { bytes = null; }

        var value = bytes is null ? new T() :
            JsonSerializer.Deserialize<T>(bytes, Options) ?? throw new JsonException("Null settings");
        validate?.Invoke(value);

        writable = true;
        return value;
    }

    public void Save(T value)
    {
        if (!writable) throw new InvalidOperationException("Load or repair settings before saving");
        ArgumentNullException.ThrowIfNull(value);
        validate?.Invoke(value);
        var temp = path + "." + Guid.NewGuid().ToString("N") + ".tmp";
        try
        {
            File.WriteAllBytes(temp, JsonSerializer.SerializeToUtf8Bytes(value, Options));
            File.Move(temp, path, overwrite: true);
        }
        finally { File.Delete(temp); }
    }
}
