"""
working_memory.py — Komponen Memori Kerja
Menyimpan fakta OAV selama satu sesi konsultasi.
"""
import logging
from dataclasses import dataclass
from typing import Optional, List, Dict, Tuple, Any

logger = logging.getLogger(__name__)


@dataclass
class Fact:
    object: str
    attribute: str
    value: str
    cf: float = 1.0
    source: str = "user"


class SchemaValidationError(ValueError):
    """Error untuk fakta yang melanggar skema."""
    pass


class WorkingMemory:
    """
    Memori kerja untuk satu sesi konsultasi.
    Menyimpan fakta OAV dan mendukung penambahan, pencarian, override, dan ekspor.
    """

    def __init__(self, schema: dict):
        self._facts: Dict[Tuple[str, str, str], Fact] = {}
        self._schema = schema
        self._log: List[Dict[str, Any]] = []

    def _validate_fact(self, fact: Fact) -> None:
        objects_schema = self._schema.get("objects", {})

        if fact.object not in objects_schema:
            raise SchemaValidationError(
                f"Objek '{fact.object}' tidak dikenal di skema. Objek valid: {list(objects_schema.keys())}"
            )

        obj_schema = objects_schema[fact.object]
        allowed_attrs = obj_schema.get("attributes", {})

        if fact.attribute not in allowed_attrs:
            raise SchemaValidationError(
                f"Atribut '{fact.attribute}' tidak valid untuk objek '{fact.object}'. Atribut valid: {list(allowed_attrs.keys())}"
            )

        if fact.source == "user":
            allowed_values = allowed_attrs[fact.attribute].get("allowed_values")
            if allowed_values is not None and fact.value not in allowed_values:
                raise SchemaValidationError(
                    f"Nilai '{fact.value}' tidak valid untuk '{fact.object}.{fact.attribute}'. Nilai valid: {allowed_values}"
                )

    def add_fact(self, fact: Fact) -> None:
        self._validate_fact(fact)
        key = (fact.object, fact.attribute, fact.value)

        # Jika objek "ronde": satu atribut hanya punya 1 nilai aktif dari user
        if fact.object == "ronde":
            conflicting_keys = [
                k for k in self._facts
                if k[0] == fact.object and k[1] == fact.attribute and k[2] != fact.value
            ]
            for ck in conflicting_keys:
                old_fact = self._facts.pop(ck)
                log_entry = {
                    "event": "override_ronde",
                    "attribute": fact.attribute,
                    "old_value": old_fact.value,
                    "old_cf": old_fact.cf,
                    "new_value": fact.value,
                    "new_cf": fact.cf,
                    "source": fact.source,
                }
                self._log.append(log_entry)
                logger.info(
                    f"[Override] ronde.{fact.attribute}: '{old_fact.value}' -> '{fact.value}'"
                )

        if key in self._facts:
            existing = self._facts[key]
            if abs(existing.cf - fact.cf) > 1e-6:
                self._log.append({
                    "event": "update_cf",
                    "key": key,
                    "old_cf": existing.cf,
                    "new_cf": fact.cf,
                    "source": fact.source,
                })

        self._facts[key] = fact

    def get_fact(self, object: str, attribute: str, value: Optional[str] = None) -> Optional[Fact]:
        if value is not None:
            return self._facts.get((object, attribute, value))

        candidates = [
            f for (o, a, v), f in self._facts.items()
            if o == object and a == attribute
        ]
        if not candidates:
            return None
        return max(candidates, key=lambda f: f.cf)

    def get_facts_by_attr(self, object: str, attribute: str) -> List[Fact]:
        return [
            f for (o, a, v), f in self._facts.items()
            if o == object and a == attribute
        ]

    def has_fact(self, object: str, attribute: str, value: Optional[str] = None) -> bool:
        if value is not None:
            return (object, attribute, value) in self._facts
        return any(o == object and a == attribute for (o, a, v) in self._facts)

    def reset(self) -> None:
        self._facts.clear()
        self._log.clear()

    def export(self) -> List[dict]:
        ronde_facts = [
            {"object": f.object, "attribute": f.attribute, "value": f.value, "cf": f.cf, "source": f.source}
            for f in self._facts.values() if f.object == "ronde"
        ]
        saran_facts = sorted(
            [
                {"object": f.object, "attribute": f.attribute, "value": f.value, "cf": f.cf, "source": f.source}
                for f in self._facts.values() if f.object == "saran"
            ],
            key=lambda x: x["cf"],
            reverse=True
        )
        return ronde_facts + saran_facts

    def get_log(self) -> List[dict]:
        return list(self._log)

    def missing_required_facts(self) -> List[str]:
        required = self._schema.get("required_attributes", [])
        return [attr for attr in required if not self.has_fact("ronde", attr)]

    def __len__(self) -> int:
        return len(self._facts)

