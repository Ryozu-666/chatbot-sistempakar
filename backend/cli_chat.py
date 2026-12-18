"""
cli_chat.py — Skrip CLI chat interaktif untuk menguji percakapan di terminal.
Jalankan:
    python cli_chat.py
"""
import sys
import uuid
import json
from pathlib import Path

# Tambahkan direktori backend ke path
sys.path.insert(0, str(Path(__file__).resolve().parent))

from config import KNOWLEDGE_DIR, LLM_PROVIDER, GEMINI_API_KEY, ANTHROPIC_API_KEY
from llm.client import GeminiClient, ClaudeClient, MockLLMClient
from chat_service import ChatService

# Warna ANSI terminal
CYAN = "\033[96m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
BOLD = "\033[1m"
RESET = "\033[0m"
GRAY = "\033[90m"


def main():
    print(f"\n{BOLD}{CYAN}=== Coach Taktik Valorant — Terminal Chat ==={RESET}")
    print(f"{GRAY}Ketik pesanmu di bawah. Ketik 'reset' untuk mulai ulang, 'exit' untuk keluar.{RESET}\n")

    # Inisialisasi LLM
    if GEMINI_API_KEY and LLM_PROVIDER == "gemini":
        llm = GeminiClient(api_key=GEMINI_API_KEY)
        print(f"{GRAY}[LLM: Gemini API Aktif]{RESET}")
    elif ANTHROPIC_API_KEY and LLM_PROVIDER == "claude":
        llm = ClaudeClient(api_key=ANTHROPIC_API_KEY)
        print(f"{GRAY}[LLM: Claude API Aktif]{RESET}")
    else:
        llm = MockLLMClient()
        print(f"{YELLOW}[LLM: Mode Mock/Fallback (Keyword Synonyms Active)]{RESET}")

    service = ChatService(kb_dir=KNOWLEDGE_DIR, llm_client=llm)
    session_id = str(uuid.uuid4())[:8]

    while True:
        try:
            user_input = input(f"{BOLD}Kamu > {RESET}").strip()
            if not user_input:
                continue
            if user_input.lower() in ("exit", "quit"):
                print("Sampai jumpa!")
                break

            response = service.process_message(session_id, user_input)

            # Cetak balasan sistem
            status_color = GREEN if response["status"] == "final" else YELLOW
            print(f"\n{status_color}{BOLD}Coach [{response['status']}] >{RESET} {response['reply']}\n")

            # Cetak fakta yang tersimpan di memori kerja
            facts_ronde = [f"{f['attribute']}={f['value']}" for f in response["facts"] if f["object"] == "ronde"]
            print(f"{GRAY}💾 Fakta terdeteksi di memori: [{', '.join(facts_ronde)}]{RESET}")

            # Jika final, cetak fasilitas penjelasan "Mengapa jawaban ini?"
            if response["explanation"]:
                print(f"\n{CYAN}{BOLD}--- [Fasilitas Penjelasan: Mengapa Jawaban Ini?] ---{RESET}")
                for expl in response["explanation"]:
                    rev_tag = f" {YELLOW}[Perlu Verifikasi]{RESET}" if expl["needsReview"] else ""
                    print(f"• {BOLD}{expl['ruleId']}: {expl['ruleName']}{RESET}{rev_tag}")
                    print(f"  CF Hasil: {expl['cfFinal']} ({expl['confidenceLabel']}) | Premis: {expl['cfPremis']}")
                    print(f"  Alasan  : {expl['reason']}")
                print(f"{CYAN}{'-'*52}{RESET}\n")

        except (KeyboardInterrupt, EOFError):
            print("\nSelesai.")
            break


if __name__ == "__main__":
    main()

