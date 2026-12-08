"""
Capture full-page screenshots of every app page with headless Microsoft Edge / Chrome,
driven over the Chrome DevTools Protocol (waits until Streamlit has finished rendering).

The app must be running first:  streamlit run app.py   (http://localhost:8501)
Run:  python docs/capture_screenshots.py
"""
import asyncio
import base64
import json
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

import websockets

OUT = Path(__file__).resolve().parent / "screenshots"
OUT.mkdir(exist_ok=True)
BASE = "http://localhost:8501"
PORT = 9333
WIDTH = 1440

PAGES = [
    ("01_home", "/"),
    ("02_dashboard", "/dashboard"),
    ("03_student_profile", "/student_profile"),
    ("04_data_insights", "/insights"),
    ("05_predict_student", "/predict_student?example=struggling"),
    ("06_batch_prediction", "/batch"),
    ("07_model_performance", "/model_performance"),
    ("08_retrain", "/retrain"),
    ("09_about", "/about"),
]

CANDIDATES = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    shutil.which("msedge") or "", shutil.which("google-chrome") or "", shutil.which("chromium") or "",
]

READY_JS = """
(() => {
  const app = document.querySelector('[data-testid="stApp"]');
  if (!app) return false;
  if (document.querySelector('[data-testid="stStatusWidget"]')) return false;      // "Running…"
  if (document.querySelector('[data-testid="stSkeleton"]')) return false;
  if (!document.querySelector('h1')) return false;
  const charts = [...document.querySelectorAll('[data-testid="stVegaLiteChart"]')]
      .filter(c => c.offsetParent !== null);
  return charts.every(c => c.querySelector('canvas, svg'));
})()
"""


class CDP:
    def __init__(self, ws):
        self.ws, self.n = ws, 0

    async def call(self, method, **params):
        self.n += 1
        my = self.n
        await self.ws.send(json.dumps({"id": my, "method": method, "params": params}))
        while True:
            msg = json.loads(await self.ws.recv())
            if msg.get("id") == my:
                if "error" in msg:
                    raise RuntimeError(msg["error"])
                return msg.get("result", {})

    async def eval(self, expr):
        r = await self.call("Runtime.evaluate", expression=expr, returnByValue=True, awaitPromise=True)
        return r.get("result", {}).get("value")


async def capture(cdp, name, path):
    await cdp.call("Emulation.setDeviceMetricsOverride", width=WIDTH, height=900, deviceScaleFactor=1, mobile=False)
    await cdp.call("Page.navigate", url=BASE + path)
    await asyncio.sleep(2)
    deadline = time.time() + 60
    stable = 0
    while time.time() < deadline:
        stable = stable + 1 if await cdp.eval(READY_JS) else 0
        if stable >= 3:          # ready on 3 consecutive checks
            break
        await asyncio.sleep(0.7)
    await asyncio.sleep(1.5)     # let chart transitions finish
    h = await cdp.eval("Math.max(document.querySelector('[data-testid=\"stMain\"]')?.scrollHeight || 0, 900)")
    h = int(min(h + 20, 6000))
    await cdp.call("Emulation.setDeviceMetricsOverride", width=WIDTH, height=h, deviceScaleFactor=1, mobile=False)
    await asyncio.sleep(1.5)
    shot = await cdp.call("Page.captureScreenshot", format="png", captureBeyondViewport=False)
    (OUT / f"{name}.png").write_bytes(base64.b64decode(shot["data"]))
    print(f"saved {name}.png  ({WIDTH}x{h})")


async def main():
    exe = next((c for c in CANDIDATES if c and Path(c).exists()), None)
    if not exe:
        sys.exit("No Edge/Chrome found.")
    profile = tempfile.mkdtemp(prefix="edu_shots_")
    proc = subprocess.Popen([exe, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                             f"--remote-debugging-port={PORT}", f"--user-data-dir={profile}",
                             "--force-color-profile=srgb", "about:blank"],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(40):
            try:
                targets = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json").read())
                page = next(t for t in targets if t["type"] == "page")
                break
            except Exception:  # noqa: BLE001
                time.sleep(0.5)
        else:
            sys.exit("Browser did not start.")
        async with websockets.connect(page["webSocketDebuggerUrl"], max_size=50_000_000) as ws:
            cdp = CDP(ws)
            await cdp.call("Page.enable")
            await cdp.call("Runtime.enable")
            for name, path in PAGES:
                await capture(cdp, name, path)
    finally:
        proc.terminate()
        shutil.rmtree(profile, ignore_errors=True)


if __name__ == "__main__":
    asyncio.run(main())
