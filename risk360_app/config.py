from dataclasses import dataclass
from pathlib import Path
import os


ROOT = Path(__file__).resolve().parents[1]
WEB_DIR = ROOT / "web"
DEFAULT_DATABASE_URL = "postgresql://risk360_app@127.0.0.1:5432/risk360_dev"


def load_dotenv(path: Path = ROOT / ".env") -> None:
    if not path.exists():
        return
    for raw_line in path.read_text().splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


@dataclass(frozen=True)
class Settings:
    app_name: str = "Risk360"
    env: str = os.environ.get("RISK360_ENV", "local")
    database_url: str = os.environ.get("DATABASE_URL", DEFAULT_DATABASE_URL)
    host: str = os.environ.get("HOST", "localhost")
    port: int = int(os.environ.get("PORT", "4173"))


load_dotenv()
settings = Settings(
    env=os.environ.get("RISK360_ENV", "local"),
    database_url=os.environ.get("DATABASE_URL", DEFAULT_DATABASE_URL),
    host=os.environ.get("HOST", "localhost"),
    port=int(os.environ.get("PORT", "4173")),
)
