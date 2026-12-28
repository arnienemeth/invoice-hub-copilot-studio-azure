"""Receivables engine: customer payment-risk score, dunning (3 levels), bank statement matching.
Input rows come straight from Dataverse 'List rows' (logical names with publisher prefix) - keys are resolved by suffix."""
import datetime as dt, re
from collections import defaultdict

def _k(row, *names, exclude=()):
    """Find a Dataverse column by suffix of its logical name (prefix like cr2a8_ varies); skips OData annotations and *_base."""
    for n in names:
        for k in row:
            kl = k.lower()
            if "@" in kl or kl.startswith("_") or kl.endswith("_base"): continue
            if kl.endswith(n) and not any(kl.endswith(x) for x in exclude):
                return row[k]
    return None

def _d(v):
    """Dataverse 'user local' dates arrive as local midnight in UTC (2026-11-15T23:00:00Z = 16 Nov in Bratislava).
    +3 h brings 22:00Z/23:00Z to the right day and leaves 00:00Z and plain dates unchanged."""
    if not v: return None
    v = str(v)
    try:
        if "T" in v: return (dt.datetime.fromisoformat(v[:19]) + dt.timedelta(hours=3)).date()
        return dt.date.fromisoformat(v[:10])
    except ValueError: return None

def _f(v):
    try: return float(v)
    except (TypeError, ValueError): return 0.0

def norm_invoice(r):
    return dict(id=_k(r, "issuedinvoiceid"), number=_k(r, "invoicenumber"), customer=_k(r, "customer", exclude=("customeremail",)),
                email=_k(r, "customeremail", "email"), issue=_d(_k(r, "issuedate")), due=_d(_k(r, "duedate")),
                amount=_f(_k(r, "_amounteur", "_amount", "_invoiceamount", exclude=("paidamounteur", "paidamount"))),
                paid_date=_d(_k(r, "paiddate", "paymentdate", "datepaid", "paidon")), days_late_col=_k(r, "dayslate"),
                paid_amount=_f(_k(r, "paidamounteur", "paidamount")), reminder_level=int(_f(_k(r, "reminderlevel"))))

def _finish(i):
    """paid = has a payment date OR fully paid amount; days late from dates, else from the Days Late column."""
    i["paid"] = bool(i["paid_date"]) or (i["amount"] > 0 and i["paid_amount"] >= i["amount"] - 0.01)
    if i["paid"]:
        i["late"] = (i["paid_date"] - i["due"]).days if (i["paid_date"] and i["due"]) else int(_f(i["days_late_col"]))
    return i

def customer_risk(invoices, today):
    by = defaultdict(list)
    for i in invoices: by[i["customer"]].append(i)
    out = {}
    for c, inv in by.items():
        paid = sorted([i for i in inv if i["paid"] and i["due"]], key=lambda i: i["due"])
        late = [i["late"] for i in paid]
        open_ = [i for i in inv if not i["paid"]]
        overdue = [i for i in open_ if i["due"] and i["due"] < today]
        open_amt = sum(i["amount"] - i["paid_amount"] for i in open_)
        over_amt = sum(i["amount"] - i["paid_amount"] for i in overdue)
        max_over = max([(today - i["due"]).days for i in overdue] or [0])
        if len(paid) < 3:
            out[c] = dict(score=None, level="New", avg_days_late=None, open_amount=round(open_amt, 2), overdue_amount=round(over_amt, 2),
                          reason=f"Limited history ({len(paid)} paid invoices) - monitor first payments"); continue
        avg = sum(max(0, d) for d in late) / len(late)
        share_late = sum(d > 7 for d in late) / len(late)
        recent = [max(0, d) for d in late[-4:]]; older = [max(0, d) for d in late[:-4]] or recent
        trend = sum(recent) / len(recent) - sum(older) / len(older)
        score = 1.6 * avg + 30 * share_late + max(0, trend) * 1.5 + min(20, max_over / 2)
        score = int(max(0, min(100, round(score))))
        level = "High" if score >= 50 else "Medium" if score >= 25 else "Low"
        why = [f"avg {avg:.0f} days late", f"{share_late:.0%} paid >7 days late"]
        if trend > 5: why.append(f"getting worse (+{trend:.0f} days recently)")
        if overdue: why.append(f"{len(overdue)} overdue now, max {max_over} days")
        out[c] = dict(score=score, level=level, avg_days_late=round(avg, 1), open_amount=round(open_amt, 2),
                      overdue_amount=round(over_amt, 2), reason="; ".join(why))
    return out

TEMPL = {
 "en": {1: ("Friendly reminder: invoice {n} ({amt} EUR) is {d} days past due",
            "Dear {c},\n\nthis is a friendly reminder that invoice {n} for {amt} EUR was due on {due}. If you have already paid, please ignore this message.\n\nBest regards,\nTatraTech s.r.o. - Accounts receivable"),
        2: ("Payment reminder: invoice {n} is {d} days overdue",
            "Dear {c},\n\naccording to our records, invoice {n} for {amt} EUR (due {due}) is still unpaid, now {d} days after the due date. Please settle the amount within 7 days to IBAN SK62 1100 0000 0029 3455 6781 (VS {vs}).\n\nKind regards,\nTatraTech s.r.o."),
        3: ("FINAL NOTICE: invoice {n} - {d} days overdue",
            "Dear {c},\n\ndespite previous reminders, invoice {n} for {amt} EUR (due {due}) remains unpaid ({d} days overdue). Unless payment is received within 5 business days, we will charge statutory late-payment interest and the flat EUR 40 recovery compensation under the Slovak Commercial Code (sections 369 and 369c) and consider further steps.\n\nTatraTech s.r.o.")},
 "sk": {1: ("Priateľská pripomienka: faktúra {n} ({amt} EUR) je {d} dní po splatnosti",
            "Dobrý deň,\n\ndovoľujeme si pripomenúť, že faktúra {n} na sumu {amt} EUR bola splatná {due}. Ak ste ju už uhradili, považujte túto správu za bezpredmetnú.\n\nS pozdravom\nTatraTech s.r.o."),
        2: ("Upomienka: faktúra {n} je {d} dní po splatnosti",
            "Dobrý deň,\n\nfaktúra {n} na sumu {amt} EUR (splatná {due}) je stále neuhradená, {d} dní po splatnosti. Prosíme o úhradu do 7 dní na IBAN SK62 1100 0000 0029 3455 6781 (VS {vs}).\n\nS pozdravom\nTatraTech s.r.o."),
        3: ("POSLEDNÁ VÝZVA: faktúra {n} - {d} dní po splatnosti",
            "Dobrý deň,\n\nnapriek predchádzajúcim upomienkam faktúra {n} na sumu {amt} EUR (splatná {due}) zostáva neuhradená ({d} dní po splatnosti). Ak úhradu neprijmeme do 5 pracovných dní, uplatníme úrok z omeškania a paušálnu náhradu 40 EUR podľa § 369 a § 369c Obchodného zákonníka.\n\nTatraTech s.r.o.")}}

def reminders(invoices, risk, today, lang="en"):
    out = []
    for i in invoices:
        if i["paid"] or not i["due"] or i["due"] >= today: continue
        d = (today - i["due"]).days
        lvl = 1 if d <= 14 else 2 if d <= 30 else 3
        if lvl <= i["reminder_level"]: continue      # already sent this level
        subj, body = TEMPL.get(lang, TEMPL["en"])[lvl]
        f = dict(n=i["number"], amt=f"{i['amount'] - i['paid_amount']:.2f}", d=d, due=i["due"].strftime("%d.%m.%Y"), c=i["customer"],
                 vs=re.sub(r"\D", "", i["number"] or "")[-10:])
        out.append(dict(invoiceId=i["id"], invoiceNumber=i["number"], customer=i["customer"], customerEmail=i["email"],
                        daysOverdue=d, level=lvl, amountDue=round(i["amount"] - i["paid_amount"], 2),
                        customerRisk=(risk.get(i["customer"]) or {}).get("level"), subject=subj.format(**f), body=body.format(**f)))
    return sorted(out, key=lambda r: (-r["level"], -r["daysOverdue"]))

def match_bank(bank_rows, invoices):
    open_by_vs = {re.sub(r"\D", "", i["number"] or "")[-8:]: i for i in invoices if not i["paid"]}
    out = []
    for r in bank_rows:
        if _k(r, "matchresult"):          # processed in an earlier run -> never count a payment twice
            continue
        vs = re.sub(r"\D", "", str(_k(r, "variablesymbol") or ""))[-8:]
        amt = _f(_k(r, "amounteur", "amount")); tid = _k(r, "banktransactionid")
        inv = open_by_vs.get(vs) if vs else None
        if not inv:
            out.append(dict(transactionId=tid, status="Unmatched", invoiceNumber=None, invoiceId=None, note="No open invoice with this variable symbol - check manually")); continue
        due = round(inv["amount"] - inv["paid_amount"], 2)
        st = "Matched" if abs(amt - due) < 0.01 else "Partial" if amt < due else "Overpaid"
        out.append(dict(transactionId=tid, status=st, invoiceNumber=inv["number"], invoiceId=inv["id"], amount=amt, amountDue=due,
                        bookingDate=str(_d(_k(r, "bookingdate")) or ""),
                        remaining=round(max(0, due - amt), 2), note=f"{st}: paid {amt:.2f} of {due:.2f} EUR"))
    return out

PAID, OPEN, OVERDUE = 0, 693420001, 693420002   # Payment Status choice values in Dataverse

def apply_payments(inv, bank, today):
    """Apply today's bank matches to the invoices BEFORE dunning, so nobody gets a reminder for an invoice just paid."""
    by_id = {i["id"]: i for i in inv}; updates = []
    for b in bank:
        i = by_id.get(b.get("invoiceId"))
        if not i or b["status"] == "Unmatched": continue
        i["paid_amount"] = round(i["paid_amount"] + b["amount"], 2)
        full = i["paid_amount"] >= i["amount"] - 0.01
        pdate = dt.date.fromisoformat(b["bookingDate"]) if b.get("bookingDate") else today
        if full:
            i["paid"] = True; i["paid_date"] = pdate; i["late"] = (pdate - i["due"]).days if i["due"] else 0
        updates.append(dict(invoiceId=i["id"], invoiceNumber=i["number"], paidAmount=i["paid_amount"],
                            paidDate=str(pdate) if full else None,
                            paymentStatus=PAID if full else (OVERDUE if i["due"] and i["due"] < today else OPEN),
                            daysLate=i["late"] if full else max(0, (today - i["due"]).days) if i["due"] else 0))
    return updates

def run(payload, today=None, lang="en"):
    today = today or dt.date.today()
    inv = [_finish(norm_invoice(r)) for r in payload.get("invoices", [])]
    bank = match_bank(payload.get("bank", []), inv)
    invoice_updates = apply_payments(inv, bank, today)
    risk = customer_risk(inv, today)
    cust_ids = {}
    for c in payload.get("customers", []):
        cust_ids[_k(c, "customername", "name")] = _k(c, "customerid")
    customers = [dict(customerId=cust_ids.get(c), customer=c, **v) for c, v in sorted(risk.items(), key=lambda x: -(x[1]["score"] or 0))]
    rem = reminders(inv, risk, today, lang)
    overdue = [i for i in inv if not i["paid"] and i["due"] and i["due"] < today]
    summary = (f"AR check {today}: {len(overdue)} overdue invoices, {sum(i['amount']-i['paid_amount'] for i in overdue):,.2f} EUR overdue; "
               f"{len(rem)} reminders to send; high-risk customers: {', '.join(c['customer'] for c in customers if c['level']=='High') or 'none'}; "
               f"bank: {sum(b['status']=='Matched' for b in bank)} matched, {sum(b['status']=='Partial' for b in bank)} partial, {sum(b['status']=='Unmatched' for b in bank)} unmatched"
               f"{' (no new bank transactions)' if not bank else ''}.")
    return dict(date=str(today), summary=summary, customers=customers, reminders=rem, bankMatches=bank, invoiceUpdates=invoice_updates)
