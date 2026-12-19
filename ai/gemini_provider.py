from ai.provider_interface import AIProvider, ProviderError, classify_error


class GeminiProvider(AIProvider):
    name = "Gemini"

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        if not self.api_key:
            raise ProviderError("GEMINI_API_KEY is not configured (Streamlit secrets or environment).")
        try:
            from google import genai
            from google.genai import types
        except ImportError as e:
            raise ProviderError("Google GenAI SDK not installed. Run: pip install google-genai") from e
        try:
            client = genai.Client(api_key=self.api_key)
            resp = client.models.generate_content(
                model=self.model, contents=user_prompt,
                config=types.GenerateContentConfig(system_instruction=system_prompt, temperature=0.1))
            return (resp.text or "").strip()
        except Exception as e:
            raise classify_error(e, "Gemini") from e
