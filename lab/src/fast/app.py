import json
import time

# very small import surface; near-zero init time
COLD_START = True

def handler(event, context):
    global COLD_START
    start = time.time()

    status = "cold" if COLD_START else "warm"
    COLD_START = False

    return {
        "statusCode": 200,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps({
            "fn": "fast",
            "status": status,
            "ts": time.time(),
            "duration_ms": int((time.time() - start) * 1000)
        })
    }
