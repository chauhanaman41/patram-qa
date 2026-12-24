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
            page.goto(url)
            page.set_default_timeout(240000)
            frames = []

            def capture(caption: str, secs: int = 6) -> None:
                page.evaluate(
                    """label=>{
                    let e=document.getElementById('caption');
                    if(!e){e=document.createElement('div');e.id='caption';document.body.appendChild(e)}
                    e.style.cssText='position:fixed;bottom:0;left:0;right:0;background:#13354a;color:#fff;padding:21px 34px;font-size:22px;z-index:9999';
                    e.textContent=label
                }""",
                    caption,
                )
                page.wait_for_timeout(280)
                frames.append((page.screenshot(), secs))

            def click(name: str) -> None:
                page.get_by_role("button", name=name, exact=True).click()

            def ask(q: str) -> None:
                click("Ask")
                page.get_by_label("Question", exact=True).fill(q)
                capture(q, 4)
                click("Submit Question")
                page.locator(".workspace").wait_for()

            click("Create Collection")
            page.locator("#pdf-upload").set_input_files(seed_demo(tmp))
            expect(page.get_by_role("status")).to_contain_text("3 page", timeout=240000)
            capture(f"{reader}   /   One synthetic annual report, two financial years and a missing state.")
            ask("What was Punjab revenue in FY2025?")
            expect(page.get_by_label("Verified answer")).to_contain_text("58")
            page.locator(".viewer-stage img").evaluate("e=>e.decode()")
            capture("The value is 58 crore. PDF page 3 is printed as page 1. The footnote excludes returns.")
            ask("Punjab ka revenue FY2024 se FY2025 tak kitna badha?")
            expect(page.get_by_label("Verified answer")).to_contain_text("16")
            expect(page.get_by_label("Choose visualization")).to_have_value("17")
            page.locator(".viewer-stage img").evaluate("e=>e.decode()")
            click("Show formula details")
            capture(
                "A Hinglish comparison links 42 and 58 to their source pages. The increase is 16 crore.", 7
            )
            page.locator(".cite-chip").nth(2).click()
            page.locator(".viewer-stage img").evaluate("e=>e.decode()")
            page.get_by_label("Choose visualization").select_option("1")
            expect(page.get_by_label("Choose visualization")).to_have_value("1")
            expect(page.locator('[aria-label="Rendered visualization"]')).to_contain_text("42")
            capture(
                "Switch to a table and inspect the second source. Both operands stay attached to the answer."
            )
            ask("What was Gujarat revenue in FY2025?")
            expect(page.get_by_test_id("missing-answer")).to_have_text("not found")
            assert not page.locator(".cite-chip").count()
            capture("The year matches, but the state does not. The app abstains and clears prior citations.")
            click("Runs")
            expect(page.locator("meter")).to_have_count(5)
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
