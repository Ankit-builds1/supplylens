"""Generate inventories only for the two bundled, non-installable fixtures."""

import json
import os
import socket
import subprocess
import tempfile
import time
from pathlib import Path

import requests


def identities(pkg: dict) -> list[str]:
    return [
        f"pkg:{pkg['type']}/{name['name']}@{v['version']}"
        for ns in pkg["namespaces"]
        if not ns["namespace"]
        for name in ns["names"]
        if name["name"].startswith("sl-study-")
        for v in name["versions"]
    ]


def query(endpoint: str) -> dict:
    reply = requests.post(
        endpoint, json={"query": Path("configs/inventory.graphql").read_text()}, timeout=20
    )
    reply.raise_for_status()
    body = reply.json()
    if body.get("errors"):
        raise ValueError(body["errors"])
    data = body["data"]
    nodes = sorted(x for pkg in data["packages"] for x in identities(pkg))
    edges = sorted(
        [x, y]
        for e in data["IsDependency"]
        for x in identities(e["package"])
        for y in identities(e["dependencyPackage"])
    )
    if not nodes:
        raise ValueError("No fixture packages in GUAC")
    return {"packages": nodes, "edges": edges}


def run() -> None:
    dest = Path(".local/inventory")
    dest.mkdir(exist_ok=True, parents=True)
    endpoint = "http://127.0.0.1:18473/query"
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 18473))
    with tempfile.TemporaryDirectory(dir=".local") as tmp:
        for lang in ["python", "javascript"]:
            subprocess.run(
                [
                    os.getenv("SYFT", "syft"),
                    "dir:fixtures/" + lang + "-sample",
                    "-q",
                    "-o",
                    f"cyclonedx-json@1.5={tmp}/{lang}.json",
                ],
                env={**os.environ, "SYFT_CHECK_FOR_APP_UPDATE": "false"},
                check=True,
                timeout=60,
            )
        server = subprocess.Popen(
            [os.getenv("GUACGQL", "guacgql"), "--gql-listen-port", "18473", "--kv-store", "memmap"]
        )
        try:
            for _ in range(80):
                if server.poll() is not None:
                    raise RuntimeError("GUAC failed to start")
                try:
                    if requests.post(endpoint, json={"query": "{__typename}"}, timeout=1).ok:
                        break
                except requests.ConnectionError:
                    pass
                time.sleep(0.25)
            else:
                raise TimeoutError("GUAC not ready")
            receipt = subprocess.run(
                [os.getenv("GUACONE", "guacone"), "collect", "files", "--gql-addr", endpoint, tmp],
                check=True,
                timeout=90,
                capture_output=True,
            )
            if b"completed ingesting 2 documents of 2" not in receipt.stdout + receipt.stderr:
                raise RuntimeError(
                    "Could not verify ingestion of both documents with guacone v1.1.0"
                )
            graph = query(endpoint)
            for p in Path(tmp).glob("*.json"):
                (dest / p.name).write_bytes(p.read_bytes())
            (dest / "graph.json").write_text(json.dumps(graph, indent=2) + "\n")
            print(len(graph["packages"]), "identities,", len(graph["edges"]), "relationships")
        finally:
            if server.poll() is None:
                server.terminate()
                server.wait(timeout=10)


if __name__ == "__main__":
    run()
