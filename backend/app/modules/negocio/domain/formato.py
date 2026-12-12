import uuid


def nuevo_id() -> str:
    return uuid.uuid4().hex[:8]


def fmt(n: float) -> str:
    return f"S/ {float(n or 0):.2f}"
