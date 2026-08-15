"""
LLM Provider Module

Abstraction layer for LLM interaction. Currently supports Google Gemini.
Handles API calls, error handling, and structured output parsing.
"""

import json
import os
from typing import Dict, Any, Optional


def create_provider(api_key: str = None, model: str = "gemini-2.0-flash"):
    """
    Create an LLM provider instance.

    Args:
        api_key: Gemini API key. Falls back to GEMINI_API_KEY env var.
        model: Model name to use.

    Returns:
        GeminiProvider instance.
    """
    key = api_key or os.environ.get("GEMINI_API_KEY", "")
    return GeminiProvider(api_key=key, model=model)


class GeminiProvider:
    """Google Gemini LLM provider."""

    def __init__(self, api_key: str, model: str = "gemini-2.0-flash"):
        self.api_key = api_key
        self.model = model
        self._client = None

    @property
    def is_available(self) -> bool:
        """Check if the LLM provider is configured and available."""
        return bool(self.api_key and self.api_key != "your_gemini_api_key_here")

    def _get_client(self):
        """Lazy-initialize the Gemini client."""
        if self._client is None:
            if not self.is_available:
                raise ValueError(
                    "Gemini API key not configured. "
                    "Set GEMINI_API_KEY in .env file."
                )
            import google.generativeai as genai
            genai.configure(api_key=self.api_key)
            self._client = genai.GenerativeModel(self.model)
        return self._client

    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.3,
    ) -> Dict[str, Any]:
        """
        Generate text using the LLM.

        Args:
            system_prompt: System-level instructions.
            user_prompt: The section-specific prompt with evidence context.
            temperature: Generation temperature (lower = more deterministic).

        Returns:
            Parsed JSON response with section_content, claims, warnings.

        Raises:
            ValueError: If API key is not configured.
            RuntimeError: If the API call fails.
        """
        client = self._get_client()

        full_prompt = f"{system_prompt}\n\n{user_prompt}"

        try:
            response = client.generate_content(
                full_prompt,
                generation_config={
                    "temperature": temperature,
                    "max_output_tokens": 4096,
                    "response_mime_type": "application/json",
                },
            )

            # Parse the JSON response
            text = response.text.strip()
            result = json.loads(text)

            # Ensure expected structure
            if "section_content" not in result:
                result["section_content"] = text
            if "claims" not in result:
                result["claims"] = []
            if "warnings" not in result:
                result["warnings"] = []

            return result

        except json.JSONDecodeError as e:
            # If JSON parsing fails, wrap the text response
            return {
                "section_content": response.text if 'response' in dir() else "",
                "claims": [],
                "warnings": [f"LLM response was not valid JSON: {str(e)}"],
            }
        except Exception as e:
            raise RuntimeError(f"LLM generation failed: {str(e)}") from e

    def generate_text_only(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.3,
    ) -> str:
        """
        Generate text without JSON structure (for simpler prompts).

        Returns:
            Raw text response.
        """
        client = self._get_client()
        full_prompt = f"{system_prompt}\n\n{user_prompt}"

        try:
            response = client.generate_content(
                full_prompt,
                generation_config={
                    "temperature": temperature,
                    "max_output_tokens": 4096,
                },
            )
            return response.text.strip()
        except Exception as e:
            raise RuntimeError(f"LLM generation failed: {str(e)}") from e
