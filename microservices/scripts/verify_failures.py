"""Real, reversible fault tests limited to the events-microservices Compose project.

Restores every stopped service/temporary override in finally blocks. Never removes
volumes. Run after verify.py against a healthy stack; no synthetic service evidence.
"""
import argparse
import datetime
import json
import pathlib
import subprocess
import time
import urllib.parse

import verify as api

ROOT = pathlib.Path(__file__).resolve().parents[1]
REPORT = {"timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(), "checks": []}


def compose(*args, override=None):
    command = ["docker", "compose", "--project-directory", str(ROOT), "-f", str(ROOT / "compose.yml")]
    if override:
        command += ["-f", str(override)]
    result = subprocess.run(command + list(args), text=True, capture_output=True, timeout=180)
    if result.returncode:
        # No Compose config/environment output is retained: it could reveal secrets.
        raise RuntimeError("Compose operation failed: " + args[0])
    return result.stdout


def check(name, valid, details=None):
    REPORT["checks"].append({"name": name, "passed": bool(valid), "details": details})
    print(("PASS " if valid else "FAIL ") + name, flush=True)
    if not valid:
        raise AssertionError(name)


def recover(pid, seconds=120):
    deadline = time.monotonic() + seconds
    success = 0
    while time.monotonic() < deadline:
        try:
            status, result = api.request("http://localhost:18083/demo/participants/" + pid, timeout=20)
            success = success + 1 if status == 200 and not result["degraded"] else 0
            if success >= 3:
                return
        except (OSError, TimeoutError):
            success = 0
        time.sleep(1)
    raise AssertionError("Participant dependency did not recover")


def role(pid, expected, revision=None):
    return api.eventually("/api/queries/roles/" + pid, lambda status, data:
        status == 200 and data["tache"] == expected and (revision is None or data["revision"] == revision), seconds=120)[1]


def independent_databases():
    evidence = {}
    for service, expected, forbidden in [("participant-db", "participants", "roles"), ("role-db", "roles", "participants")]:
        # Password is expanded inside the container, never passed in command text.
        raw = compose("exec", "-T", service, "sh", "-c",
                      'MYSQL_PWD="$MYSQL_PASSWORD" mysql --protocol=TCP -h127.0.0.1 -u"$MYSQL_USER" -Nse "SHOW DATABASES"')
        databases = raw.splitlines()
        check(service + " account has isolated business database", expected in databases and forbidden not in databases)
        evidence[service] = databases
    REPORT["databaseVisibility"] = evidence


def scenario():
    independent_databases()
    status, participant = api.request("/api/participants", "POST", {"nom": "Pannes", "prenom": "Validation"})
    check("Failure scenario participant created", status == 201)
    pid = participant["id"]
    REPORT["participantId"] = pid
    recover(pid)
    status, _ = api.request("/api/commands/roles/" + pid, "POST")
    check("Failure scenario aggregate created", status == 202)
    role(pid, None, 0)
    status, _ = api.request("/api/commands/roles/" + pid, "PUT", {"tache": "ANIMATEUR"})
    check("Initial assignment accepted", status == 202)
    role(pid, "ANIMATEUR", 1)

    # A real JDBC dependency outage; both participant instances lose the same DB.
    try:
        compose("stop", "participant-db")
        start = time.monotonic()
        status, fallback = api.request("http://localhost:18083/demo/participants/" + pid, timeout=25)
        check("Real MySQL outage triggers honest fallback", status == 503 and fallback["degraded"]
              and fallback["participant"] is None, {"elapsedSeconds": round(time.monotonic() - start, 3)})
        status, _ = api.request("/api/commands/roles/" + pid, "PUT", {"tache": "SERVEUR"}, timeout=25)
        check("MySQL outage blocks dependent command", status == 503)
        unchanged = role(pid, "ANIMATEUR", 1)
        check("Independent role database remains readable without participant DB", unchanged["revision"] == 1)
    finally:
        compose("start", "participant-db")
    api.eventually("http://localhost:18081/actuator/health/readiness", lambda s, d: s == 200 and d["status"] == "UP", seconds=120, auth=False)
    recover(pid)
    check("JDBC dependency recovers without data loss", role(pid, "ANIMATEUR", 1)["revision"] == 1)

    # An incorrect interservice URL is a discovery/network failure, not a fake 503.
    override = ROOT / ".local" / "bad-url.compose.json"
    override.parent.mkdir(exist_ok=True)
    override.write_text(json.dumps({"services": {"role-service": {"environment": {
        "PARTICIPANT_BASE_URL": "http://service-inexistant"}}}}), encoding="utf-8")
    try:
        compose("up", "-d", "--no-deps", "role-service", override=override)
        api.eventually("http://localhost:18083/actuator/health", lambda s, d: s == 200 and d["status"] == "UP", seconds=120, auth=False)
        status, fallback = api.request("http://localhost:18083/demo/participants/" + pid)
        check("Incorrect service URL triggers network fallback", status == 503 and fallback["degraded"]
              and fallback["reason"] == "DEPENDENCY_UNAVAILABLE")
    finally:
        compose("up", "-d", "--no-deps", "role-service")
        override.unlink(missing_ok=True)
    api.eventually("http://localhost:18083/actuator/health", lambda s, d: s == 200 and d["status"] == "UP", seconds=120, auth=False)
    recover(pid)
    check("Correct service URL restores synchronous calls", True)
    check("Role and projection revision survive service recreation", role(pid, "ANIMATEUR", 1)["revision"] == 1)
    # A new command after recreation must reconstruct aggregate state from Axon.
    status, _ = api.request("/api/commands/roles/" + pid, "PUT", {"tache": "SERVEUR"})
    check("Event-sourced aggregate accepts command after recreation", status == 202)
    role(pid, "SERVEUR", 2)

    try:
        compose("stop", "participant-1", "participant-2")
        # Registry propagation can initially contain stale entries. Either network
        # refusal or no instances must be classified as dependency unavailability.
        status, fallback = api.request("http://localhost:18083/demo/participants/" + pid, timeout=25)
        check("Both business-service instances offline trigger fallback", status == 503 and fallback["degraded"])
    finally:
        compose("start", "participant-1", "participant-2")
    recover(pid)
    check("Business service outage recovers", True)

    try:
        compose("stop", "participant-1")
        deadline = time.monotonic() + 120
        seen = []
        while time.monotonic() < deadline:
            try:
                status, result = api.request("http://localhost:18083/demo/participants/" + pid, timeout=20)
                if status == 200 and result["participant"]["instanceId"] == "participant-2":
                    seen.append("participant-2")
                else:
                    seen.clear()
                if len(seen) >= 8:
                    break
            except (OSError, TimeoutError):
                seen.clear()
            time.sleep(0.4)
        check("Discovery removes stopped instance and surviving instance serves calls", len(seen) >= 8)
    finally:
        compose("start", "participant-1")
    recover(pid)

    # Persistent event store and projection, with no volume deletion.
    compose("restart", "axon-server")
    api.eventually("http://localhost:18024/actuator/health", lambda s, d: s == 200 and d["status"] == "UP", seconds=120, auth=False)
    recover(pid)
    role(pid, "SERVEUR", 2)
    status, _ = api.request("/api/commands/roles/" + pid, "PUT", {"tache": "INVITE"})
    check("Axon event journal survives server restart and accepts subsequent command", status == 202)
    role(pid, "INVITE", 3)
    check("Projection agrees with persistent Axon event history", True)
    REPORT["status"] = "PASSED"


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=pathlib.Path, default=ROOT / ".local" / "failure-scenarios.json")
    args = parser.parse_args()
    try:
        scenario()
    except Exception as error:
        REPORT["status"] = "FAILED"
        REPORT["error"] = type(error).__name__ + ": " + str(error)
        raise
    finally:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(REPORT, ensure_ascii=False, indent=2), encoding="utf-8")
