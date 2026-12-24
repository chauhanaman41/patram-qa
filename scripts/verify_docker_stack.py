"""Live end-to-end verification of Docker PostgreSQL 16, SeaweedFS S3, OpenSearch 2.17.1 k-NN, and Redis 7."""

from __future__ import annotations

import json
import os
import socket
import uuid
from pathlib import Path
from tempfile import TemporaryDirectory

import httpx
from apps.api.dependencies import build_container
from scripts.seed_public_demo import seed_demo

from patram_qa.contracts.evidence import Chunk
from patram_qa.storage.opensearch import build_opensearch_chunk_doc, opensearch_index_template_path


def _redis_cmd(raw: bytes, host: str = "127.0.0.1", port: int = 6380) -> str:
    with socket.create_connection((host, port), timeout=5) as s:
        s.sendall(raw)
        return s.recv(4096).decode("utf-8", errors="replace").strip()


def main() -> None:
    report: dict[str, object] = {}

    # 1. Redis 7 live check (default host port 6380 to avoid host-port collisions on 6379)
    redis_port = int(os.environ.get("REDIS_HOST_PORT", "6380"))
    pong = _redis_cmd(b"*1\r\n$4\r\nPING\r\n", port=redis_port)
    assert pong == "+PONG", f"Unexpected Redis response: {pong!r}"
    probe_key = f"patram:verify:{uuid.uuid4().hex[:8]}"
    probe_val = uuid.uuid4().hex
    set_cmd = (
        f"*3\r\n$3\r\nSET\r\n${len(probe_key)}\r\n{probe_key}\r\n${len(probe_val)}\r\n{probe_val}\r\n"
    ).encode()
    assert _redis_cmd(set_cmd, port=redis_port) == "+OK"
    get_cmd = f"*2\r\n$3\r\nGET\r\n${len(probe_key)}\r\n{probe_key}\r\n".encode()
    got = _redis_cmd(get_cmd, port=redis_port)
    assert probe_val in got, f"Unexpected Redis GET response: {got!r}"
    del_cmd = f"*2\r\n$3\r\nDEL\r\n${len(probe_key)}\r\n{probe_key}\r\n".encode()
    _redis_cmd(del_cmd, port=redis_port)
    report["redis"] = {"status": "passed", "port": redis_port, "response": pong, "roundtrip": True}

    # 2. OpenSearch 2.17.1 + k-NN index template + BM25 + vector search
    os_url = os.environ.get("SEARCH_URL", "http://127.0.0.1:9200").rstrip("/")
    idx_name = f"patram-chunks-verify-{uuid.uuid4().hex[:8]}"
    with httpx.Client(timeout=20.0) as client:
        health = client.get(f"{os_url}/_cluster/health").json()
        assert health["status"] in ("green", "yellow")
        tpl = json.loads(opensearch_index_template_path().read_text(encoding="utf-8"))
        tpl["index_patterns"] = [idx_name]
        tpl["priority"] = 999
        tpl_resp = client.put(f"{os_url}/_index_template/{idx_name}", json=tpl)
        assert tpl_resp.status_code == 200, tpl_resp.text
        try:
            create_resp = client.put(f"{os_url}/{idx_name}")
            assert create_resp.status_code in (200, 201), create_resp.text
            ch = Chunk(
                snapshot_id=uuid.uuid4(),
                version_id=uuid.uuid4(),
                page_index=2,
                title="Annual Report FY2025",
                header_path="State / Revenue",
                exact_codes=["AB-007"],
                search_text="Punjab FY2025 revenue INR 58 crore excludes returns",
                raw_text="Punjab 58",
                token_count=8,
            )
            vec = [0.0] * 1024
            vec[0] = 1.0
            doc = build_opensearch_chunk_doc(ch, workspace_id="ws-1", collection_id="col-1", embedding=vec)
            put_resp = client.put(f"{os_url}/{idx_name}/_doc/{ch.id}?refresh=true", json=doc)
            assert put_resp.status_code in (200, 201), put_resp.text
            bm25 = client.post(
                f"{os_url}/{idx_name}/_search",
                json={"query": {"match": {"body": "Punjab revenue"}}},
            ).json()
            assert bm25["hits"]["total"]["value"] == 1
            knn = client.post(
                f"{os_url}/{idx_name}/_search",
                json={"size": 1, "query": {"knn": {"embedding": {"vector": vec, "k": 1}}}},
            ).json()
            assert knn["hits"]["total"]["value"] == 1
            report["opensearch"] = {
                "status": "passed",
                "cluster_status": health["status"],
                "bm25_hits": bm25["hits"]["total"]["value"],
                "knn_hits": knn["hits"]["total"]["value"],
                "dimension": 1024,
            }
        finally:
            client.delete(f"{os_url}/{idx_name}")
            client.delete(f"{os_url}/_index_template/{idx_name}").raise_for_status()

    # 3. Live PostgreSQL 16 + SeaweedFS S3 via production AppContainer
    pg_port = os.environ.get("POSTGRES_HOST_PORT", "5433")
    pg_pwd = os.environ.get("POSTGRES_PASSWORD", "patram_local_dev")
    s3_endpoint = os.environ.get("S3_ENDPOINT", "http://127.0.0.1:9000")
    os.environ.update(
        {
            "PATRAM_READER": "native",
            "DATABASE_URL": f"postgresql+psycopg://patram:{pg_pwd}@127.0.0.1:{pg_port}/patram",
            "S3_ENDPOINT": s3_endpoint,
            "S3_BUCKET": "patram-evidence",
            "S3_ACCESS_KEY": os.environ.get("S3_ACCESS_KEY", "patramadmin"),
            "S3_SECRET_KEY": os.environ.get("S3_SECRET_KEY", "patramlocaldev"),
        }
    )
    container = build_container("production")
    try:
        try:
            container.objects.client.create_bucket(Bucket=container.objects.bucket)
        except container.objects.client.exceptions.BucketAlreadyOwnedByYou:
            pass
        container.objects.client.head_bucket(Bucket=container.objects.bucket)
        with TemporaryDirectory() as tmp:
            pdf = seed_demo(Path(tmp)).read_bytes()
            col = container.service.create_collection(f"docker-verify-{uuid.uuid4().hex[:6]}")
            ingest = container.service.ingest_pdf(col.id, pdf, "Annual_Report_Demo.pdf")
            assert ingest.claim_count >= 2
            roundtrip = container.objects.get_bytes(ingest.version.object_key)
            assert roundtrip == pdf
            qa_checks = []
            for q, expected in [
                ("What was Punjab revenue in FY2025?", "58"),
                ("Punjab ka revenue FY2024 se FY2025 tak kitna badha?", "16"),
                ("What was Gujarat revenue in FY2025?", "not found"),
            ]:
                ans = container.service.answer_question(col.id, q)
                if expected == "not found":
                    assert ans.to_public_payload() == {"answer": "not found", "citations": []}
                else:
                    assert ans.claims and ans.claims[0].value == expected and ans.citations, ans
                qa_checks.append({"question": q, "expected": expected, "matched": True})
        report["reader"] = "native"
        report["postgres_16_and_seaweedfs_s3"] = {
            "status": "passed",
            "postgres_port": int(pg_port),
            "s3_endpoint": s3_endpoint,
            "bucket": container.objects.bucket,
            "object_roundtrip_bytes": len(pdf),
            "claims_persisted": ingest.claim_count,
            "qa_checks": qa_checks,
        }
    finally:
        container.repo.close()

    out_path = Path("var/runs/docker-stack.json")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
