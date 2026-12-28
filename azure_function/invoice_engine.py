"""Invoice Hub engine: normalize (PDF via Document Intelligence / Peppol UBL XML), validate, deduplicate.
Same code is reused later inside the Azure Function."""
import csv, re, pathlib, xml.etree.ElementTree as ET
from decimal import Decimal

TOL = Decimal("0.02")
VALID_SK_VAT_RATES = {Decimal("23"), Decimal("19"), Decimal("5"), Decimal("0")}
OWN_VAT_ID = "SK2120654321"   # TatraTech s.r.o.

def D(x):
    if x is None or x == "": return None
    return Decimal(str(x)).quantize(Decimal("0.01"))

def norm_iban(s): return re.sub(r"\s", "", s or "").upper() or None

def iban_valid(i):
    if not i or len(i) < 15: return False
    r = i[4:] + i[:4]
    return int("".join(str(int(c, 36)) for c in r)) % 97 == 1

# ---------------- normalizers ----------------
def from_ubl(path):
    ns = {"cbc": "urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2",
          "cac": "urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2"}
    r = ET.parse(path).getroot(); t = lambda p: (r.findtext(p, namespaces=ns) or "").strip()
    sup = "cac:AccountingSupplierParty/cac:Party/"
    lines = []
    for ln in r.findall("cac:InvoiceLine", ns):
        lines.append(dict(desc=ln.findtext("cac:Item/cbc:Name", namespaces=ns),
                          qty=D(ln.findtext("cbc:InvoicedQuantity", namespaces=ns)),
                          price=D(ln.findtext("cac:Price/cbc:PriceAmount", namespaces=ns)),
                          amount=D(ln.findtext("cbc:LineExtensionAmount", namespaces=ns))))
    return dict(source="peppol-ubl", vendor_name=t(sup + "cac:PartyName/cbc:Name"),
                vendor_vat_id=t(sup + "cac:PartyTaxScheme/cbc:CompanyID"),
                vendor_ico=t(sup + "cac:PartyLegalEntity/cbc:CompanyID"),
                customer_vat_id=t("cac:AccountingCustomerParty/cac:Party/cac:PartyTaxScheme/cbc:CompanyID"),
                invoice_number=t("cbc:ID"), issue_date=t("cbc:IssueDate"), due_date=t("cbc:DueDate"),
                iban=norm_iban(t("cac:PaymentMeans/cac:PayeeFinancialAccount/cbc:ID")),
                net=D(t("cac:LegalMonetaryTotal/cbc:TaxExclusiveAmount")), vat=D(t("cac:TaxTotal/cbc:TaxAmount")),
                total=D(t("cac:LegalMonetaryTotal/cbc:PayableAmount")),
                vat_rate=D(t("cac:TaxTotal/cac:TaxSubtotal/cac:TaxCategory/cbc:Percent")), lines=lines, confidence=1.0)

def from_di(res):
    ar = res["analyzeResult"]; doc = ar["documents"][0]; f = doc["fields"]; content = ar.get("content", "")
    def s(k):
        x = f.get(k) or {}; return x.get("valueString") or x.get("valueDate") or x.get("content")
    def m(k):
        x = f.get(k) or {}; return D((x.get("valueCurrency") or {}).get("amount", x.get("valueNumber")))
    iban = None
    for p in (f.get("PaymentDetails") or {}).get("valueArray", []):
        iban = iban or ((p.get("valueObject") or {}).get("IBAN") or {}).get("valueString")
    if not iban:
        mm = re.search(r"IBAN:?\s*([A-Z]{2}[\d ]{20,34})", content); iban = mm.group(1) if mm else None
    rate = None
    mm = re.search(r"DPH\s*(\d{1,2})\s*%", content)
    if mm: rate = D(mm.group(1))
    lines = []
    for it in (f.get("Items") or {}).get("valueArray", []):
        o = it.get("valueObject") or {}
        g = lambda k: o.get(k) or {}
        lines.append(dict(desc=g("Description").get("content"), qty=D(g("Quantity").get("valueNumber")),
                          price=D((g("UnitPrice").get("valueCurrency") or {}).get("amount")),
                          amount=D((g("Amount").get("valueCurrency") or {}).get("amount"))))
    # printed label "IČ DPH: SK..." is authoritative (DI's VendorTaxId sometimes returns the DIČ without 'SK')
    mm = re.search(r"IČ DPH:\s*(SK\d+)", content)
    vat_id = mm.group(1) if mm else (s("VendorTaxId") or "").replace(" ", "")
    cust_ids = re.findall(r"IČ DPH:\s*(SK\d+)", content)
    return dict(source="pdf-docintel", vendor_name=s("VendorName"), vendor_vat_id=vat_id, vendor_ico=None,
                customer_vat_id=(s("CustomerTaxId") or (cust_ids[1] if len(cust_ids) > 1 else "")).replace(" ", ""),
                invoice_number=s("InvoiceId"), issue_date=s("InvoiceDate"), due_date=s("DueDate"),
                iban=norm_iban(iban), net=m("SubTotal"), vat=m("TotalTax"), total=m("InvoiceTotal"),
                vat_rate=rate, lines=lines, confidence=round(doc.get("confidence", 0), 2))

# ---------------- master data ----------------
def load_suppliers(path):
    with open(path, encoding="utf-8") as fh: return list(csv.DictReader(fh))

def _key(name): return re.sub(r"[^a-z0-9]", "", (name or "").lower().split(" s.r.o")[0].split(" a.s")[0])

def match_supplier(inv, suppliers):
    for s in suppliers:
        if inv["vendor_vat_id"] and inv["vendor_vat_id"] == s["ic_dph"]: return s, "vat_id"
    for s in suppliers:
        if _key(inv["vendor_name"]) and _key(inv["vendor_name"]) == _key(s["supplier"]): return s, "name"
    return None, None

# ---------------- validation ----------------
def validate(inv, suppliers, seen):
    issues = []; add = lambda code, msg, sev: issues.append(dict(code=code, message=msg, severity=sev))
    sup, how = match_supplier(inv, suppliers); inv["supplier_match"] = how
    if not sup: add("UNKNOWN_SUPPLIER", "Supplier not in master data", "high")
    net, vat, tot, rate = inv["net"], inv["vat"], inv["total"], inv["vat_rate"]
    if None not in (net, vat, tot) and abs(net + vat - tot) > TOL:
        add("WRONG_TOTAL", f"Net {net} + VAT {vat} = {net+vat}, but invoice total is {tot}", "high")
    if rate is not None and rate not in VALID_SK_VAT_RATES:
        add("WRONG_VAT_RATE", f"VAT rate {rate} % is not a valid Slovak rate (23/19/5/0 %)", "high")
    elif None not in (net, vat, rate) and abs((net * rate / 100).quantize(Decimal('0.01')) - vat) > TOL:
        add("VAT_CALC_MISMATCH", f"VAT {vat} does not equal {rate} % of {net}", "medium")
    if inv["lines"] and net is not None:
        s = sum((l["amount"] or 0) for l in inv["lines"])
        bad = [l for l in inv["lines"] if None not in (l["qty"], l["price"], l["amount"]) and abs(l["qty"]*l["price"]-l["amount"]) > TOL]
        if bad or abs(s - net) > TOL:
            add("LINE_MATH_ERROR", f"Line items sum {s} / qty×price mismatch vs net {net}", "medium")
    vid = inv["vendor_vat_id"] or ""
    if not re.fullmatch(r"SK\d{10}", vid) or (sup and vid != sup["ic_dph"]):
        add("INVALID_VAT_ID", f"Supplier VAT ID '{vid}' invalid or differs from master ({sup['ic_dph'] if sup else '-'})", "medium")
    if inv["customer_vat_id"] and re.sub(r"\D", "", inv["customer_vat_id"]) != re.sub(r"\D", "", OWN_VAT_ID):  # DI may return DIČ without 'SK'
        add("WRONG_CUSTOMER", f"Invoice addressed to {inv['customer_vat_id']}, not TatraTech", "high")
    if inv["iban"]:
        if not iban_valid(inv["iban"]): add("IBAN_INVALID", "IBAN checksum invalid", "high")
        elif sup and inv["iban"] != sup["iban"]:
            add("IBAN_CHANGED", f"IBAN {inv['iban']} differs from known supplier IBAN – possible fraud, verify by phone", "critical")
    if inv["issue_date"] and inv["due_date"] and inv["due_date"] < inv["issue_date"]:
        add("DUE_BEFORE_ISSUE", f"Due date {inv['due_date']} is before issue date {inv['issue_date']}", "medium")
    key = ((sup or {}).get("ico") or inv["vendor_name"], inv["invoice_number"])
    if key in seen: add("DUPLICATE", f"Same supplier + invoice number already received ({seen[key]})", "critical")
    else: seen[key] = inv["file"]
    inv["supplier"] = sup["supplier"] if sup else inv["vendor_name"]
    inv["default_cost_center"] = sup["default_cost_center"] if sup else None
    inv["default_account"] = sup["default_account"] if sup else None
    return issues
