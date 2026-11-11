import logging

def setup_logging(level: str) -> None:
    logger = logging.getLogger("atlas")
    logger.setLevel(level)
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s"))
        logger.addHandler(handler)

def kv(**fields) -> str:
    return " ".join(f"{k}={v}" for k, v in fields.items() if v is not None)