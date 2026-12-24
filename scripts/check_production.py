"""Exercise the production repository with an ephemeral PostgreSQL cluster and mocked S3."""

import os
import secrets
import socket
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from apps.api.dependencies import build_container
from moto import mock_aws
from scripts.seed_public_demo import seed_demo


def check():
    pg = Path(os.environ.get("PG_BIN", r"C:\Program Files\PostgreSQL\18\bin"))
    with TemporaryDirectory(dir="var") as tmp:
        root = Path(tmp).resolve()
        cluster = str(root / "pg")
        pwd = secrets.token_hex(16)
        pw = root / "auth"
        pw.write_text(pwd)
        subprocess.run(
            [
                pg / "initdb",
                "-D",
                cluster,
                "--username=patram",
                "--encoding=UTF8",
                "--locale=C",
                "--auth=scram-sha-256",
                f"--pwfile={pw}",
            ],
            check=True,
        )
        pw.unlink()
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        ctl = [pg / "pg_ctl", "-D", cluster, "-w"]
        subprocess.run([*ctl, "-l", str(root / "log"), "-o", f"-h 127.0.0.1 -p {port}", "start"], check=True)
        try:
            with (
                mock_aws(),
                patch.dict(
                    os.environ,
                    {
                        "PATRAM_READER": "native",
                        "DATABASE_URL": f"postgresql://patram:{pwd}@127.0.0.1:{port}/postgres",
                        "S3_ENDPOINT": "https://s3.amazonaws.com",
                        "S3_ACCESS_KEY": "testing",
                        "S3_SECRET_KEY": "testing",
                    },
                ),
            ):
                c = build_container("production")
                try:
                    c.objects.client.create_bucket(Bucket=c.objects.bucket)
                    svc = c.service
                    col = svc.create_collection("QA")
                    pdf = seed_demo(root).read_bytes()
                    ingest = svc.ingest_pdf(col.id, pdf, "demo.pdf")
                    assert ingest.claim_count >= 2
                    assert c.objects.get_bytes(ingest.version.object_key) == pdf
                    for question, expected in [
                        ("What was Punjab revenue in FY2025?", "58"),
                        ("Punjab ka revenue FY2024 se FY2025 tak kitna badha?", "16"),
                        ("What was Gujarat revenue in FY2025?", "not found"),
                    ]:
                        answer = svc.answer_question(col.id, question)
                        assert expected in answer.answer, answer
                        print(expected, "passed")
                finally:
                    c.repo.close()
        finally:
            subprocess.run([*ctl, "stop", "-m", "fast"], check=True)


if __name__ == "__main__":
    check()
