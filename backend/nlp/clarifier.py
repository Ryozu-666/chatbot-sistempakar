"""
clarifier.py — Modul Loop Klarifikasi
Membuat satu pertanyaan klarifikasi untuk atribut wajib berikutnya yang belum lengkap.
Mengikuti urutan prioritas di facts_schema.json.
Mendukung tawaran pilihan bernomor jika satu atribut gagal dijawab 2 kali berturut-turut.
"""
import logging
from typing import List, Dict, Any, Optional
from ..llm.client import BaseLLMClient, LLMClientError

logger = logging.getLogger(__name__)

FRIENDLY_NAMES = {
    "tipe_motor": "tipe motor (matic, bebek, atau sport)",
    "sistem_bahan_bakar": "sistem bahan bakar (injeksi atau karburator)",
    "gejala_utama": "gejala utama yang dirasakan (brebet, susah start, mati mendadak, tarikan berat, suara kasar, boros bbm, asap knalpot, atau mesin panas)",
    "kondisi_muncul": "kondisi saat gejala muncul (mesin dingin, mesin panas, saat akselerasi, saat idle, atau saat hujan)",
    "detail_gejala": "detail suara atau asap (ngelitik, klotok-klotok, gredek, asap putih, asap hitam, bau bensin, asap pekat, atau tidak ada)",
    "lampu_indikator": "lampu indikator mesin/MIL (ya atau tidak)",
    "jarak_tempuh_servis": "riwayat servis (baru servis, jarak sedang, atau lama tidak servis)",
    "kondisi_oli": "kondisi oli mesin (baru ganti, lama, atau tidak tahu)"
}


class Clarifier:
    def __init__(self, schema: dict, llm_client: BaseLLMClient):
        self.schema = schema
        self.llm_client = llm_client
        self.required_attributes: List[str] = schema.get("required_attributes", ["peta", "sisi", "site", "agent"])
        self.ronde_attrs: Dict[str, Any] = schema.get("objects", {}).get("ronde", {}).get("attributes", {})

    def get_next_missing_attribute(self, missing_attrs: List[str]) -> Optional[str]:
        """Ambil atribut yang hilang dengan prioritas urutan di facts_schema.json."""
        for attr in self.required_attributes:
            if attr in missing_attrs:
                return attr
        # Jika atribut wajib sudah habis, ambil atribut opsional yang hilang jika ada
        return missing_attrs[0] if missing_attrs else None

    def generate_clarification_question(
        self,
        attribute: str,
        attempt_count: int = 1,
        existing_facts: Optional[List[dict]] = None
    ) -> str:
        """
        Menyusun pertanyaan klarifikasi untuk SATU atribut.
        Jika attempt_count >= 2: berikan pilihan bernomor.
        """
        attr_info = self.ronde_attrs.get(attribute, {})
        allowed_vals = attr_info.get("allowed_values", [])
        attr_name_id = FRIENDLY_NAMES.get(attribute, attribute)

        # Jika pengguna gagal 2x berturut-turut: sajikan pilihan bernomor
        if attempt_count >= 2 and allowed_vals:
            numbered_options = "\n".join(f"{i+1}. {val}" for i, val in enumerate(allowed_vals))
            return (
                f"Saya belum menangkap pilihan {attr_name_id} kamu. "
                f"Silakan ketik nama atau nomor pilihan berikut:\n{numbered_options}"
            )

        # Usahakan gunakan LLM untuk menyusun pertanyaan yang ramah
        options_str = ", ".join(allowed_vals) if allowed_vals else "bebas"
        system_prompt = (
            "Anda adalah konsultan mekanik ahli motor yang ramah dan solutif. "
            "Tugas Anda: buat SATU kalimat pertanyaan singkat dalam Bahasa Indonesia untuk menanyakan atribut keluhan yang kurang. "
            "Anda WAJIB menyebutkan contoh atau pilihan yang valid dalam tanda kurung atau kalimat. "
            "JANGAN menanyakan lebih dari satu hal sekaligus."
        )
        user_prompt = (
            f"Atribut yang perlu ditanyakan: '{attribute}' ({attr_name_id}).\n"
            f"Pilihan nilai valid: [{options_str}].\n"
            f"Fakta yang sudah diketahui: {existing_facts or []}."
        )

        try:
            question = self.llm_client.complete(system=system_prompt, user=user_prompt, json_mode=False)
            if question and len(question.strip()) > 5:
                return question.strip()
        except LLMClientError:
            pass

        # Fallback template yang terstruktur dan ramah dibaca manusia (tanpa underscore)
        friendly_options_str = options_str.replace("_", " ")
        return f"Bagaimana dengan {attr_name_id}? Pilihan: {friendly_options_str}."

