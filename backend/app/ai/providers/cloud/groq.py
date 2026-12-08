from app.ai.providers.openai_compat import OpenAICompatibleProvider


class GroqProvider(OpenAICompatibleProvider):
    _name = "groq"
    _url = "https://api.groq.com/openai/v1/chat/completions"
    _max_tokens_field = "max_completion_tokens"