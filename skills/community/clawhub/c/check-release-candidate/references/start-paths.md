# Start paths by kind of product

Every item starts the build under test, not an older install that answers instead. After each one, check that
`--version`, About or the version endpoint names the same revision. Add every start path found later to the list.

- **Desktop app, Linux:** the application menu, the terminal command, every desktop shortcut (look in the desktop
  folder), a file opened from the file manager (by association and through "Open with"), and the login or autostart
  entry if any.
- **Desktop app, Windows and macOS:** the Start menu or Launchpad, desktop shortcuts, a document double-clicked in the
  file manager, and "Open with". The installed-apps list proves registration (name, version, icon), not that it
  starts. Windows installers: [windows-installers.md](windows-installers.md).
- **Service or bot:** its unit, container or scheduler entry, the version endpoint, a restart, a reboot, and
  reconnecting after the network drops.
- **Mobile app:** the icon, deep links, notification taps, an upgrade over the previous build.
- **Command-line tool:** every installed command name, with `--version`.
