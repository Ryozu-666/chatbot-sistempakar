"""
test_forward_chaining.py — Unit test untuk mesin inferensi forward chaining (Domain Mesin Motor).
"""
import pytest
import json
from pathlib import Path
from backend.inference.working_memory import WorkingMemory, Fact
from backend.inference.forward_chaining import run_inference, combine_cf, missing_required_facts

KB_DIR = Path(__file__).resolve().parent.parent / "knowledge"


@pytest.fixture
def schema():
    with open(KB_DIR / "facts_schema.json", encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture
def rules():
    with open(KB_DIR / "rules.json", encoding="utf-8") as f:
        return json.load(f)["rules"]


def test_rule_fires_correctly(schema, rules):
    wm = WorkingMemory(schema)
    wm.add_fact(Fact("ronde", "tipe_motor", "matic"))
    wm.add_fact(Fact("ronde", "gejala_utama", "brebet"))
    wm.add_fact(Fact("ronde", "kondisi_muncul", "saat_akselerasi"))

    res = run_inference(wm, rules)
    fired_ids = [j["rule_id"] for j in res["jejak"]]
    assert "R01" in fired_ids
    assert wm.has_fact("saran", "diagnosis")


def test_rule_does_not_fire_missing_condition(schema, rules):
    wm = WorkingMemory(schema)
    wm.add_fact(Fact("ronde", "tipe_motor", "matic"))
    wm.add_fact(Fact("ronde", "gejala_utama", "brebet"))
    # sengaja tidak isi kondisi_muncul

    res = run_inference(wm, rules)
    fired_ids = [j["rule_id"] for j in res["jejak"]]
    assert "R01" not in fired_ids


def test_chaining_forward_chaining(schema, rules):
    """
    R02 (tarikan_berat saat akselerasi pada matic) terpicu -> menghasilkan saran.diagnosis Keausan roller/V-Belt
    R22 (urgensi segera_periksa) berantai terpicu dari diagnosis R02
    """
    wm = WorkingMemory(schema)
    wm.add_fact(Fact("ronde", "tipe_motor", "matic"))
    wm.add_fact(Fact("ronde", "gejala_utama", "tarikan_berat"))
    wm.add_fact(Fact("ronde", "kondisi_muncul", "saat_akselerasi"))

    res = run_inference(wm, rules)
    fired_ids = [j["rule_id"] for j in res["jejak"]]
    assert "R02" in fired_ids
    assert "R22" in fired_ids

    # R02 harus mendahului R22 dalam jejak penalaran
    idx_r02 = next(i for i, j in enumerate(res["jejak"]) if j["rule_id"] == "R02")
    idx_r22 = next(i for i, j in enumerate(res["jejak"]) if j["rule_id"] == "R22")
    assert idx_r02 < idx_r22


def test_safety_rule_emergency_stop(schema, rules):
    """
    Aturan keselamatan kritis: R06 (overheating + lampu indikator) -> memicu R21 (urgensi: berhenti_sekarang).
    """
    wm = WorkingMemory(schema)
    wm.add_fact(Fact("ronde", "tipe_motor", "matic"))
    wm.add_fact(Fact("ronde", "gejala_utama", "mesin_panas"))
    wm.add_fact(Fact("ronde", "kondisi_muncul", "mesin_panas"))
    wm.add_fact(Fact("ronde", "lampu_indikator", "ya"))

    res = run_inference(wm, rules)
    fired_ids = [j["rule_id"] for j in res["jejak"]]
    assert "R06" in fired_ids
    assert "R21" in fired_ids

    urgensi_fact = wm.get_fact("saran", "urgensi")
    assert urgensi_fact is not None
    assert urgensi_fact.value == "berhenti_sekarang"


def test_combine_cf_two_rules(schema):
    """
    Perhitungan manual penggabungan CF untuk kesimpulan sama:
    Rule 1: cf = 0.8
    Rule 2: cf = 0.7
    CF_gabungan = CF1 + CF2 * (1 - CF1)
                = 0.8 + 0.7 * (1 - 0.8)
                = 0.8 + 0.14 = 0.94
    """
    test_rules = [
        {
            "id": "T1",
            "nama": "Test 1",
            "if": [{"object": "ronde", "attribute": "tipe_motor", "op": "eq", "value": "matic"}],
            "then": {"object": "saran", "attribute": "diagnosis", "value": "Injektor tersumbat"},
            "cf": 0.8,
            "alasan": "Alasan 1",
            "status": "terverifikasi"
        },
        {
            "id": "T2",
            "nama": "Test 2",
            "if": [{"object": "ronde", "attribute": "gejala_utama", "op": "eq", "value": "brebet"}],
            "then": {"object": "saran", "attribute": "diagnosis", "value": "Injektor tersumbat"},
            "cf": 0.7,
            "alasan": "Alasan 2",
            "status": "terverifikasi"
        }
    ]

    wm = WorkingMemory(schema)
    wm.add_fact(Fact("ronde", "tipe_motor", "matic"))
    wm.add_fact(Fact("ronde", "gejala_utama", "brebet"))

    res = run_inference(wm, test_rules)
    fact = wm.get_fact("saran", "diagnosis", value="Injektor tersumbat")
    assert fact is not None
    assert abs(fact.cf - 0.94) < 1e-4


def test_cf_premis_affects_conclusion_cf(schema):
    test_rules = [
        {
            "id": "T3",
            "nama": "Test Premis",
            "if": [{"object": "ronde", "attribute": "tipe_motor", "op": "eq", "value": "matic"}],
            "then": {"object": "saran", "attribute": "diagnosis", "value": "Roller aus"},
            "cf": 0.8,
            "alasan": "Test Premis Alasan",
            "status": "terverifikasi"
        }
    ]
    wm = WorkingMemory(schema)
    wm.add_fact(Fact("ronde", "tipe_motor", "matic", cf=0.5))

    run_inference(wm, test_rules)
    fact = wm.get_fact("saran", "diagnosis", value="Roller aus")
    assert fact is not None
    assert abs(fact.cf - 0.40) < 1e-4


def test_fixpoint_no_infinite_loop(schema, rules):
    wm = WorkingMemory(schema)
    wm.add_fact(Fact("ronde", "tipe_motor", "matic"))
    wm.add_fact(Fact("ronde", "gejala_utama", "brebet"))
    wm.add_fact(Fact("ronde", "kondisi_muncul", "saat_akselerasi"))

    res = run_inference(wm, rules)
    assert res["total_iterasi"] <= 10
