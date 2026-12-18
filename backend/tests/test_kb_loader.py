"""
test_kb_loader.py — Unit test untuk kb_loader (Domain Mesin Motor).
"""
from pathlib import Path
from backend.knowledge_base.kb_loader import load_kb, validate_rules

KB_DIR = Path(__file__).resolve().parent.parent / "knowledge"


def test_load_kb_success():
    rules, schema, metadata, synonyms = load_kb(KB_DIR)
    assert len(rules) >= 20, "Harus memiliki minimal 20 aturan"
    assert "required_attributes" in schema
    assert "sumber_pengetahuan" in metadata or "version" in metadata
    assert len(synonyms) > 0


def test_all_rules_have_required_fields():
    rules, _, _, _ = load_kb(KB_DIR)
    required = {"id", "nama", "if", "then", "cf", "alasan", "status"}
    for r in rules:
        assert required.issubset(set(r.keys())), f"Aturan {r.get('id')} kurang field wajib"


def test_no_duplicate_rule_ids():
    rules, _, _, _ = load_kb(KB_DIR)
    ids = [r["id"] for r in rules]
    assert len(ids) == len(set(ids))


def test_all_cf_valid():
    rules, _, _, _ = load_kb(KB_DIR)
    for r in rules:
        assert 0.0 <= r["cf"] <= 1.0


def test_chain_rules_present():
    rules, _, _, _ = load_kb(KB_DIR)
    chain_rules = [r for r in rules if any(c["object"] == "saran" for c in r["if"])]
    assert len(chain_rules) >= 2, "Harus ada aturan berantai (chaining)"
