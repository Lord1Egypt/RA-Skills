# Local application path cache

The default `dcc-mcp` route remembers only paths the user explicitly provides.
It stores a product id, normalized absolute path, timestamps, and whether the
path was supplied by the user. It never stores credentials, arguments, or
automatically starts a process.

To reuse a cache from a custom state directory, pass its absolute local path
with `--cache-file` before the subcommand. The default is under the user home
directory in `AppData/Local` on Windows and `.local/state` on other platforms.
Supply literal paths. Network share and device paths are rejected.

```bash
python scripts/app_path_cache.py set --product obs --path "C:\\Program Files\\obs-studio\\bin\\64bit\\obs64.exe"
python scripts/app_path_cache.py prompt --product obs --name "OBS Studio" \
  --install-available --host-install-url https://obsproject.com/download
python scripts/app_path_cache.py get --product obs
```

When a cached path exists, the agent tells the user the path and asks for
explicit confirmation before starting. When it is stale or absent, the agent
asks for a new absolute path and may show the install hint:
`dccmcp install --dcc-type <id> --dcc-path "<path>"`.
