# Getting it into MetaTrader

Multi Timeframe Signal Workshop is a MetaTrader **indicator**, not an expert advisor. It draws on the chart and sends alerts; it never opens or closes trades. It is free on the MQL5 Market, with one product per platform: [MT5](https://www.mql5.com/en/market/product/207714) and [MT4](https://www.mql5.com/en/market/product/207716).

## Install

If the indicator is missing, give the user these steps with the listing for their MetaTrader version.

1. Sign in to your MQL5 account in the target terminal. Open the matching Market listing above or search for **Multi Timeframe Signal Workshop** in the terminal's **Market** tab.
2. Select **Download** on the listing and install the free indicator in that terminal.
3. Press `Ctrl+N` and confirm it appears under **Navigator > Indicators > Market**. If it is missing, check the MT4 or MT5 edition and the terminal where you installed it.

The user handles sign-in and installation. Once they confirm installation, continue with their terminal's data directory.

## Put the files in place

The indicator reads its signal files from the terminal's data directory, not from the install directory.

1. Ask the user to open **File > Open Data Folder** in the terminal they trade in and paste the path from the file explorer's address bar. Never guess it: one computer often has several terminals, each with its own data directory under `...\MetaQuotes\Terminal\<long id>\`. The directory holds `MQL5` on MT5 and `MQL4` on MT4.
2. If you can write to that path from where you run (the same computer, or the Wine prefix of a terminal on Linux or macOS, `drive_c/users/<user>/AppData/Roaming/MetaQuotes/Terminal/<id>/`), write the files yourself under `MQL5\Files\MTFSignalWorkshop\Signals\` (`MQL4\...` on MT4), creating missing directories. Read each file back.
3. Otherwise give the user each file in its own code block with its exact name, and these steps:
   1. In the data directory, open `MQL5` (`MQL4` on MT4), then `Files`, then `MTFSignalWorkshop`, then `Signals`. Create a directory that is missing, with exactly that name.
   2. Open Notepad, paste the file's content, and pick **File > Save as**.
   3. Set **Save as type** to **All files (\*.\*)** and **Encoding** to **UTF-8**, type the exact name with its extension, such as `RSI dip in daily uptrend.txt`, and save.
   4. Windows hides extensions by default, so check the file is not saved as `....txt.txt`.

## Run it

1. Drag **Multi Timeframe Signal Workshop** (the terminal lists it as MTF Signal Workshop) from **Navigator > Indicators > Market** onto a chart and press OK. Its panel appears on the chart.
2. On the panel, click **+ Signal**, then **Load from file**, pick the signal by name, and press **Save**. Repeat per signal. A signal file edited later reloads on every chart within a few seconds.
3. Alerts: **Settings** on the panel sets the Alert window, sound, push and email for every signal. Push needs the user's MetaQuotes ID in **Tools > Options > Notifications**, and email needs **Tools > Options > Email**; the user sets those up.
