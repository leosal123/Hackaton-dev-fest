from __future__ import annotations

import json
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
RUTA = BACKEND / "openapi.json"

sys.path.insert(0, str(BACKEND))


def generar() -> str:
    from app.main import app

    return json.dumps(app.openapi(), indent=2, ensure_ascii=False, sort_keys=True) + "\n"


def main() -> None:
    RUTA.write_text(generar(), encoding="utf-8")


if __name__ == "__main__":
    main()
