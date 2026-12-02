"""LLM backend adapters (Ollama local, OpenAI-compatible frontier pilot, and dry-run pipeline mode)."""

from asksecure.llm.client import LLMClient, LLMResponse

__all__ = ["LLMClient", "LLMResponse"]
