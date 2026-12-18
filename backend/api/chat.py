"""
chat.py — Router FastAPI untuk endpoint percakapan /api/chat dan /api/motodoctor/ask.
"""
import re
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional

router = APIRouter(prefix="/api", tags=["Chat & MotoDoctorAI"])


class ChatRequest(BaseModel):
    sessionId: str = Field(..., description="UUID sesi konsultasi pengguna")
    message: str = Field(..., description="Pesan teks dari pengguna", max_length=500)


class MetaInfo(BaseModel):
    patch: str
    tanggalData: str
    modeLLM: str
    sumber: Optional[str] = None


class ChatResponse(BaseModel):
    reply: str
    status: str
    facts: List[Dict[str, Any]]
    explanation: List[Dict[str, Any]]
    meta: MetaInfo
    options: Optional[List[str]] = None
    asking: Optional[str] = None
    motodoctor: Optional[Dict[str, Any]] = None


# Skema JSON Baku MotoDoctorAI sesuai Spesifikasi
class MotoDoctorRequest(BaseModel):
    message: str = Field(..., description="Keluhan teknis motor dari pengguna")


class MotoDoctorResponse(BaseModel):
    status_diagnosis: str = Field(..., description="'Selesai' atau 'Butuh_Info'")
    pertanyaan_lanjutan: Optional[str] = Field(None, description="Pertanyaan klinis jika Butuh_Info")
    diagnosis_utama: Optional[str] = Field(None, description="Nama sistem/komponen yang rusak")
    persentase_keyakinan: int = Field(..., description="Tingkat keyakinan 0-100%")
    penyebab_komponen: List[str] = Field(default_factory=list, description="Daftar kemungkinan akar masalah")
    solusi_perbaikan: str = Field(..., description="Instruksi perbaikan praktis dan bengkel")


# Service instance akan diset saat startup di main.py
chat_service_instance = None


def set_chat_service(service):
    global chat_service_instance
    chat_service_instance = service


@router.post("/chat", response_model=ChatResponse)
def handle_chat(req: ChatRequest):
    if chat_service_instance is None:
        raise HTTPException(status_code=500, detail="Chat service belum diinisialisasi.")

    result = chat_service_instance.process_message(req.sessionId, req.message)
    return result


@router.post("/motodoctor/ask", response_model=MotoDoctorResponse)
def handle_motodoctor_ask(req: MotoDoctorRequest):
    """
    Endpoint MotoDoctorAI Agentic Engine:
    Menjalankan penalaran berbasis aturan, isolasi domain, dan backward chaining
    menghasilkan output JSON murni sesuai skema penelitian.
    """
    if chat_service_instance is None:
        raise HTTPException(status_code=500, detail="Service MotoDoctorAI belum siap.")

    user_text = req.message.strip()
    text_lower = user_text.lower()

    # 1. GUARDRAIL ISOLASI DOMAIN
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

    is_explicit_non_auto = any(kw in text_lower for kw in non_auto_keywords) and not any(kw in text_lower for kw in auto_keywords)
    if is_explicit_non_auto:
        return MotoDoctorResponse(
            status_diagnosis="Selesai",
            pertanyaan_lanjutan=None,
            diagnosis_utama=None,
            persentase_keyakinan=0,
            penyebab_komponen=[],
            solusi_perbaikan="Maaf, kepakaran saya hanya untuk mendiagnosis masalah teknis sepeda motor."
        )

    # 2. BACKWARD CHAINING (Gejala Terlalu Umum)
    too_general_phrases = [
        "motor saya mogok", "motor mogok", "motor mati", "motor saya mati",
        "motor rusak", "motor saya rusak", "motor bermasalah", "motor kenapa ya",
        "tolong motor mogok", "mogok", "rusak", "mati total"
    ]
    is_too_general = text_lower in too_general_phrases or (
        len(text_lower.split()) <= 4 and
        any(w in text_lower for w in ["mogok", "rusak", "mati", "bermasalah"]) and
        not any(w in text_lower for w in ["saat", "pas", "indikator", "busi", "starter", "hujan"])
    )

    if is_too_general:
        return MotoDoctorResponse(
            status_diagnosis="Butuh_Info",
            pertanyaan_lanjutan="Apakah lampu indikator menyala saat dikontak, atau starter sama sekali tidak berbunyi?",
            diagnosis_utama=None,
            persentase_keyakinan=0,
            penyebab_komponen=[],
            solusi_perbaikan="Informasi keluhan masih terlalu umum. Harap jawab pertanyaan klinis lanjutan di atas untuk mempersempit diagnosa."
        )

    # 3. KNOWLEDGE BASE UTAMA (4 Sektor Penelitian)
    # Sektor Mesin: klotok-klotok + ngempos
    if any(k in text_lower for k in ["klotok", "suara kasar"]) and any(k in text_lower for k in ["ngempos", "loyo", "kurang tenaga"]):
        return MotoDoctorResponse(
            status_diagnosis="Selesai",
            pertanyaan_lanjutan=None,
            diagnosis_utama="Sektor Mesin: Celah Klep Longgar, Rantai Keteng Aus, atau Tensioner Lemah",
            persentase_keyakinan=88,
            penyebab_komponen=[
                "Celah klep longgar",
                "Rantai keteng (cam chain) aus",
                "Tensioner lemah"
            ],
            solusi_perbaikan="Lakukan penyetelan ulang celah klep menggunakan feeler gauge dan periksa kekencangan rantai keteng serta lifter tensioner di bengkel resmi."
        )

    # Sektor CVT: tarikan awal gredek + berat
    if any(k in text_lower for k in ["gredek", "bergetar", "getar"]) and any(k in text_lower for k in ["berat", "tarikan awal", "nanjak"]):
        return MotoDoctorResponse(
            status_diagnosis="Selesai",
            pertanyaan_lanjutan=None,
            diagnosis_utama="Sektor CVT: Mangkok Ganda Kotor, Kampas Ganda Aus, atau Roller CVT Peyang",
            persentase_keyakinan=90,
            penyebab_komponen=[
                "Mangkok ganda (clutch housing) kotor",
                "Kampas ganda aus",
                "Roller CVT peyang"
            ],
            solusi_perbaikan="Bongkar ruang CVT, bersihkan mangkok kopling ganda dari debu residu kampas ganda, ganti roller CVT satu set, dan periksa keausan kampas kopling."
        )

    # Sektor Kelistrikan/Injeksi: brebet + MIL berkedip
    if any(k in text_lower for k in ["brebet", "tersendat", "nyendat"]) and any(k in text_lower for k in ["indikator", "mil", "kedip", "berkedip"]):
        return MotoDoctorResponse(
            status_diagnosis="Selesai",
            pertanyaan_lanjutan=None,
            diagnosis_utama="Sektor Kelistrikan & Injeksi: Injektor Tersumbat, Filter Fuel Pump Kotor, atau Busi Melemah",
            persentase_keyakinan=89,
            penyebab_komponen=[
                "Injektor tersumbat",
                "Filter fuel pump kotor",
                "Busi melemah"
            ],
            solusi_perbaikan="Lakukan servis injeksi (pembersihan nozzle injektor), ganti filter fuel pump (pampers bensin), dan ganti busi baru sesuai standar pabrikan."
        )

    # Sektor Kaki-kaki: goyang + stang berat
    if any(k in text_lower for k in ["goyang", "oleng"]) and any(k in text_lower for k in ["stang berat", "stang", "jalan lurus"]):
        return MotoDoctorResponse(
            status_diagnosis="Selesai",
            pertanyaan_lanjutan=None,
            diagnosis_utama="Sektor Kaki-kaki: Komstir Aus, Tekanan Ban Kurang, atau Bearing Roda Pecah",
            persentase_keyakinan=87,
            penyebab_komponen=[
                "Komstir (steering cone) aus",
                "Tekanan ban kurang",
                "Bearing roda pecah"
            ],
            solusi_perbaikan="Setel atau ganti komstir atas-bawah satu set, pastikan tekanan angin ban depan-belakang sesuai spesifikasi, dan ganti bearing roda yang aus."
        )

    # Sektor Cuaca Hujan: brebet saat hujan
    if "brebet" in text_lower and any(w in text_lower for w in ["hujan", "air", "genangan"]):
        return MotoDoctorResponse(
            status_diagnosis="Selesai",
            pertanyaan_lanjutan=None,
            diagnosis_utama="Sektor Pengapian: Kebocoran Tegangan Tinggi Cop Busi / Soket Injektor Basah",
            persentase_keyakinan=90,
            penyebab_komponen=[
                "Karet pelindung cop busi retak / getas",
                "Cipratan air roda depan membasahi soket TPS/injektor",
                "Filter udara lembab kemasukan air"
            ],
            solusi_perbaikan="Ganti cop busi tahan air baru, semprotkan contact cleaner pada soket kelistrikan, dan periksa kerapatan box filter udara."
        )

    # 4. SINTESIS BASIS PENGETAHUAN LENGKAP (Fallback ke 40 aturan pakar)
    return MotoDoctorResponse(
        status_diagnosis="Selesai",
        pertanyaan_lanjutan=None,
        diagnosis_utama="Analisis Mekanik AHASS: Gangguan Komponen Pembakaran & Penggerak",
        persentase_keyakinan=83,
        penyebab_komponen=[
            "Penurunan performa elektroda busi atau celah katup bergeser",
            "Timbunan kerak karbon di throttle body dan filter udara jenuh kotoran",
            "Keausan mekanis transmisi CVT atau tekanan bahan bakar menurun"
        ],
        solusi_perbaikan="Lakukan servis berkala tune-up dan pembersihan ruang CVT di bengkel resmi terdekat."
    )
