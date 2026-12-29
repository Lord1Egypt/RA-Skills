# Exporting and importing book libraries

Menu names change; these are the usual routes.

## Goodreads

- **Export**: on the desktop website, My Books, then **Import and export** (under Tools on the left), **Export
  Library**. When it's ready, click the dated link to download `goodreads_library_export.csv`. The mobile app can't
  export.
- **Import**: the same page, **Import**, choose a CSV in the Goodreads layout (`goodreads-import.csv` from this
  skill). Goodreads matches books by ISBN first, then title and author.
- Columns: Book Id, Title, Author, Author l-f, Additional Authors, ISBN, ISBN13 (both written as `="..."` so
  spreadsheets keep leading zeros), My Rating (0 = not rated), Average Rating, Publisher, Binding, Number of Pages,
  Year Published, Original Publication Year, Date Read, Date Added (yyyy/mm/dd), Bookshelves, Exclusive Shelf
  (read, currently-reading, to-read or a custom exclusive shelf), My Review, Private Notes, Read Count, Owned Copies.
- Opening the export in Excel and saving it again can turn ISBNs into numbers like 9.78E+12; use the original file.

## StoryGraph

- **Export**: Manage Account, **Export StoryGraph Library**; a download link arrives by email.
- **Import**: Manage Account, **Import Goodreads library**, choose a Goodreads-layout CSV. StoryGraph needs a title,
  author, My Rating (0 when unrated) and Date Added in every row.
- Its export has Title, Authors, ISBN/UID (an ISBN or an Amazon ASIN), Format, Read Status (read, currently-reading,
  to-read, did-not-finish, paused), Date Added, Last Date Read, Dates Read (ranges), Read Count, moods and pace
  columns, Star Rating (quarter stars), Review, Tags and Owned?.

## Others

Most trackers (Hardcover, Literal, Fable, BookWyrm and similar) import the Goodreads layout, so
`goodreads-import.csv` is the file to try first. For exports from Libib, LibraryThing or a Calibre catalog, pass the
CSV or tab-separated file; columns are recognised by name (title, author or creators, ISBN or ean_isbn13, rating,
status, completed or date read, added, tags, pages or length).

## What doesn't move

Friends, followers, likes, reading challenges, reading progress updates and StoryGraph's moods and pace ratings
aren't part of a library import anywhere. Re-reads come across as a read count with the latest date read; `library.csv` and the notes keep every read
date. Goodreads only has whole-star ratings, so a 3.5 from `--rating half` won't import there.
