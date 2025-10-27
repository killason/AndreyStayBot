from groq import Groq

class GroqChat:
    def __init__(self, api_key: str | None, model: str):
        self.client = Groq(api_key=api_key) if api_key else None
        self.model = model

    def complete(self, prompt: str, system: str | None = None) -> str:
        if not self.client:
            return "(AI отключён)"
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})

        resp = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=0.7,
        )
        return resp.choices[0].message.content.strip()
