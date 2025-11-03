import concurrent.futures as cf
import time, random, sys, requests

API = sys.argv[1] if len(sys.argv) > 1 else "https://YOUR_API.execute-api.REGION.amazonaws.com/Prod"
PATH = sys.argv[2] if len(sys.argv) > 2 else "/heavy"  # /fast or /heavy
REQS = int(sys.argv[3]) if len(sys.argv) > 3 else 200
CONCURRENCY = int(sys.argv[4]) if len(sys.argv) > 4 else 30

def hit(i):
    try:
        t0 = time.time()
        r = requests.get(API + PATH, timeout=10)
        dt = (time.time() - t0) * 1000
        return (i, r.status_code, dt, r.text[:120])
    except Exception as e:
        return (i, 0, -1, str(e))

with cf.ThreadPoolExecutor(max_workers=CONCURRENCY) as ex:
    futs = [ex.submit(hit, i) for i in range(REQS)]
    results = [f.result() for f in cf.as_completed(futs)]

latencies = [r[2] for r in results if r[2] >= 0]
latencies.sort()
def p(n): return latencies[int(len(latencies)*n/100)]
print(f"n={len(latencies)} p50={p(50):.1f}ms p90={p(90):.1f}ms p95={p(95):.1f}ms p99={p(99):.1f}ms")
