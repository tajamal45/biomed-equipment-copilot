from ai.provider_interface import AIProvider, ProviderError, classify_error


class GroqProvider(AIProvider):
    name = "Groq"

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        if not self.api_key:
            raise ProviderError("GROQ_API_KEY is not configured (Streamlit secrets or environment).")
        try:
            from groq import Groq
        except ImportError as e:
            raise ProviderError("Groq SDK not installed. Run: pip install groq") from e
        try:
            client = Groq(api_key=self.api_key, timeout=60.0, max_retries=1)
            resp = client.chat.completions.create(
                model=self.model, temperature=0.1,
                messages=[{"role": "system", "content": system_prompt},
                          {"role": "user", "content": user_prompt}])
            return (resp.choices[0].message.content or "").strip()
        except Exception as e:
            raise classify_error(e, "Groq") from e
