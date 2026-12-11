"""Start only the built Config/Eureka JARs, verify HTTP, then stop our own processes."""
import datetime
import json
import os
import pathlib
import shutil
import socket
import subprocess
import time
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUTPUT = ROOT / ".local"


def main():
    OUTPUT.mkdir(exist_ok=True)
    java = str(pathlib.Path(os.environ["JAVA_HOME"]) / "bin/java.exe") if os.environ.get("JAVA_HOME") else shutil.which("java")
    if not java:
        raise RuntimeError("An existing Java 17+ installation is required")
    processes, logs = [], []
    report = {"timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(), "checks": []}
    try:
        for name, port in [("config-server", 18888), ("discovery-server", 18761)]:
            with socket.socket() as probe:
                probe.bind(("127.0.0.1", port))
            jar = ROOT / name / "target" / (name + "-1.0.0-SNAPSHOT.jar")
            if not jar.exists():
                raise RuntimeError("Build first: " + name)
            log = open(OUTPUT / (name + "-smoke.log"), "wb")
            logs.append(log)
            processes.append(subprocess.Popen(
                [java, "-Xmx256m", "-jar", str(jar)], cwd=ROOT,
                stdout=log, stderr=subprocess.STDOUT,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)))
        def fetch(url):
            req = urllib.request.Request(url, headers={"Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=3) as response:
                return response.status, json.load(response)
        deadline = time.monotonic() + 50
        pending = {18888, 18761}
        while pending and time.monotonic() < deadline:
            for port in list(pending):
                try:
                    status, body = fetch(f"http://localhost:{port}/actuator/health")
                    if status == 200 and body["status"] == "UP":
                        pending.remove(port)
                except (OSError, ValueError):
                    pass
            if pending:
                time.sleep(0.5)
        if pending:
            raise RuntimeError("Services not ready: " + str(sorted(pending)))
        status, config = fetch("http://localhost:18888/role-service/default")
        sources = [entry["source"] for entry in config["propertySources"]]
        assert status == 200 and any(source.get("demo.config-source") == "centralized-events-config" for source in sources)
        assert any(source.get("resilience4j.retry.instances.participants.max-attempts") == 3 for source in sources)
        report["checks"].append({"name": "Config Server serves central role configuration", "passed": True})
        status, registry = fetch("http://localhost:18761/eureka/apps")
        assert status == 200 and "applications" in registry
        report["checks"].append({"name": "Eureka registry responds to real HTTP", "passed": True})
        report["status"] = "PASSED"
        print("PASS Config Server central configuration; PASS Eureka HTTP registry")
    except Exception as error:
        report["status"] = "FAILED"
        report["error"] = type(error).__name__ + ": " + str(error)
        raise
    finally:
        for process in processes:
            process.terminate()
        for process in processes:
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)
        for log in logs:
            log.close()
        report["started_processes_stopped"] = all(p.poll() is not None for p in processes)
        (OUTPUT / "platform-smoke.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
