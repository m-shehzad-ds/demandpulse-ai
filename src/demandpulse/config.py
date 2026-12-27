from pathlib import Path
import os
ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
ARTIFACTS = ROOT / "artifacts"
DB_PATH = Path(os.getenv("DEMANDPULSE_DB", str(ROOT / "runtime" / "demandpulse.sqlite")))
SOURCE_URL = "https://archive.ics.uci.edu/static/public/352/online+retail.zip"
EXPECTED_SOURCE_SHA256 = "f5385cbb54bbebf7196389109c6b0621faab0c304e3702548165e71c84aede8b"
N_SKUS = 12
HORIZON = 7
VALID_FOLDS = 6
TEST_FOLDS = 8
RANDOM_STATE = 42
