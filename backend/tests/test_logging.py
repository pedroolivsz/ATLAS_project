import logging

from app.core.logging import kv, setup_logging


def test_setup_idempotente_e_aplica_nivel():
    logger = logging.getLogger("atlas")
    saved = (logger.handlers[:], logger.level)
    logger.handlers.clear()
    try:
        setup_logging("DEBUG")
        setup_logging("WARNING")
        assert len(logger.handlers) == 1 and logger.level == logging.WARNING
    finally:
        logger.handlers[:], logger.level = saved[0], saved[1]


def test_kv_omite_nulos():
    assert kv(a=1, b=None, c="x") == "a=1 c=x"