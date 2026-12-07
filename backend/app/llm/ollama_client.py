"""Ollama local LLM client with grounded prompting and explicit error handling."""

import time
from dataclasses import dataclass
from typing import List, Optional
import httpx

from app.core.config import get_settings
from app.core.logging import logger
from app.retrieval.retriever import RetrievedChunk

GROUNDED_SYSTEM_PROMPT = """You are DocuEval, an evidence-grounded document assistant.

Answer questions using only the supplied retrieved document context.

Never use outside knowledge to fill missing information.

Never invent policies, figures, dates, conditions, quotations, page numbers, or document references.

If the supplied evidence is insufficient, ambiguous, or contradictory, explicitly state that you cannot determine the answer from the available documents.

Provide citations only for evidence that directly supports your answer.

Distinguish between facts directly stated in documents and reasonable interpretations.

If multiple documents disagree, explain the conflict rather than selecting an unsupported answer."""

GENERAL_SYSTEM_PROMPT = """You are DocuEval AI, a helpful, accurate, and concise assistant.

Answer general knowledge questions clearly and accurately.

Do not claim to be citing user documents when answering in general conversation mode."""


class OllamaError(Exception):
    """Base error for Ollama failures."""


class OllamaUnavailableError(OllamaError):
    """Raised when Ollama server cannot be reached."""


class ModelNotInstalledError(OllamaError):
    """Raised when the requested Ollama model is not pulled."""


class OllamaTimeoutError(OllamaError):
    """Raised when Ollama generation times out."""


class OllamaInvalidResponseError(OllamaError):
    """Raised when Ollama returns malformed or empty response."""


@dataclass
class LLMGenerationResult:
    answer: str
    model_used: str
    latency_ms: float


def build_context_prompt(query: str, chunks: List[RetrievedChunk], max_chars: int = 12000) -> str:
    """Build a bounded context prompt from retrieved chunks."""
    sections: List[str] = []
    total_len = 0
    for idx, chunk in enumerate(chunks, start=1):
        page_info = f"Page {chunk.page_number}" if chunk.page_number is not None else "Page unavailable"
        header = f"[Source {idx}] Document: {chunk.document_name} | {page_info} | Chunk: {chunk.chunk_id}"
        block = f"{header}\n{chunk.text}\n"
        if total_len + len(block) > max_chars and sections:
            break
        sections.append(block)
        total_len += len(block)

    context_str = "\n---\n".join(sections)
    return (
        f"Retrieved Document Context:\n\n{context_str}\n\n"
        f"Question: {query}\n\n"
        "Answer using ONLY the retrieved document context above. "
        "Cite sources as [Source N] where appropriate. "
        "If the context does not contain enough information, state: "
        '"I could not find sufficient evidence in the available documents to answer this question."'
    )


class OllamaService:
    """Client for local Ollama inference."""

    def __init__(
        self,
        base_url: Optional[str] = None,
        model: Optional[str] = None,
        timeout_seconds: Optional[int] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ):
        settings = get_settings()
        self.base_url = (base_url or settings.OLLAMA_BASE_URL).rstrip("/")
        self.model = model or settings.OLLAMA_MODEL
        self.timeout_seconds = timeout_seconds or settings.OLLAMA_TIMEOUT_SECONDS
        self.temperature = settings.OLLAMA_TEMPERATURE if temperature is None else temperature
        self.max_tokens = max_tokens or settings.OLLAMA_MAX_TOKENS

    def check_availability(self, model_name: Optional[str] = None) -> dict:
        target_model = model_name or self.model
        try:
            with httpx.Client(timeout=3.0) as client:
                resp = client.get(f"{self.base_url}/api/tags")
                resp.raise_for_status()
                models = [m.get("name", "") for m in resp.json().get("models", [])]
                installed = any(
                    m == target_model or m.startswith(f"{target_model}:")
                    for m in models
                )
                return {
                    "reachable": True,
                    "model_installed": installed,
                    "configured_model": target_model,
                    "available_models": models,
                }
        except Exception as exc:
            return {
                "reachable": False,
                "model_installed": False,
                "configured_model": target_model,
                "available_models": [],
                "error": str(exc),
            }

    def _call_ollama_chat(
        self,
        messages: List[dict],
        target_model: str,
    ) -> LLMGenerationResult:
        payload = {
            "model": target_model,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": self.temperature,
                "num_predict": self.max_tokens,
            },
        }

        t0 = time.perf_counter()
        try:
            with httpx.Client(timeout=float(self.timeout_seconds)) as client:
                resp = client.post(f"{self.base_url}/api/chat", json=payload)
        except httpx.TimeoutException as exc:
            raise OllamaTimeoutError(
                f"Ollama request timed out after {self.timeout_seconds}s for model '{target_model}'."
            ) from exc
        except httpx.ConnectError as exc:
            raise OllamaUnavailableError(
                f"Ollama server is not reachable at {self.base_url}. Please start Ollama."
            ) from exc
        except Exception as exc:
            raise OllamaUnavailableError(f"Failed to communicate with Ollama: {exc}") from exc

        if resp.status_code == 404:
            raise ModelNotInstalledError(
                f"Model '{target_model}' is not installed in Ollama. Run: ollama pull {target_model}"
            )
        if resp.status_code != 200:
            detail = resp.text[:300]
            if "not found" in detail.lower():
                raise ModelNotInstalledError(
                    f"Model '{target_model}' is not installed in Ollama. Run: ollama pull {target_model}"
                )
            raise OllamaError(f"Ollama returned HTTP {resp.status_code}: {detail}")

        try:
            data = resp.json()
        except Exception as exc:
            raise OllamaInvalidResponseError(f"Ollama returned invalid JSON: {exc}") from exc

        if data.get("error"):
            raise OllamaError(f"Ollama model error: {data['error']}")

        content = (data.get("message") or {}).get("content", "").strip()
        if not content:
            raise OllamaInvalidResponseError(
                f"Ollama model '{target_model}' returned an empty response."
            )

        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        logger.info("Ollama generated answer using %s in %.1f ms", target_model, latency_ms)
        return LLMGenerationResult(answer=content, model_used=target_model, latency_ms=latency_ms)

    def generate_answer(
        self,
        query: str,
        chunks: List[RetrievedChunk],
        model: Optional[str] = None,
        history: Optional[List[dict]] = None,
    ) -> LLMGenerationResult:
        target_model = model or self.model
        user_prompt = build_context_prompt(query, chunks)
        messages = [{"role": "system", "content": GROUNDED_SYSTEM_PROMPT}]
        if history:
            messages.extend(history)
        messages.append({"role": "user", "content": user_prompt})
        return self._call_ollama_chat(messages, target_model)

    def generate_general_answer(
        self,
        query: str,
        model: Optional[str] = None,
        history: Optional[List[dict]] = None,
    ) -> LLMGenerationResult:
        target_model = model or self.model
        messages = [{"role": "system", "content": GENERAL_SYSTEM_PROMPT}]
        if history:
            messages.extend(history)
        messages.append({"role": "user", "content": query})
        return self._call_ollama_chat(messages, target_model)


def get_ollama_service() -> OllamaService:
    return OllamaService()
