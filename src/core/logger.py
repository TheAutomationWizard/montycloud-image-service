import logging, json
from .config import LOG_LEVEL
class JsonFormatter(logging.Formatter):
    def format(self, record):
        payload = {"name": record.name, "level": record.levelname, "message": record.getMessage()}
        if record.exc_info:
            payload["exc"] = self.formatException(record.exc_info)
        return json.dumps(payload)
def get_logger(name: str):
    logger = logging.getLogger(name)
    if not logger.handlers:
        h = logging.StreamHandler()
        h.setFormatter(JsonFormatter())
        logger.addHandler(h)
    logger.setLevel(LOG_LEVEL)
    return logger
