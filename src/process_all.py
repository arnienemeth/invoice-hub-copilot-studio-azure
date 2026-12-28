"""Process all incoming invoices: extract -> validate -> AI categorize -> results + accuracy report.
Usage: python src/process_all.py            (calls Azure; PDF results cached in cache/)
       python src/process_all.py --offline  (only XML + already cached PDFs, no AI)"""
import sys, csv, json, time, pathlib, datetime
sys.path.insert(0, str(pathlib.Path(__file__).parent))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "azure_function"))  # invoice_engine lives here
try: sys.stdout.reconfigure(encoding="utf-8")
except Exception: pass
from invoice_engine import from_ubl, from_di, validate, load_suppliers
ROOT = pathlib.Path(__file__).resolve().parent.parent
OFFLINE = "--offline" in sys.argv
if not OFFLINE:
    from azure_clients import analyze_invoice, chat_json

suppliers = load_suppliers(ROOT / "data/master/suppliers.csv")
files = sorted([*ROOT.glob("data/incoming/pdf/*.pdf"), *ROOT.glob("data/incoming/scan/*.pdf"), *ROOT.glob("data/incoming/xml/*.xml")],
               key=lambda p: p.name)
invoices, seen = [], {}
for p in files:
    if p.suffix == ".xml": inv = from_ubl(p)
    else:
        c = ROOT / "cache" / (p.stem + ".di.json")
        if OFFLINE and not c.exists(): continue
        inv = from_di(json.loads(c.read_text(encoding="utf-8")) if OFFLINE else analyze_invoice(p))
    inv["file"] = p.name
    inv["issues"] = validate(inv, suppliers, seen)
    invoices.append(inv)
    print(f"{p.name:45} {str(inv['total']):>10}  {','.join(i['code'] for i in inv['issues']) or 'OK'}")

# ---- AI categorization (batches of 10 -> few calls, stays under 10 req/min) ----
SYSTEM = ("You classify supplier invoices of TatraTech s.r.o. (Slovak machining manufacturer). "
          "Cost centers: VYR=Production, IT=IT, OBCH=Sales (travel, customer meetings, company cars), ADM=Administration (office, cleaning, accounting, security). "
          "Accounts (Slovak chart): 501 material/consumables, 502 energy, 511 repairs & maintenance, 512 travel/accommodation, "
          "513 representation/catering, 518 other services (cloud, telecom, logistics, cleaning, accounting, security, software licences). "
          "The cost center is the DEPARTMENT THAT CONSUMES the service, independent of the account: telecom, internet, cloud, hosting and software licences -> IT; "
          "freight of goods, machine repairs, production material and energy -> VYR; travel, hotels, client catering, company car service -> OBCH; "
          "office supplies, cleaning, accounting, security guards -> ADM. "
          'Return JSON {"results":[{"id":..,"cost_center":..,"account":..,"confidence":0-1,"reason":"<=12 words English"}]}')
if not OFFLINE:
    for b in range(0, len(invoices), 10):
        batch = invoices[b:b+10]
        payload = [{"id": i["file"], "supplier": i["supplier"], "items": [l["desc"] for l in i["lines"]][:5]} for i in batch]
        out, usage = chat_json(SYSTEM, json.dumps(payload, ensure_ascii=False), max_tokens=1500)
        byid = {r["id"]: r for r in out.get("results", [])}
        for i in batch:
            i["ai"] = byid.get(i["file"], {})
            # Hybrid rule: known supplier -> master default (learned from approved history); AI is the cross-check
            # and the only source for new suppliers. Disagreement is flagged for the approver.
            i["final_cost_center"] = i.get("default_cost_center") or i["ai"].get("cost_center")
            i["final_account"] = i.get("default_account") or str(i["ai"].get("account"))
            if i.get("default_cost_center") and i["ai"].get("cost_center") != i["default_cost_center"]:
                i["category_note"] = f"AI suggests {i['ai'].get('cost_center')} instead of {i['default_cost_center']}"
        print(f"AI batch {b//10+1}: {usage.get('total_tokens')} tokens"); time.sleep(7)

# ---- accuracy vs expected ----
exp = {r["file"]: r for r in csv.DictReader(open(ROOT / "data/expected/expected_incoming.csv", encoding="utf-8"))}
tp = fp = fn = 0; field_ok = field_n = cc_ok = acc_ok = ai_n = fin_ok = 0; rows = []
IGN = {"VAT_CALC_MISMATCH"}  # secondary signal
for i in invoices:
    e = exp[i["file"]]; want = set() if e["expected_issues"] == "OK" else set(e["expected_issues"].split(";"))
    got = {x["code"] for x in i["issues"]} - IGN
    tp += len(want & got); fp += len(got - want); fn += len(want - got)
    for k, ek in [("invoice_number", "invoice_number"), ("issue_date", "issue_date"), ("due_date", "due_date"), ("net", "net"), ("vat", "vat"), ("total", "stated_total")]:
        field_n += 1; field_ok += str(i[k]) == e[ek] or (i[k] is not None and e[ek] and float(i[k]) == float(e[ek]))
    ai = i.get("ai", {})
    if ai:
        ai_n += 1; cc_ok += ai.get("cost_center") == e["expected_cost_center"]; acc_ok += str(ai.get("account")) == e["expected_account"]
        fin_ok += i.get("final_cost_center") == e["expected_cost_center"] and i.get("final_account") == e["expected_account"]
    rows.append([i["file"], i["source"], i["confidence"], i["supplier"], i["invoice_number"], i["issue_date"], i["due_date"], i["net"], i["vat_rate"], i["vat"], i["total"], i["iban"],
                 ai.get("cost_center", ""), ai.get("account", ""), ai.get("confidence", ""), ai.get("reason", ""), i.get("final_cost_center", ""), i.get("final_account", ""),
                 ";".join(x["code"] for x in i["issues"]) or "OK", max([{"critical":3,"high":2,"medium":1}[x["severity"]] for x in i["issues"]] or [0]),
                 " | ".join(x["message"] for x in i["issues"]), e["expected_issues"], "yes" if want == got else "NO"])
(ROOT / "results").mkdir(exist_ok=True)
with open(ROOT / "results/invoice_results.csv", "w", newline="", encoding="utf-8-sig") as fh:
    w = csv.writer(fh); w.writerow(["file","source","extraction_confidence","supplier","invoice_number","issue_date","due_date","net","vat_rate","vat","total","iban",
        "ai_cost_center","ai_account","ai_confidence","ai_reason","final_cost_center","final_account","issues","risk_level_0_3","issue_details","expected_issues","issues_match"]); w.writerows(rows)
json.dump(invoices, open(ROOT / "results/invoices.json", "w", encoding="utf-8"), ensure_ascii=False, default=str, indent=1)
prec = tp / (tp + fp) if tp + fp else 0; rec = tp / (tp + fn) if tp + fn else 0
rep = f"""# Invoice Hub – accuracy report ({datetime.date.today()})
Invoices processed: {len(invoices)} (PDF/scan: {sum(i['source']=='pdf-docintel' for i in invoices)}, Peppol XML: {sum(i['source']=='peppol-ubl' for i in invoices)})
Field extraction accuracy: {field_ok}/{field_n} = {field_ok/field_n:.1%}
Issue detection: precision {prec:.1%}, recall {rec:.1%} (TP {tp}, FP {fp}, FN {fn})
AI only (no master data): cost center {cc_ok}/{ai_n}, account {acc_ok}/{ai_n}
Final categorization (master default + AI cross-check): {fin_ok}/{ai_n}
Mismatches: {', '.join(r[0] for r in rows if r[-1]=='NO') or 'none'}
"""
(ROOT / "results/accuracy_report.md").write_text(rep, encoding="utf-8"); print("\n" + rep)
