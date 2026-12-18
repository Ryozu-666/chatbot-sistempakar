"""
extractor.py — Ekstraksi fakta dari kalimat bebas ke JSON terstruktur OAV.
Menggunakan LLM dengan fallback ke pencocokan kata kunci berbasis synonyms.json.
Semua output divalidasi ketat terhadap facts_schema.json.
"""
import json
import logging
import re
from typing import List, Dict, Any, Tuple
from ..config import PROMPTS_DIR
from ..llm.client import BaseLLMClient, LLMClientError

logger = logging.getLogger(__name__)


def build_schema_summary(schema: dict) -> str:
    """Membentuk teks ringkasan atribut dan nilai yang diizinkan dari facts_schema.json."""
    lines = []
    ronde_attrs = schema.get("objects", {}).get("ronde", {}).get("attributes", {})
    for attr, info in ronde_attrs.items():
        req = "WAJIB" if info.get("required") else "Opsional"
        vals = info.get("allowed_values")
        vals_str = ", ".join(vals) if vals else "bebas"
        lines.append(f"- Atribut '{attr}' ({req}): [{vals_str}]")
    return "\n".join(lines)


def clean_json_string(raw: str) -> str:
    """Membersihkan format markdown ```json ... ``` jika LLM tetap menyertakannya."""
    text = raw.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.IGNORECASE)
        text = re.sub(r"\s*```$", "", text)
    return text.strip()


class NLPExtractor:
    def __init__(self, schema: dict, synonyms: dict, llm_client: BaseLLMClient):
        self.schema = schema
        self.synonyms = synonyms
        self.llm_client = llm_client
        self.schema_summary = build_schema_summary(schema)

        prompt_path = PROMPTS_DIR / "extractor.txt"
        if prompt_path.exists():
            with open(prompt_path, "r", encoding="utf-8") as f:
                self.prompt_template = f.read()
        else:
            self.prompt_template = "DAFTAR ATRIBUT:\n{schema_summary}\nFormat output JSON array."

    def normalize_value(self, attribute: str, raw_val: str) -> str:
        """Normalisasi nilai berdasarkan kamus sinonim jika ada."""
        if not isinstance(raw_val, str):
            return str(raw_val)
        val_clean = raw_val.strip().lower()
        attr_synonyms = self.synonyms.get(attribute, {})
        for syn_key, standard_val in attr_synonyms.items():
            if val_clean == syn_key.lower():
                return standard_val
        return raw_val

    def validate_extracted_facts(self, raw_facts: list) -> List[Dict[str, Any]]:
        """
        Validasi ketat terhadap facts_schema.json:
        - Objek harus 'ronde'
        - Atribut harus ada di schema.objects.ronde.attributes
        - Nilai harus ada di allowed_values
        Fakta yang tidak valid DIBUANG, tidak diperbaiki diam-diam.
        """
        valid_facts = []
        ronde_attrs = self.schema.get("objects", {}).get("ronde", {}).get("attributes", {})

        for item in raw_facts:
            if not isinstance(item, dict):
                continue
            obj = item.get("object", "ronde")
            attr = item.get("attribute")
            val = item.get("value")

            if obj != "ronde" or not attr or not val:
                continue

            if attr not in ronde_attrs:
                logger.warning(f"Fakta dibuang: atribut '{attr}' tidak ada di skema.")
                continue

            # Normalisasi sinonim
            norm_val = self.normalize_value(attr, val)

            allowed = ronde_attrs[attr].get("allowed_values")
            if allowed is not None and norm_val not in allowed:
                logger.warning(f"Fakta dibuang: nilai '{norm_val}' tidak diizinkan untuk atribut '{attr}'.")
                continue

            valid_facts.append({
                "object": "ronde",
                "attribute": attr,
                "value": norm_val,
                "cf": 1.0,
                "source": "user"
            })

        return valid_facts

    def extract_with_synonyms_fallback(self, user_message: str) -> List[Dict[str, Any]]:
        """
        Fallback ekstraksi berbasis allowed_values skema dan kamus sinonim jika LLM tidak tersedia.
        Mendukung nilai dengan spasi maupun underscore (misal: 'susah_start' dan 'susah start').
        """
        extracted = []
        msg_lower = user_message.lower().strip()
        msg_normalized = msg_lower.replace("_", " ")

        ronde_attrs = self.schema.get("objects", {}).get("ronde", {}).get("attributes", {})

        # 1. Cek langsung allowed_values dari skema (baik format underscore maupun spasi)
        for attr, attr_info in ronde_attrs.items():
            allowed = attr_info.get("allowed_values") or []
            for val in allowed:
                val_lower = val.lower()
                val_spaced = val_lower.replace("_", " ")
                pattern1 = r"(?:\b|^)" + re.escape(val_lower) + r"(?:\b|$)"
                pattern2 = r"(?:\b|^)" + re.escape(val_spaced) + r"(?:\b|$)"
                if (
                    re.search(pattern1, msg_lower)
                    or re.search(pattern2, msg_lower)
                    or re.search(pattern2, msg_normalized)
                ):
                    extracted.append({
                        "object": "ronde",
                        "attribute": attr,
                        "value": val
                    })
                    break

        # 2. Cek kamus sinonim untuk kata-kata bahasa sehari-hari (misal: 'nyendat' -> 'brebet')
        for attr, syn_map in self.synonyms.items():
            if any(e["attribute"] == attr for e in extracted):
                continue
            sorted_keys = sorted(syn_map.keys(), key=len, reverse=True)
            for syn_key in sorted_keys:
                syn_lower = syn_key.lower()
                pattern = r"(?:\b|^)" + re.escape(syn_lower) + r"(?:\b|$)"
                if re.search(pattern, msg_lower) or re.search(pattern, msg_normalized):
                    extracted.append({
                        "object": "ronde",
                        "attribute": attr,
                        "value": syn_map[syn_key]
                    })
                    break

        return self.validate_extracted_facts(extracted)

    def extract(self, user_message: str, existing_facts: list) -> Tuple[List[Dict[str, Any]], str]:
        """
        Ekstraksi fakta dari kalimat pengguna.
        Return: (list_fakta_valid, mode: 'llm' | 'fallback')
        """
        system_prompt = self.prompt_template.replace("{schema_summary}", self.schema_summary)
        user_input_prompt = f"Existing facts: {json.dumps(existing_facts)}\nUser message: \"{user_message}\""

        # Coba panggil LLM
        for attempt in range(2):
            try:
                raw_response = self.llm_client.complete(
                    system=system_prompt,
                    user=user_input_prompt,
                    json_mode=True
                )
                cleaned = clean_json_string(raw_response)
                parsed = json.loads(cleaned)
                if isinstance(parsed, list):
                    valid_facts = self.validate_extracted_facts(parsed)
                    if not valid_facts and user_message.strip():
                        fallback_facts = self.extract_with_synonyms_fallback(user_message)
                        if fallback_facts:
                            return fallback_facts, "fallback"
                    return valid_facts, "llm"
                else:
                    logger.warning("Respon LLM bukan list JSON, mencoba ulang...")
            except (LLMClientError, json.JSONDecodeError) as e:
                logger.warning(f"Ekstraksi LLM percobaan {attempt + 1} gagal: {e}")
                if attempt == 0:
                    continue  # Coba 1 kali lagi

        # Jika kedua percobaan gagal, fallback ke mode kata kunci
        logger.info("Menggunakan mode fallback kata kunci (synonyms).")
        fallback_facts = self.extract_with_synonyms_fallback(user_message)
        return fallback_facts, "fallback"
