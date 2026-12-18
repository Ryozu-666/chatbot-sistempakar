"""
chat_service.py — Orkestrator Utama Chat & Sesi Percakapan
Menghubungkan NLP Extractor, Memori Kerja, Loop Klarifikasi, Forward Chaining, dan Narrator.
"""
import logging
from typing import Dict, Any, Optional
from .config import MAX_MESSAGE_LENGTH, MAX_TURNS_PER_SESSION
from .knowledge_base.kb_loader import load_kb
from .inference.working_memory import WorkingMemory, Fact
from .inference.forward_chaining import run_inference, missing_required_facts
from .nlp.extractor import NLPExtractor
from .nlp.clarifier import Clarifier
from .nlp.narrator import Narrator
from .llm.client import BaseLLMClient

logger = logging.getLogger(__name__)

RESET_KEYWORDS = {"mulai ulang", "reset", "restart", "start over", "ulangi"}


class SessionState:
    def __init__(self, session_id: str, schema: dict):
        self.session_id = session_id
        self.wm = WorkingMemory(schema)
        self.turns_count = 0
        self.attribute_attempts: Dict[str, int] = {}  # { "peta": 1, ... }
        self.last_asked_attribute: Optional[str] = None


class ChatService:
    def __init__(self, kb_dir, llm_client: BaseLLMClient):
        self.rules, self.schema, self.metadata, self.synonyms = load_kb(kb_dir)
        self.llm_client = llm_client
        self.extractor = NLPExtractor(self.schema, self.synonyms, self.llm_client)
        self.clarifier = Clarifier(self.schema, self.llm_client)
        self.narrator = Narrator(self.metadata, self.llm_client)
        self.sessions: Dict[str, SessionState] = {}

    def get_or_create_session(self, session_id: str) -> SessionState:
        if session_id not in self.sessions:
            self.sessions[session_id] = SessionState(session_id, self.schema)
        return self.sessions[session_id]

    def reset_session(self, session_id: str) -> None:
        if session_id in self.sessions:
            self.sessions[session_id].wm.reset()
            self.sessions[session_id].turns_count = 0
            self.sessions[session_id].attribute_attempts.clear()
            self.sessions[session_id].last_asked_attribute = None

    def process_message(self, session_id: str, message: str) -> Dict[str, Any]:
        """
        Memproses satu giliran pesan dari pengguna.
        Return payload terstandarisasi untuk API dan Fase 4.
        """
        # 1. Validasi panjang pesan
        if not message or len(message.strip()) == 0:
            return {
                "reply": "Pesan tidak boleh kosong. Ceritakan keluhan mesin motormu (tipe motor, gejala, dan kondisi saat terjadi).",
                "status": "needs_clarification",
                "facts": [],
                "explanation": [],
                "options": None,
                "asking": None,
                "meta": {
                    "patch": self.metadata.get("version", "1.0.0"),
                    "tanggalData": self.metadata.get("last_updated", "-"),
                    "sumber": self.metadata.get("sumber_pengetahuan", "Panduan Servis Resmi"),
                    "modeLLM": "fallback"
                }
            }

        if len(message) > MAX_MESSAGE_LENGTH:
            return {
                "reply": f"Pesan terlalu panjang (maksimal {MAX_MESSAGE_LENGTH} karakter). Harap persingkat pertanyaanmu.",
                "status": "needs_clarification",
                "facts": [],
                "explanation": [],
                "options": None,
                "asking": None,
                "meta": {
                    "patch": self.metadata.get("version", "1.0.0"),
                    "tanggalData": self.metadata.get("last_updated", "-"),
                    "sumber": self.metadata.get("sumber_pengetahuan", "Panduan Servis Resmi"),
                    "modeLLM": "fallback"
                }
            }

        session = self.get_or_create_session(session_id)
        session.turns_count += 1

        # Cek batas giliran per sesi
        if session.turns_count > MAX_TURNS_PER_SESSION:
            return {
                "reply": "Sesi telah mencapai batas maksimum giliran. Silakan ketik 'mulai ulang' untuk sesi baru.",
                "status": "needs_clarification",
                "facts": session.wm.export(),
                "explanation": [],
                "options": None,
                "asking": None,
                "meta": {
                    "patch": self.metadata.get("version", "1.0.0"),
                    "tanggalData": self.metadata.get("last_updated", "-"),
                    "sumber": self.metadata.get("sumber_pengetahuan", "Panduan Servis Resmi"),
                    "modeLLM": "fallback"
                }
            }

        msg_clean = message.strip().lower()

        # 2. Tangani perintah reset
        if msg_clean in RESET_KEYWORDS:
            self.reset_session(session_id)
            return {
                "reply": "Memori kerja sesi telah direset. Silakan mulai konsultasi baru dengan menyebutkan tipe motor dan gejala yang dialami.",
                "status": "needs_clarification",
                "facts": [],
                "explanation": [],
                "options": None,
                "asking": None,
                "meta": {
                    "patch": self.metadata.get("version", "1.0.0"),
                    "tanggalData": self.metadata.get("last_updated", "-"),
                    "sumber": self.metadata.get("sumber_pengetahuan", "Panduan Servis Resmi"),
                    "modeLLM": "fallback"
                }
            }

        # 2b. GUARDRAIL ISOLASI DOMAIN (MotoDoctorAI)
        # Menolak pertanyaan di luar topik teknis sepeda motor dengan arahan ramah untuk konsultasi kendaraan
        non_auto_keywords = [
            "resep", "nasi goreng", "masak", "makanan", "kambing", "ayam", "kue",
            "coding", "program", "python", "javascript", "html", "css", "buatkan web",
            "puisi", "pantun", "cerpen", "lagu", "film", "lirik", "game", "valorant",
            "pacar", "cinta", "jodoh", "presiden", "politik", "pemilu", "dpr",
            "cuaca", "kurs", "dollar", "crypto", "bitcoin", "saham", "artikel"
        ]
        auto_keywords = [
            "motor", "mesin", "busi", "cvt", "injeksi", "karbu", "oli", "rem", "ban",
            "stang", "knalpot", "starter", "aki", "accu", "bensin", "radiator", "kopling",
            "roller", "v-belt", "kompresi", "beat", "vario", "scoopy", "mio", "nmax",
            "pcx", "klotok", "brebet", "gredek", "ngempos", "mogok", "mati", "oleng",
            "goyang", "kasar", "asap", "ngebul", "spidometer", "mil", "kedip", "suara",
            "getar", "boros", "panas", "servis", "bengkel", "roda", "shock", "klep"
        ]
        is_explicit_non_auto = any(kw in msg_clean for kw in non_auto_keywords) and not any(kw in msg_clean for kw in auto_keywords)
        
        if is_explicit_non_auto:
            pesan_arahan = "Maaf, kepakaran saya khusus untuk mendiagnosis masalah teknis sepeda motor sesuai basis pengetahuan yang telah dipelajari. Apakah ada keluhan atau kendala terkait sepeda motor Anda yang ingin dikonsultasikan?"
            motodoctor_out = {
                "status_diagnosis": "Selesai",
                "pertanyaan_lanjutan": "Apakah ada keluhan atau kendala terkait sepeda motor Anda yang ingin dikonsultasikan?",
                "diagnosis_utama": None,
                "persentase_keyakinan": 0,
                "penyebab_komponen": [],
                "solusi_perbaikan": pesan_arahan
            }
            return {
                "reply": pesan_arahan,
                "status": "final",
                "facts": session.wm.export(),
                "explanation": [],
                "options": None,
                "asking": None,
                "motodoctor": motodoctor_out,
                "meta": {
                    "patch": self.metadata.get("version", "1.1.0"),
                    "tanggalData": self.metadata.get("last_updated", "-"),
                    "sumber": self.metadata.get("sumber_pengetahuan", "Panduan Servis Resmi"),
                    "modeLLM": "guardrail"
                }
            }

        # 3. Ekstraksi fakta dari pesan
        existing_facts = session.wm.export()
        extracted_facts, mode_extractor = self.extractor.extract(message, existing_facts)

        # Dukungan jawaban nomor pilihan (misal: '1', '4', 'nomor 2') saat atribut ditanyakan
        if session.last_asked_attribute and not any(f["attribute"] == session.last_asked_attribute for f in extracted_facts):
            import re
            num_match = re.search(r"^\s*(?:nomor|no\.?)?\s*(\d+)\s*$", msg_clean)
            if num_match:
                chosen_idx = int(num_match.group(1)) - 1
                attr_info = self.schema.get("objects", {}).get("ronde", {}).get("attributes", {}).get(session.last_asked_attribute, {})
                allowed = attr_info.get("allowed_values") or []
                if 0 <= chosen_idx < len(allowed):
                    extracted_facts.append({
                        "object": "ronde",
                        "attribute": session.last_asked_attribute,
                        "value": allowed[chosen_idx],
                        "cf": 1.0,
                        "source": "user"
                    })

        # 4. Tambahkan fakta ke memori kerja (koreksi nilai otomatis ditangani oleh WorkingMemory)
        for f in extracted_facts:
            session.wm.add_fact(Fact(
                object=f["object"],
                attribute=f["attribute"],
                value=f["value"],
                cf=f.get("cf", 1.0),
                source="user"
            ))

        # 5. Cek kelengkapan fakta wajib
        missing_attrs = missing_required_facts(session.wm)

        # 6. Loop klarifikasi jika fakta wajib belum lengkap
        if missing_attrs:
            target_attr = self.clarifier.get_next_missing_attribute(missing_attrs)
            
            # Hitung attempt untuk atribut target
            attempts = session.attribute_attempts.get(target_attr, 0) + 1
            session.attribute_attempts[target_attr] = attempts
            session.last_asked_attribute = target_attr

            clarification_question = self.clarifier.generate_clarification_question(
                attribute=target_attr,
                attempt_count=attempts,
                existing_facts=session.wm.export()
            )

            attr_info = self.schema.get("objects", {}).get("ronde", {}).get("attributes", {}).get(target_attr, {})
            options = attr_info.get("allowed_values", [])

            return {
                "reply": clarification_question,
                "status": "needs_clarification",
                "facts": session.wm.export(),
                "explanation": [],
                "options": options,
                "asking": target_attr,
                "meta": {
                    "patch": self.metadata.get("version", "1.0.0"),
                    "tanggalData": self.metadata.get("last_updated", "-"),
                    "sumber": self.metadata.get("sumber_pengetahuan", "Panduan Servis Resmi"),
                    "modeLLM": mode_extractor
                }
            }

        # 7. Semua fakta wajib lengkap -> Jalankan Forward Chaining
        inference_result = run_inference(session.wm, self.rules)
        kesimpulan = inference_result.get("kesimpulan", [])
        jejak = inference_result.get("jejak", [])

        # 8. Rangkai jawaban natural via Narrator
        all_facts = session.wm.export()
        reply_text, explanation_blocks, mode_narrator = self.narrator.generate_answer(
            facts=all_facts,
            kesimpulan=kesimpulan,
            jejak=jejak
        )

        overall_mode = "fallback" if (mode_extractor == "fallback" or mode_narrator == "fallback") else "llm"
        status_result = "final" if kesimpulan else "no_knowledge"

        return {
            "reply": reply_text,
            "status": status_result,
            "facts": all_facts,
            "explanation": explanation_blocks,
            "options": None,
            "asking": None,
            "meta": {
                "patch": self.metadata.get("version", "1.0.0"),
                "tanggalData": self.metadata.get("last_updated", "-"),
                "sumber": self.metadata.get("sumber_pengetahuan", "Panduan Servis Resmi"),
                "modeLLM": overall_mode
            }
        }

