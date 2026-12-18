/**
 * MotoDoctorAI - RAG Data Ingestion Script
 * Ingests "Rancang_Bangun_Sistem_Pakar_Diagnosis_Kerusakan_Me.pdf"
 * Chunks text using RecursiveCharacterTextSplitter and stores vectors into ChromaDB.
 */

import fs from "fs";
import path from "path";
import { fileURLToPath } from "url";
import { PDFLoader } from "@langchain/community/document_loaders/fs/pdf";
import { RecursiveCharacterTextSplitter } from "@langchain/textsplitters";
import { Chroma } from "@langchain/community/vectorstores/chroma";
import { GoogleGenerativeAIEmbeddings } from "@langchain/google-genai";
import { OpenAIEmbeddings } from "@langchain/openai";

// Resolve __dirname in ES Modules
const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

// 1. Konfigurasi Path Dokumen & Parameter RAG
const PDF_FILENAME = "Rancang_Bangun_Sistem_Pakar_Diagnosis_Kerusakan_Me.pdf";
const POSSIBLE_PATHS = [
  path.join(__dirname, "src", "docs", PDF_FILENAME),
  path.join(__dirname, PDF_FILENAME),
  path.join(process.cwd(), "src", "docs", PDF_FILENAME),
  path.join(process.cwd(), PDF_FILENAME)
];

const CHUNK_SIZE = 1000;
const CHUNK_OVERLAP = 200;
const COLLECTION_NAME = "motodoctor_knowledge";
const CHROMA_URL = process.env.CHROMA_URL || "http://localhost:8000";

/**
 * Inisialisasi Model Embedding (Mendukung Gemini atau OpenAI)
 */
function initializeEmbeddings() {
  if (process.env.GEMINI_API_KEY || process.env.GOOGLE_API_KEY) {
    console.log("[Embedding] Menggunakan Google Generative AI (text-embedding-004)...");
    return new GoogleGenerativeAIEmbeddings({
      apiKey: process.env.GEMINI_API_KEY || process.env.GOOGLE_API_KEY,
      modelName: "text-embedding-004",
    });
  }

  if (process.env.OPENAI_API_KEY) {
    console.log("[Embedding] Menggunakan OpenAI (text-embedding-3-small)...");
    return new OpenAIEmbeddings({
      openAIApiKey: process.env.OPENAI_API_KEY,
      modelName: "text-embedding-3-small",
    });
  }

  // Default fallback ke Google Gemini
  console.warn("[Warning] API Key belum diset di environment. Default ke GoogleGenerativeAIEmbeddings.");
  return new GoogleGenerativeAIEmbeddings({
    apiKey: process.env.GEMINI_API_KEY || "YOUR_API_KEY_HERE",
    modelName: "text-embedding-004",
  });
}

/**
 * Fungsi Utama Proses Data Ingestion ke ChromaDB
 */
async function runIngestion() {
  console.log("==================================================");
  console.log("  MotoDoctorAI - RAG Vector Ingestion Pipeline    ");
  console.log("==================================================");

  // A. Cari lokasi file PDF
  const resolvedPdfPath = POSSIBLE_PATHS.find(p => fs.existsSync(p));
  if (!resolvedPdfPath) {
    throw new Error(
      `File PDF "${PDF_FILENAME}" tidak ditemukan. Pastikan file berada di folder ./src/docs/ atau root proyek.`
    );
  }
  console.log(`[Loader] Menemukan file PDF di: ${resolvedPdfPath}`);

  // B. Ekstraksi Dokumen Menggunakan PDFLoader
  console.log("[Loader] Membaca dan mengekstrak halaman PDF...");
  const loader = new PDFLoader(resolvedPdfPath, { splitPages: true });
  const rawDocs = await loader.load();
  console.log(`[Loader] Sukses mengekstrak ${rawDocs.length} halaman dokumen.`);

  // C. Konfigurasi & Pemotongan Teks (Chunking)
  console.log(`[Splitter] Memotong dokumen (chunkSize: ${CHUNK_SIZE}, overlap: ${CHUNK_OVERLAP})...`);
  const textSplitter = new RecursiveCharacterTextSplitter({
    chunkSize: CHUNK_SIZE,
    chunkOverlap: CHUNK_OVERLAP,
    separators: ["\n\n", "\n", " ", ""],
  });

  const chunkedDocs = await textSplitter.splitDocuments(rawDocs);
  console.log(`[Splitter] Berhasil menghasilkan ${chunkedDocs.length} potongan teks (chunks).`);

  // D. Sanitasi & Penambahan Metadata
  chunkedDocs.forEach((doc, index) => {
    doc.metadata = {
      ...doc.metadata,
      chunk_id: index + 1,
      source_name: PDF_FILENAME,
      domain: "sistem_pakar_diagnosis_motor",
      ingested_at: new Date().toISOString()
    };
  });

  // Tampilkan sampel chunk pertama
  console.log("\n--- Sampel Data Chunk #1 ---");
  console.log(`Content Preview: ${chunkedDocs[0].pageContent.substring(0, 150).replace(/\n/g, " ")}...`);
  console.log("Metadata:", chunkedDocs[0].metadata);
  console.log("----------------------------\n");

  // E. Inisialisasi Embeddings & Vector Store ChromaDB
  const embeddings = initializeEmbeddings();

  console.log(`[ChromaDB] Menghubungkan ke ChromaDB (${CHROMA_URL})...`);
  console.log(`[ChromaDB] Menyimpan ${chunkedDocs.length} chunks ke collection "${COLLECTION_NAME}"...`);

  const vectorStore = await Chroma.fromDocuments(chunkedDocs, embeddings, {
    collectionName: COLLECTION_NAME,
    url: CHROMA_URL,
    collectionMetadata: {
      "hnsw:space": "cosine",
      description: "Knowledge Base MotoDoctorAI - Jurnal Diagnosis Motor",
    },
  });

  console.log(`\n[SUCCESS] Berhasil menyimpan ${chunkedDocs.length} chunks ke koleksi "${COLLECTION_NAME}" di ChromaDB!`);
  console.log("Vector store siap digunakan untuk Similarity Search / Retriever pada sistem RAG.");
  console.log("==================================================");

  return vectorStore;
}

// Jalankan pipeline ingestion
runIngestion().catch((error) => {
  console.error("\n[ERROR] Proses data ingestion gagal:", error.message || error);
  process.exit(1);
});

