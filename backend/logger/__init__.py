"""Make GLOBAL_LOGGER available to anyone importing it from this package."""

from .custom_logger import CustomLogger

# Python runs this file when it first imports the package. CustomLogger
# sets up the outputs, and GLOBAL_LOGGER is what other modules use to write
# messages, for example GLOBAL_LOGGER.info("Document uploaded").
_LOGGER_INSTANCE = CustomLogger()
GLOBAL_LOGGER = _LOGGER_INSTANCE.get_logger("ZenithAI_Backend")
