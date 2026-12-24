"""Structured (JSON) logs: one line per event, easy to search and chart."""
import json
import logging
import sys
import time
import uuid

logger = logging.getLogger('product')
handler = logging.StreamHandler(sys.stdout)   # containers log to stdout
handler.setFormatter(logging.Formatter('%(message)s'))
logger.addHandler(handler)
logger.setLevel(logging.INFO)


def log_event(event, **fields):
    record = {'ts': time.strftime('%Y-%m-%dT%H:%M:%S'), 'event': event,
              'request_id': fields.pop('request_id', uuid.uuid4().hex[:8]),
              **fields}
    logger.info(json.dumps(record, ensure_ascii=False))
    return record
