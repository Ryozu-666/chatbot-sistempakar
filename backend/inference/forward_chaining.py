"""
forward_chaining.py — Mesin Inferensi Forward Chaining
Menerapkan forward chaining dengan perhitungan Certainty Factor (CF).
"""
import logging
from typing import List, Dict, Any, Tuple
from .working_memory import WorkingMemory, Fact

logger = logging.getLogger(__name__)

MAX_ITERATIONS = 50


def _eval_condition(cond: dict, wm: WorkingMemory) -> Tuple[bool, float]:
    obj = cond["object"]
    attr = cond["attribute"]
    op = cond["op"]
    expected = cond["value"]

    if op == "eq":
        fact = wm.get_fact(obj, attr, value=expected)
        if fact is None:
            return False, 0.0
        return True, fact.cf

    facts_for_attr = wm.get_facts_by_attr(obj, attr)
    if not facts_for_attr:
        return False, 0.0

    if op == "neq":
        non_match = [f for f in facts_for_attr if f.value != expected]
        if non_match:
            return True, min(f.cf for f in non_match)
        return False, 0.0

    elif op == "in":
        match = [f for f in facts_for_attr if f.value in expected]
        if match:
            return True, max(f.cf for f in match)
        return False, 0.0

    elif op == "not_in":
        non_match = [f for f in facts_for_attr if f.value not in expected]
        if non_match:
            return True, min(f.cf for f in non_match)
        return False, 0.0

    else:
        raise ValueError(f"Operator tidak dikenal: '{op}'")


def _eval_rule(rule: dict, wm: WorkingMemory) -> Tuple[bool, float]:
    min_cf = 1.0
    for cond in rule["if"]:
        matched, cf = _eval_condition(cond, wm)
        if not matched:
            return False, 0.0
        min_cf = min(min_cf, cf)
    return True, min_cf


def combine_cf(cf1: float, cf2: float) -> float:
    """CF_gabungan = CF1 + CF2 * (1 - CF1)"""
    return cf1 + cf2 * (1.0 - cf1)


def run_inference(wm: WorkingMemory, rules: List[dict]) -> Dict[str, Any]:
    """
    Jalankan forward chaining sampai fixpoint atau MAX_ITERATIONS.
    Returns:
    {
        "kesimpulan": [...],
        "jejak": [...],
        "total_iterasi": int
    }
    """
    fired_ids = set()
    trace = []
    cf_accumulator: Dict[Tuple[str, str, str], float] = {}

    iteration = 0
    while iteration < MAX_ITERATIONS:
        iteration += 1
        fired_this_iteration = False

        for rule in rules:
            rule_id = rule["id"]
            if rule_id in fired_ids:
                continue

            matched, cf_premis = _eval_rule(rule, wm)
            if not matched:
                continue

            cf_rule = rule["cf"]
            cf_raw = cf_rule * cf_premis

            then = rule["then"]
            conclusion_key = (then["object"], then["attribute"], then["value"])

            if conclusion_key in cf_accumulator:
                prev_cf = cf_accumulator[conclusion_key]
                cf_final = combine_cf(prev_cf, cf_raw)
            else:
                cf_final = cf_raw

            cf_accumulator[conclusion_key] = cf_final

            # Kumpulkan fakta pemicu
            trigger_facts = []
            for cond in rule["if"]:
                matched_fact = (
                    wm.get_fact(cond["object"], cond["attribute"], value=cond["value"])
                    if cond["op"] == "eq"
                    else wm.get_fact(cond["object"], cond["attribute"])
                )
                if matched_fact:
                    trigger_facts.append({
                        "object": matched_fact.object,
                        "attribute": matched_fact.attribute,
                        "value": matched_fact.value,
                        "cf": matched_fact.cf,
                    })

            new_fact = Fact(
                object=then["object"],
                attribute=then["attribute"],
                value=then["value"],
                cf=round(cf_final, 4),
                source=rule_id,
            )
            wm.add_fact(new_fact)

            fired_ids.add(rule_id)
            fired_this_iteration = True

            trace.append({
                "iterasi": iteration,
                "rule_id": rule_id,
                "rule_name": rule.get("nama", rule_id),
                "fakta_pemicu": trigger_facts,
                "cf_premis": round(cf_premis, 4),
                "cf_rule": cf_rule,
                "cf_kesimpulan": round(cf_final, 4),
                "kesimpulan": {
                    "object": then["object"],
                    "attribute": then["attribute"],
                    "value": then["value"],
                },
                "alasan": rule.get("alasan", ""),
                "status": rule.get("status", "terverifikasi"),
            })

        if not fired_this_iteration:
            break

    kesimpulan = sorted(
        [f for f in wm.export() if f["object"] == "saran"],
        key=lambda x: x["cf"],
        reverse=True,
    )

    return {
        "kesimpulan": kesimpulan,
        "jejak": trace,
        "total_iterasi": iteration,
    }


def missing_required_facts(wm: WorkingMemory) -> List[str]:
    return wm.missing_required_facts()

