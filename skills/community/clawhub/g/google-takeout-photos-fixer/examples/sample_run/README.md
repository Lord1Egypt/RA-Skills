# Example: a two-part Takeout with every sidecar quirk

The run used an invented Takeout split over two zips (photos in the first, most sidecars in the second). The zips
aren't shipped; this folder holds what the run wrote. The Takeout held:

- `IMG_0001.jpg` with a plain `.json` sidecar and a location, also present in the album "Holiday 2019";
- `IMG_0002.jpg` whose camera EXIF says 2015 while Google says 2019;
- a screenshot with a very long name whose sidecar name was cut short;
- `PXL_...jpg` with a `.supplemental-me.json` sidecar;
- `DSC00041.JPG` and `DSC00041(1).JPG` with sidecars `...supplemental-metadata.json` and `...supplemental-metadata(1).json`;
- `IMG_0003-edited.jpg` (uses the original's sidecar);
- a Live Photo (`IMG_0004.HEIC` + `IMG_0004.MP4`, only the HEIC has a sidecar);
- a WhatsApp image with no sidecar, a PNG with no date anywhere, and a sidecar whose photo isn't in either zip.

    python scripts/takeout_fix.py takeout-001.zip takeout-002.zip --out "Photos fixed" --tz Europe/London

`takeout-report.md` and `takeout-files.csv` are what it wrote next to the fixed copies.
