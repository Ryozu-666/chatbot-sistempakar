/**
 * mockData.js — Data tiruan lengkap Pakar Diagnosis Mesin Motor
 */

export const MOCK_GREETING = {
  id: "greeting",
  sender: "system",
  status: "greeting",
  text: `Selamat datang di MotoDoctor AI (Pakar Diagnosis Mesin Motor 4-Tak).
Ceritakan keluhan motor Anda untuk mengetahui perkiraan kerusakan, tingkat urgensi keselamatan, dan langkah penanganan yang aman.

Contoh keluhan:
- "Motor matic saya brebet pas ditarik gas (saat akselerasi)"
- "Vario tarikan berat dan bergetar (gredek) waktu digas"
- "Mesin motor sangat panas dan lampu indikator menyala"

Rekomendasi disusun berdasarkan Buku Manual Pemilik & Panduan Servis Resmi Pabrikan. Demi keselamatan, hindari membongkar sistem injeksi, kelistrikan, atau rem sendiri.`,
  time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
  facts: [],
  explanation: [],
  meta: {
    patch: "1.0.0",
    sumber: "Buku Manual Pemilik & Panduan Servis Resmi",
    tanggalData: "2026-10-29",
    modeLLM: "llm"
  }
};

export const MOCK_CLARIFICATION_RESPONSE = {
  reply: "Kapan kondisi gejala tersebut biasanya muncul? Pilihan: mesin_dingin, mesin_panas, saat_akselerasi, saat_idle, saat_hujan.",
  status: "needs_clarification",
  options: ["mesin_dingin", "mesin_panas", "saat_akselerasi", "saat_idle", "saat_hujan"],
  asking: "kondisi_muncul",
  facts: [
    { object: "ronde", attribute: "tipe_motor", value: "matic", cf: 1.0, source: "user" },
    { object: "ronde", attribute: "gejala_utama", value: "brebet", cf: 1.0, source: "user" }
  ],
  explanation: [],
  meta: {
    patch: "1.0.0",
    sumber: "Buku Manual Pemilik & Panduan Servis Resmi",
    tanggalData: "2026-10-29",
    modeLLM: "llm"
  }
};

export const MOCK_FINAL_RESPONSE = {
  reply: `Berikut adalah hasil diagnosis mesin motor Anda:

- Tingkat Urgensi: [SEGERA PERIKSA]
- Diagnosis (Keyakinan Tinggi): Penyumbatan lubang injektor atau filter udara kotor sehingga pasokan bahan bakar dan udara terganggu saat gas dibuka
- Urgensi (Keyakinan Tinggi): segera_periksa

Peringatan Keselamatan: Hindari membongkar sistem injeksi, kelistrikan, atau rem sendiri. Segera bawa ke bengkel terdekat.

Sumber Data: Buku Manual Pemilik & Panduan Servis Resmi Pabrikan 4-Tak Injeksi (2026-10-29).`,
  status: "final",
  options: null,
  asking: null,
  facts: [
    { object: "ronde", attribute: "tipe_motor", value: "matic", cf: 1.0, source: "user" },
    { object: "ronde", attribute: "gejala_utama", value: "brebet", cf: 1.0, source: "user" },
    { object: "ronde", attribute: "kondisi_muncul", value: "saat_akselerasi", cf: 1.0, source: "user" },
    { object: "saran", attribute: "diagnosis", value: "Penyumbatan lubang injektor atau filter udara kotor sehingga pasokan bahan bakar dan udara terganggu saat gas dibuka", cf: 0.82, source: "R01" },
    { object: "saran", attribute: "urgensi", value: "segera_periksa", cf: 0.82, source: "R01" }
  ],
  explanation: [
    {
      ruleId: "R01",
      ruleName: "Injektor atau Filter Udara Kotor saat Akselerasi",
      triggerFacts: [
        { object: "ronde", attribute: "tipe_motor", value: "matic", cf: 1.0 },
        { object: "ronde", attribute: "gejala_utama", value: "brebet", cf: 1.0 },
        { object: "ronde", attribute: "kondisi_muncul", value: "saat_akselerasi", cf: 1.0 }
      ],
      conclusion: {
        object: "saran",
        attribute: "diagnosis",
        value: "Penyumbatan lubang injektor atau filter udara kotor sehingga pasokan bahan bakar dan udara terganggu saat gas dibuka"
      },
      cfPremis: 1.0,
      cfRule: 0.82,
      cfFinal: 0.82,
      confidenceLabel: "Tinggi",
      reason: "Saat tuas gas ditarik, debit udara meningkat namun lubang injektor yang tersumbat deposit membuat rasio campuran bahan bakar terlalu miskin, memicu gejala tersendat.",
      status: "terverifikasi",
      needsReview: false
    }
  ],
  meta: {
    patch: "1.0.0",
    sumber: "Buku Manual Pemilik & Panduan Servis Resmi",
    tanggalData: "2026-10-29",
    modeLLM: "llm"
  }
};

export const MOCK_NO_KNOWLEDGE_RESPONSE = {
  reply: "Sistem belum memiliki basis pengetahuan diagnosis untuk kombinasi keluhan ini. Silakan konsultasikan langsung ke bengkel resmi terdekat.",
  status: "no_knowledge",
  options: null,
  asking: null,
  facts: [
    { object: "ronde", attribute: "tipe_motor", value: "sport", cf: 1.0, source: "user" },
    { object: "ronde", attribute: "gejala_utama", value: "boros_bbm", cf: 1.0, source: "user" },
    { object: "ronde", attribute: "kondisi_muncul", value: "saat_hujan", cf: 1.0, source: "user" }
  ],
  explanation: [],
  meta: {
    patch: "1.0.0",
    sumber: "Buku Manual Pemilik & Panduan Servis Resmi",
    tanggalData: "2026-10-29",
    modeLLM: "fallback"
  }
};
