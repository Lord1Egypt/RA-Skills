# Google Takeout photos report

12 photos and videos found; 11 written to `Photos fixed`, sorted by year.

| Date came from | Files |
|---|---|
| Google's JSON sidecar | 9 |
| The camera's own EXIF date | 0 |
| A date in the file name | 1 |
| Nothing (in 'No date') | 1 |

- EXIF date added to 6 JPEGs that had none (GPS added to 2); 1 JPEGs kept the camera's own EXIF.
- Motion-photo videos (`.MP` or no extension) copied: 0.
- Video creation time set on 1 videos that had none.
- Duplicates skipped (the same photo in an album and a year folder): 1.
- Times written in Europe/London (EXIF has no time zone; the offset is stored too).

## Camera date and Google's date disagree by more than two days

Usually the camera's clock was wrong, or the date was edited in Google Photos. The camera's EXIF was kept; the file date follows Google.

| File | Camera | Google |
|---|---|---|
| Photos from 2019/IMG_0002.jpg | 2015-01-01 10:00:00 | 2019-06-23 18:28:54 |

## 1 sidecars with no photo

Takeout splits big libraries across several zips; give all of them together. Otherwise the photo may have been deleted before the export.

- Photos from 2018/GONE.jpg

## No date found

- Photos from 2020/random.png
