"""
narrator.py — Penghasil Jawaban Natural dari Hasil Inferensi
Menghasilkan teks penjelasan percakapan menggunakan LLM atau template fallback.
Penjelasan teknis ("Mengapa jawaban ini?") disusun murni oleh KODE, bukan LLM.
"""
import logging
from typing import Dict, Any, List, Tuple
from ..config import PROMPTS_DIR, get_cf_label
from ..llm.client import BaseLLMClient, LLMClientError

logger = logging.getLogger(__name__)


class Narrator:
    def __init__(self, metadata: dict, llm_client: BaseLLMClient):
        self.metadata = metadata
        self.llm_client = llm_client

        prompt_path = PROMPTS_DIR / "answer.txt"
        if prompt_path.exists():
            with open(prompt_path, "r", encoding="utf-8") as f:
                self.prompt_template = f.read()
        else:
            self.prompt_template = "Rangkum kesimpulan inferensi berikut dengan ramah dan akurat:\n{inference_summary}"

    def build_structured_explanation(self, jejak: List[dict]) -> List[dict]:
        """
        Menyusun blok 'Mengapa jawaban ini?' secara deterministik langsung oleh KODE.
        Fase 4 (UI) akan mengonsumsi array ini apa adanya.
        """
        explanation_blocks = []
        for entry in jejak:
            explanation_blocks.append({
                "ruleId": entry.get("rule_id"),
                "ruleName": entry.get("rule_name"),
                "triggerFacts": entry.get("fakta_pemicu", []),
                "conclusion": entry.get("kesimpulan", {}),
                "cfPremis": entry.get("cf_premis"),
                "cfRule": entry.get("cf_rule"),
                "cfFinal": entry.get("cf_kesimpulan"),
                "confidenceLabel": get_cf_label(entry.get("cf_kesimpulan", 0.0)),
                "reason": entry.get("alasan", ""),
                "status": entry.get("status", "terverifikasi"),
                "needsReview": entry.get("status") == "perlu_verifikasi_pakar"
            })
        return explanation_blocks

    def format_inference_summary_for_prompt(self, kesimpulan: List[dict], jejak: List[dict]) -> str:
        """Membuat ringkasan teks terstruktur untuk dimasukkan ke prompt LLM."""
        if not kesimpulan:
            return "TIDAK ADA ATURAN YANG TERPICU. Basis pengetahuan belum mencakup skenario ini."

        lines = []
        for k in kesimpulan:
            attr = k["attribute"].upper()
            val = k["value"]
            cf = k["cf"]
            label = get_cf_label(cf)
            lines.append(f"- [{attr}] (Keyakinan: {label}, CF={cf:.2f}): {val}")

        lines.append("\nAlasan dan Trik Pendukung:")
        for j in jejak:
            review_note = " [PERHATIAN: Perlu Verifikasi Pakar]" if j.get("status") == "perlu_verifikasi_pakar" else ""
            lines.append(f"• Aturan {j['rule_id']} ({j['rule_name']}){review_note}: {j['alasan']}")

        return "\n".join(lines)

    def generate_fallback_reply(self, facts: List[dict], kesimpulan: List[dict], jejak: List[dict]) -> str:
        """Fallback template teks jika LLM offline atau error."""
        sumber = self.metadata.get("sumber_pengetahuan", "Buku Manual Pemilik & Panduan Servis Resmi")
        tgl = self.metadata.get("last_updated", "-")

        if not kesimpulan:
            return (
                "Maaf, sistem belum memiliki basis pengetahuan untuk kombinasi gejala motor ini.\n"
                f"Sumber data: {sumber} ({tgl})."
            )

        parts = ["Hasil Diagnosis Pakar Mesin Motor:"]
        
        # Tampilkan urgensi pertama jika ada
        urgensi_fact = next((k for k in kesimpulan if k["attribute"] == "urgensi"), None)
        if urgensi_fact:
            urg_label = urgensi_fact["value"].replace("_", " ").upper()
            parts.append(f"- Tingkat Urgensi: [{urg_label}]")

        for k in kesimpulan:
            if k["attribute"] == "urgensi":
                continue
            attr = k["attribute"].replace("_", " ").capitalize()
            val = k["value"]
            label = get_cf_label(k["cf"])
            parts.append(f"- {attr} (Keyakinan {label}): {val}")

        # Catatan peringatan verifikasi
        unverified = [j["rule_id"] for j in jejak if j.get("status") == "perlu_verifikasi_pakar"]
        if unverified:
            parts.append(f"\nCatatan: Rekomendasi dari aturan {', '.join(unverified)} masih perlu verifikasi mekanik ahli.")

        parts.append("\nPeringatan Keselamatan: Hindari membongkar sistem injeksi, kelistrikan, atau rem sendiri. Segera bawa ke bengkel terdekat.")
        parts.append(f"\nSumber Data: {sumber} ({tgl}).")
        return "\n".join(parts)

    def generate_answer(
        self,
        facts: List[dict],
        kesimpulan: List[dict],
        jejak: List[dict]
    ) -> Tuple[str, List[dict], str]:
        """
        Menghasilkan teks jawaban dan blok penjelasan.
        Return: (reply_text, explanation_list, mode: 'llm' | 'fallback')
        """
        explanation = self.build_structured_explanation(jejak)
        sumber = self.metadata.get("sumber_pengetahuan", "Buku Manual Pemilik & Panduan Servis Resmi")
        tgl = self.metadata.get("last_updated", "2026-10-29")

        # Kasus kosong: langsung jawab tanpa LLM untuk akurasi
        if not kesimpulan:
            reply = (
                "Sistem belum memiliki basis pengetahuan untuk kombinasi gejala motor ini. "
                "Coba jelaskan gejala lain atau kapan gejala tersebut muncul.\n\n"
                f"Sumber Data: {sumber} (Diperbarui: {tgl})."
            )
            return reply, explanation, "fallback"

        facts_summary = "\n".join(f"- {f['attribute']}: {f['value']}" for f in facts if f["object"] == "ronde")
        inference_summary = self.format_inference_summary_for_prompt(kesimpulan, jejak)

        prompt = (
            self.prompt_template
            .replace("{sumber_pengetahuan}", sumber)
            .replace("{tanggal_data}", tgl)
            .replace("{facts_summary}", facts_summary)
            .replace("{inference_summary}", inference_summary)
        )

        for attempt in range(2):
            try:
                reply = self.llm_client.complete(
                    system="Anda adalah Pakar Diagnosis Mesin Motor. Rangkai data inferensi menjadi jawaban konsultasi yang ramah, solutif, dan mengutamakan keselamatan.",
                    user=prompt,
                    json_mode=False
                )
                if reply and len(reply.strip()) > 10:
                    return reply.strip(), explanation, "llm"
            except LLMClientError as e:
                logger.warning(f"Narrator LLM percobaan {attempt + 1} gagal: {e}")

        logger.info("Narrator beralih ke template fallback.")
        fallback_reply = self.generate_fallback_reply(facts, kesimpulan, jejak)
        return fallback_reply, explanation, "fallback"

