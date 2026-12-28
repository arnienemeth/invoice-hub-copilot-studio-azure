"""Invoice Hub – Azure Function (Python v2 model).
POST /api/process-invoice?fileName=X.pdf  body = raw file (application/octet-stream)
   or JSON {"fileName": "...pdf|.xml", "contentBase64": "..."}
Returns normalized invoice + validation findings + AI cost-center/account + status + approver.
Duplicate detection against already stored invoices is done in Power Automate (Dataverse lookup)."""
import base64, csv, io, json, os, pathlib, time, urllib.request, urllib.error, logging
import azure.functions as func
import invoice_engine as eng

app = func.FunctionApp(http_auth_level=func.AuthLevel.FUNCTION)
HERE = pathlib.Path(__file__).parent
SUPPLIERS = eng.load_suppliers(HERE / "master/suppliers.csv")
COST_CENTERS = {r["code"]: r for r in csv.DictReader(open(HERE / "master/cost_centers.csv", encoding="utf-8"))}
SEV = {"critical": 3, "high": 2, "medium": 1}

def _req(url, data=None, headers=None, method=None, retries=5):
    for a in range(retries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=headers or {}, method=method), timeout=60) as r:
                return dict(r.headers), r.read()
        except urllib.error.HTTPError as e:
            if e.code == 429 and a < retries - 1:
                time.sleep(int(e.headers.get("Retry-After") or 10) + 1); continue
            raise RuntimeError(f"HTTP {e.code}: {e.read()[:300].decode('utf-8', 'ignore')}")

def analyze_pdf(pdf: bytes):
    ep = os.environ["DI_ENDPOINT"].rstrip("/"); key = os.environ["DI_KEY"]
    hdr, _ = _req(f"{ep}/documentintelligence/documentModels/prebuilt-invoice:analyze?api-version=2024-11-30",
                  json.dumps({"base64Source": base64.b64encode(pdf).decode()}).encode(),
                  {"Ocp-Apim-Subscription-Key": key, "Content-Type": "application/json"}, "POST")
    op = hdr.get("Operation-Location") or hdr.get("operation-location")
    for _ in range(40):
        time.sleep(2)
        _, raw = _req(op, headers={"Ocp-Apim-Subscription-Key": key}); res = json.loads(raw)
        if res.get("status") == "succeeded": return res
        if res.get("status") == "failed": raise RuntimeError("Document Intelligence failed")
    raise TimeoutError("Document Intelligence timeout")

SYSTEM = ("You classify supplier invoices of TatraTech s.r.o. (Slovak machining manufacturer). "
          "Cost centers: VYR=Production, IT=IT, OBCH=Sales, ADM=Administration. Accounts: 501 material, 502 energy, "
          "511 repairs & maintenance, 512 travel/accommodation, 513 representation/catering, 518 other services. "
          "The cost center is the DEPARTMENT THAT CONSUMES the service: telecom, internet, cloud, hosting, software licences -> IT; "
          "freight of goods, machine repairs, production material and energy -> VYR; travel, hotels, client catering, company car service -> OBCH; "
          "office supplies, cleaning, accounting, security guards -> ADM. "
          'Return JSON {"cost_center":..,"account":..,"confidence":0-1,"reason":"<=12 words English"}')

def categorize(inv):
    ep = os.environ["AOAI_ENDPOINT"].rstrip("/")
    url = f"{ep}/openai/deployments/{os.environ.get('AOAI_DEPLOYMENT','invoice-mini')}/chat/completions?api-version={os.environ.get('AOAI_API_VERSION','2024-12-01-preview')}"
    body = {"messages": [{"role": "system", "content": SYSTEM},
                         {"role": "user", "content": json.dumps({"supplier": inv["supplier"], "items": [l["desc"] for l in inv["lines"]][:5]}, ensure_ascii=False)}],
            "temperature": 0, "max_tokens": 200, "response_format": {"type": "json_object"}}
    _, raw = _req(url, json.dumps(body).encode(), {"api-key": os.environ["AOAI_KEY"], "Content-Type": "application/json"}, "POST")
    return json.loads(json.loads(raw)["choices"][0]["message"]["content"])

@app.route(route="process-invoice", methods=["POST"])
def process_invoice(req: func.HttpRequest) -> func.HttpResponse:
    try:
        ctype = (req.headers.get("Content-Type") or "").lower()
        if "json" in ctype:
            # JSON mode: {"fileName": "...", "contentBase64": "<base64>" | {"$content": "<base64>"}}
            b = req.get_json(); name = str(b.get("fileName", "invoice")).strip(); c = b["contentBase64"]
            if isinstance(c, str) and c.lstrip().startswith("{"): c = json.loads(c)
            if isinstance(c, dict): c = c.get("$content", "")
            data = base64.b64decode(c)
        else:
            # Binary mode (simplest from Power Automate): body = raw file, ?fileName=INV-001.pdf
            name = str(req.params.get("fileName") or req.headers.get("x-file-name") or "invoice").strip()
            data = req.get_body()
        if not data: return func.HttpResponse(json.dumps({"error": "Empty file"}), status_code=400, mimetype="application/json")
        if name.lower().endswith(".xml"): inv = eng.from_ubl(io.BytesIO(data))
        elif name.lower().endswith(".pdf"): inv = eng.from_di(analyze_pdf(data))
        else: return func.HttpResponse(json.dumps({"error": "Only .pdf and .xml are supported"}), status_code=400, mimetype="application/json")
        inv["file"] = name
        issues = eng.validate(inv, SUPPLIERS, {})
        try: ai = categorize(inv)
        except Exception as e: logging.warning("AI categorization failed: %s", e); ai = {}
        cc = inv.get("default_cost_center") or ai.get("cost_center")
        acc = inv.get("default_account") or str(ai.get("account") or "")
        lvl = max([SEV[x["severity"]] for x in issues] or [0])
        c = COST_CENTERS.get(cc or "", {}); total = float(inv["total"] or 0)
        approver = c.get("approver", "") if total <= float(c.get("approval_limit_eur") or 0) else "Jana Baláková (finančná manažérka) – over limit"
        note = f"AI suggests {ai.get('cost_center')} instead of {cc}" if inv.get("default_cost_center") and ai.get("cost_center") not in (None, cc) else ""
        out = {"fileName": name, "source": inv["source"], "extractionConfidence": inv["confidence"],
               "supplier": inv["supplier"], "supplierKnown": inv.get("supplier_match") is not None,
               "invoiceNumber": inv["invoice_number"], "issueDate": inv["issue_date"], "dueDate": inv["due_date"],
               "netAmount": float(inv["net"] or 0), "vatRate": float(inv["vat_rate"] or 0), "vatAmount": float(inv["vat"] or 0),
               "totalAmount": total, "iban": inv["iban"] or "",
               "costCenter": cc or "", "account": acc, "aiConfidence": ai.get("confidence", 0), "aiReason": ai.get("reason", ""),
               "categoryNote": note, "issuesText": ";".join(x["code"] for x in issues) or "OK", "riskLevel": lvl,
               "status": "Blocked" if lvl == 3 else "Needs Review" if lvl else "Ready for Approval",
               "approver": approver, "findings": issues,
               "invoiceName": f"{inv['supplier']} – {inv['invoice_number']}"}
        return func.HttpResponse(json.dumps(out, ensure_ascii=False, default=str), mimetype="application/json")
    except Exception as e:
        logging.exception("process-invoice failed")
        return func.HttpResponse(json.dumps({"error": str(e)}), status_code=500, mimetype="application/json")

import ar_engine

@app.route(route="ar-daily", methods=["POST"])
def ar_daily(req: func.HttpRequest) -> func.HttpResponse:
    """POST /api/ar-daily  body: {"invoices": [Issued Invoice rows], "customers": [Customer rows], "bank": [Bank Transaction rows]}
    (rows exactly as returned by Dataverse 'List rows'). Returns customer risk scores, reminders to send, bank matches, summary."""
    try:
        payload = req.get_json()
        logging.info("ar-daily: %s invoices, %s customers, %s bank rows; invoice keys: %s", len(payload.get("invoices", [])),
                     len(payload.get("customers", [])), len(payload.get("bank", [])),
                     [k for k in (payload.get("invoices") or [{}])[0] if "@" not in k])
        out = ar_engine.run(payload, lang=os.environ.get("REMINDER_LANG", "en"))
        return func.HttpResponse(json.dumps(out, ensure_ascii=False, default=str), mimetype="application/json")
    except Exception as e:
        logging.exception("ar-daily failed")
        return func.HttpResponse(json.dumps({"error": str(e)}), status_code=500, mimetype="application/json")
