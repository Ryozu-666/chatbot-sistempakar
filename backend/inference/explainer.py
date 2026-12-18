"""
explainer.py — Fasilitas Penjelasan
Menyusun jejak inferensi menjadi penjelasan terstruktur yang ramah dan siap pakai.
"""
from typing import Dict, Any, List


def format_explanation(inference_result: dict) -> dict:
    jejak = inference_result.get("jejak", [])
    kesimpulan = inference_result.get("kesimpulan", [])
    total_iter = inference_result.get("total_iterasi", 0)

    kesimpulan_terurut = sorted(kesimpulan, key=lambda x: x["cf"], reverse=True)

    peringatan = [
        {
            "rule_id": j["rule_id"],
            "rule_name": j["rule_name"],
            "pesan": "⚠️ Aturan ini belum diverifikasi oleh pakar domain. Perlu konfirmasi lebih lanjut."
        }
        for j in jejak
        if j.get("status") == "perlu_verifikasi_pakar"
    ]

    attr_values: Dict[str, list] = {}
    for k in kesimpulan:
        attr = k["attribute"]
        attr_values.setdefault(attr, []).append({"value": k["value"], "cf": k["cf"]})

    konflik = [
        {
            "attribute": attr,
            "kandidat": sorted(vals, key=lambda x: x["cf"], reverse=True),
            "rekomendasi": sorted(vals, key=lambda x: x["cf"], reverse=True)[0]["value"]
        }
        for attr, vals in attr_values.items()
        if len(vals) > 1
    ]

    return {
        "ringkasan": f"{len(jejak)} aturan terpicu dalam {total_iter} iterasi, menghasilkan {len(kesimpulan)} saran.",
        "kesimpulan_utama": kesimpulan_terurut,
        "aturan_terpicu": jejak,
        "peringatan": peringatan,
        "konflik": konflik,
    }

