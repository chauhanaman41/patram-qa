"""Check the loopback Compose proxy and dispatch an isolated snapshot check via Redis."""

import json
import subprocess
import uuid
from pathlib import Path
from tempfile import TemporaryDirectory

import httpx
from scripts.seed_public_demo import seed_demo


def main():
    with (
        httpx.Client(base_url="http://127.0.0.1:15173", timeout=60, trust_env=False) as client,
        TemporaryDirectory(dir="var") as tmp,
    ):
        for url in ["/", "/app", "/docs", "/eval", "/get-started", "/about"]:
            assert "text/html" in client.get(url).raise_for_status().headers["content-type"]
        ready = client.get("/v1/health/ready").raise_for_status().json()
        assert ready["reader"] == "native" and ready["storage_backend"] == "postgres"
        assert client.get("/v1/missing-route").status_code == 404
        col = (
            client.post("/v1/collections", json={"name": "compose-check-" + uuid.uuid4().hex[:8]})
            .raise_for_status()
            .json()
        )
        scope = "/v1/collections/" + col["id"]
        pdf = seed_demo(Path(tmp)).read_bytes()
        doc = (
            client.post(scope + "/documents", files={"file": ("annual.pdf", pdf, "application/pdf")})
            .raise_for_status()
            .json()
        )
        assert doc["page_count"] == 3 and doc["claim_count"] >= 2
        checks = []
        for question, expected in [
            ("What was Punjab revenue in FY2025?", "58"),
            ("Punjab ka revenue FY2024 se FY2025 tak kitna badha?", "16"),
            ("What was Gujarat revenue in FY2025?", "not found"),
        ]:
            q = (
                client.post(
                    scope + "/questions", json={"question": question, "version_ids": [doc["version_id"]]}
                )
                .raise_for_status()
                .json()
            )
            answer = client.get("/v1/answers/" + q["answer_id"]).raise_for_status().json()
            pages = sorted({c["page"] for c in answer["citations"]})
            if expected == "not found":
                assert answer == {"answer": "not found", "citations": []}
            else:
                assert answer["claims"][0]["value"] == expected
                assert pages == ([3] if expected == "58" else [2, 3])
            checks.append({"answer": answer["answer"], "pages": pages})
        script = "from apps.worker.main import verify_projection;import sys,json;print(json.dumps(verify_projection.delay(sys.argv[1]).get(timeout=25)))"
        proc = subprocess.run(
            [
                "docker",
                "compose",
                "--profile",
                "full",
                "exec",
                "-T",
                "api",
                "python",
                "-c",
                script,
                col["id"],
            ],
            check=True,
            timeout=45,
            capture_output=True,
            text=True,
        )
        result = json.loads(proc.stdout)
        assert result["verified"] and result["snapshot_id"] == doc["snapshot_id"] and not result["swapped"]
        report = {
            "reader": ready["reader"],
            "storage": ready["storage_backend"],
            "checks": checks,
            "worker": result,
        }
        Path("var/runs/compose-qa.json").write_text(json.dumps(report, indent=2))
        print(report)


if __name__ == "__main__":
    main()
