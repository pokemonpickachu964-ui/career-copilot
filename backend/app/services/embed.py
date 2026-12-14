"""Embedder interface. TF-IDF is the default; a provider embedder is optional."""
from __future__ import annotations

from functools import lru_cache

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.config import settings

# A cosine of 0.30 already means "same role, similar vocabulary" for TF-IDF on
# resumes and job ads, so it maps to a full semantic score of 1.0.
TFIDF_FULL_COSINE = 0.30
PROVIDER_FULL_COSINE = 0.55


class Embedder:
    name = "base"
    full_cosine = 0.30

    def fit(self, corpus: list[str]) -> None:  # pragma: no cover - interface
        raise NotImplementedError

    def similarity(self, left: str, right: str) -> float:  # pragma: no cover - interface
        raise NotImplementedError

    def score(self, left: str, right: str) -> float:
        return min(1.0, self.similarity(left, right) / self.full_cosine)


class TfidfEmbedder(Embedder):
    name = "tfidf"
    full_cosine = TFIDF_FULL_COSINE

    def __init__(self) -> None:
        self.vectorizer = TfidfVectorizer(
            stop_words="english", ngram_range=(1, 2), sublinear_tf=True, min_df=1, max_features=20000
        )
        self._matrix = None
        self._docs: dict[str, np.ndarray] = {}

    def fit(self, corpus: list[str]) -> None:
        docs = [d for d in corpus if d and d.strip()]
        if not docs:
            self.vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
            self._docs = {}
            return
        self.vectorizer.fit(docs)
        self._docs = {}

    def _vector(self, text: str) -> np.ndarray:
        key = text[:4000]
        cached = self._docs.get(key)
        if cached is not None:
            return cached
        vec = self.vectorizer.transform([key])
        if len(self._docs) > 400:
            self._docs.clear()
        self._docs[key] = vec
        return vec

    def similarity(self, left: str, right: str) -> float:
        if not left or not right:
            return 0.0
        try:
            return float(cosine_similarity(self._vector(left), self._vector(right))[0][0])
        except ValueError:
            return 0.0


class ProviderEmbedder(Embedder):
    """OpenAI-compatible embeddings; only built when a key and model are set."""

    name = "provider"
    full_cosine = PROVIDER_FULL_COSINE

    def __init__(self, base_url: str, api_key: str, model: str) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model
        self._cache: dict[str, np.ndarray] = {}

    def fit(self, corpus: list[str]) -> None:
        return None

    def _embed(self, text: str) -> np.ndarray:
        import httpx

        key = text[:2000]
        if key in self._cache:
            return self._cache[key]
        response = httpx.post(
            f"{self.base_url}/embeddings",
            headers={"Authorization": f"Bearer {self.api_key}"},
            json={"model": self.model, "input": key},
            timeout=15.0,
        )
        response.raise_for_status()
        vector = np.array(response.json()["data"][0]["embedding"], dtype=float)
        self._cache[key] = vector
        return vector

    def similarity(self, left: str, right: str) -> float:
        try:
            a, b = self._embed(left), self._embed(right)
            denom = (np.linalg.norm(a) * np.linalg.norm(b)) or 1.0
            return float(np.dot(a, b) / denom)
        except Exception:
            return 0.0


def build_embedder() -> Embedder:
    if settings.EMBEDDING_MODEL and settings.LLM_API_KEY and settings.LLM_BASE_URL:
        return ProviderEmbedder(settings.LLM_BASE_URL, settings.LLM_API_KEY, settings.EMBEDDING_MODEL)
    return TfidfEmbedder()


@lru_cache(maxsize=8)
def _cached(corpus_key: str, corpus_json: str) -> TfidfEmbedder:
    import json

    embedder = TfidfEmbedder()
    embedder.fit(json.loads(corpus_json))
    return embedder


def embedder_for(job_texts: list[str]) -> Embedder:
    """One fitted TF-IDF space over all JDs plus the resume text."""
    import json

    if not job_texts:
        return TfidfEmbedder()
    import hashlib

    digest = hashlib.sha1("".join(job_texts)[:8000].encode("utf-8")).hexdigest()[:12]
    key = f"{len(job_texts)}-{sum(len(t) for t in job_texts)}-{digest}"
    return _cached(key, json.dumps(job_texts[:400]))
