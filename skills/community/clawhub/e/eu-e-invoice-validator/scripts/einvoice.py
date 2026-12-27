"""Read an e-invoice: UBL 2.1 (Invoice or CreditNote), UN/CEFACT CII D16B, or a Factur-X / ZUGFeRD PDF with the
XML inside. Works out the syntax and specification (BT-24) and pulls the main business terms into a summary.
Standard library only.
"""
import re
import zlib
import xml.etree.ElementTree as ET
from decimal import Decimal, InvalidOperation

NS = {
    "inv": "urn:oasis:names:specification:ubl:schema:xsd:Invoice-2",
    "cn": "urn:oasis:names:specification:ubl:schema:xsd:CreditNote-2",
    "cac": "urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2",
    "cbc": "urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2",
    "rsm": "urn:un:unece:uncefact:data:standard:CrossIndustryInvoice:100",
    "ram": "urn:un:unece:uncefact:data:standard:ReusableAggregateBusinessInformationEntity:100",
    "udt": "urn:un:unece:uncefact:data:standard:UnqualifiedDataType:100",
}

# BT-24 specification identifiers, most specific first
SPECS = [
    ("xeinkauf.de:kosit:xrechnung", "XRechnung (Germany)", "xrechnung"),
    ("kosit:standard:xrechnung", "XRechnung (Germany, version before 3.0)", "xrechnung"),
    ("urn:peppol:france", "Peppol France", "peppol"),
    ("peppol.eu:2017:poacc:billing", "Peppol BIS Billing 3.0", "peppol"),
    ("urn:factur-x.eu:1p0:minimum", "Factur-X / ZUGFeRD MINIMUM", "minimum"),
    ("urn:factur-x.eu:1p0:basicwl", "Factur-X / ZUGFeRD BASIC WL", "basicwl"),
    ("urn:factur-x.eu:1p0:basic", "Factur-X / ZUGFeRD BASIC", "en16931"),
    ("urn:factur-x.eu:1p0:extended", "Factur-X / ZUGFeRD EXTENDED", "extended"),
    ("extended-ctc-fr", "EXTENDED-CTC-FR (France)", "extended"),
    ("urn:cen.eu:en16931:2017", "EN 16931 (core)", "en16931"),
]


class NotAnInvoice(Exception):
    pass


# ---------------------------------------------------------------- reading files

def load(path):
    """Return (root element, info) for an XML or PDF file. info: syntax, doc, source, spec_id, spec, family."""
    data = open(path, "rb").read()
    info = {"file": path, "source": "xml"}
    if data[:5] == b"%PDF-":
        xml, name, notes = pdf_invoice_xml(data)
        levels = [n[6:] for n in notes if n.startswith("level=")]
        notes = [n for n in notes if not n.startswith("level=")]
        info.update(source="pdf", attachment=name, pdf_notes=notes, xmp_level=levels[0] if levels else None)
        if xml is None:
            kinds = [n for n in notes if n.startswith("contains")]
            raise NotAnInvoice("PDF " + "; ".join(kinds) if kinds else
                               "PDF without an embedded XML invoice (an ordinary PDF, not Factur-X/ZUGFeRD)")
        data = xml
    try:
        root = ET.fromstring(data)
    except ET.ParseError as e:
        raise NotAnInvoice(f"not well-formed XML ({e})")
    info.update(identify(root))
    return root, info


def identify(root):
    tag = root.tag
    if tag == "{%s}Invoice" % NS["inv"]:
        syntax, doc = "UBL", "Invoice"
    elif tag == "{%s}CreditNote" % NS["cn"]:
        syntax, doc = "UBL", "CreditNote"
    elif tag == "{%s}CrossIndustryInvoice" % NS["rsm"]:
        syntax, doc = "CII", "CrossIndustryInvoice"
    else:
        raise NotAnInvoice(f"root element {tag} is not a UBL Invoice/CreditNote or a CII CrossIndustryInvoice")
    spec_id = text(root, "cbc:CustomizationID" if syntax == "UBL" else
                   "rsm:ExchangedDocumentContext/ram:GuidelineSpecifiedDocumentContextParameter/ram:ID")
    spec, family = "unknown specification", "unknown"
    for key, name, fam in SPECS:
        if spec_id and key in spec_id:
            spec, family = name, fam
            break
    return {"syntax": syntax, "doc": doc, "spec_id": spec_id, "spec": spec, "family": family}


def pdf_invoice_xml(data):
    """Find the XML invoice embedded in a PDF (Factur-X, ZUGFeRD, or an XRechnung attached to a PDF).

    Looks at every stream: embedded-file streams first, then any stream whose (decoded) content is an invoice.
    Returns (xml bytes or None, attachment file name or None, notes).
    """
    notes = []
    if b"/Encrypt" in data:
        notes.append("the PDF is encrypted, so attachments may be unreadable")
    xmp = [data]  # the metadata may be plain text in the file or in a compressed stream (collected below)
    names = [n.decode("latin-1") for n in re.findall(rb"/(?:UF|F)\s*\(([^)]*\.xml)\)", data, re.I)]
    candidates = []
    for m in re.finditer(rb"<<((?:(?!>>\s*stream).){0,3000}?)>>\s*stream\r?\n", data, re.S):
        head = m.group(1)
        start = m.end()
        end = data.find(b"endstream", start)
        if end < 0:
            continue
        raw = data[start:end].rstrip(b"\r\n")
        length = re.search(rb"/Length\s+(\d+)(?!\d)(?!\s+\d+\s+R)", head)
        if length and int(length.group(1)) <= len(raw):
            raw = raw[:int(length.group(1))]
        body = raw
        if b"/FlateDecode" in head:
            try:
                body = zlib.decompressobj().decompress(raw)
            except zlib.error:
                continue
        elif b"/Filter" in head:
            continue
        if b"/Metadata" in head or b"xmpmeta" in body[:200] or b"<rdf:RDF" in body[:300]:
            xmp.append(body)
        is_file = b"/EmbeddedFile" in head
        kind = _root_kind(body)
        if kind == "invoice":
            candidates.append((0 if is_file else 1, body))
        elif kind and is_file:
            notes.append(kind)
    notes += _xmp_notes(xmp)
    if not candidates:
        return None, (names[0] if names else None), notes
    candidates.sort(key=lambda c: c[0])
    return candidates[0][1], (names[0] if names else None), notes


def _xmp_notes(chunks):
    """PDF/A part and Factur-X/ZUGFeRD conformance level from the first XMP packet that declares them."""
    notes = []
    for c in chunks:
        meta = re.search(rb"<x:xmpmeta.*?</x:xmpmeta>|<rdf:RDF.*?</rdf:RDF>", c, re.S)
        if not meta:
            continue
        m = meta.group(0)
        part = re.search(rb"pdfaid:part[>=\"']+\s*(\d)", m)
        level = re.search(rb"(?:fx|zf|zugferd)[^:]*:ConformanceLevel[>=\"']+\s*([A-Za-z0-9 ]+)", m)
        if part and not any(n.startswith("PDF/A") for n in notes):
            notes.append(f"PDF/A-{part.group(1).decode()} declared in the metadata")
        if level:
            notes.append(f"Factur-X/ZUGFeRD level in the metadata: {level.group(1).decode().strip()}")
            notes.append("level=" + level.group(1).decode().strip())
            break
    return notes


def _root_kind(body):
    """'invoice' if the XML's root is an invoice; a note for other known roots; None if not XML."""
    head = body[:300000]
    for bom in (b"\xef\xbb\xbf", b"\xff\xfe", b"\xfe\xff"):
        if head.startswith(bom):
            if bom != b"\xef\xbb\xbf":  # UTF-16: look at it as UTF-8 for the root name only
                head = head.decode("utf-16", "ignore").encode("utf-8")
            else:
                head = head[3:]
            break
    head = re.sub(rb"<!--.*?-->|<\?.*?\?>", b"", head, flags=re.S).lstrip()
    m = re.match(rb"<(?:[\w.-]+:)?([\w.-]+)", head)
    if not m:
        return None
    root = m.group(1)
    if root in (b"CrossIndustryInvoice", b"Invoice", b"CreditNote"):
        return "invoice"
    if root == b"CrossIndustryDocument":
        return "contains a ZUGFeRD 1.0 invoice: an obsolete format, not EN 16931 (ask the sender for ZUGFeRD 2 / Factur-X)"
    if root == b"SCRDMCCBDACIOMessageStructure":
        return "contains an Order-X document: a purchase order, not an invoice"
    return f"contains an XML attachment that is not an invoice (root <{root.decode('latin-1')}>)"


# ---------------------------------------------------------------- picking values

def node(el, path):
    return el.find(path, NS) if el is not None else None


def text(el, path):
    n = node(el, path)
    return " ".join(n.text.split()) if n is not None and n.text and n.text.strip() else None


def texts(el, path):
    return [" ".join(n.text.split()) for n in el.findall(path, NS) if n.text and n.text.strip()] if el is not None else []


def attr(el, path, name):
    n = node(el, path)
    return n.get(name) if n is not None else None


def dec(value):
    try:
        return Decimal(value.replace(" ", "")) if value not in (None, "") else None
    except (InvalidOperation, AttributeError):
        return None


def date(value):
    """CII dates are YYYYMMDD (format 102); show them as YYYY-MM-DD like UBL."""
    if value and re.fullmatch(r"\d{8}", value):
        return f"{value[:4]}-{value[4:6]}-{value[6:]}"
    return value


# Paths per syntax: (UBL relative to the root / party / line, CII relative to the same)
CII_AGR = "rsm:SupplyChainTradeTransaction/ram:ApplicableHeaderTradeAgreement/"
CII_DEL = "rsm:SupplyChainTradeTransaction/ram:ApplicableHeaderTradeDelivery/"
CII_SET = "rsm:SupplyChainTradeTransaction/ram:ApplicableHeaderTradeSettlement/"
CII_SUM = CII_SET + "ram:SpecifiedTradeSettlementHeaderMonetarySummation/"

HEADER = {  # BT: (UBL, CII)
    "BT-1": ("cbc:ID", "rsm:ExchangedDocument/ram:ID"),
    "BT-2": ("cbc:IssueDate", "rsm:ExchangedDocument/ram:IssueDateTime/udt:DateTimeString"),
    "BT-3": ("cbc:InvoiceTypeCode|cbc:CreditNoteTypeCode", "rsm:ExchangedDocument/ram:TypeCode"),
    "BT-5": ("cbc:DocumentCurrencyCode", CII_SET + "ram:InvoiceCurrencyCode"),
    "BT-8": ("cac:InvoicePeriod/cbc:DescriptionCode", CII_SET + "ram:ApplicableTradeTax/ram:DueDateTypeCode"),
    "BT-9": ("cbc:DueDate|cac:PaymentMeans/cbc:PaymentDueDate",
             CII_SET + "ram:SpecifiedTradePaymentTerms/ram:DueDateDateTime/udt:DateTimeString"),
    "BT-10": ("cbc:BuyerReference", CII_AGR + "ram:BuyerReference"),
    "BT-13": ("cac:OrderReference/cbc:ID", CII_AGR + "ram:BuyerOrderReferencedDocument/ram:IssuerAssignedID"),
    "BT-20": ("cac:PaymentTerms/cbc:Note", CII_SET + "ram:SpecifiedTradePaymentTerms/ram:Description"),
    "BT-23": ("cbc:ProfileID", "rsm:ExchangedDocumentContext/ram:BusinessProcessSpecifiedDocumentContextParameter/ram:ID"),
    "BT-24": ("cbc:CustomizationID", "rsm:ExchangedDocumentContext/ram:GuidelineSpecifiedDocumentContextParameter/ram:ID"),
    "BT-81": ("cac:PaymentMeans/cbc:PaymentMeansCode", CII_SET + "ram:SpecifiedTradeSettlementPaymentMeans/ram:TypeCode"),
    "BT-83": ("cac:PaymentMeans/cbc:PaymentID", CII_SET + "ram:PaymentReference"),
    "BT-84": ("cac:PaymentMeans/cac:PayeeFinancialAccount/cbc:ID",
              CII_SET + "ram:SpecifiedTradeSettlementPaymentMeans/ram:PayeePartyCreditorFinancialAccount/ram:IBANID"),
}
TOTALS = {
    "BT-106": ("cac:LegalMonetaryTotal/cbc:LineExtensionAmount", CII_SUM + "ram:LineTotalAmount"),
    "BT-107": ("cac:LegalMonetaryTotal/cbc:AllowanceTotalAmount", CII_SUM + "ram:AllowanceTotalAmount"),
    "BT-108": ("cac:LegalMonetaryTotal/cbc:ChargeTotalAmount", CII_SUM + "ram:ChargeTotalAmount"),
    "BT-109": ("cac:LegalMonetaryTotal/cbc:TaxExclusiveAmount", CII_SUM + "ram:TaxBasisTotalAmount"),
    "BT-112": ("cac:LegalMonetaryTotal/cbc:TaxInclusiveAmount", CII_SUM + "ram:GrandTotalAmount"),
    "BT-113": ("cac:LegalMonetaryTotal/cbc:PrepaidAmount", CII_SUM + "ram:TotalPrepaidAmount"),
    "BT-114": ("cac:LegalMonetaryTotal/cbc:PayableRoundingAmount", CII_SUM + "ram:RoundingAmount"),
    "BT-115": ("cac:LegalMonetaryTotal/cbc:PayableAmount", CII_SUM + "ram:DuePayableAmount"),
}
PARTY = {  # relative to the party element
    "name": ("cac:PartyLegalEntity/cbc:RegistrationName", "ram:Name"),
    "trading_name": ("cac:PartyName/cbc:Name", "ram:SpecifiedLegalOrganization/ram:TradingBusinessName"),
    "legal_id": ("cac:PartyLegalEntity/cbc:CompanyID", "ram:SpecifiedLegalOrganization/ram:ID"),
    "vat_id": ("cac:PartyTaxScheme/cbc:CompanyID", "ram:SpecifiedTaxRegistration/ram:ID[@schemeID='VA']"),
    "endpoint": ("cbc:EndpointID", "ram:URIUniversalCommunication/ram:URIID"),
    "street": ("cac:PostalAddress/cbc:StreetName", "ram:PostalTradeAddress/ram:LineOne"),
    "city": ("cac:PostalAddress/cbc:CityName", "ram:PostalTradeAddress/ram:CityName"),
    "postcode": ("cac:PostalAddress/cbc:PostalZone", "ram:PostalTradeAddress/ram:PostcodeCode"),
    "country": ("cac:PostalAddress/cac:Country/cbc:IdentificationCode", "ram:PostalTradeAddress/ram:CountryID"),
}
PARTIES = {"seller": ("cac:AccountingSupplierParty/cac:Party", CII_AGR + "ram:SellerTradeParty"),
           "buyer": ("cac:AccountingCustomerParty/cac:Party", CII_AGR + "ram:BuyerTradeParty")}
DELIVERY = ("cac:Delivery/cac:DeliveryLocation/cac:Address", CII_DEL + "ram:ShipToTradeParty/ram:PostalTradeAddress")
DELIVERY_PARTS = ({"street": "cbc:StreetName", "city": "cbc:CityName", "postcode": "cbc:PostalZone",
                   "country": "cac:Country/cbc:IdentificationCode"},
                  {"street": "ram:LineOne", "city": "ram:CityName", "postcode": "ram:PostcodeCode", "country": "ram:CountryID"})
VAT = ("cac:TaxTotal/cac:TaxSubtotal", CII_SET + "ram:ApplicableTradeTax",
       {"BT-116": ("cbc:TaxableAmount", "ram:BasisAmount"), "BT-117": ("cbc:TaxAmount", "ram:CalculatedAmount"),
        "BT-118": ("cac:TaxCategory/cbc:ID", "ram:CategoryCode"), "BT-119": ("cac:TaxCategory/cbc:Percent", "ram:RateApplicablePercent"),
        "BT-120": ("cac:TaxCategory/cbc:TaxExemptionReason", "ram:ExemptionReason"),
        "BT-121": ("cac:TaxCategory/cbc:TaxExemptionReasonCode", "ram:ExemptionReasonCode")})
DOC_AC = ("cac:AllowanceCharge", CII_SET + "ram:SpecifiedTradeAllowanceCharge",
          {"charge": ("cbc:ChargeIndicator", "ram:ChargeIndicator/udt:Indicator"), "amount": ("cbc:Amount", "ram:ActualAmount"),
           "category": ("cac:TaxCategory/cbc:ID", "ram:CategoryTradeTax/ram:CategoryCode"),
           "rate": ("cac:TaxCategory/cbc:Percent", "ram:CategoryTradeTax/ram:RateApplicablePercent"),
           "reason": ("cbc:AllowanceChargeReason", "ram:Reason")})
LINES = ("cac:InvoiceLine|cac:CreditNoteLine", "rsm:SupplyChainTradeTransaction/ram:IncludedSupplyChainTradeLineItem",
         {"BT-126": ("cbc:ID", "ram:AssociatedDocumentLineDocument/ram:LineID"),
          "BT-129": ("cbc:InvoicedQuantity|cbc:CreditedQuantity", "ram:SpecifiedLineTradeDelivery/ram:BilledQuantity"),
          "BT-131": ("cbc:LineExtensionAmount",
                     "ram:SpecifiedLineTradeSettlement/ram:SpecifiedTradeSettlementLineMonetarySummation/ram:LineTotalAmount"),
          "BT-146": ("cac:Price/cbc:PriceAmount", "ram:SpecifiedLineTradeAgreement/ram:NetPriceProductTradePrice/ram:ChargeAmount"),
          "BT-149": ("cac:Price/cbc:BaseQuantity", "ram:SpecifiedLineTradeAgreement/ram:NetPriceProductTradePrice/ram:BasisQuantity"),
          "BT-151": ("cac:Item/cac:ClassifiedTaxCategory/cbc:ID", "ram:SpecifiedLineTradeSettlement/ram:ApplicableTradeTax/ram:CategoryCode"),
          "BT-152": ("cac:Item/cac:ClassifiedTaxCategory/cbc:Percent",
                     "ram:SpecifiedLineTradeSettlement/ram:ApplicableTradeTax/ram:RateApplicablePercent"),
          "BT-153": ("cac:Item/cbc:Name", "ram:SpecifiedTradeProduct/ram:Name")})

LINE_AC = ("cac:AllowanceCharge", "ram:SpecifiedLineTradeSettlement/ram:SpecifiedTradeAllowanceCharge")


def _first(el, paths):
    for p in paths.split("|"):
        v = text(el, p)
        if v is not None:
            return v
    return None


def _all(el, paths):
    out = []
    for p in paths.split("|"):
        out += el.findall(p, NS)
    return out


def summary(root, info):
    """The main business terms as plain values (strings; amounts as Decimal)."""
    i = 0 if info["syntax"] == "UBL" else 1
    s = {"syntax": info["syntax"], "doc": info["doc"]}
    for bt, paths in HEADER.items():
        s[bt] = _first(root, paths[i])
    for bt in ("BT-2", "BT-9"):
        s[bt] = date(s[bt])
    cur = s["BT-5"]
    for bt, paths in TOTALS.items():
        s[bt] = dec(_first(root, paths[i]))
    vat_total = None  # BT-110: the tax total in the invoice currency
    if info["syntax"] == "UBL":
        for t in root.findall("cac:TaxTotal/cbc:TaxAmount", NS):
            if t.get("currencyID") == cur or vat_total is None:
                vat_total = dec(t.text)
    else:
        for t in root.findall(CII_SUM + "ram:TaxTotalAmount", NS):
            if t.get("currencyID") in (cur, None) or vat_total is None:
                vat_total = dec(t.text)
    s["BT-110"] = vat_total
    for who, paths in PARTIES.items():
        p = node(root, paths[i])
        s[who] = {k: (_first(p, v[i]) if p is not None else None) for k, v in PARTY.items()}
        s[who]["legal_scheme"] = attr(p, PARTY["legal_id"][i], "schemeID") if p is not None else None
        if info["syntax"] == "UBL" and p is not None:  # VAT id is the PartyTaxScheme whose scheme is VAT
            for pts in p.findall("cac:PartyTaxScheme", NS):
                if (text(pts, "cac:TaxScheme/cbc:ID") or "").upper() == "VAT":
                    s[who]["vat_id"] = text(pts, "cbc:CompanyID")
    d = node(root, DELIVERY[i])
    s["delivery"] = {k: text(d, v) for k, v in DELIVERY_PARTS[i].items()} if d is not None else None
    s["vat"] = [{bt: (dec(text(v, p[i])) if bt in ("BT-116", "BT-117", "BT-119") else text(v, p[i]))
                 for bt, p in VAT[2].items()} for v in _all(root, VAT[i])]
    s["doc_ac"] = []
    for a in _all(root, DOC_AC[i]):
        row = {k: text(a, p[i]) for k, p in DOC_AC[2].items()}
        row["charge"] = (row["charge"] or "").lower() == "true"
        row["amount"], row["rate"] = dec(row["amount"]), dec(row["rate"])
        s["doc_ac"].append(row)
    s["lines"] = []
    for ln in _all(root, LINES[i]):
        row = {}
        for bt, p in LINES[2].items():
            row[bt] = _first(ln, p[i])
        for bt in ("BT-129", "BT-131", "BT-146", "BT-149", "BT-152"):
            row[bt] = dec(row[bt])
        row["ac"] = None  # line charges minus line allowances (BG-28, BG-27)
        for a in _all(ln, LINE_AC[i]):
            amt = dec(text(a, DOC_AC[2]["amount"][i]))
            if amt is not None:
                charge = (text(a, DOC_AC[2]["charge"][i]) or "").lower() == "true"
                row["ac"] = (row["ac"] or 0) + (amt if charge else -amt)
        q = _all(ln, LINES[2]["BT-129"][i])
        row["unit"] = q[0].get("unitCode") if q else None
        s["lines"].append(row)
    s["notes"] = texts(root, "cbc:Note") if info["syntax"] == "UBL" else texts(root, "rsm:ExchangedDocument/ram:IncludedNote/ram:Content")
    return s
