# Example: a beneficiary list and a pacs.008

`beneficiaries.csv` holds 14 invented companies at addresses in 12 countries, written the way they usually sit in
address-line columns. `pacs008.xml` is an invented customer credit transfer with an unstructured debtor address, a
structured agent address and a creditor address that mixes a country element with free-text lines.

    python scripts/iso_address.py examples/party_list/beneficiaries.csv examples/party_list/pacs008.xml --out examples/party_list/output

`output/addresses.csv` shows every address split into its elements; `pacs008-structured.xml` is the message with
its addresses rewritten; `address-report.md` counts the results, names the message version (pacs.008.001.08, so
PostalAddress24), lists the one address with no country under "Needs a person", and lists the creditor address
that came out hybrid (its "Hinterhaus, 2. Hof" line fits no field) under "Check these".
