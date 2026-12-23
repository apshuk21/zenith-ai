"""Write log messages as JSON so each detail can be searched separately."""

import os
import atexit
import logging
from datetime import datetime
import structlog

from config.settings import settings


def add_severity(logger, method_name, event_dict):
    """Copy the log level into a field called "severity".

    Cloud Logging (which collects Cloud Run's output) recognises "severity" in a JSON
    log line and uses it to colour and filter entries. Our own "level" field is kept
    too, so nothing that reads "level" breaks.
    """
    # structlog passes the logger, method name (like "info"), and a dictionary
    # of details. Return that dictionary for the next processing step.
    level = event_dict.get("level")
    if level:
        event_dict["severity"] = level.upper()
    return event_dict


class CustomLogger:
    """Set up logging and manage the log file for this run."""

    # Python calls __init__ when we create a CustomLogger. Values stored
    # on self stay available to the other methods of this object.
    def __init__(self, log_dir="logs"):
        """Create the log folder and schedule an upload check for normal exit."""
        # By default, create logs/ in the folder where the program started.
        self.logs_dir = os.path.join(os.getcwd(), log_dir)
        os.makedirs(self.logs_dir, exist_ok=True)

        # Use the same timestamp for the local filename and the cloud copy.
        # A leading underscore marks an attribute intended for internal use.
        self._timestamp = datetime.now().strftime("%m_%d_%Y_%H_%M_%S")
        log_file = f"{self._timestamp}.log"
        self.log_file_path = os.path.join(self.logs_dir, log_file)

        # Skip future uploads once this file has been uploaded successfully.
        self._gcs_flushed = False

        # Passing the method without () lets atexit call it later.
        atexit.register(self.flush_to_gcs)

    def get_logger(self, name=__file__):
        """Return a named logger for calls like logger.info("File saved")."""
        # If the caller passes a file path, keep just the filename.
        logger_name = os.path.basename(name)

        # Each handler sends messages to one destination. INFO includes
        # warnings and errors too, while DEBUG messages are skipped.
        file_handler = logging.FileHandler(self.log_file_path)
        file_handler.setLevel(logging.INFO)
        file_handler.setFormatter(logging.Formatter("%(message)s"))  # Raw JSON lines

        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        console_handler.setFormatter(logging.Formatter("%(message)s"))

        # Connect both destinations to Python’s default logger if unconfigured.
        logging.basicConfig(
            level=logging.INFO,
            format="%(message)s",  # Structlog will handle JSON rendering
            handlers=[console_handler, file_handler],
        )

        # Processors run in order. They add details such as time and level,
        # then JSONRenderer turns the dictionary into one line of text.
        structlog.configure(
            processors=[
                structlog.processors.TimeStamper(fmt="iso", utc=True, key="timestamp"),
                structlog.processors.add_log_level,
                add_severity,
                structlog.processors.format_exc_info,  # log.exception(...) -> readable traceback field
                structlog.processors.EventRenamer(to="event"),
                structlog.processors.JSONRenderer(),
            ],
            logger_factory=structlog.stdlib.LoggerFactory(),
            cache_logger_on_first_use=True,
        )

        return structlog.get_logger(logger_name)

    def flush_to_gcs(self):
        """Cloud mode only: upload the current log file to GCS. Safe to call multiple times."""
        if self._gcs_flushed:
            return

        # Local mode: the log file in ./logs is enough, never touch Google Cloud
        if not settings.is_cloud:
            return

        gcs_bucket = settings.GCS_BUCKET_NAME
        gcp_project = settings.GCP_PROJECT

        if not gcs_bucket:
            print("[Logger] GCS_BUCKET_NAME not set — skipping GCS log upload.")
            return

        if not os.path.exists(self.log_file_path):
            print("[Logger] Log file not found — skipping GCS log upload.")
            return

        try:
            from google.cloud import storage  # only needed (and imported) in cloud mode

            # The client connects to Cloud Storage. A blob represents one
            # file inside the bucket, identified by its path.
            client = storage.Client(project=gcp_project or None)
            bucket = client.bucket(gcs_bucket)
            gcs_path = f"logs/{self._timestamp}.log"
            blob = bucket.blob(gcs_path)
            blob.upload_from_filename(self.log_file_path, content_type="text/plain")

            self._gcs_flushed = True
            print(f"[Logger] Logs uploaded to gs://{gcs_bucket}/{gcs_path}")
        except Exception as e:
            # Use print here intentionally — the structlog logger may not be
            # available during shutdown, and we don't want to lose this error
            print(f"[Logger] Failed to upload logs to GCS: {e}")
