"""Receivables engine: overdue totals, reminders, bank matching, date handling. No Azure needed."""
import csv, datetime as dt, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "azure_function"))
import ar_engine

TODAY = dt.date(2026, 12, 25)


def rows(path):
    return list(csv.DictReader(open(ROOT / path, encoding="utf-8")))


def payload():
    """Shape the CSV rows like a Dataverse 'List rows' response."""
    inv = [{"cr2a8_issuedinvoiceid": r["invoice_number"], "cr2a8_invoicenumber": r["invoice_number"], "cr2a8_customer": r["customer"],
            "cr2a8_customeremail": r["customer_email"], "cr2a8_issuedate": r["issue_date"], "cr2a8_duedate": r["due_date"],
            "cr2a8_invoiceamount": r["amount_eur"], "cr2a8_paymentdate": r["paid_date"] or None,
            "cr2a8_paidamount": r["paid_amount_eur"] or None} for r in rows("data/receivables/issued_invoices_2026.csv")]
    bank = [{"cr2a8_banktransactionid": str(n), "cr2a8_bookingdate": r["booking_date"], "cr2a8_transactionamount": r["amount_eur"],
             "cr2a8_variablesymbol": r["variable_symbol"]} for n, r in enumerate(rows("data/bank/bank_statement_2026-12.csv"))]
    return {"invoices": inv, "bank": bank, "customers": []}


def test_daily_check_matches_the_live_run():
    out = ar_engine.run(payload(), today=TODAY)
    assert "8 overdue invoices, 33,409.10 EUR overdue" in out["summary"]
    assert len(out["reminders"]) == 8
    assert sum(c["level"] == "High" for c in out["customers"]) == 4
    assert [sum(b["status"] == s for b in out["bankMatches"]) for s in ("Matched", "Partial", "Unmatched")] == [4, 2, 1]


def test_reminder_is_not_repeated_for_the_same_level():
    p = payload()
    level = {r["invoiceId"]: r["level"] for r in ar_engine.run(p, today=TODAY)["reminders"]}
    for r in p["invoices"]:
        r["cr2a8_reminderlevel"] = level.get(r["cr2a8_issuedinvoiceid"], 0)
    assert ar_engine.run(p, today=TODAY)["reminders"] == []


def test_paid_today_gets_no_reminder():
    p = {"customers": [], "invoices": [{"cr2a8_issuedinvoiceid": "1", "cr2a8_invoicenumber": "FV20269999", "cr2a8_customer": "A",
         "cr2a8_duedate": "2026-12-01", "cr2a8_invoiceamount": 100}],
         "bank": [{"cr2a8_banktransactionid": "t", "cr2a8_bookingdate": "2026-12-24", "cr2a8_transactionamount": 100, "cr2a8_variablesymbol": "20269999"}]}
    out = ar_engine.run(p, today=TODAY)
    assert out["reminders"] == [] and out["invoiceUpdates"][0]["paymentStatus"] == ar_engine.PAID


def test_processed_bank_transaction_is_not_counted_twice():
    p = payload()
    for r in p["bank"]:
        r["cr2a8_matchresult"] = "Matched"
    assert ar_engine.run(p, today=TODAY)["bankMatches"] == []


def test_dataverse_local_midnight_is_read_as_the_right_day():
    assert ar_engine._d("2026-11-15T23:00:00Z") == dt.date(2026, 11, 16)   # winter time
    assert ar_engine._d("2026-07-15T22:00:00Z") == dt.date(2026, 7, 16)    # summer time
    assert ar_engine._d("2026-11-16") == dt.date(2026, 11, 16)
