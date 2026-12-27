# File format tiers and how each is slimmed

1. **Direct-text tier**: `.txt .md .html .xml .json .yaml .csv .log .ini .conf` and source scripts — pull sections by question, drop repeated headers/footers and blank lines, normalize tables, rank hits first.
2. **Container-document tier**: Word / WPS Writer, Excel / WPS Spreadsheets, PowerPoint / WPS Presentation, PDF, OFD (GB/T 33190-2016), GB/T 44720-2024, ODF, EPUB, EML / MSG — unpack locally into clean title tree, body and tables, then pick relevant sections. WPS officially supports 48 office extensions.
3. **System and software-file tier**: `.sys .dll .so .exe .msi .dmg .pkg .deb .rpm .apk`, archives, images, databases, CAD drawings — export a question-ready text face first: directory tree, dependency list, config items, logs, stack traces, field descriptions, symbol tables.

Audio and video are media categories and outside this skill.
