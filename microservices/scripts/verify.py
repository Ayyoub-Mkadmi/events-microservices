"""Authentic HTTP acceptance checks. Standard library only; never print credentials."""
import argparse
import base64
import concurrent.futures
import datetime
import json
import pathlib
import time
import urllib.error
import urllib.request
import uuid

ROOT = pathlib.Path(__file__).resolve().parents[1]
ENV = {}
for line in (ROOT / ".env").read_text(encoding="utf-8-sig").splitlines():
    if line and not line.startswith("#") and "=" in line:
        key, value = line.split("=", 1)
        ENV[key] = value
AUTH = "Basic " + base64.b64encode(
    (ENV.get("DEMO_USERNAME", "etudiant") + ":" + ENV["DEMO_PASSWORD"]).encode()).decode()
BASE = "http://127.0.0.1:18080"
REPORT = {"timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(), "checks": []}


def request(path, method="GET", body=None, auth=True, timeout=25):
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    if auth:
        headers["Authorization"] = auth if isinstance(auth, str) else AUTH
    url = path if path.startswith("http") else BASE + path
    # Ports bind IPv4 only. Windows IPv6 localhost fallback otherwise adds ~2s,
    # invalidating latency measurements of a fast open circuit.
    if url.startswith("http://localhost:"):
        url = url.replace("http://localhost:", "http://127.0.0.1:", 1)
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body is not None else None,
                                 method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as res:
            status, raw = res.status, res.read()
    except urllib.error.HTTPError as e:
        status, raw = e.code, e.read()
    try:
        data = json.loads(raw)
    except (ValueError, UnicodeError):
        data = None
    return status, data


def check(name, condition, details=None):
    REPORT["checks"].append({"name": name, "passed": bool(condition), "details": details})
    print(("PASS " if condition else "FAIL ") + name)
    if not condition:
        raise AssertionError(name)


def eventually(path, predicate, seconds=90, auth=True):
    deadline = time.monotonic() + seconds
    last = None
    while time.monotonic() < deadline:
        try:
            last = request(path, auth=auth, timeout=5)
            if predicate(*last):
                return last
        except (OSError, TimeoutError):
            pass
        time.sleep(1)
    raise AssertionError("Timed out waiting for " + path)


def scenario():
    for port in [18888, 18761, 18080, 18081, 18082, 18083, 18084, 18085, 18086, 18087]:
        eventually(f"http://localhost:{port}/actuator/health", lambda s, d: s == 200 and d["status"] == "UP", auth=False)
    check("ten application endpoints healthy", True)
    def registered(status, data):
        if status != 200 or not data:
            return False
        entries = data.get("applications", {}).get("application", [])
        counts = {entry["name"]: len([instance for instance in entry.get("instance", [])
                                     if instance.get("status") == "UP"]) for entry in entries}
        return counts.get("PARTICIPANT-SERVICE") == 2 and counts.get("ROLE-SERVICE") == 1 and counts.get("GATEWAY") == 1
    code, registry = eventually("http://localhost:18761/eureka/apps", registered, auth=False)
    applications = registry.get("applications", {}).get("application", []) if registry else []
    counts = {entry["name"]: len(entry.get("instance", [])) for entry in applications}
    check("Eureka registers both directory instances and business routing services", code == 200
          and counts.get("PARTICIPANT-SERVICE") == 2 and counts.get("ROLE-SERVICE") == 1
          and counts.get("GATEWAY") == 1, counts)
    code, _ = request("/api/catalogue/roles", auth=False)
    check("Gateway rejects anonymous API requests", code == 401)
    code, roles = eventually("/api/catalogue/roles", lambda s, data: s == 200 and data is not None
                             and set(data) == {"INVITE", "ORGANISATEUR", "SERVEUR", "ANIMATEUR"}, seconds=120)
    check("Original Tache enum preserved", code == 200 and set(roles) == {"INVITE", "ORGANISATEUR", "SERVEUR", "ANIMATEUR"})
    code, config = request("http://localhost:18888/role-service/default", auth=False)
    check("Central configuration served", code == 200 and any(
        p["source"].get("demo.config-source") == "centralized-events-config" for p in config["propertySources"]))
    code, participant = request("/api/participants", "POST", {"nom": "Demonstration", "prenom": "Amal"})
    check("Participant created", code == 201)
    pid = participant["id"]
    REPORT["participantId"] = pid
    eventually("/api/demo/participants/" + pid, lambda s, data: s == 200 and not data["degraded"], seconds=120)
    instances = set()
    for _ in range(8):
        code, p = request("/api/participants/" + pid)
        check("Participant routed successfully", code == 200)
        instances.add(p["instanceId"])
    check("Gateway balances two participant instances", len(instances) == 2, sorted(instances))
    code, _ = request("/api/commands/roles/" + pid, "PUT", {"tache": "INVITE"})
    check("Remote missing aggregate is a controlled 404", code == 404)
    code, _ = request("/api/commands/roles/" + pid, "POST")
    check("Axon profile registration accepted", code == 202)
    eventually("/api/queries/roles/" + pid, lambda s, d: s == 200 and d["tache"] is None)
    time.sleep(1)
    code, _ = request("/api/commands/roles/" + pid, "POST")
    check("Duplicate aggregate registration is a controlled 409", code == 409)
    time.sleep(1)
    code, _ = request("/api/commands/roles/" + pid, "PUT", {"tache": "SERVEUR"})
    check("Role command accepted", code == 202)
    _, role = eventually("/api/queries/roles/" + pid, lambda s, d: s == 200 and d["tache"] == "SERVEUR")
    check("MySQL projection updated", role["revision"] == 1)
    time.sleep(1)
    code, _ = request("/api/commands/roles/" + pid, "PUT", {"tache": "UNKNOWN"})
    check("Unknown role rejected", code == 400)
    code, _ = request("/api/commands/roles/" + pid, "DELETE")
    check("Clear command accepted", code == 202)
    eventually("/api/queries/roles/" + pid, lambda s, d: s == 200 and d["tache"] is None and d["revision"] == 2)
    code, _ = request("/api/participants/" + pid)
    check("Clearing role preserves participant", code == 200)
    time.sleep(1.1)
    interservice = set()
    for _ in range(4):
        code, result = request("/api/demo/participants/" + pid)
        check("Synchronous service call works", code == 200 and not result["degraded"])
        interservice.add(result["participant"]["instanceId"])
    check("Role service balances participant instances", len(interservice) == 2, sorted(interservice))
    time.sleep(1.1)
    def unavailable_requests():
        count = 0
        for port in [18081, 18082]:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/actuator/prometheus", timeout=5) as response:
                exposition = response.read().decode()
            for line in exposition.splitlines():
                if line.startswith("http_server_requests_seconds_count{") and 'status="503"' in line and 'uri="/participants/{id}"' in line:
                    count += float(line.split(" #", 1)[0].rsplit(" ", 1)[1])
        return count
    before_attempts = unavailable_requests()
    start = time.monotonic()
    code, failure = request("/api/demo/participants/" + pid + "?fault=unavailable")
    elapsed = time.monotonic() - start
    check("Availability fallback is honest", code == 503 and failure["degraded"] and failure["participant"] is None)
    check("Retries include two 500 ms pauses", elapsed >= 0.95, round(elapsed, 3))
    deadline = time.monotonic() + 3
    while time.monotonic() < deadline and unavailable_requests() < before_attempts + 3:
        time.sleep(0.1)
    actual_attempts = unavailable_requests() - before_attempts
    check("One logical failure makes exactly three real HTTP attempts", actual_attempts == 3, actual_attempts)
    code, result = request("/api/demo/participants/" + pid + "?fault=corrupt")
    check("Corrupt response rejected", code == 503 and result["degraded"])
    # A clean series of logical failures opens the configured 4-call circuit.
    for _ in range(4):
        time.sleep(1.05)
        request("/api/demo/participants/" + pid + "?fault=unavailable")
    start = time.monotonic()
    code, result = request("/api/demo/participants/" + pid)
    check("Open circuit fails fast", code == 503 and result["reason"] == "CIRCUIT_OPEN"
          and time.monotonic() - start < 0.9)
    time.sleep(11)
    for _ in range(2):
        code, result = request("/api/demo/participants/" + pid)
        check("Half-open probe recovers", code == 200)
    time.sleep(1.1)
    # Concurrent requests make exceeding five permissions deterministic.
    with concurrent.futures.ThreadPoolExecutor(max_workers=12) as pool:
        statuses = list(pool.map(lambda _: request("/api/demo/participants/" + pid)[0], range(12)))
    check("Rate limiter returns 429 for burst", 429 in statuses, {"200": statuses.count(200), "429": statuses.count(429)})
    # Wait out limiter before the timeout demonstration.
    time.sleep(1.1)
    start = time.monotonic()
    code, result = request("/api/demo/participants/" + pid + "?fault=slow")
    elapsed = time.monotonic() - start
    check("Response exceeding five seconds times out", code == 503 and result["degraded"] and 15 <= elapsed < 22, round(elapsed, 3))
    eventually("http://localhost:19091/api/v1/targets", lambda s, d: s == 200 and len(d["data"]["activeTargets"]) == 10
               and all(t["health"] == "up" for t in d["data"]["activeTargets"]), auth=False)
    check("Prometheus scrapes all ten applications", True)
    grafana_auth = "Basic " + base64.b64encode(("etudiant:" + ENV["GRAFANA_PASSWORD"]).encode()).decode()
    code, health = request("http://localhost:13001/api/datasources/uid/events-prometheus/health", auth=grafana_auth)
    check("Grafana datasource is healthy", code == 200 and health.get("status") == "OK")
    code, metrics = request("http://localhost:13001/api/datasources/proxy/uid/events-prometheus/api/v1/query?query=up", auth=grafana_auth)
    check("Grafana queries real collected data", code == 200 and metrics.get("status") == "success"
          and len(metrics["data"]["result"]) == 10)
    eventually("http://localhost:19411/api/v2/services",
               lambda s, d: s == 200 and "role-service" in d and "participant-service" in d, auth=False)
    check("Zipkin receives business-service spans", True)
    code, traces = request("http://localhost:19411/api/v2/traces?serviceName=role-service&limit=20", auth=False)
    names = [{span.get("localEndpoint", {}).get("serviceName") for span in trace} for trace in (traces or [])]
    check("Shared trace crosses both business services", code == 200 and any(
        {"role-service", "participant-service"}.issubset(group) for group in names))
    REPORT["participantId"] = pid
    REPORT["status"] = "PASSED"


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=pathlib.Path, default=ROOT / ".local" / "acceptance.json")
    args = parser.parse_args()
    try:
        scenario()
    except Exception as exc:
        REPORT["status"] = "FAILED"
        REPORT["error"] = type(exc).__name__ + ": " + str(exc)
        raise
    finally:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(REPORT, ensure_ascii=False, indent=2), encoding="utf-8")
