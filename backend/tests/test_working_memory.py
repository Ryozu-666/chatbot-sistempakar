"""
test_working_memory.py — Unit test untuk WorkingMemory (Domain Mesin Motor).
"""
import pytest
import json
from pathlib import Path
from backend.inference.working_memory import WorkingMemory, Fact, SchemaValidationError

KB_DIR = Path(__file__).resolve().parent.parent / "knowledge"


@pytest.fixture
def schema():
    with open(KB_DIR / "facts_schema.json", encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture
def wm(schema):
    return WorkingMemory(schema)


def test_add_valid_fact(wm):
    fact = Fact(object="ronde", attribute="tipe_motor", value="matic", cf=1.0, source="user")
    wm.add_fact(fact)
    assert wm.has_fact("ronde", "tipe_motor")
    assert wm.has_fact("ronde", "tipe_motor", value="matic")


def test_invalid_object_rejected(wm):
    with pytest.raises(SchemaValidationError, match="tidak dikenal"):
        wm.add_fact(Fact(object="senjata", attribute="tipe_motor", value="matic"))


def test_invalid_attribute_rejected(wm):
    with pytest.raises(SchemaValidationError, match="tidak valid"):
        wm.add_fact(Fact(object="ronde", attribute="cuaca", value="Hujan"))


def test_invalid_value_rejected_for_user_fact(wm):
    with pytest.raises(SchemaValidationError, match="tidak valid"):
        wm.add_fact(Fact(object="ronde", attribute="tipe_motor", value="truk", source="user"))


def test_override_ronde_fact(wm):
    wm.add_fact(Fact(object="ronde", attribute="tipe_motor", value="matic", source="user"))
    wm.add_fact(Fact(object="ronde", attribute="tipe_motor", value="bebek", source="user"))
    assert not wm.has_fact("ronde", "tipe_motor", value="matic")
    assert wm.has_fact("ronde", "tipe_motor", value="bebek")
    assert any(log["event"] == "override_ronde" for log in wm.get_log())


def test_saran_multiple_values_allowed(wm):
    wm.add_fact(Fact(object="saran", attribute="diagnosis", value="Injektor kotor", cf=0.82, source="R01"))
    wm.add_fact(Fact(object="saran", attribute="diagnosis", value="Busi melemah", cf=0.75, source="R04"))
    assert wm.has_fact("saran", "diagnosis", value="Injektor kotor")
    assert wm.has_fact("saran", "diagnosis", value="Busi melemah")
    assert len(wm.get_facts_by_attr("saran", "diagnosis")) == 2


def test_missing_required_facts(wm):
    assert set(wm.missing_required_facts()) == {"tipe_motor", "gejala_utama", "kondisi_muncul"}
    wm.add_fact(Fact(object="ronde", attribute="tipe_motor", value="matic", source="user"))
    wm.add_fact(Fact(object="ronde", attribute="gejala_utama", value="brebet", source="user"))
    wm.add_fact(Fact(object="ronde", attribute="kondisi_muncul", value="saat_akselerasi", source="user"))
    assert wm.missing_required_facts() == []


def test_reset(wm):
    wm.add_fact(Fact(object="ronde", attribute="tipe_motor", value="matic", source="user"))
    wm.reset()
    assert len(wm) == 0
    assert wm.get_log() == []
