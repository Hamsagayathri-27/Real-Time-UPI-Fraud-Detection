"""Central configuration. Override with environment variables."""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_CSV = Path(os.environ.get("UPI_DATA_CSV", BASE_DIR / "data" / "upi_transactions.csv"))
ARTIFACT_DIR = Path(os.environ.get("UPI_ARTIFACT_DIR", BASE_DIR / "artifacts"))
DB_PATH = Path(os.environ.get("UPI_DB_PATH", BASE_DIR / "upi_fraud_v2.db"))

# --- security (CHANGE THESE in any real deployment) -------------------------
API_KEY = os.environ.get("UPI_API_KEY", "dev-key-change-me")
SECRET_KEY = os.environ.get("UPI_SECRET_KEY", "dev-secret-change-me")
# demo logins created on first start (change them in Settings -> or delete the DB and edit here)
DEFAULT_USERS = [
    ("admin", os.environ.get("UPI_ADMIN_PASSWORD", "Admin@123"), "admin", "Admin", "Bank Admin"),
    ("analyst", os.environ.get("UPI_ANALYST_PASSWORD", "Analyst@123"), "analyst", "Analyst", "Bank Analyst"),
]

# --- decision thresholds (0-100 risk score) ---------------------------------
REVIEW_THRESHOLD = float(os.environ.get("UPI_REVIEW_THRESHOLD", 40))
BLOCK_THRESHOLD = float(os.environ.get("UPI_BLOCK_THRESHOLD", 70))

# --- UPI business limits (INR) ----------------------------------------------
UPI_PER_TXN_LIMIT = 100_000        # standard NPCI per-transaction cap
DAILY_DEBIT_ALERT = 100_000        # per-customer daily debit limit (also shown as "user daily limit")
HIGH_VALUE_NIGHT = 20_000          # night-time (00:00-05:59) high value
KYC_RISK_AMOUNT = 10_000
NEW_BENEFICIARY_AMOUNT = 25_000
BALANCE_DRAIN_RATIO = 0.90
BALANCE_DRAIN_MIN_AMOUNT = 5_000

NEW_DEVICE_AMOUNT = 5_000
# risk level bands (score >=): MEDIUM, HIGH, CRITICAL
LEVEL_MEDIUM, LEVEL_HIGH, LEVEL_CRITICAL = 30, 55, 80

# --- velocity windows --------------------------------------------------------
VELOCITY_WINDOW_SEC = 10 * 60
VELOCITY_COUNT = 5
GEO_HOP_WINDOW_SEC = 30 * 60
FAILED_WINDOW_SEC = 15 * 60
FAILED_COUNT = 3
MULE_WINDOW_SEC = 60 * 60
MULE_DISTINCT_SENDERS = 5

# --- ML usage ----------------------------------------------------------------
# The supervised model is only blended in if its hold-out ROC-AUC reaches this.
MIN_SUPERVISED_AUC = 0.65
ANOMALY_WEIGHT = 0.25
SUPERVISED_WEIGHT = 0.20
