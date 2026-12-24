"""Run an isolated browser regression on the compiled application and encode captioned evidence."""

import json
import socket
import subprocess
import threading
import time
from pathlib import Path
from tempfile import TemporaryDirectory

import imageio_ffmpeg
import uvicorn
from apps.api.dependencies import build_container
from apps.api.main import create_app
from playwright.sync_api import expect, sync_playwright
from scripts.seed_public_demo import seed_demo


def record(tmp: Path) -> None:
    out = Path("artifacts/public/submission")
    out.mkdir(parents=True, exist_ok=True)
    c = build_container("local", db_path=str(tmp / "demo.db"), objects_dir=str(tmp / "objects"))
    reader = "Native PDF control" if c.settings.inference.reader == "native" else "Patram 1.5 + PDF geometry"
    app = create_app(c)
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    url = f"http://127.0.0.1:{sock.getsockname()[1]}"
    server = uvicorn.Server(uvicorn.Config(app, log_level="error"))
    thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
    thread.start()
    try:
        for _ in range(100):
            if server.started:
                break
            time.sleep(0.05)
        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel="chrome", headless=True)
            page = browser.new_page(viewport={"width": 1440, "height": 960})
            page.goto(url + "/app")
            page.set_default_timeout(20000)
            frames = []

            def capture(caption: str, secs: int = 6) -> None:
                page.evaluate(
                    """label=>{
                    let e=document.getElementById('caption');
                    if(!e){e=document.createElement('div');e.id='caption';document.body.appendChild(e)}
                    e.style.cssText='position:fixed;pointer-events:none;bottom:0;left:0;right:0;background:#13354a;color:#fff;padding:21px 34px;font-size:22px;z-index:9999';
                    e.textContent=label
                }""",
                    caption,
                )
                page.wait_for_timeout(280)
                frames.append((page.screenshot(), secs))

            def click(name: str) -> None:
                page.get_by_role("button", name=name, exact=True).click()

            def ask(q: str) -> None:
                page.get_by_label("Ask a question").fill(q)
                capture(q, 4)
                click("Submit question")

            click("+ Collection")
            page.get_by_label("New collection name").fill("Annual reports")
            click("Save")
            expect(page.get_by_label("Workspace collection")).to_contain_text("Annual reports")
            click("+ Add PDF")
            page.locator("input[type=file]").set_input_files(seed_demo(tmp))
            click("Ingest PDF")
            expect(page.get_by_text("Annual_Report_Demo.pdf · active", exact=False)).to_be_visible(
                timeout=240000
            )
            expect(page.get_by_role("button", name="Cancel")).to_have_count(0)
            source = page.locator(".source-item input[type=checkbox]").first
            source.uncheck()
            page.get_by_label("Ask a question").fill("test")
            expect(page.get_by_label("Submit question")).to_be_disabled()
            source.check()
            page.get_by_label("Ask a question").fill("")
            capture(f"{reader} / Generated annual report. Two financial years and one missing state.")
            ask("What was Punjab revenue in FY2025?")
            expect(page.get_by_label("Verified answer").last).to_contain_text(
                "58", timeout=120000 if c.settings.inference.reader != "native" else 12000
            )
            page.get_by_role("tab", name="Crop / Table").click()
            page.locator('img[alt^="High-DPI crop"]').evaluate("e=>e.decode()")
            capture("The value is 58 crore on PDF page 3. The footnote excludes returns.")
            page.get_by_role("tab", name="PDF Page").click()
            ask("Punjab ka revenue FY2024 se FY2025 tak kitna badha?")
            expect(page.get_by_label("Verified answer").last).to_contain_text(
                "16", timeout=120000 if c.settings.inference.reader != "native" else 12000
            )
            expect(page.get_by_label("Choose visualization")).to_have_value("17", timeout=15000)
            page.get_by_label("Verified answer").last.get_by_role("button", name="Trace & Formula").click()
            capture("The Hinglish comparison cites 42 and 58. The increase is 16 crore.", 7)
            page.get_by_label("Choose visualization").select_option("1")
            expect(page.get_by_label("Choose visualization")).to_have_value("1")
            expect(page.locator('[aria-label="Rendered visualization"]')).to_contain_text("42")
            capture("Both source values remain visible in the table.")
            ask("What was Gujarat revenue in FY2025?")
            expect(page.get_by_test_id("missing-answer")).to_have_text(
                "not found", timeout=120000 if c.settings.inference.reader != "native" else 12000
            )
            expect(page.get_by_label("Choose visualization")).to_have_count(0)
            capture("The state is absent. The app abstains. Earlier answers remain in the thread.")
            page.goto(url + "/eval")
            expect(page.get_by_text("FinQA test", exact=True)).to_be_visible()
            data = json.loads(Path("var/runs/finqa/scores.json").read_text())
            delta = data["header_vs_row"]["delta"] * 100
            capture(
                f"FinQA development split   /   Keeping column names improved complete retrieval by {delta:.1f} percentage points.",
                8,
            )
            browser.close()
            target = out / (
                "walkthrough.mp4" if c.settings.inference.reader == "native" else "patram-walkthrough.mp4"
            )
            with subprocess.Popen(
                [
                    imageio_ffmpeg.get_ffmpeg_exe(),
                    "-loglevel",
                    "error",
                    "-y",
                    "-f",
                    "image2pipe",
                    "-framerate",
                    "4",
                    "-i",
                    "-",
                    "-pix_fmt",
                    "yuv420p",
                    "-c:v",
                    "libx264",
                    "-threads",
                    "2",
                    "-movflags",
                    "+faststart",
                    str(target),
                ],
                stdin=subprocess.PIPE,
            ) as ff:
                assert ff.stdin
                for i, (frame, seconds) in enumerate(frames):
                    Path(f"var/frame-{i}.png").write_bytes(frame)
                    ff.stdin.write(frame * (4 * seconds))
                ff.stdin.close()
                if ff.wait():
                    raise RuntimeError("Video encoder failed")
            print(imageio_ffmpeg.count_frames_and_secs(str(target)))
    finally:
        server.should_exit = True
        thread.join(10)
        c.repo._conn.close()
        sock.close()


if __name__ == "__main__":
    with TemporaryDirectory(dir="var") as base:
        record(Path(base))
