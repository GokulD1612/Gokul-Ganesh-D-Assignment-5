import logging
import os
from logging.handlers import TimedRotatingFileHandler


def configure_logging(app):
    log_dir = os.environ.get("LOG_DIR")
    if log_dir:
        os.makedirs(log_dir, exist_ok=True)
        handler = TimedRotatingFileHandler(
            os.path.join(log_dir, "api.log"),
            when="D",
            interval=1,
            backupCount=14,
        )
    else:
        handler = logging.StreamHandler()

    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s"))
    app.logger.setLevel(logging.INFO)

    matching_handler = False
    if isinstance(handler, TimedRotatingFileHandler):
        for existing in app.logger.handlers:
            if getattr(existing, "baseFilename", None) == getattr(handler, "baseFilename", None):
                matching_handler = True
                break
    if not matching_handler:
        app.logger.addHandler(handler)
    app.logger.propagate = False
