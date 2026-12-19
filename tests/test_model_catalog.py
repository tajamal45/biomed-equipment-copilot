import unittest
from types import SimpleNamespace as NS
from ai.model_catalog import list_models, parse_gemini_models, parse_groq_models
from ai.provider_interface import ProviderError


class TestModelCatalog(unittest.TestCase):
    def test_groq_filters_non_chat(self):
        models = [NS(id="llama-3.3-70b-versatile"), NS(id="whisper-large-v3"),
                  NS(id="llama-guard-4-12b"), NS(id="openai/gpt-oss-120b")]
        self.assertEqual(parse_groq_models(models),
                         ["llama-3.3-70b-versatile", "openai/gpt-oss-120b"])

    def test_gemini_filters_and_strips_prefix(self):
        models = [NS(name="models/gemini-2.5-flash", supported_actions=["generateContent"]),
                  NS(name="models/text-embedding-004", supported_actions=["embedContent"]),
                  NS(name="models/imagen-4", supported_actions=["generateContent"])]
        self.assertEqual(parse_gemini_models(models), ["gemini-2.5-flash"])

    def test_no_key_clear_error(self):
        with self.assertRaises(ProviderError):
            list_models("Groq", None)
        with self.assertRaises(ProviderError):
            list_models("Gemini", "")


if __name__ == "__main__":
    unittest.main()
