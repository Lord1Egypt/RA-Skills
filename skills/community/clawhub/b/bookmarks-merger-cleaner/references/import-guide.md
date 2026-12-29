# Exporting and importing bookmarks

Menu names change a little between versions; these are the current ones on Windows and Mac.

## Export

| Browser | Steps | File |
|---|---|---|
| Chrome, Brave, Vivaldi | Bookmarks manager (Ctrl+Shift+O, Cmd+Option+B on Mac), the three-dot menu, Export bookmarks | bookmarks_<date>.html |
| Edge | Favorites (Ctrl+Shift+O), the three-dot menu, Export favorites | favorites_<date>.html |
| Firefox | Bookmarks, Manage bookmarks (Ctrl+Shift+O), Import and Backup, Export Bookmarks to HTML | bookmarks.html |
| Safari (Mac) | File, Export, Bookmarks | Safari Bookmarks.html |
| Opera | Bookmarks, the menu, Export bookmarks | HTML |

If a browser won't open (an old computer, a broken profile), the files are still on disk:

- Chrome: `%LOCALAPPDATA%\Google\Chrome\User Data\Default\Bookmarks` (Windows),
  `~/Library/Application Support/Google/Chrome/Default/Bookmarks` (Mac). Other profiles are in `Profile 1`, `Profile 2`.
- Edge: `%LOCALAPPDATA%\Microsoft\Edge\User Data\Default\Bookmarks`.
- Firefox: `bookmarkbackups` folder inside the profile holds `.jsonlz4` backups (compressed; need Firefox to restore).
- Safari: `~/Library/Safari/Bookmarks.plist` (copy it out; macOS may ask for Full Disk Access). Its Reading List
  comes out as a folder called "Reading List", with the dates the items were added.

## Import

| Browser | Steps |
|---|---|
| Chrome, Brave | Bookmarks manager, three-dot menu, Import bookmarks, choose the HTML. Lands in a folder called "Imported". |
| Edge | Settings, Profiles, Import browser data, "Favorites or bookmarks HTML file". |
| Firefox | Manage bookmarks, Import and Backup, Import Bookmarks from HTML. |
| Safari | File, Import From, Bookmarks HTML File. Lands in a folder named after the date. |

To end up with exactly the cleaned set, remove the old bookmarks first (or use a fresh browser profile), then
import. Synced browsers (Chrome sign-in, Firefox Sync, iCloud) copy the import to the person's other devices too.

Opera and Vivaldi import the same HTML file from their bookmark managers too (Import bookmarks, HTML file).
