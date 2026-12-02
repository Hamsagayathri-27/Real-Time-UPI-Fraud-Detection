import os
import sys

import config

if not (config.ARTIFACT_DIR / "anomaly.joblib").exists():
    print("[setup] No trained models found - training now (about 10 seconds)...")
    import train
    sys.argv = [sys.argv[0]]
    train.main()

from app import db  # noqa: E402
from app.app import create_app  # noqa: E402

app = create_app()

if __name__ == "__main__":
    if db.one("SELECT COUNT(*) n FROM transactions")["n"] == 0:
        print("[setup] Database is empty. Sign in as admin -> Settings -> 'Load demo history', "
              "or run:  python seed.py")
    host, port = os.environ.get("HOST", "127.0.0.1"), int(os.environ.get("PORT", 5000))
    print(f"\n  UPI Fraud Detection System -> http://{host}:{port}   (admin / Admin@123  |  analyst / Analyst@123)\n")
    app.run(host=host, port=port, threaded=True, debug=False)
