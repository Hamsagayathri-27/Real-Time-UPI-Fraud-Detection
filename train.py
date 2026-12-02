"""Train models + build customer profiles from the UPI dataset.

Usage:  python train.py [--csv data/upi_transactions.csv]
Outputs (artifacts/): anomaly.joblib, supervised.joblib, profiles.joblib, metrics.json
"""
import argparse
import json
import time

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier, IsolationForest
from sklearn.metrics import (accuracy_score, average_precision_score, confusion_matrix, f1_score,
                             precision_score, recall_score, roc_auc_score)
from sklearn.model_selection import train_test_split

import config
from app.features import ANOMALY_FEATURES, SUPERVISED_FEATURES, frame_to_matrix


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", default=str(config.DATA_CSV))
    args = ap.parse_args()

    t0 = time.time()
    df = pd.read_csv(args.csv)
    df = df[df["transaction_type"] == "UPI"].reset_index(drop=True)
    print(f"UPI rows: {len(df):,} | labelled fraud: {int(df.is_fraud.sum()):,} "
          f"({df.is_fraud.mean():.3%})")
    config.ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)

    # ---- 1. customer behaviour profiles (debit amounts) ---------------------
    deb = df[df.transaction_direction == "Debit"]
    g = deb.groupby("customer_id").transaction_amount.agg(["count", "mean", "max"])
    profiles = {c: (int(r["count"]), float(r["mean"]), float(r["max"]))
                for c, r in g.iterrows()}
    glob = {
        "amount_p99": float(deb.transaction_amount.quantile(0.99)),
        "amount_p995": float(deb.transaction_amount.quantile(0.995)),
        "amount_median": float(deb.transaction_amount.median()),
    }
    joblib.dump({"customers": profiles, "global": glob}, config.ARTIFACT_DIR / "profiles.joblib")
    print(f"profiles: {len(profiles):,} customers | global p99.5 = ₹{glob['amount_p995']:,.0f}")

    # ---- 2. unsupervised anomaly model (no labels needed) --------------------
    sample = df.sample(min(80_000, len(df)), random_state=7)
    Xa = frame_to_matrix(sample, ANOMALY_FEATURES)
    iso = IsolationForest(n_estimators=200, contamination="auto", random_state=7, n_jobs=-1).fit(Xa)
    raw = -iso.score_samples(Xa)
    lo, hi = float(np.percentile(raw, 50)), float(np.percentile(raw, 99.9))
    joblib.dump({"model": iso, "lo": lo, "hi": hi}, config.ARTIFACT_DIR / "anomaly.joblib")

    # ---- 3. supervised model, evaluated honestly ----------------------------
    X = frame_to_matrix(df, SUPERVISED_FEATURES)
    y = df.is_fraud.to_numpy()
    Xt, Xv, yt, yv = train_test_split(X, y, test_size=0.25, stratify=y, random_state=7)
    clf = HistGradientBoostingClassifier(max_iter=200, learning_rate=0.05,
                                         class_weight="balanced", random_state=7).fit(Xt, yt)
    p = clf.predict_proba(Xv)[:, 1]
    auc, ap_ = float(roc_auc_score(yv, p)), float(average_precision_score(yv, p))
    joblib.dump({"model": clf, "p50": float(np.percentile(p, 50)), "p99": float(np.percentile(p, 99))},
                config.ARTIFACT_DIR / "supervised.joblib")

    usable = auc >= config.MIN_SUPERVISED_AUC
    pred = (p >= 0.5).astype(int)
    tn, fp, fn, tp = confusion_matrix(yv, pred, labels=[0, 1]).ravel()
    now = time.time()
    metrics = {
        "accuracy": round(float(accuracy_score(yv, pred)) * 100, 2),
        "precision": round(float(precision_score(yv, pred, zero_division=0)) * 100, 2),
        "recall": round(float(recall_score(yv, pred, zero_division=0)) * 100, 2),
        "f1": round(float(f1_score(yv, pred, zero_division=0)) * 100, 2),
        "confusion": {"tp": int(tp), "fn": int(fn), "fp": int(fp), "tn": int(tn), "threshold": 0.5},
        "train_rows": int(len(yt)), "holdout_rows": int(len(yv)), "anomaly_sample_rows": int(len(sample)),
        "trained_ts": now,
        "events": [
            {"ts": now, "kind": "ok", "text": "Models trained from dataset (anomaly + supervised)."},
            {"ts": now, "kind": "ok" if usable else "warn",
             "text": ("Supervised model passed the AUC gate and is used in scoring." if usable else
                      f"Supervised model held out at AUC {auc:.3f} (< {config.MIN_SUPERVISED_AUC}); excluded from scoring.")},
        ],
        "trained_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "upi_rows": int(len(df)), "fraud_rate": float(df.is_fraud.mean()),
        "supervised_holdout_auc": round(auc, 4),
        "supervised_holdout_avg_precision": round(ap_, 4),
        "supervised_used_in_scoring": bool(usable),
        "global": glob,
    }
    (config.ARTIFACT_DIR / "metrics.json").write_text(json.dumps(metrics, indent=2))
    print(json.dumps(metrics, indent=2))
    if not usable:
        print("\nNOTE: supervised AUC is near 0.5 -> the dataset's is_fraud label carries no learnable "
              "signal.\n      The engine will rely on rules + anomaly detection and ignore this model.")
    print(f"done in {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
