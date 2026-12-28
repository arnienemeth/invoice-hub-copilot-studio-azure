"""Build clean CSVs for Dataverse import (Power Apps -> Tables -> Create with data from file)."""
import csv, json, pathlib, datetime
ROOT = pathlib.Path(__file__).resolve().parent.parent; OUT = ROOT / "dataverse_import"; OUT.mkdir(exist_ok=True)
TODAY = datetime.date(2026, 12, 22)
def rd(p): return list(csv.DictReader(open(ROOT / p, encoding="utf-8")))
def wr(name, header, rows):
    with open(OUT / name, "w", newline="", encoding="utf-8-sig") as f: w = csv.writer(f); w.writerow(header); w.writerows(rows)
    print(f"{name:32} {len(rows):4} rows")
wr("01_Cost_Centers.csv", ["Cost Center Name", "Code", "Approver", "Approval Limit EUR"],
   [[r["name"], r["code"], r["approver"], r["approval_limit_eur"]] for r in rd("data/master/cost_centers.csv")])
cc = {r["code"]: r for r in rd("data/master/cost_centers.csv")}
wr("02_Suppliers.csv", ["Supplier Name", "ICO", "DIC", "VAT ID", "IBAN", "Default Cost Center", "Default Account", "Payment Terms Days", "Address"],
   [[r["supplier"], r["ico"], r["dic"], r["ic_dph"], r["iban"], r["default_cost_center"], r["default_account"], r["payment_terms_days"], r["address"]] for r in rd("data/master/suppliers.csv")])
wr("03_Customers.csv", ["Customer Name", "ICO", "VAT ID", "Email", "Payment Terms Days"],
   [[r["customer"], r["ico"], r["ic_dph"], r["email"], r["payment_terms_days"]] for r in rd("data/master/customers.csv")])
inv = json.load(open(ROOT / "results/invoices.json", encoding="utf-8"))
SEV = {"critical": 3, "high": 2, "medium": 1}; rows = []; finds = []
for i in inv:
    lvl = max([SEV[x["severity"]] for x in i["issues"]] or [0]); c = cc.get(i.get("final_cost_center") or "", {})
    total = float(i["total"] or 0)
    status = "Blocked" if lvl == 3 else "Needs Review" if lvl else "Ready for Approval"
    approver = c.get("approver", "") if total <= float(c.get("approval_limit_eur") or 0) else "Jana Baláková (finančná manažérka) – over limit"
    name = f"{i['supplier']} – {i['invoice_number']}"
    rows.append([name, i["supplier"], i["invoice_number"], i["issue_date"], i["due_date"], i["net"], i["vat_rate"], i["vat"], i["total"], i["iban"],
                 i.get("final_cost_center", ""), i.get("final_account", ""), (i.get("ai") or {}).get("confidence", ""), (i.get("ai") or {}).get("reason", ""),
                 i.get("category_note", ""), ";".join(x["code"] for x in i["issues"]) or "OK", lvl, status, approver, i["source"], i["confidence"], i["file"]])
    for x in i["issues"]:
        finds.append([f"{x['code']} – {i['invoice_number']}", name, x["code"], x["severity"], x["message"], "Open"])
wr("04_Incoming_Invoices.csv", ["Invoice Name", "Supplier", "Invoice Number", "Issue Date", "Due Date", "Net Amount", "VAT Rate", "VAT Amount", "Total Amount", "IBAN",
   "Cost Center", "Account", "AI Confidence", "AI Reason", "Category Note", "Issues", "Risk Level", "Status", "Approver", "Source", "Extraction Confidence", "File Name"], rows)
wr("05_Invoice_Findings.csv", ["Finding Name", "Invoice", "Code", "Severity", "Message", "Finding Status"], finds)
ar = []
for r in rd("data/receivables/issued_invoices_2026.csv"):
    due = datetime.date.fromisoformat(r["due_date"])
    if r["paid_date"]:
        late = (datetime.date.fromisoformat(r["paid_date"]) - due).days; st = "Paid"
    else:
        late = (TODAY - due).days; st = "Overdue" if late > 0 else "Open"
    ar.append([r["invoice_number"], r["customer"], r["customer_email"], r["issue_date"], r["due_date"], r["amount_eur"], r["paid_date"], r["paid_amount_eur"], st, late])
wr("06_Issued_Invoices.csv", ["Invoice Number", "Customer", "Customer Email", "Issue Date", "Due Date", "Amount EUR", "Paid Date", "Paid Amount EUR", "Payment Status", "Days Late"], ar)
wr("07_Bank_Transactions.csv", ["Transaction Name", "Booking Date", "Amount EUR", "Counterparty", "Counterparty IBAN", "Variable Symbol", "Message", "Match Status"],
   [[f"{r['booking_date']} {r['counterparty']} {r['amount_eur']}", r["booking_date"], r["amount_eur"], r["counterparty"], r["counterparty_iban"], r["variable_symbol"], r["message"], "Unmatched"]
    for r in rd("data/bank/bank_statement_2026-12.csv")])
