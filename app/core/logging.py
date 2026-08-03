from loguru import logger

logger.remove()
logger.add("logs/app.log", rotation="10 MB", retention="30 days", level="INFO")
logger.add(lambda msg: print(msg, end=""), level="INFO")
