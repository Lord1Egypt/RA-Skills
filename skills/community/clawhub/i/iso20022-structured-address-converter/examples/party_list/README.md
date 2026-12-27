# Example: a beneficiary list and a pacs.008

`beneficiaries.csv` holds 14 invented companies at addresses in 12 countries, written the way they usually sit in
address-line columns. `pacs008.xml` is an invented customer credit transfer with an unstructured debtor address, a
structured agent address and a creditor address that mixes a country element with free-text lines.

    python scripts/iso_address.py examples/party_list/beneficiaries.csv examples/party_list/pacs008.xml --out examples/party_list/output

`output/addresses.csv` shows every address split into its elements; `pacs008-structured.xml` is the message with
its addresses rewritten; `address-report.md` counts the results and lists the one address with no country or
postcode for a person to fix.
