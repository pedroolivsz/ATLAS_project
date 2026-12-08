from app.ai.providers.openai_compat import OpenAICompatibleProvider


class GeminiProvider(OpenAICompatibleProvider):
    _name = "gemini"
    _url = "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"