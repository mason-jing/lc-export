"""Logging configuration shared by both program entry points."""

import logging


def configure_logging(*, verbose: bool = False, extra_verbose: bool = False) -> None:
    file_handler = logging.FileHandler("debug.log", encoding="utf-8")
    file_handler.setLevel(logging.DEBUG)

    stream_handler = logging.StreamHandler()
    stream_handler.setLevel(logging.DEBUG if extra_verbose else logging.INFO if verbose else logging.WARNING)

    logging.basicConfig(
        level=logging.DEBUG,
        format="%(asctime)s [%(levelname)s] %(filename)s:%(lineno)d - %(message)s",
        handlers=[file_handler, stream_handler],
    )
