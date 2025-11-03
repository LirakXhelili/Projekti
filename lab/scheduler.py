import boto3, time, math, datetime as dt

boto3.setup_default_session(profile_name="serverless-lab")

REGION = "eu-central-1"
ALIAS = "live"  # we'll publish a version+alias, or you can target $LATEST with Lambda URLs

# map function names to desired “per request” concurrency expectation
TARGETS = {
    "FastFunc":  ("fast",  "/fast"),
    "HeavyFunc": ("heavy", "/heavy"),
}

API_URL = "https://f8jnrj97uf.execute-api.eu-central-1.amazonaws.com/Prod "

lambda_client = boto3.client("lambda", region_name=REGION)
cw = boto3.client("cloudwatch", region_name=REGION)

def get_invocations_sum(fn, minutes=5):
    end = dt.datetime.now(dt.timezone.utc)
    start = end - dt.timedelta(minutes=minutes)
    resp = cw.get_metric_statistics(
        Namespace="AWS/Lambda",
        MetricName="Invocations",
        Dimensions=[{"Name":"FunctionName","Value":fn}],
        StartTime=start, EndTime=end,
        Period=60, Statistics=["Sum"]
    )
    pts = [p["Sum"] for p in resp.get("Datapoints",[])]
    return sum(pts)

def forecast_concurrency(invocations_last_5min):
    # naive forecast: expected RPS ~ recent RPS; provision 1 per 10 RPS, min 1 when busy
    rps = invocations_last_5min / 300.0
    if rps < 0.2:
        return 0  # low traffic: skip provisioned concurrency (use warm-up pings)
    return max(1, math.ceil(rps / 10.0))

def set_provisioned(fn, qualifier, provisioned):
    # Note: function version must be published and referenced by alias
    if provisioned == 0:
        # delete prov. concurrency if exists
        try:
            lambda_client.delete_provisioned_concurrency_config(
                FunctionName=fn, Qualifier=qualifier
            )
        except lambda_client.exceptions.ProvisionedConcurrencyConfigNotFoundException:
            pass
        return "deleted"
    else:
        lambda_client.put_provisioned_concurrency_config(
            FunctionName=fn, Qualifier=qualifier, ProvisionedConcurrentExecutions=provisioned
        )
        return f"set:{provisioned}"

def warm_call(path, n=3):
    import requests, concurrent.futures as cf
    with cf.ThreadPoolExecutor(max_workers=n) as ex:
        futs = [ex.submit(requests.get, API_URL + path, timeout=5) for _ in range(n)]
        for f in futs: 
            try: f.result()
            except: pass

def loop_once():
    for fn, (_tag, path) in TARGETS.items():
        inv = get_invocations_sum(fn, minutes=5)
        target = forecast_concurrency(inv)

        if target > 0:
            # Assume you created/published a version & alias "live"
            action = set_provisioned(fn, ALIAS, target)
            print(f"[{fn}] inv5m={inv:.0f} rps≈{inv/300:.2f} -> provisioned {action}")
        else:
            # low traffic: no provisioned concurrency; send warm calls
            warm_call(path, n=2)
            # also try to delete provisioned concurrency if lingering
            try:
                set_provisioned(fn, ALIAS, 0)
            except Exception:
                pass
            print(f"[{fn}] inv5m={inv:.0f} rps≈{inv/300:.2f} -> warm ping")

if __name__ == "__main__":
    while True:
        loop_once()
        time.sleep(60)  # run every minute
