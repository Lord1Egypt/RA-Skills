# Google Photos Takeout: getting it and using the result

## Requesting it

1. takeout.google.com, Deselect all, tick Google Photos. "All photo albums included" lets you pick years or albums.
2. Next step: export once, .zip, and a size. 50 GB parts mean fewer files; the default 2 GB makes many parts.
3. Google emails links when it's ready (hours to days). Download every part within a week.

## What's inside

- `Takeout/Google Photos/Photos from 2019/` and so on: every photo, by year.
- Album folders (`Holiday 2019/`): the same photos again, so a library looks bigger than it is.
- A `.json` sidecar per photo with the date taken (`photoTakenTime`, UTC), the location (`geoData`, or `geoDataExif`
  from the camera), the description and people. Newer exports name most of them `.supplemental-metadata.json`,
  often cut short (`.supplemental-meta.json`, `.supplemental-me.json`) when the full name would be too long. The
  skill matches on the photo name stored inside each sidecar, so the file name doesn't need to be exact.
- Edited photos appear twice: the original and `name-edited.jpg` (localised: `-bearbeitet`, `-modifié`...).
- Live Photos and Motion Photos can come as a still plus a short video with the same name (on Pixel phones the video
  may end in `.MP` or have no extension). The skill gives the video the still's sidecar when it has none of its own.
- A sidecar can carry both `geoDataExif` and `geoData`; when one is all zeros the skill uses the other.

Sidecars and their photos can land in different zip parts, which is why the skill wants all parts together.

## After the fix

- **Apple Photos / iCloud**: File, Import, choose the output folder. Photos sorts by EXIF date, then file date.
- **Immich, PhotoPrism, Synology Photos, Nextcloud**: point the import or upload at the output folder.
- **Windows Photos, Lightroom, digiKam**: import the folder; they read EXIF and fall back to the file date.
- **An external drive or NAS**: copy the folder; keep the Takeout zips until you've checked the result.

Albums aren't recreated in other apps from the year layout. Use `--layout albums` to keep album folders instead:
each album folder gets its own copy of its photos, even when the same photo is also in a year folder.

## Things it doesn't change

- Camera photos that already have an EXIF date keep it untouched; only their file date is set from Google. JPEGs
  with EXIF but no date get the date added; the rest of their EXIF stays as it was.
- HEIC/HEIF, PNG, GIF, WebP and RAW files get their file date only (no EXIF writing).
- Descriptions, people tags and favourites stay in the sidecars.
