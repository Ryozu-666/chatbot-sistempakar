# MotoDoctor AI — Sistem Pakar Diagnosis Kerusakan Mesin Sepeda Motor

Aplikasi chatbot sistem pakar berbasis web untuk membantu diagnosis awal kerusakan mesin sepeda motor 4-tak (matic, bebek, dan sport). Sistem ini memadukan **Mesin Inferensi Forward Chaining + Certainty Factor** sebagai pengambil keputusan utama dengan **Gemini API** untuk pemahaman bahasa alami (NLP) dan penyusunan penjelasan konsultasi.

---

## Fitur Utama

- **Arsitektur Hybrid Expert System**: Keputusan diagnosis dan tingkat urgensi keselamatan ditentukan 100% oleh mesin aturan (*Forward Chaining*), bukan tebakan bebas LLM.
- **Integrasi Gemini API + Fallback Mode**: Mendukung ekstraksi keluhan bahasa bebas dan penyusunan narasi konsultasi via Gemini API (`gemini-3.5-flash-lite`), serta tetap berfungsi normal menggunakan pencocokan sinonim dan templat jika API tidak aktif.
- **Basis Pengetahuan Komprehensif**:
  - Representasi fakta **OAV (Object–Attribute–Value)** pada `backend/knowledge/facts_schema.json`.
  - **57 kaidah produksi `IF-THEN`** beserta nilai **Certainty Factor (CF)** pada `backend/knowledge/rules.json` (mencakup 120/120 kombinasi `tipe_motor × gejala_utama × kondisi_muncul`).
  - Kamus sinonim bahasa sehari-hari pengendara pada `backend/knowledge/synonyms.json`.
- **Chaining Urgensi Keselamatan**: Evaluasi berantai otomatis ke tiga tingkat urgensi (`BERHENTI SEKARANG`, `SEGERA PERIKSA`, `AMAN LANJUT`).
- **Transparansi Penalaran**:
  - **Panel Memori Kerja**: Menampilkan fakta aktif OAV beserta tombol koreksi fakta.
  - **Panel Mengapa Jawaban Ini?**: Menampilkan jejak inferensi aturan yang terpicu, premis `IF`, kesimpulan `THEN`, nilai CF, dan alasan mekanik.
- **Clarification Loop & Domain Isolation Guardrail**: Bertanya satu per satu jika gejala belum lengkap, serta menolak pertanyaan di luar topik teknis sepeda motor dengan arahan kembali ke konsultasi kendaraan.

---

## Arsitektur Sistem

```text
Pengguna (React + Vite UI)
        │
        ▼  POST /api/chat
FastAPI Backend (backend/chat_service.py)
  ├── 1. Domain Isolation Guardrail
  ├── 2. NLP Extractor (Gemini API / Fallback Sinonim) ──▶ Validasi Skema OAV
  ├── 3. Working Memory (OAV) & Clarification Loop
  ├── 4. Forward Chaining Engine + Certainty Factor (57 Aturan IF-THEN)
  └── 5. Narrator (Gemini API / Template Fallback) + Explainer Deterministik
```

---

## Struktur Direktori

```text
Chatbot-SistemPakar/
├── backend/
│   ├── api/                # Endpoint FastAPI (/api/chat, /api/motodoctor/ask)
│   ├── inference/          # Working memory OAV, Forward Chaining, CF, Explainer
│   ├── knowledge/          # facts_schema.json, rules.json (57 aturan), synonyms.json
│   ├── knowledge_base/     # Loader & validator basis pengetahuan
│   ├── llm/                # Client Gemini, Claude, dan Mock LLM
│   ├── nlp/                # Extractor, Clarifier, dan Narrator
│   ├── prompts/            # System prompt untuk extractor, narrator, guardrail
│   ├── tests/              # 31 unit tests (pytest)
│   ├── chat_service.py     # Orkestrator percakapan & sesi
│   ├── config.py           # Konfigurasi environment (.env loader native)
│   └── main.py             # Entry point FastAPI
├── frontend/
│   ├── src/
│   │   ├── components/     # Header, ChatArea, MessageItem, MemoryPanel, WhyPanel, Icons
│   │   ├── services/       # Klien HTTP ke /api/chat
│   │   ├── tests/          # 8 unit tests komponen (Vitest)
│   │   ├── App.jsx
│   │   └── index.css       # Desain Utilitarian Dark & responsif mobile
│   └── package.json
├── package.json            # Script menjalankan backend + frontend bersamaan
├── run.bat / run.ps1       # Launcher cepat Windows
└── .gitignore
```

---

## Prasyarat

- **Python 3.10+** (disarankan virtual environment `.venv`)
- **Node.js 18+** dan `npm`
- **Gemini API Key** (opsional — jika kosong, sistem otomatis berjalan pada mode fallback rule engine)

---

## Instalasi & Konfigurasi

### 1. Clone Repositori
```bash
git clone https://github.com/Ryozu-666/chatbot-sistempakar.git
cd chatbot-sistempakar
```

### 2. Setup Backend (Python)
```powershell
python -m venv .venv
.\.venv\Scripts\pip.exe install -r backend\requirements.txt
```

Buat file `backend/.env` (salin dari `backend/.env.example`) dan isi API key Anda:
```env
GEMINI_API_KEY=masukkan_api_key_gemini_anda
LLM_PROVIDER=gemini
LLM_MODEL=gemini-3.5-flash-lite
APP_ENV=development
MAX_MESSAGE_LENGTH=500
MAX_TURNS_PER_SESSION=30
CF_THRESHOLD_HIGH=0.8
CF_THRESHOLD_MEDIUM=0.6
```

### 3. Setup Frontend & Root Dependencies (Node.js)
```bash
npm install
npm --prefix frontend install
```

---

## Menjalankan Aplikasi

Jalankan Backend (port `8000`) dan Frontend (port `5173`) secara bersamaan dengan satu perintah:

```bash
npm run dev
```

Atau jalankan script launcher di Windows:
- PowerShell: `.\run.ps1`
- Command Prompt / Explorer: `run.bat`

Setelah aktif, buka browser di:
- **Aplikasi Web**: `http://localhost:5173`
- **Dokumentasi API (Swagger)**: `http://localhost:8000/docs`

---

## Menjalankan Pengujian (Unit Tests)

```bash
# Backend (31 tests — Forward Chaining, Working Memory, KB Loader, NLP & Guardrail)
npm run test:backend

# Frontend (8 tests — Komponen UI Chat, MemoryPanel, WhyPanel)
npm run test:frontend

# Jalankan seluruh test suite
npm test
```

---

## Lisensi & Kredit

Dikembangkan sebagai **Tugas Proyek Akhir Mata Kuliah Sistem Pakar — Universitas Yatsi Madani**.  
Basis pengetahuan disusun dari Buku Manual Pemilik & Panduan Servis Resmi Pabrikan Sepeda Motor 4-Tak Injeksi.
