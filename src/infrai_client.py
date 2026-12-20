import json
import os
import time
import uuid
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from openai import OpenAI


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(f"Infrai request rejected: {code}")
        self.code = code
        self.detail = detail
        self.status = status


class InfraiClient:
    def __init__(self, api_key: str | None = None, base_url="https://api.infrai.cc/v1"):
        self.api_key = api_key or os.environ["INFRAI_API_KEY"]
        self.base_url = base_url.rstrip("/")
        self.openai = OpenAI(api_key=self.api_key, base_url=base_url)

    def _request(self, path: str, payload: dict[str, Any], method: str = "POST") -> dict[str, Any]:
        body = json.dumps(payload).encode("utf-8")
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        for attempt in range(4):
            try:
                request = Request(f"{self.base_url}{path}", data=body, headers=headers, method=method)
                with urlopen(request, timeout=30) as response:
                    status = response.status
                    raw = response.read().decode("utf-8")
            except HTTPError as exc:
                status = exc.code
                raw = exc.read().decode("utf-8")
            except URLError as exc:
                if attempt == 3:
                    raise RuntimeError(f"transport error: {exc.reason}") from exc
                time.sleep(2**attempt)
                continue

            envelope = json.loads(raw)
            if not envelope.get("ok"):
                error = envelope.get("error", {})
                raise InfraiError(error.get("code", "REQUEST_REJECTED"), error, status)
            if status == 429 and attempt < 3:
                time.sleep(2**attempt)
                continue
            if status >= 500 and attempt < 3:
                time.sleep(2**attempt)
                continue
            return envelope["data"]
        raise RuntimeError("request retry budget exhausted")

    def embed(self, text: str) -> list[float]:
        result = self.openai.embeddings.create(input=text, model="text-embedding-3-small")
        return list(result.data[0].embedding)

    def ensure_collection(self, dimension: int) -> None:
        self._request("/vector/collection/create", {
            "collection": "legal-matters",
            "dimension": dimension,
            "metric": "cosine",
            "metadata": {"request_id": str(uuid.uuid4())},
        })

    def upsert(self, vectors: list[dict[str, Any]]) -> dict[str, Any]:
        return self._request("/vector/upsert", {"collection": "legal-matters", "vectors": vectors})

    def query(self, embedding: list[float]) -> list[dict[str, Any]]:
        data = self._request("/vector/query", {
            "collection": "legal-matters",
            "embedding": embedding,
            "top_k": 5,
            "filter": {},
            "include_metadata": True,
        })
        return data.get("matches", data if isinstance(data, list) else [])

    def rerank(self, query: str, candidates: list[str]) -> list[str]:
        data = self._request("/ai/rerank", {
            "query": query,
            "candidates": candidates,
            "top_k": min(3, len(candidates)),
            "model": "auto",
            "vendor": "cohere",
        })
        return data.get("results", candidates)

    def answer(self, question: str, context: list[str]) -> str:
        response = self.openai.chat.completions.create(
            model="auto",
            messages=[
                {"role": "system", "content": "Answer from the supplied legal-team context. Be concise."},
                {"role": "user", "content": f"Question: {question}\nContext:\n" + "\n".join(context)},
            ],
        )
        return response.choices[0].message.content or ""
