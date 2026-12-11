"""Run the collection with the runtime already bundled in local Postman Desktop.

Uses existing Edge/Playwright; installs nothing and never opens Postman account data.
The temporary third-party bundle and credentials stay outside Git, in memory/.local.
"""
import datetime
import json
import os
import pathlib
import struct
import time
import urllib.parse
from playwright.sync_api import sync_playwright
import verify as api

ROOT = pathlib.Path(__file__).resolve().parents[2]


def bundled_runtime():
    install = pathlib.Path(os.environ["LOCALAPPDATA"]) / "Postman"
    versions = sorted(install.glob("app-*/resources/app.asar"),
                      key=lambda p: tuple(int(x) for x in p.parent.parent.name[4:].split(".")), reverse=True)
    if not versions:
        raise RuntimeError("Existing Postman Desktop installation not found; no installation performed")
    archive = versions[0]
    with archive.open("rb") as stream:
        sizes = struct.unpack("<4I", stream.read(16))
        header = json.loads(stream.read(sizes[3]))
        entry = header["files"]["js"]["files"]["scratchpad"]["files"]["postman-runtime.js"]
        stream.seek(8 + sizes[1] + int(entry["offset"]))
        data = stream.read(entry["size"])
    output = api.ROOT / ".local" / "postman-runtime.js"
    output.parent.mkdir(exist_ok=True)
    output.write_bytes(data)
    return output, archive.parent.parent.name[4:]


def main():
    bundle, version = bundled_runtime()
    collection = json.loads((api.ROOT / "postman/events-microservices.postman_collection.json").read_text(encoding="utf-8"))
    for variable in collection["variable"]:
        if variable["key"] == "username":
            variable["value"] = api.ENV.get("DEMO_USERNAME", "etudiant")
        if variable["key"] == "password":
            variable["value"] = api.ENV["DEMO_PASSWORD"]
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="msedge", headless=True)
        context = browser.new_context()
        context.route("**/*", lambda route: route.continue_() if
                      urllib.parse.urlsplit(route.request.url).hostname in {"localhost", "127.0.0.1"} else route.abort())
        page = context.new_page()
        page.goto("http://localhost:18080", wait_until="domcontentloaded")
        page.add_script_tag(path=str(bundle))
        result = page.evaluate("""collectionJson => new Promise(resolve => {
          const definitions = self.webpackChunk_postman_app_scratchpad[0][1];
          const definition = Object.values(definitions).find(fn => fn.toString().includes('"postman-collection":'));
          if (!definition) return resolve({error: 'Unrecognized bundled runtime'});
          const source = definition.toString();
          if (!source.endsWith('(1)}')) return resolve({error: 'Unrecognized runtime entry'});
          // Export the existing Browserify loader; no runtime/request/test behavior is changed.
          const moduleObject = {exports: {}};
          eval('(' + source.replace(/\\(1\\)\\}$/, '}') + ')')(moduleObject, moduleObject.exports, () => {});
          const load = moduleObject.exports;
          const runtime = load(1);
          const sdk = load(Number(source.match(/"postman-collection":(\\d+)/)[1]));
          const collection = new sdk.Collection(collectionJson);
          const report = {requests: [], assertions: [], scriptErrors: []};
          new runtime.Runner().run(collection, {
            timeout: {request: 25000, script: 10000}, delay: {item: 1500},
            requester: {disableCookies: true, strictSSL: true}
          }, (error, run) => {
            if (error) return resolve({error: error.message});
            run.start({
              request: (error, cursor, response, request, item) => report.requests.push({
                name: item.name, status: response ? response.code : null, error: error ? error.message : null}),
              assertion: (cursor, assertions) => assertions.forEach(assertion => report.assertions.push({
                name: assertion.name || assertion.assertion, passed: assertion.passed === true && !assertion.error && !assertion.skipped,
                error: assertion.error ? assertion.error.message : null})),
              script: (error) => { if (error) report.scriptErrors.push(error.message); },
              done: error => resolve({...report, error: error ? error.message : null})
            });
          });
          setTimeout(() => resolve({...report, error: 'Collection timeout'}), 150000);
        })""", collection)
        browser.close()
    result["timestamp"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
    result["engine"] = "Existing Postman Desktop bundled Postman Runtime"
    result["desktopVersion"] = version
    passed = (not result.get("error") and len(result.get("requests", [])) == len(collection["item"])
              and len(result.get("assertions", [])) >= len(collection["item"])
              and all(entry["passed"] for entry in result["assertions"]) and not result.get("scriptErrors"))
    result["status"] = "PASSED" if passed else "FAILED"
    fixture_path = api.ROOT / ".local" / "failure-scenarios.json"
    if passed and fixture_path.exists():
        fixture = json.loads(fixture_path.read_text(encoding="utf-8"))
        deadline = time.monotonic() + 45
        healthy = 0
        while time.monotonic() < deadline and healthy < 3:
            status, response = api.request("http://127.0.0.1:18083/demo/participants/" + fixture["participantId"])
            healthy = healthy + 1 if status == 200 and not response["degraded"] else 0
            time.sleep(1)
        result["dependencyRecoveredAfterCollection"] = healthy == 3
        if healthy != 3:
            passed = False
            result["status"] = "FAILED"
            result["error"] = "Dependency did not recover after collection"
    destination = api.ROOT / ".local" / "postman-run.json"
    destination.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(result["status"], "Postman Runtime:", len(result.get("requests", [])), "requests,",
          len(result.get("assertions", [])), "assertions", flush=True)
    if not passed:
        raise RuntimeError("Collection execution failed; inspect the sanitized local report")


if __name__ == "__main__":
    main()
