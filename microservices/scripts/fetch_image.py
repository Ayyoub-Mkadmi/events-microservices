"""Download verified public Docker Hub image layers through the host, then docker load.

Fallback for Docker Desktop proxy TLS timeouts. No credentials, daemon changes,
registry mirrors or republishing. Standard Docker archive, exact linux/amd64 image.
"""
import argparse
import concurrent.futures
import gzip
import hashlib
import json
import pathlib
import shutil
import subprocess
import tarfile
import time
import urllib.error
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]


def sha256_file(path):
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main(image, blob_host="registry-1.docker.io", manifest_digest=None):
    repository, tag = image.rsplit(":", 1)
    repository = repository if "/" in repository else "library/" + repository
    cache = ROOT / ".local" / "image-cache" / repository.replace("/", "_") / tag
    cache.mkdir(parents=True, exist_ok=True)
    token_url = "https://auth.docker.io/token?service=registry.docker.io&scope=repository:" + repository + ":pull"

    def read_url(request, timeout=45):
        for attempt in range(6):
            try:
                with urllib.request.urlopen(request, timeout=timeout) as response:
                    return response.read()
            except (OSError, urllib.error.URLError):
                if attempt == 5:
                    raise RuntimeError("Registry metadata unavailable after retries") from None
                time.sleep(min(2 ** attempt, 10))

    def token():
        return json.loads(read_url(token_url))["token"]

    def metadata(reference):
        headers = {"Authorization": "Bearer " + token(), "Accept": ", ".join([
            "application/vnd.oci.image.index.v1+json", "application/vnd.docker.distribution.manifest.list.v2+json",
            "application/vnd.oci.image.manifest.v1+json", "application/vnd.docker.distribution.manifest.v2+json"])}
        req = urllib.request.Request("https://registry-1.docker.io/v2/" + repository + "/manifests/" + reference, headers=headers)
        raw = read_url(req)
        return json.loads(raw), "sha256:" + hashlib.sha256(raw).hexdigest()

    manifest, source_digest = metadata(manifest_digest or tag)
    if manifest_digest and source_digest != manifest_digest:
        raise RuntimeError("Requested immutable manifest digest mismatch")
    if "manifests" in manifest:
        candidates = [entry for entry in manifest["manifests"]
                      if entry.get("platform", {}).get("os") == "linux"
                      and entry.get("platform", {}).get("architecture") == "amd64"]
        if len(candidates) != 1:
            raise RuntimeError("Expected one linux/amd64 platform")
        expected = candidates[0]["digest"]
        manifest, source_digest = metadata(expected)
        if source_digest != expected:
            raise RuntimeError("Platform manifest digest mismatch")
    (cache / "resolved-manifest.json").write_text(json.dumps(manifest), encoding="utf-8")

    def verify_loaded(config):
        found = subprocess.run(["docker", "image", "inspect", image], capture_output=True, text=True)
        if found.returncode:
            return False
        inspection = json.loads(found.stdout)[0]
        if inspection["RootFS"]["Layers"] != config["rootfs"]["diff_ids"]:
            return False
        if any(value and inspection["Config"].get(key) != value for key, value in config["config"].items()):
            return False
        proof = {"image": image, "platform": "linux/amd64", "manifestDigest": source_digest,
                 "configDigest": manifest["config"]["digest"], "loadedImageId": inspection["Id"],
                 "verifiedLayers": len(manifest["layers"]), "loaded": True}
        (cache / "verification.json").write_text(json.dumps(proof, indent=2), encoding="utf-8")
        return True

    cached_config = cache / (manifest["config"]["digest"].split(":")[1] + ".blob")
    if cached_config.exists() and sha256_file(cached_config) == manifest["config"]["digest"].split(":")[1]:
        if verify_loaded(json.loads(cached_config.read_text(encoding="utf-8"))):
            print("Verified already loaded public image", image, flush=True)
            return

    def download(descriptor):
        digest = descriptor["digest"].split(":", 1)[1]
        path = cache / (digest + ".blob")
        if path.exists() and sha256_file(path) == digest:
            return path
        partial = cache / (digest + ".partial")
        for attempt in range(6):
            try:
                while (partial.stat().st_size if partial.exists() else 0) < descriptor["size"]:
                    offset = partial.stat().st_size if partial.exists() else 0
                    headers = {"Authorization": "Bearer " + token()} if blob_host == "registry-1.docker.io" else {}
                    headers["Range"] = "bytes=" + str(offset) + "-" + str(min(offset + 4 * 1024 * 1024 - 1, descriptor["size"] - 1))
                    headers["Cache-Control"] = "no-cache"
                    req = urllib.request.Request("https://" + blob_host + "/v2/" + repository + "/blobs/" + descriptor["digest"], headers=headers)
                    with urllib.request.urlopen(req, timeout=45) as response:
                        if response.status == 206 and not response.headers.get("Content-Range", "").startswith("bytes " + str(offset) + "-"):
                            raise RuntimeError("Unexpected range response")
                        mode = "ab" if offset and response.status == 206 else "wb"
                        with partial.open(mode) as output:
                            shutil.copyfileobj(response, output, length=1024 * 1024)
                    if partial.stat().st_size <= offset:
                        raise RuntimeError("Layer transfer made no progress")
                if partial.stat().st_size != descriptor["size"]:
                    partial.unlink()
                    raise RuntimeError("Incorrect layer size")
                if sha256_file(partial) != digest:
                    partial.unlink()
                    raise RuntimeError("Layer digest mismatch")
                partial.replace(path)
                print("Verified layer", digest[:12], descriptor["size"], "bytes", flush=True)
                return path
            except Exception as error:
                # A redirected URL can contain a short-lived signature; never print it.
                print("Retry layer", digest[:12], "attempt", attempt + 1, type(error).__name__, flush=True)
                if attempt == 5:
                    raise RuntimeError("Unable to download verified layer " + digest[:12]) from None
                time.sleep(min(2 ** attempt, 15))

    descriptors = [manifest["config"]] + manifest["layers"]
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        paths = list(pool.map(download, descriptors))
    config_path = cache / (manifest["config"]["digest"].split(":")[1] + ".json")
    shutil.copyfile(paths[0], config_path)
    layers = []
    for descriptor, blob in zip(manifest["layers"], paths[1:]):
        name = descriptor["digest"].split(":")[1] + "/layer.tar"
        layer_path = cache / name
        layer_path.parent.mkdir(exist_ok=True)
        if not layer_path.exists():
            with blob.open("rb") as stream:
                magic = stream.read(2)
            source = gzip.open(blob, "rb") if magic == b"\x1f\x8b" else blob.open("rb")
            with source, layer_path.open("wb") as output:
                shutil.copyfileobj(source, output, length=1024 * 1024)
        layers.append(name)
    archive_manifest = cache / "manifest.json"
    archive_manifest.write_text(json.dumps([{"Config": config_path.name, "RepoTags": [image], "Layers": layers}]), encoding="utf-8")
    archive = cache / "image.tar"
    with tarfile.open(archive, "w") as output:
        output.add(config_path, arcname=config_path.name)
        output.add(archive_manifest, arcname="manifest.json")
        for name in layers:
            output.add(cache / name, arcname=name)
    result = subprocess.run(["docker", "load", "--input", str(archive)], capture_output=True, text=True, timeout=600)
    if result.returncode:
        raise RuntimeError("docker load failed: " + result.stderr[-500:])
    inspection = json.loads(subprocess.check_output(["docker", "image", "inspect", image], text=True))[0]
    config = json.loads(config_path.read_text(encoding="utf-8"))
    # Containerd-backed Docker can expose a rewritten archive manifest as Id.
    # Verify immutable uncompressed layer digests and every nonempty image setting.
    if inspection["RootFS"]["Layers"] != config["rootfs"]["diff_ids"]:
        raise RuntimeError("Loaded image layer digests mismatch")
    if any(value and inspection["Config"].get(key) != value for key, value in config["config"].items()):
        raise RuntimeError("Loaded image runtime settings mismatch")
    proof = {"image": image, "platform": "linux/amd64", "manifestDigest": source_digest,
             "configDigest": manifest["config"]["digest"], "loadedImageId": inspection["Id"],
             "verifiedLayers": len(layers), "loaded": True}
    (cache / "verification.json").write_text(json.dumps(proof, indent=2), encoding="utf-8")
    print("Loaded verified public image", image, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("image", help="Public Docker Hub image:tag")
    parser.add_argument("--blob-host", choices=["registry-1.docker.io", "mirror.gcr.io"], default="registry-1.docker.io")
    parser.add_argument("--manifest-digest", help="Optional immutable manifest reference instead of the moving tag")
    args = parser.parse_args()
    main(args.image, args.blob_host, args.manifest_digest)
