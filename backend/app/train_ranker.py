"""Train the optional XGBoost rank:pairwise ranker.

Run inside backend/:  ../.venv/bin/python -m app.train_ranker

Labels come from the real `feedback` table. Because a fresh install has almost no feedback, the
script ADDS SYNTHETIC rows and the reported NDCG@10 is measured on those synthetic labels. It is
printed and stored as "synthetic": true so nobody can mistake it for production quality.
"""
import json
import random
from collections import defaultdict

import numpy as np
from sqlalchemy import select

from app.db import SessionLocal
from app.models import Feedback, Job, Match, User
from app.services.ranker_ml import FEATURES, METRICS_PATH, MODEL_PATH, build_features
from app.services.engine import market_medians
from app.services.matching import Ranker

RELEVANCE = {"dismiss": 0, "view": 1, "save": 2, "apply": 3}
SYNTHETIC_GROUPS = 260
SYNTHETIC_ROWS_PER_GROUP = 12


def real_groups(db) -> list[tuple[list[list[float]], list[int]]]:
    """One query group per user, using stored matches + that user's feedback actions."""
    medians = market_medians(db)
    groups = []
    for user in db.scalars(select(User).where(User.role == "jobseeker")).all():
        rows = db.scalars(select(Match).where(Match.user_id == user.id)).all()
        if len(rows) < 3:
            continue
        actions = defaultdict(int)
        for event in db.scalars(select(Feedback).where(Feedback.user_id == user.id)).all():
            actions[event.job_id] = max(actions[event.job_id], RELEVANCE.get(event.action, 0))
        features, labels = [], []
        for match in rows:
            job = db.get(Job, match.job_id)
            if job is None:
                continue
            row = {
                "job": job,
                "match": {
                    "match_score": match.match_score, "semantic_score": match.semantic_score,
                    "skill_score": match.skill_score, "exp_fit": match.exp_fit,
                    "edu_fit": match.edu_fit, "location_fit": match.location_fit,
                },
            }
            features.append(build_features(row, medians.get((job.country or "", job.currency or ""))))
            labels.append(actions.get(job.id, 0))
        if len(features) >= 3:
            groups.append((features, labels))
    return groups


def synthetic_groups(count: int, seed: int = 7) -> list[tuple[list[list[float]], list[int]]]:
    """Plausible pairs from a hidden utility, so the model has something to learn from."""
    rng = random.Random(seed)
    groups = []
    for _ in range(count):
        features, labels = [], []
        for _ in range(SYNTHETIC_ROWS_PER_GROUP):
            semantic = min(1.0, max(0.0, rng.gauss(0.45, 0.25)))
            skill = min(1.0, max(0.0, rng.gauss(0.5, 0.3)))
            exp = min(1.0, max(0.0, rng.gauss(0.7, 0.35)))
            edu = rng.choice([0.0, 0.5, 1.0])
            loc = rng.choice([0.0, 0.5, 1.0])
            recency = rng.random()
            salary = rng.random()
            trust = rng.choice([0.7, 0.85, 0.9, 1.0])
            match = 100 * (0.35 * semantic + 0.25 * skill + 0.15 * exp + 0.15 * edu + 0.10 * loc)
            features.append([match / 100, semantic, skill, exp, edu, loc, recency, salary, trust,
                             rng.random() * 0.5, float(rng.random() < 0.3), float(rng.random() < 0.2),
                             rng.random(), float(rng.random() < 0.8)])
            # hidden utility the model has to discover: relevance is not just the match score
            utility = 0.45 * semantic + 0.3 * skill + 0.15 * loc + 0.1 * recency + rng.gauss(0, 0.08)
            labels.append(int(min(3, max(0, round(utility * 3.2)))))
        if len(set(labels)) > 1:  # a group with one label teaches the pairwise objective nothing
            groups.append((features, labels))
    return groups


def ndcg_at_k(labels: list[int], scores: list[float], k: int = 10) -> float:
    order = np.argsort(-np.asarray(scores))[:k]
    gains = np.asarray(labels, dtype=float)[order]
    discounts = 1.0 / np.log2(np.arange(2, len(gains) + 2))
    dcg = float(np.sum((2 ** gains - 1) * discounts))
    ideal = np.sort(np.asarray(labels, dtype=float))[::-1][:k]
    idcg = float(np.sum((2 ** ideal - 1) * discounts[: len(ideal)]))
    return dcg / idcg if idcg else 0.0


def main() -> None:
    from xgboost import XGBRanker

    db = SessionLocal()
    try:
        groups = real_groups(db)
        real_count = sum(len(labels) for _, labels in groups)
        synthetic = []
        if real_count < 200 or len(groups) < 10:
            synthetic = synthetic_groups(SYNTHETIC_GROUPS)
            groups = groups + synthetic
        print(f"groups={len(groups)} rows={sum(len(l) for _, l in groups)} "
              f"real_rows={real_count} synthetic_rows={sum(len(l) for _, l in synthetic) or 0}")
    finally:
        db.close()

    rng = random.Random(11)
    rng.shuffle(groups)
    split = max(1, int(len(groups) * 0.8))
    train, test = groups[:split], groups[split:] or groups[:1]

    X = np.array([feature for features, _ in train for feature in features], dtype=float)
    y = np.array([label for _, labels in train for label in labels], dtype=float)
    qid = np.array([index for index, (features, _) in enumerate(train) for _ in features], dtype=int)

    model = XGBRanker(
        objective="rank:pairwise", n_estimators=180, max_depth=4, learning_rate=0.08,
        subsample=0.9, colsample_bytree=0.9, eval_metric="ndcg@10", random_state=42,
    )
    model.fit(X, y, qid=qid, verbose=False)

    scores = []
    for features, labels in test:
        prediction = model.predict(np.array(features, dtype=float))
        scores.append(ndcg_at_k(labels, prediction, k=10))
    ndcg = float(np.mean(scores)) if scores else 0.0

    baseline = []
    for features, labels in test:
        heuristic = [Ranker().rank([{"job": SimpleJob(feature).job, "match": SimpleJob(feature).match}])[0]["rank_score"]
                     for feature in features]
        baseline.append(ndcg_at_k(labels, heuristic, k=10))
    baseline_ndcg = float(np.mean(baseline)) if baseline else 0.0

    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    model.save_model(str(MODEL_PATH))
    report = {
        "model": "XGBRanker(rank:pairwise)",
        "features": FEATURES,
        "ndcg_at_10": round(ndcg, 4),
        "weighted_baseline_ndcg_at_10": round(baseline_ndcg, 4),
        "synthetic": True,
        "note": ("Labels include synthetic generator rows because the feedback table is small on a "
                 "fresh install. NDCG@10 is measured on held-out synthetic groups and must be read "
                 "as a pipeline check, not as production quality."),
        "eval_groups": len(test),
        "train_rows": int(X.shape[0]),
    }
    METRICS_PATH.write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))


class SimpleJob:
    """Rebuild the ranker inputs from a feature vector (used for the baseline comparison)."""

    def __init__(self, feature: list[float]) -> None:
        from types import SimpleNamespace

        self.job = SimpleNamespace(
            salary_min=None, salary_max=None, country="", currency="",
            posted_at=None, source="seed", min_exp_years=0.0, is_remote=False, visa_sponsorship=False,
        )
        self.match = {
            "match_score": feature[0] * 100, "semantic_score": feature[1], "skill_score": feature[2],
            "exp_fit": feature[3], "edu_fit": feature[4], "location_fit": feature[5],
        }


if __name__ == "__main__":
    main()
