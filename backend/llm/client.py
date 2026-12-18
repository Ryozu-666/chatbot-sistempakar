"""
client.py — Abstraksi antarmuka tunggal untuk LLM provider (Gemini, Claude, Mock).
"""
import abc
import json
import logging
import time
import urllib.request
import urllib.error
from typing import Optional, Dict, Any, Callable

logger = logging.getLogger(__name__)


class LLMClientError(Exception):
    """Exception khusus untuk error komunikasi dengan LLM."""
    pass


class BaseLLMClient(abc.ABC):
    @abc.abstractmethod
    def complete(self, system: str, user: str, json_mode: bool = False) -> str:
        """Mengirim prompt ke LLM dan mengembalikan string jawaban."""
        pass


class GeminiClient(BaseLLMClient):
    def __init__(self, api_key: str, model: str = "gemini-1.5-flash", timeout: int = 10):
        self.api_key = api_key
        self.model = model
        self.timeout = timeout

    def complete(self, system: str, user: str, json_mode: bool = False) -> str:
        if not self.api_key:
            raise LLMClientError("GEMINI_API_KEY tidak dikonfigurasi di environment variable.")

        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent?key={self.api_key}"
        
        prompt_text = f"{system}\n\n[USER INPUT]:\n{user}" if system else user
        
        generation_config: Dict[str, Any] = {
            "temperature": 0.0,
        }
        if json_mode:
            generation_config["responseMimeType"] = "application/json"

        payload = {
            "contents": [
                {
                    "parts": [{"text": prompt_text}]
                }
            ],
            "generationConfig": generation_config
        }

        data_bytes = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=data_bytes,
            headers={"Content-Type": "application/json"},
            method="POST"
        )

        # Retry logic: max 2 retry dengan backoff bertahap (1s, 2s)
        max_retries = 2
        last_error = None
        for attempt in range(max_retries + 1):
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as response:
                    res_body = response.read().decode("utf-8")
                    res_json = json.loads(res_body)
                    candidates = res_json.get("candidates", [])
                    if not candidates:
                        raise LLMClientError("Tidak ada respon candidate dari Gemini API.")
                    parts = candidates[0].get("content", {}).get("parts", [])
                    if not parts:
                        raise LLMClientError("Respon teks kosong dari Gemini API.")
                    return parts[0].get("text", "").strip()
            except urllib.error.HTTPError as e:
                status_code = e.code
                last_error = f"HTTP Error {status_code}"
                if status_code in (429, 503) and attempt < max_retries:
                    time.sleep(attempt + 1)
                    continue
                raise LLMClientError(f"Gemini API gagal ({status_code}).")
            except Exception as e:
                last_error = str(e)
                if attempt < max_retries:
                    time.sleep(attempt + 1)
                    continue
                raise LLMClientError("Koneksi ke LLM timeout atau gagal.")

        raise LLMClientError(f"LLM request gagal setelah retry: {last_error}")


class ClaudeClient(BaseLLMClient):
    def __init__(self, api_key: str, model: str = "claude-3-5-sonnet-20241022", timeout: int = 10):
        self.api_key = api_key
        self.model = model
        self.timeout = timeout

    def complete(self, system: str, user: str, json_mode: bool = False) -> str:
        if not self.api_key:
            raise LLMClientError("ANTHROPIC_API_KEY tidak dikonfigurasi di environment variable.")

        url = "https://api.anthropic.com/v1/messages"
        payload = {
            "model": self.model,
            "max_tokens": 1024,
            "temperature": 0.0,
            "system": system,
            "messages": [{"role": "user", "content": user}]
        }

        data_bytes = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=data_bytes,
            headers={
                "Content-Type": "application/json",
                "x-api-key": self.api_key,
                "anthropic-version": "2023-06-01"
            },
            method="POST"
        )

        max_retries = 2
        for attempt in range(max_retries + 1):
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as response:
                    res_body = response.read().decode("utf-8")
                    res_json = json.loads(res_body)
                    contents = res_json.get("content", [])
                    if not contents:
                        raise LLMClientError("Respon teks kosong dari Claude API.")
                    return contents[0].get("text", "").strip()
            except urllib.error.HTTPError as e:
                status_code = e.code
                if status_code in (429, 529, 503) and attempt < max_retries:
                    time.sleep(attempt + 1)
                    continue
                raise LLMClientError(f"Claude API gagal ({status_code}).")
            except Exception:
                if attempt < max_retries:
                    time.sleep(attempt + 1)
                    continue
                raise LLMClientError("Koneksi ke LLM timeout atau gagal.")


class MockLLMClient(BaseLLMClient):
    """Mock client untuk unit testing deterministik tanpa network."""
    def __init__(self, handler: Optional[Callable[[str, str, bool], str]] = None):
        self.handler = handler
        self.calls: list = []

    def complete(self, system: str, user: str, json_mode: bool = False) -> str:
        self.calls.append({"system": system, "user": user, "json_mode": json_mode})
        if self.handler:
            return self.handler(system, user, json_mode)
        return "[]" if json_mode else "Mock response"

