import logging
import uuid
import sys
import os,functools
from datetime import datetime

logger = logging.getLogger(__name__)

print(logger.name)

class ErrorIDFilter(logging.Filter):
    """Injects a unique error_id into ERROR and CRITICAL log records."""
    def filter(self, record):
        if record.levelno >= logging.ERROR:
            # Generate a unique short ID or full UUID
            record.error_id = f"ERR-{uuid.uuid4().hex[:8].upper()}"
        else:
            # Default placeholder for non-error logs so the formatter doesn't crash
            record.error_id = "N/A"
        return True

def setup_global_logging(system_logger=None):
    
    # 1. Create your new customized logger
    my_custom_logger = logging.getLogger("comparator_logger")
    my_custom_logger.setLevel(logging.INFO)  # Set your desired level
    
    if system_logger is not None:
        # 2. Find and copy the file handler(s) from the existing logger
        handler_found = False
        for handler in system_logger.handlers:
            if isinstance(handler, logging.FileHandler):
                handler = update_handler(handler)
                my_custom_logger.addHandler(handler)
                handler_found = True

        # 3. Fallback: If the system logger uses parent handlers (like the root logger)
        if not handler_found:
            root_logger = logging.getLogger()
            for handler in root_logger.handlers:
                if isinstance(handler, logging.FileHandler):
                    handler = update_handler(handler)
                    my_custom_logger.addHandler(handler)
    else:
        handler = logging.StreamHandler(sys.stdout)
        handler = update_handler(handler)
        my_custom_logger.addHandler(handler)

def update_handler(handler):
    
    # 1. Define a format that includes our custom %(error_id)s variable
    log_format = logging.Formatter(
        '[%(asctime)s] [%(levelname)s] [ID: %(error_id)s] %(name)s: %(message)s'
    )
    # 2- update the handler formatter
    handler.setFormatter(log_format)

    # 3. Attach the custom filter to the handler
    handler.addFilter(ErrorIDFilter())
    return handler



def track_function_preformance(func):
    """Print the function name, start time, end time and process ID (PID)."""
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        logger = logging.getLogger("comparator_logger")
        start = datetime.now()
        logger.info(f"[START] function: {func.__qualname__} | started: {start} | PID: {os.getpid()}")
        try:
            return func(*args, **kwargs)
        finally:
            end = datetime.now()
            logger.info(f"[END]   function: {func.__qualname__} | ended: {end} | PID: {os.getpid()}")
            logger.info(f"Time execution for this function {func.__qualname__} is {end - start}")
    return wrapper

