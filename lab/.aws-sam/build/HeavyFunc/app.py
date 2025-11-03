import json
import time

# simulate heavy imports by sleeping on first import
time.sleep(1.25)  # "package load" penalty

# large global to simulate ML/model/lib load
BIG_BUFFER = bytearray(5 * 1024 * 1024)  # 5MB
COLD_START = True

def handler(event, context):
    global COLD_START
    start = time.time()

    if COLD_START:
        # additional first-invoke penalty (e.g., model warm-up)
        time.sleep(0.8)
        status = "cold"
        COLD_START = False
    else:
        status = "warm"

    return {
        "statusCode": 200,
        "headers": {"Content-Type": "application/json"},
            "body": json.dumps({
            "fn": "heavy",
            "status": status,
            "ts": time.time(),
            "duration_ms": int((time.time() - start) * 1000)
        })
    }
