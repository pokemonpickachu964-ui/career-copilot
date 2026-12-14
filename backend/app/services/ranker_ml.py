"""Optional XGBoost rank:pairwise ranker. The weighted ranker stays the fallback.

The model is trained by `python -m app.train_ranker` (run inside backend/). If the model file
or xgboost is missing, `load_if_available()` returns None and matching.get_ranker() falls back.
"""
import json
import logging
from pathlib import Path

import numpy as np

from app.config import DATA_DIR, ROOT
from app.services import matching

log = logging.getLogger("careercopilot.ranker_ml")
MODEL_PATH = DATA_DIR / "ranker.json"
METRICS_PATH = DATA_DIR / "ranker_metrics.json"
SEED_MODEL = ROOT / "backend" / "seed" / "ranker_model.json"
SEED_METRICS = ROOT / "backend" / "seed" / "ranker_metrics.json"

FEATURES = [
    "match", "semantic", "skill", "exp", "edu", "loc",
    "recency", "salary", "trust",
    "min_exp", "is_remote", "visa", "log_salary", "has_salary",
]


def build_features(row: dict, market_median: float | None = None) -> list[float]:
    """One feature vector per (user, job) pair. `row` needs job + match + rank_parts."""
    job = row["job"]
    match = row["match"]
    parts = row.get("rank_parts") or {}
    recency = parts.get("recency", matching.recency_score(getattr(job, "posted_at", None)))
    salary = parts.get("salary", matching.salary_fit(job, market_median))
    trust = parts.get("source_trust", matching.trust_score(getattr(job, "source", "seed")))
    low = job.salary_min or job.salary_max or 0
    high = job.salary_max or job.salary_min or 0
    midpoint = (low + high) / 2 if (low or high) else 0.0
    return [
        match.get("match_score", 0.0) / 100.0,
        match.get("semantic_score", 0.0),
        match.get("skill_score", 0.0),
        match.get("exp_fit", 0.0),
        match.get("edu_fit", 0.0),
        match.get("location_fit", 0.0),
        float(recency),
        float(salary),
        float(trust),
        min(1.0, float(getattr(job, "min_exp_years", 0.0) or 0.0) / 10.0),
        1.0 if getattr(job, "is_remote", False) else 0.0,
        1.0 if getattr(job, "visa_sponsorship", False) else 0.0,
        float(np.log1p(midpoint) / 20.0),
        1.0 if midpoint else 0.0,
    ]


class MLRanker:
    """Ranker interface implementation backed by XGBRanker."""

    name = "xgboost"
    _booster = None

    def __init__(self, booster) -> None:
        self._booster = booster

    @classmethod
    def load_if_available(cls) -> "MLRanker | None":
        try:
            from xgboost import XGBRanker  # imported inside the try so a missing wheel is harmless

            if not MODEL_PATH.exists():
                # a shipped, pre-trained model (synthetic labels, see ranker_metrics.json)
                if SEED_MODEL.exists():
                    DATA_DIR.mkdir(parents=True, exist_ok=True)
                    MODEL_PATH.write_bytes(SEED_MODEL.read_bytes())
                    if SEED_METRICS.exists():
                        METRICS_PATH.write_bytes(SEED_METRICS.read_bytes())
                else:
                    return None
            booster = XGBRanker()
            booster.load_model(str(MODEL_PATH))
            return cls(booster)
        except Exception as exc:  # noqa: BLE001 - any problem means "use the weighted ranker"
            log.info("ml_ranker_unavailable", extra={"extra_fields": {"error": type(exc).__name__}})
            return None

    def rank(self, rows: list[dict], market_median: float | None = None) -> list[dict]:
        fallback = matching.Ranker()
        try:
            matrix = np.array(
                [build_features(row, row.get("_median", market_median)) for row in rows], dtype=float
            )
            predictions = np.asarray(self._booster.predict(matrix), dtype=float)
        except Exception:  # noqa: BLE001
            return fallback.rank(rows, market_median)
        order = np.argsort(-predictions)
        low, high = float(predictions.min()), float(predictions.max())
        spread = (high - low) or 1.0
        ranked = []
        for index in order:
            row = rows[int(index)]
            job, match = row["job"], row["match"]
            median = row.get("_median", market_median)
            row["rank_parts"] = {
                "match": round(match["match_score"] / 100.0, 3),
                "recency": round(matching.recency_score(getattr(job, "posted_at", None)), 3),
                "salary": round(matching.salary_fit(job, median), 3),
                "source_trust": round(matching.trust_score(getattr(job, "source", "seed")), 3),
            }
            # 0..100 model score across this batch; ordering is what matters
            row["rank_score"] = round(100.0 * (float(predictions[index]) - low) / spread, 2)
            row["ranker"] = "xgboost"
            ranked.append(row)
        return ranked


def metrics() -> dict:
    if METRICS_PATH.exists():
        return json.loads(METRICS_PATH.read_text())
    return {}


def info() -> dict:
    """What the API reports about the active ranker."""
    from app.services import matching

    ranker = matching.get_ranker()
    data = {"active": ranker.name, "fallback": "weighted"}
    if ranker.name == "xgboost":
        data["metrics"] = metrics()
    return data
