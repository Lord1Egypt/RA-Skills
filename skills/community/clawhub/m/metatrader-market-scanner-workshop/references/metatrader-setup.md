# Getting it into MetaTrader

Market Scanner Workshop is a MetaTrader **indicator**, not an expert advisor. It lists the symbols where signals fire and sends alerts; it never opens or closes trades. It is a paid product on the MQL5 Market, with one product per platform: [MT5](https://www.mql5.com/en/market/product/210286) and [MT4](https://www.mql5.com/en/market/product/210295).

## Install

If the scanner is missing, give the user these steps with the listing for their MetaTrader version.

1. Sign in to your MQL5 account in the target terminal. Open the matching Market listing above or search for **Market Scanner Workshop** in the terminal's **Market** tab.
2. Buy it if needed, then install it in that terminal using the same account.
3. Press `Ctrl+N` and confirm it appears under **Navigator > Indicators > Market**. If the purchase is missing, check the signed-in account and the MT4 or MT5 edition.

The user handles sign-in, purchase and activation. Once they confirm installation, continue with their terminal's data directory.

## Put the files in place

The scanner reads its bucket and signal files from the terminal's data directory, not from the install directory.

1. Ask the user to open **File > Open Data Folder** in the terminal they trade in and paste the path from the file explorer's address bar. Never guess it: one computer often has several terminals, each with its own data directory under `...\MetaQuotes\Terminal\<long id>\`. The directory holds `MQL5` on MT5 and `MQL4` on MT4.
2. If you can write to that path from where you run (the same computer, or the Wine prefix of a terminal on Linux or macOS, `drive_c/users/<user>/AppData/Roaming/MetaQuotes/Terminal/<id>/`), write the files yourself under `MQL5\Files\MarketScannerWorkshop\` (`MQL4\...` on MT4): bucket files in `Buckets\`, signal files in `Signals\`, creating missing directories. Read each file back.
3. Otherwise give the user each file in its own code block with its exact name and directory, and these steps:
   1. In the data directory, open `MQL5` (`MQL4` on MT4), then `Files`, then `MarketScannerWorkshop`, then `Buckets` or `Signals`. Create a directory that is missing, with exactly that name.
   2. Open Notepad, paste the file's content, and pick **File > Save as**.
   3. Set **Save as type** to **All files (\*.\*)** and **Encoding** to **UTF-8**, type the exact name with its extension, such as `Dip buys.json` or `H4 RSI under 30.txt`, and save.
   4. Windows hides extensions by default, so check the file is not saved as `....json.txt` or `....txt.txt`.

## Run it

1. Open a spare chart (**File > New Chart**, any symbol): the scanner takes over the whole chart window. Drag **Market Scanner Workshop** from **Navigator > Indicators > Market** onto it and press OK.
2. With its dialogs closed, the scanner reads new and changed files within 2 seconds. Pick the bucket in the dropdown at the top. It adds the bucket's symbols to Market Watch by itself, since MetaTrader loads history only for symbols there.
3. Alerts: the cog at the top right opens **Settings**, with the Alert window, sound, push and email. Push needs the user's MetaQuotes ID in **Tools > Options > Notifications**, and email needs **Tools > Options > Email**; the user sets those up.
