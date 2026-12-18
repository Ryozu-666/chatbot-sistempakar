import { PDFLoader } from "@langchain/community/document_loaders/fs/pdf";
import { RecursiveCharacterTextSplitter } from "langchain/text_splitter";

async function prosesBukuManual() {
  try {
    // 1. Inisialisasi Loader dan muat dokumen PDF
    const loader = new PDFLoader("src/docs/Rancang_Bangun_Sistem_Pakar_Diagnosis_Kerusakan_Me.pdf");
    const rawDocs = await loader.load();
    console.log(`Berhasil memuat ${rawDocs.length} halaman PDF.`);

    // 2. Konfigurasi Text Splitter
    const textSplitter = new RecursiveCharacterTextSplitter({
      chunkSize: 1000,      // Maksimal 1000 karakter per potongan
      chunkOverlap: 200,    // Mempertahankan 200 karakter irisan antar potongan
      separators: ["\n\n", "\n", " ", ""], // Prioritas pemisahan: Paragraf -> Baris -> Kata
    });

    // 3. Eksekusi pemotongan teks menjadi Chunks
    const chunks = await textSplitter.splitDocuments(rawDocs);

    console.log(`Total potongan teks (chunks) yang dihasilkan: ${chunks.length}`);
    
    // Menampilkan sampel data pertama
    console.log("===================================");
    console.log("Sampel Chunk #1:\n", chunks[0].pageContent);
    console.log("Metadata:", chunks[0].metadata); 
    console.log("===================================");

    return chunks;
  } catch (error) {
    console.error("Gagal memproses file PDF:", error);
  }
}

// Jalankan fungsi
prosesBukuManual();

