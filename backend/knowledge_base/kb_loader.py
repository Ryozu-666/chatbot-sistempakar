"""
kb_loader.py — Loader dan Validator Basis Pengetahuan
Memuat rules.json, facts_schema.json, dan synonyms.json dari folder knowledge/.
"""
import json
import logging
from pathlib import Path
from typing import Tuple, List, Dict, Any

logger = logging.getLogger(__name__)

REQUIRED_RULE_FIELDS = {"id", "nama", "if", "then", "cf", "alasan", "status"}
VALID_OPERATORS = {"eq", "neq", "in", "not_in"}
VALID_STATUSES = {"terverifikasi", "perlu_verifikasi_pakar"}
REQUIRED_THEN_FIELDS = {"object", "attribute", "value"}
REQUIRED_COND_FIELDS = {"object", "attribute", "op", "value"}


class KBLoadError(Exception):
    """Exception untuk error saat memuat basis pengetahuan."""
    pass


def load_schema(schema_path: Path) -> dict:
    try:
        with open(schema_path, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        raise KBLoadError(f"File skema tidak ditemukan: {schema_path}")
    except json.JSONDecodeError as e:
        raise KBLoadError(f"facts_schema.json bukan JSON valid: {e}")


def load_synonyms(synonyms_path: Path) -> dict:
    try:
        with open(synonyms_path, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}
    except json.JSONDecodeError as e:
        raise KBLoadError(f"synonyms.json bukan JSON valid: {e}")


def validate_rules(rules: list) -> list:
    errors = []
    ids_seen = set()

    for i, rule in enumerate(rules):
        rule_id = rule.get("id", f"#{i+1}")
        prefix = f"Aturan {rule_id}"

        missing = REQUIRED_RULE_FIELDS - set(rule.keys())
        if missing:
            errors.append(f"{prefix}: field wajib hilang: {sorted(missing)}")
            continue

        if rule["id"] in ids_seen:
            errors.append(f"{prefix}: id '{rule['id']}' duplikat")
        ids_seen.add(rule["id"])

        if not isinstance(rule["cf"], (int, float)) or not (0.0 <= rule["cf"] <= 1.0):
            errors.append(f"{prefix}: cf={rule['cf']} harus berupa angka dalam rentang [0.0, 1.0]")

        if rule["status"] not in VALID_STATUSES:
            errors.append(f"{prefix}: status '{rule['status']}' tidak valid. Gunakan: {sorted(VALID_STATUSES)}")

        if not isinstance(rule["if"], list) or len(rule["if"]) == 0:
            errors.append(f"{prefix}: blok 'if' harus berupa list tidak kosong")
        else:
            for j, cond in enumerate(rule["if"]):
                cond_missing = REQUIRED_COND_FIELDS - set(cond.keys())
                if cond_missing:
                    errors.append(f"{prefix} kondisi #{j+1}: field hilang: {sorted(cond_missing)}")
                elif cond["op"] not in VALID_OPERATORS:
                    errors.append(f"{prefix} kondisi #{j+1}: operator '{cond['op']}' tidak valid.")

                if cond.get("op") in {"in", "not_in"} and not isinstance(cond.get("value"), list):
                    errors.append(f"{prefix} kondisi #{j+1}: operator '{cond['op']}' memerlukan value berupa list")

        then = rule.get("then", {})
        then_missing = REQUIRED_THEN_FIELDS - set(then.keys())
        if then_missing:
            errors.append(f"{prefix}: blok 'then' kekurangan field: {sorted(then_missing)}")

    return errors


def load_rules(rules_path: Path) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    try:
        with open(rules_path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        raise KBLoadError(f"File aturan tidak ditemukan: {rules_path}")
    except json.JSONDecodeError as e:
        raise KBLoadError(f"rules.json bukan JSON valid: {e}")

    rules = data.get("rules", [])
    metadata = data.get("metadata", {})

    errors = validate_rules(rules)
    if errors:
        raise KBLoadError(
            f"Ditemukan {len(errors)} kesalahan validasi basis pengetahuan:\n"
            + "\n".join(f"  • {e}" for e in errors)
        )

    return rules, metadata


def load_kb(kb_dir: Path) -> Tuple[List[Dict[str, Any]], Dict[str, Any], Dict[str, Any], Dict[str, Any]]:
    """Return (rules, schema, metadata, synonyms)"""
    schema = load_schema(kb_dir / "facts_schema.json")
    rules, metadata = load_rules(kb_dir / "rules.json")
    synonyms = load_synonyms(kb_dir / "synonyms.json")
    return rules, schema, metadata, synonyms

