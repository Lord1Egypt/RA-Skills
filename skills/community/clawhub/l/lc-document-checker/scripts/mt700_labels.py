"""Data tables for prepare_presentation.py (moved out to keep the script small; edit them here)."""
import re

DOCS = [("commercial_invoice", r"commercial invoice|\binvoice"), ("bill_of_lading", r"bills? of lading|\bb/l\b|ocean bill"),
        ("transport_document", r"combined transport|multimodal|multi-modal|transport document|\bctd\b|road consignment|\bcmr\b|rail consignment"),
        ("air_waybill", r"air ?waybill"), ("packing_list", r"packing list"), ("insurance_certificate", r"insurance (?:certificate|policy)"),
        ("certificate_of_origin", r"certificate of origin"), ("inspection_certificate", r"inspection certificate"),
        ("beneficiary_certificate", r"beneficiary'?s? certificate"), ("weight_list", r"weight (?:list|certificate)"), ("draft", r"\bdrafts?\b")]

DEMONYM = {"chinese": "China", "indian": "India", "vietnamese": "Vietnam", "turkish": "Turkey", "german": "Germany", "italian": "Italy",
           "japanese": "Japan", "korean": "Korea", "thai": "Thailand", "bangladeshi": "Bangladesh", "pakistani": "Pakistan", "american": "USA",
           "british": "United Kingdom", "french": "France", "spanish": "Spain", "brazilian": "Brazil", "mexican": "Mexico", "indonesian": "Indonesia",
           "malaysian": "Malaysia", "egyptian": "Egypt", "taiwanese": "Taiwan", "dutch": "Netherlands", "canadian": "Canada", "australian": "Australia"}

LABEL = re.compile(r"^(?:documentary credit number|sequence of total|form of documentary credit|date of issue|applicable rules|"
                   r"date and place of expiry|new date of expiry|applicant|beneficiary|currency code,? amount|(?:increase|decrease) of documentary "
                   r"credit amount|new documentary credit amount[^\n]*?|percentage credit amount tolerance|available with[ .]*by[ .]*|drafts at[ .]*|"
                   r"drawee|partial shipments|transhipment|port of loading(?:/airport of departure)?|port of discharge(?:/airport of destination)?|"
                   r"place of (?:taking in charge|receipt|final destination|dispatch)[^\n]*?|latest date of shipment|description of goods(?: and/or services)?|"
                   r"documents required|additional conditions|period for presentation(?: in days)?|confirmation instructions|charges|sender'?s reference|"
                   r"number of amendment|date of amendment|special payment conditions[^\n]*?|instructions to the [a-z/ ]+bank|"
                   r"sender to receiver information|narrative|changes? to [a-z ]+)(?=\s{2,}|\s*$)", re.I)
