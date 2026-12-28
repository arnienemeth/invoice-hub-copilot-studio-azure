import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent))
from azure_clients import analyze_invoice, chat_json, ROOT
pdf = ROOT / "data/incoming/pdf/INV-001_ElektroMat.pdf"
res = analyze_invoice(pdf)
doc = res["analyzeResult"]["documents"][0]; f = doc["fields"]
def v(k):
    x = f.get(k, {}); return x.get("valueString") or x.get("valueDate") or (x.get("valueCurrency") or {}).get("amount") or x.get("content")
print("DI OK | pages:", len(res["analyzeResult"]["pages"]), "| confidence:", round(doc.get("confidence", 0), 2))
for k in ["VendorName","VendorTaxId","InvoiceId","InvoiceDate","DueDate","SubTotal","TotalTax","InvoiceTotal"]:
    print(f"  {k:13}", v(k))
items = [i["valueObject"].get("Description", {}).get("content") for i in f.get("Items", {}).get("valueArray", [])]
out, usage = chat_json(
    "Classify a supplier invoice for TatraTech s.r.o. Cost centers: VYR=Vyroba, IT, OBCH=Obchod, ADM=Administrativa. "
    "Accounts: 501 material, 502 energy, 511 repairs, 512 travel, 513 representation, 518 other services. "
    'Return JSON {"cost_center":..,"account":..,"confidence":0-1,"reason":"short, English"}',
    f"Vendor: {v('VendorName')}; items: {items}")
print("AOAI OK |", out, "| tokens:", usage.get("total_tokens"))
