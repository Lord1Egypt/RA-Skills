"""Plain-language help for e-invoice rule results: the EN 16931 business terms (BT/BG) and, for the rules people
hit most often, what the rule means and how to fix it. Rules not listed here keep their official message."""
import re

BG = {1: "Invoice note", 2: "Process control", 3: "Preceding invoice reference", 4: "Seller", 5: "Seller postal address",
      6: "Seller contact", 7: "Buyer", 8: "Buyer postal address", 9: "Buyer contact", 10: "Payee",
      11: "Seller tax representative", 12: "Seller tax representative address", 13: "Delivery information",
      14: "Invoicing period", 15: "Deliver to address", 16: "Payment instructions", 17: "Credit transfer",
      18: "Payment card information", 19: "Direct debit", 20: "Document level allowances", 21: "Document level charges",
      22: "Document totals", 23: "VAT breakdown", 24: "Additional supporting documents", 25: "Invoice line",
      26: "Invoice line period", 27: "Invoice line allowances", 28: "Invoice line charges", 29: "Price details",
      30: "Line VAT information", 31: "Item information", 32: "Item attributes"}

_BT = """1 Invoice number|2 Invoice issue date|3 Invoice type code|5 Invoice currency code|6 VAT accounting currency code|
7 Value added tax point date|8 Value added tax point date code|9 Payment due date|10 Buyer reference|11 Project reference|
12 Contract reference|13 Purchase order reference|14 Sales order reference|15 Receiving advice reference|
16 Despatch advice reference|17 Tender or lot reference|18 Invoiced object identifier|19 Buyer accounting reference|
20 Payment terms|21 Invoice note subject code|22 Invoice note|23 Business process type|24 Specification identifier|
25 Preceding invoice reference|26 Preceding invoice issue date|27 Seller name|28 Seller trading name|29 Seller identifier|
30 Seller legal registration identifier|31 Seller VAT identifier|32 Seller tax registration identifier|
33 Seller additional legal information|34 Seller electronic address|35 Seller address line 1|36 Seller address line 2|
37 Seller city|38 Seller post code|39 Seller country subdivision|40 Seller country code|41 Seller contact point|
42 Seller contact telephone number|43 Seller contact email address|44 Buyer name|45 Buyer trading name|46 Buyer identifier|
47 Buyer legal registration identifier|48 Buyer VAT identifier|49 Buyer electronic address|50 Buyer address line 1|
51 Buyer address line 2|52 Buyer city|53 Buyer post code|54 Buyer country subdivision|55 Buyer country code|
56 Buyer contact point|57 Buyer contact telephone number|58 Buyer contact email address|59 Payee name|60 Payee identifier|
61 Payee legal registration identifier|62 Seller tax representative name|63 Seller tax representative VAT identifier|
64 Tax representative address line 1|65 Tax representative address line 2|66 Tax representative city|
67 Tax representative post code|68 Tax representative country subdivision|69 Tax representative country code|
70 Deliver to party name|71 Deliver to location identifier|72 Actual delivery date|73 Invoicing period start date|
74 Invoicing period end date|75 Deliver to address line 1|76 Deliver to address line 2|77 Deliver to city|
78 Deliver to post code|79 Deliver to country subdivision|80 Deliver to country code|81 Payment means type code|
82 Payment means text|83 Remittance information|84 Payment account identifier (IBAN)|85 Payment account name|
86 Payment service provider identifier (BIC)|87 Payment card primary account number|88 Payment card holder name|
89 Mandate reference identifier|90 Bank assigned creditor identifier|91 Debited account identifier|
92 Document level allowance amount|93 Document level allowance base amount|94 Document level allowance percentage|
95 Document level allowance VAT category code|96 Document level allowance VAT rate|97 Document level allowance reason|
98 Document level allowance reason code|99 Document level charge amount|100 Document level charge base amount|
101 Document level charge percentage|102 Document level charge VAT category code|103 Document level charge VAT rate|
104 Document level charge reason|105 Document level charge reason code|106 Sum of invoice line net amounts|
107 Sum of allowances on document level|108 Sum of charges on document level|109 Invoice total amount without VAT|
110 Invoice total VAT amount|111 Invoice total VAT amount in accounting currency|112 Invoice total amount with VAT|
113 Paid amount|114 Rounding amount|115 Amount due for payment|116 VAT category taxable amount|117 VAT category tax amount|
118 VAT category code|119 VAT category rate|120 VAT exemption reason text|121 VAT exemption reason code|
122 Supporting document reference|123 Supporting document description|124 External document location|125 Attached document|
126 Invoice line identifier|127 Invoice line note|128 Invoice line object identifier|129 Invoiced quantity|
130 Invoiced quantity unit of measure|131 Invoice line net amount|132 Referenced purchase order line reference|
133 Invoice line buyer accounting reference|134 Invoice line period start date|135 Invoice line period end date|
136 Invoice line allowance amount|137 Invoice line allowance base amount|138 Invoice line allowance percentage|
139 Invoice line allowance reason|140 Invoice line allowance reason code|141 Invoice line charge amount|
142 Invoice line charge base amount|143 Invoice line charge percentage|144 Invoice line charge reason|
145 Invoice line charge reason code|146 Item net price|147 Item price discount|148 Item gross price|
149 Item price base quantity|150 Item price base quantity unit of measure|151 Invoiced item VAT category code|
152 Invoiced item VAT rate|153 Item name|154 Item description|155 Item seller's identifier|156 Item buyer's identifier|
157 Item standard identifier|158 Item classification identifier|159 Item country of origin|160 Item attribute name|
161 Item attribute value|162 Seller address line 3|163 Buyer address line 3|164 Tax representative address line 3|
165 Deliver to address line 3"""
BT = {int(k): v for k, v in (x.strip().split(" ", 1) for x in _BT.replace("\n", "").split("|"))}

VAT_CATEGORIES = {"S": "standard rate", "Z": "zero rated", "E": "exempt", "AE": "reverse charge",
                  "K": "intra-EU supply (VAT exempt)", "G": "export outside the EU", "O": "outside the scope of VAT",
                  "L": "Canary Islands (IGIC)", "M": "Ceuta and Melilla (IPSI)"}

# rule id: (what it means, how to fix it)
RULES = {
    "BR-01": ("The invoice must say which specification it follows (BT-24).", "Fill in the specification identifier, e.g. urn:cen.eu:en16931:2017."),
    "BR-02": ("Every invoice needs an invoice number (BT-1).", "Add the invoice number."),
    "BR-03": ("Every invoice needs an issue date (BT-2).", "Add the issue date."),
    "BR-04": ("Every invoice needs a type code (BT-3), e.g. 380 invoice, 381 credit note.", "Add the type code."),
    "BR-05": ("Every invoice needs a currency (BT-5).", "Add the currency code, e.g. EUR."),
    "BR-06": ("The seller's name (BT-27) is missing.", "Add the seller's legal name."),
    "BR-07": ("The buyer's name (BT-44) is missing.", "Add the buyer's name."),
    "BR-08": ("The seller's postal address (BG-5) is missing.", "Add the seller's address."),
    "BR-09": ("The seller's country code (BT-40) is missing.", "Add the two-letter country code, e.g. FR, DE."),
    "BR-10": ("The buyer's postal address (BG-8) is missing.", "Add the buyer's address."),
    "BR-11": ("The buyer's country code (BT-55) is missing.", "Add the two-letter country code."),
    "BR-12": ("The sum of the line amounts (BT-106) is missing.", "The invoicing software should always fill the totals."),
    "BR-13": ("The total without VAT (BT-109) is missing.", "The invoicing software should always fill the totals."),
    "BR-14": ("The total with VAT (BT-112) is missing.", "The invoicing software should always fill the totals."),
    "BR-15": ("The amount due (BT-115) is missing.", "The invoicing software should always fill the totals."),
    "BR-16": ("The invoice has no lines.", "Add at least one invoice line."),
    "BR-21": ("An invoice line has no line number (BT-126).", "Number every line."),
    "BR-22": ("An invoice line has no quantity (BT-129).", "Give every line a quantity."),
    "BR-23": ("An invoice line has no unit of measure (BT-130).", "Give every quantity a unit code, e.g. C62 (piece), HUR (hour)."),
    "BR-24": ("An invoice line has no net amount (BT-131).", "Give every line its amount."),
    "BR-25": ("An invoice line has no item name (BT-153).", "Name the item on every line."),
    "BR-26": ("An invoice line has no net price (BT-146).", "Give every line its unit price."),
    "BR-27": ("A net price (BT-146) is negative.", "Prices can't be negative: use a negative quantity or an allowance."),
    "BR-61": ("Paying by bank transfer needs the account (BT-84).", "Add the IBAN (or account number) to the payment details."),
    "BR-CO-09": ("A VAT number doesn't start with a country prefix.", "Write VAT numbers with their country prefix, e.g. FR12345678901 (EL for Greece)."),
    "BR-CO-10": ("The sum of the line amounts (BT-106) doesn't match the lines.", "Recalculate the totals in the invoicing software."),
    "BR-CO-13": ("The total without VAT (BT-109) isn't lines minus allowances plus charges.", "Recalculate the totals."),
    "BR-CO-14": ("The total VAT (BT-110) isn't the sum of the VAT breakdown.", "Recalculate the VAT total."),
    "BR-CO-15": ("The total with VAT (BT-112) isn't the total without VAT plus the VAT.", "Recalculate the totals."),
    "BR-CO-16": ("The amount due (BT-115) isn't the total minus what's already paid plus rounding.", "Recalculate the amount due."),
    "BR-CO-17": ("A VAT amount isn't the taxable amount times the rate, rounded to the cent.", "Recalculate the VAT for that rate."),
    "BR-CO-18": ("There is no VAT breakdown (BG-23).", "Add a VAT breakdown line for each VAT category and rate used."),
    "BR-CO-26": ("The seller has no identifier: none of BT-29, BT-30 or BT-31.", "Add the seller's VAT number or registration number."),
    "BR-S-08": ("For the standard rate, the taxable amount in the VAT breakdown doesn't match the lines.", "Recalculate the VAT breakdown."),
    "BR-S-02": ("Standard-rated items need the seller's VAT number (BT-31).", "Add the seller's VAT number."),
    "BR-AE-02": ("Reverse charge needs the seller's and the buyer's VAT numbers.", "Add both VAT numbers."),
    "BR-AE-10": ("Reverse charge needs an exemption reason (BT-120 or BT-121).", "Add e.g. code VATEX-EU-AE or the text 'Reverse charge'."),
    "BR-E-10": ("Exempt items need an exemption reason (BT-120 or BT-121).", "Add the legal reason for the exemption."),
    "BR-IC-02": ("An intra-EU supply needs both VAT numbers.", "Add the seller's and the buyer's VAT numbers."),
    "BR-IC-11": ("An intra-EU supply needs the delivery date or invoicing period.", "Add the actual delivery date (BT-72) or the period."),
    "BR-IC-12": ("An intra-EU supply needs the deliver-to country (BT-80).", "Add the delivery country."),
    "BR-CL-01": ("The invoice type code (BT-3) isn't a code in the official list.", "Use e.g. 380 (invoice) or 381 (credit note)."),
    "BR-CL-03": ("A currency code isn't a valid ISO 4217 code.", "Use a code such as EUR, GBP, USD."),
    "BR-CL-14": ("A country code isn't a valid ISO 3166 code.", "Use two letters, e.g. FR, DE, BE (GB for the UK)."),
    "BR-CL-16": ("The payment means code (BT-81) isn't in the official list.", "Use e.g. 30 (bank transfer), 58 (SEPA transfer), 59 (SEPA direct debit)."),
    "BR-CL-23": ("A unit of measure isn't in the official list.", "Use UN/ECE Rec 20/21 codes, e.g. C62 (piece), HUR (hour), KGM (kg)."),
    "BR-CL-25": ("An electronic address uses an unknown scheme.", "Use a code from the EAS list, e.g. 0009 (SIRET), 0208 (Belgian enterprise number), EM (email)."),
    "BR-DEC-23": ("A line amount has more than 2 decimals.", "Round amounts to 2 decimals."),
    "PEPPOL-EN16931-R001": ("Peppol requires the business process (BT-23).", "Set ProfileID to urn:fdc:peppol.eu:2017:poacc:billing:01:1.0."),
    "PEPPOL-EN16931-R003": ("Peppol requires a buyer reference (BT-10) or a purchase order reference (BT-13).", "Ask the buyer for their reference or PO number."),
    "PEPPOL-EN16931-R010": ("Peppol requires the buyer's electronic address (BT-49).", "Add the buyer's Peppol ID."),
    "PEPPOL-EN16931-R020": ("Peppol requires the seller's electronic address (BT-34).", "Add the seller's Peppol ID."),
    "PEPPOL-COMMON-R040": ("A GLN (scheme 0088) has a wrong check digit.", "Check the 13-digit GLN for a typo."),
    "PEPPOL-COMMON-R043": ("A Belgian enterprise number (scheme 0208) has wrong check digits.", "Check the 10-digit number for a typo."),
    "BR-DE-1": ("XRechnung requires payment instructions (BG-16).", "Add the payment means and account."),
    "BR-DE-2": ("XRechnung requires a seller contact (BG-6).", "Add a contact name, phone and email for the seller."),
    "BR-DE-15": ("XRechnung requires the buyer reference (BT-10): for public buyers this is the Leitweg-ID.", "Ask the buyer for their Leitweg-ID or reference."),
    "BR-DE-16": ("XRechnung: when VAT categories are used, the seller's VAT number (BT-31) or tax number (BT-32) is required.", "Add one of them."),
    "BR-DE-21": ("XRechnung: BT-24 should be the XRechnung identifier.", "Set it to urn:cen.eu:en16931:2017#compliant#urn:xeinkauf.de:kosit:xrechnung_3.0."),
}

_PREFIX = [
    (r"^UBL-CR-", ("An element is present that EN 16931 doesn't use; receivers may ignore it.", "Usually harmless; remove it if a receiver complains.")),
    (r"^UBL-SR-", ("An element is repeated or misused in the UBL structure.", "Fix the element named in the message.")),
    (r"^CII-SR-", ("An element is present or repeated that EN 16931 doesn't allow in CII.", "Usually a software setting; remove the element named.")),
    (r"^BR-DEC-", ("An amount has more decimals than allowed (2 for amounts).", "Round the amount to 2 decimals.")),
    (r"^BR-CL-", ("A code isn't in the official code list.", "Use a code from the list named in the message.")),
]


def bt_name(code):
    m = re.fullmatch(r"(B[TG])-(\d+)", code)
    if not m:
        return None
    return (BT if m.group(1) == "BT" else BG).get(int(m.group(2)))


def terms(message):
    """The business terms a message mentions, with their names: 'BT-112 Invoice total amount with VAT'."""
    seen = []
    for code in re.findall(r"B[TG]-\d+", message or ""):
        if code not in seen and bt_name(code):
            seen.append(code)
    return [f"{c} {bt_name(c)}" for c in seen]


def explain(rule_id, message=""):
    """(plain meaning, fix) for a rule, or (None, None) to fall back on the official message."""
    if rule_id in RULES:
        return RULES[rule_id]
    for pat, val in _PREFIX:
        if re.match(pat, rule_id or ""):
            return val
    return None, None
