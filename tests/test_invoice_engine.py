"""Validation rules, checked on the fictitious sample invoices. No Azure needed."""
import csv, pathlib, sys
import pytest
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "azure_function"))
import invoice_engine as eng

SUPPLIERS = eng.load_suppliers(ROOT / "azure_function/master/suppliers.csv")
EXPECTED = {r["file"]: r for r in csv.DictReader(open(ROOT / "data/expected/expected_incoming.csv", encoding="utf-8"))}
XML = sorted((ROOT / "data/incoming/xml").glob("*.xml"))


def codes(inv, seen=None):
    inv.setdefault("file", "test")
    return {i["code"] for i in eng.validate(inv, SUPPLIERS, {} if seen is None else seen)}


@pytest.mark.parametrize("path", XML, ids=lambda p: p.stem)
def test_xml_invoice_fields_and_issues(path):
    exp, inv = EXPECTED[path.name], eng.from_ubl(path)
    assert inv["invoice_number"] == exp["invoice_number"]
    assert inv["due_date"] == exp["due_date"]
    assert float(inv["total"]) == float(exp["stated_total"])
    want = set() if exp["expected_issues"] == "OK" else set(exp["expected_issues"].split(";"))
    # one file on its own cannot reveal a duplicate; VAT_CALC_MISMATCH is only a secondary signal
    assert codes(inv) - {"VAT_CALC_MISMATCH"} == want - {"DUPLICATE"}


def clean_invoice():
    path = next(p for p in XML if EXPECTED[p.name]["expected_issues"] == "OK")
    return eng.from_ubl(path)


def test_changed_iban_is_critical():
    inv = clean_invoice()
    inv["iban"] = next(s["iban"] for s in SUPPLIERS if s["iban"] != inv["iban"])
    inv["file"] = "x"
    issues = eng.validate(inv, SUPPLIERS, {})
    assert [(i["code"], i["severity"]) for i in issues] == [("IBAN_CHANGED", "critical")]


def test_duplicate_is_detected_within_one_batch():
    seen = {}
    assert codes(clean_invoice(), seen) == set()
    assert codes(clean_invoice(), seen) == {"DUPLICATE"}


def test_iban_checksum():
    assert eng.iban_valid(SUPPLIERS[0]["iban"])
    assert not eng.iban_valid("SK0011000000002934556781")
