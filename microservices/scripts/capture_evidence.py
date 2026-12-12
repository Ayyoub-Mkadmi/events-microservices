"""Capture genuine live web pages using the existing Edge and Playwright installation."""
import base64
import datetime
import json
import hashlib
import pathlib
import time
import urllib.parse
from playwright.sync_api import sync_playwright, expect
import verify as api

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "docs" / "evidence" / "screenshots"


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    (OUTPUT / "index.json").unlink(missing_ok=True)
    results = []
    fixture = json.loads((api.ROOT / ".local" / "failure-scenarios.json").read_text(encoding="utf-8"))
    if fixture.get("status") != "PASSED":
        raise RuntimeError("Complete verify_failures.py before final screenshots")
    pid = fixture["participantId"]
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="msedge", headless=True)
        context = browser.new_context(viewport={"width": 1600, "height": 1000}, device_scale_factor=1)
        page = context.new_page()

        def capture(name, url, ready=None, target_page=None):
            target = target_page or page
            response = target.goto(url, wait_until="domcontentloaded", timeout=45000)
            if response and response.status != 200:
                raise RuntimeError("Non-200 page: " + name)
            if ready:
                target.locator(ready).first.wait_for(state="visible", timeout=20000)
            target.wait_for_timeout(2000)
            target.screenshot(path=str(OUTPUT / (name + ".png")), full_page=True)
            results.append({"page": name, "url": url, "httpStatus": response.status if response else None,
                            "capturedAt": datetime.datetime.now(datetime.timezone.utc).isoformat()})
            print("Captured live page", name, flush=True)

        response = page.goto("http://localhost:18080", wait_until="domcontentloaded")
        if response.status != 200:
            raise RuntimeError("Interface unavailable")
        page.locator("#username").fill(api.ENV.get("DEMO_USERNAME", "etudiant"))
        page.locator("#password").fill(api.ENV["DEMO_PASSWORD"])
        page.locator('[data-tab="people"]').click()
        page.locator("#participant").fill(pid)
        page.locator("#read").click()
        expect(page.locator("#output")).to_contain_text("INVITE", timeout=15000)
        page.locator("#password").fill("")
        page.screenshot(path=str(OUTPUT / "interface-cqrs.png"), full_page=True)
        results.append({"page": "interface-cqrs", "url": "http://localhost:18080", "queryParticipant": pid,
                        "capturedAt": datetime.datetime.now(datetime.timezone.utc).isoformat()})
        capture("eureka-instances", "http://localhost:18761")
        capture("axon-server", "http://localhost:18024")
        capture("prometheus-targets", "http://localhost:19091/targets")
        capture("swagger-roles", "http://localhost:18083/swagger-ui/index.html", ".swagger-ui .info")
        capture("swagger-participants", "http://localhost:18081/swagger-ui/index.html", ".swagger-ui .info")

        status, observed = api.request("/api/demo/participants/" + pid)
        if status != 200 or observed["degraded"]:
            raise RuntimeError("Live interservice call failed before trace capture")
        def cross_service(status, traces):
            return status == 200 and any({"role-service", "participant-service"}.issubset({
                span.get("localEndpoint", {}).get("serviceName") for span in trace}) for trace in (traces or []))
        status, traces = api.eventually("http://localhost:19411/api/v2/traces?serviceName=role-service&limit=100",
                                        cross_service, seconds=30, auth=False)
        candidates = [trace for trace in traces if {"role-service", "participant-service"}.issubset({
            span.get("localEndpoint", {}).get("serviceName") for span in trace})]
        if status != 200 or not candidates:
            raise RuntimeError("No genuine distributed trace available")
        trace_id = candidates[0][0]["traceId"]
        capture("zipkin-distributed-trace", "http://localhost:19411/zipkin/traces/" + trace_id)

        grafana_auth = "Basic " + base64.b64encode(("etudiant:" + api.ENV["GRAFANA_PASSWORD"]).encode()).decode()
        grafana_context = browser.new_context(viewport={"width": 1600, "height": 1200})
        def grafana_request(route):
            destination = urllib.parse.urlsplit(route.request.url)
            if destination.hostname in {"localhost", "127.0.0.1"} and destination.port == 13001:
                headers = dict(route.request.headers)
                headers["Authorization"] = grafana_auth
                route.continue_(headers=headers)
            else:
                route.abort()
        grafana_context.route("**/*", grafana_request)
        grafana = grafana_context.new_page()
        capture("grafana-dashboard", "http://localhost:13001/d/events-roles?orgId=1&from=now-15m&to=now",
                target_page=grafana)
        grafana.wait_for_timeout(4000)
        grafana.screenshot(path=str(OUTPUT / "grafana-dashboard.png"), full_page=True)
        coverage = ROOT / "microservices" / "role-service" / "target" / "site" / "jacoco" / "index.html"
        capture("jacoco-role-service", coverage.resolve().as_uri())
        aggregate = ROOT / "microservices/coverage-report/target/site/jacoco-aggregate/index.html"
        capture("jacoco-platform", aggregate.resolve().as_uri())
        browser.close()
    platform = json.loads((api.ROOT / ".local/browser-verification.json").read_text(encoding="utf-8"))
    if platform.get("status") != "PASSED":
        raise RuntimeError("Complete real platform browser verification before publishing captures")
    for shot in platform["screenshots"]:
        if hashlib.sha256((OUTPUT / (shot["page"] + ".png")).read_bytes()).hexdigest() != shot["sha256"]:
            raise RuntimeError("Platform screenshot changed after browser verification")
        results.append(shot)
    for result in results:
        result["sha256"] = hashlib.sha256((OUTPUT / (result["page"] + ".png")).read_bytes()).hexdigest()
    supplemental = OUTPUT / "excellence-index.json"
    if supplemental.exists():
        for shot in json.loads(supplemental.read_text(encoding="utf-8")):
            if shot.get("reviewStatus") != "VISUALLY_REVIEWED":
                raise RuntimeError("Supplemental capture needs visual review")
            if hashlib.sha256((OUTPUT / (shot["page"] + ".png")).read_bytes()).hexdigest() != shot["sha256"]:
                raise RuntimeError("Supplemental capture provenance mismatch")
            results.append(shot)
    (OUTPUT / "index.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
