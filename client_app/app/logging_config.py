import logging
import os
from logging.handlers import TimedRotatingFileHandler


def configure_logging(app):
    log_dir = os.environ.get("LOG_DIR")
    if log_dir:
        os.makedirs(log_dir, exist_ok=True)
        handler = TimedRotatingFileHandler(
            os.path.join(log_dir, "client.log"),
            when="D",
            interval=1,
            backupCount=14,
        )
    else:
        handler = logging.StreamHandler()

    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s"))
    app.logger.setLevel(logging.INFO)
    if not app.logger.handlers:
        app.logger.addHandler(handler)
    app.logger.propagate = False

    route_logger = logging.getLogger("client_app")
    route_logger.setLevel(logging.INFO)
    if not route_logger.handlers:
        route_logger.addHandler(handler)
    route_logger.propagate = False
