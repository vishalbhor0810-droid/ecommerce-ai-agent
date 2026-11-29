"""
Lets DeepEval use Groq as its judge LLM instead of OpenAI.

DeepEval metrics (Faithfulness, Answer Relevancy, ...) ask a "judge" LLM to
score answers. By default that is OpenAI. Any class that inherits from
DeepEvalBaseLLM and implements these four methods can be used instead.
"""

import os

from dotenv import load_dotenv
from groq import AsyncGroq, Groq
from deepeval.models import DeepEvalBaseLLM

load_dotenv()

# Don't send usage data to DeepEval's servers
os.environ.setdefault("DEEPEVAL_TELEMETRY_OPT_OUT", "YES")

JUDGE_MODEL = "openai/gpt-oss-120b"


class GroqJudge(DeepEvalBaseLLM):

    def __init__(self, model_name=JUDGE_MODEL):
        self.model_name = model_name
        self.client = Groq(
            api_key=os.getenv("GROQ_API_KEY"),
            timeout=30,
            max_retries=4
            )
        self.async_client = AsyncGroq(
            api_key=os.getenv("GROQ_API_KEY"),
            timeout=30,
            max_retries=4
            )

    def load_model(self):
        return self.client

    def _request(self, prompt, schema):
        request = {
            "model": self.model_name,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0,
        }
        # DeepEval passes a Pydantic schema when it needs structured JSON back
        if schema is not None:
            request["response_format"] = {"type": "json_object"}
        return request

    @staticmethod
    def _parse(text, schema):
        if schema is None:
            return text
        return schema.model_validate_json(text)

    def generate(self, prompt, schema=None):
        response = self.client.chat.completions.create(**self._request(prompt, schema))
        return self._parse(response.choices[0].message.content, schema)

    async def a_generate(self, prompt, schema=None):
        response = await self.async_client.chat.completions.create(**self._request(prompt, schema))
        return self._parse(response.choices[0].message.content, schema)

    def get_model_name(self):
        return f"Groq ({self.model_name})"
