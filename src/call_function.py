"""Test the deployed Azure Function on 3 invoices: clean PDF, PDF with changed IBAN, Peppol XML with wrong total."""
import sys, json, base64, os, pathlib, urllib.request
sys.path.insert(0, str(pathlib.Path(__file__).parent))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "azure_function"))  # invoice_engine lives here
try: sys.stdout.reconfigure(encoding="utf-8")
except Exception: pass
from azure_clients import ROOT  # loads .env
url = os.environ["FUNC_URL"]
for f in ["data/incoming/pdf/INV-001_ElektroMat.pdf", "data/incoming/pdf/INV-013_Logistika_Váh.pdf", "data/incoming/xml/INV-004_KancelPlus.xml"]:
    p = ROOT / f
    body = json.dumps({"fileName": p.name, "contentBase64": base64.b64encode(p.read_bytes()).decode()}).encode()
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=120) as r: o = json.loads(r.read())
        print(f"{p.name:35} {o['totalAmount']:>9}  {o['status']:18} {o['issuesText']:15} {o['costCenter']}/{o['account']}  -> {o['approver']}")
    except urllib.error.HTTPError as e:
        print(p.name, "HTTP", e.code, e.read()[:300].decode("utf-8", "ignore"))
