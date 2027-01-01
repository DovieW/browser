"""Drive native accelerators on a separate X server using disposable fixtures."""
import json
import os
import subprocess as sp
import tempfile
import threading
import time
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

requests = []


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        requests.append(self.path)
        self.send_response(200)
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        if self.path == "/opener":
            self.wfile.write(b"""<title>Pilot /opener</title>
              <button autofocus onclick="window.open('/child')">Open</button>
              <script>document.onvisibilitychange = () => {
                if (document.hidden) document.title = "Lost focus";
              }</script>""")
            return
        if self.path == "/theme":
            self.wfile.write(b"""<script>
            const scheme = matchMedia('(prefers-color-scheme: dark)').matches;
            document.title = 'Pilot /' + (scheme ? 'dark' : 'light');
            </script>""")
            return
        self.wfile.write(f"<title>Pilot {self.path}</title>".encode())


def x(*args):
    return sp.run(["xdotool", *args], capture_output=True, text=True).stdout.strip()


def wait_for(check):
    for _ in range(150):
        if check():
            return
        time.sleep(.1)
    raise AssertionError((requests, x("getwindowfocus", "getwindowname")))


@contextmanager
def browser(*args):
    requests.clear()
    with sp.Popen([".work/checkout/src/out/linux/chrome",
                   f"--user-data-dir={root}/profile", "--ozone-platform=x11",
                   "--disable-background-networking", "--disable-sync",
                   "--no-first-run", "--no-default-browser-check",
                   "--password-store=basic", "--disable-component-update", *args],
                  stdout=log, stderr=log) as process:
        try:
            wait_for(lambda: x("search", "--onlyvisible", "--name", "Pilot /"))
            window = x("search", "--onlyvisible", "--name", "Pilot /").splitlines()[0]
            x("windowfocus", window)
            time.sleep(.6)
            yield
        finally:
            x("key", "ctrl+l")
            x("type", "chrome://quit")
            x("key", "Return")
            try:
                process.wait(timeout=8)
                assert process.returncode == 0, process.returncode
            except sp.TimeoutExpired:
                process.terminate()
                process.wait(timeout=5)
                raise


def title(page):
    wait_for(lambda: f"Pilot /{page}" in x("getwindowfocus", "getwindowname"))


with tempfile.TemporaryDirectory(dir=".work") as temp, \
     ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server, \
     open(".work/logs/linux-mods.log", "w") as log:
    root = Path(temp).resolve()
    os.environ["XDG_CONFIG_HOME"] = str(root / "config")
    os.environ["GTK_THEME"] = "Adwaita:light"
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}"
    ext = root / "fixture"
    ext.mkdir()
    names = ["dovie-v1-walk-" + part for part in ("older", "newer", "finish")]
    names += ["test-three", "test-four"]
    (ext / "manifest.json").write_text(json.dumps({
        "manifest_version": 3, "name": "Command fixture", "version": "1",
        "permissions": ["nativeMessaging"],
        "host_permissions": ["*://127.0.0.1/*"],
        "commands": {name: {"description": name} for name in names},
        "background": {"service_worker": "worker.js"}}))
    (ext / "worker.js").write_text('''
let chain = Promise.resolve();
const report = path => chain = chain.then(() => fetch("SERVER/" + path));
const send = data => chrome.runtime.sendNativeMessage("com.doview.browser", data);
chrome.commands.onCommand.addListener(c => report(c));
(async () => {
  const caps = await send({version:1, op:"capabilities"});
  if (!caps.capabilities.includes("recentTabs")) throw Error();
  const policy = {version:1, op:"configure", recentTabs:true,
    deferBackgroundRestore:true, chords:{"Ctrl+Alt+Shift+X":"test-three",
      "Ctrl+Alt+Shift+Meta+Y":"test-four"}};
  if (!(await send(policy)).ok) throw Error();
  if ((await send({...policy, version:2})).ok !== false) throw Error();
  if ((await send({...policy, chords:{"Ctrl+X":"test-three"}})).ok !== false)
    throw Error();
  const dark = {version:1, op:"setDarkOrigins", origins:["SERVER"]};
  if (!caps.capabilities.includes("darkOrigins") ||
      !(await send(dark)).ok ||
      (await send({...dark, origins:["SERVER/path"]})).ok !== false ||
      (await send({...dark, origins:["https://example.org"]})).ok !== false)
    throw Error();
  const openers = {version:1, op:"setBackgroundOpeners", hosts:["127.0.0.1"]};
  if (!(await send(openers)).ok ||
      (await send({...openers, hosts:["example.org"]})).ok !== false)
    throw Error();
  await report("ready");
})().catch(() => report("failed"));
'''.replace("SERVER", url))
    other = root / "other"
    other.mkdir()
    (other / "manifest.json").write_bytes((ext / "manifest.json").read_bytes())
    (other / "worker.js").write_text('''
chrome.runtime.sendNativeMessage("com.doview.browser",
  {version:1, op:"capabilities"}).then(
  () => fetch("SERVER/leak"), () => fetch("SERVER/denied"));
'''.replace("SERVER", url))
    mods = [f"--dovie-test-mods={ext}", f"--load-extension={ext},{other}"]
    pages = [url + "/A", url + "/B", url + "/C"]
    with browser(url + "/theme"):
        title("light")
    with browser(*pages):
        x("key", "ctrl+1")
        title("A")
        x("key", "ctrl+Tab")
        title("B")
        print("PASS stock fallback without extension", flush=True)
    with browser(*mods, *pages):
        wait_for(lambda: "/ready" in requests and "/denied" in requests)
        assert "/leak" not in requests
        print("PASS identity, protocol version, binding validation", flush=True)
        x("key", "ctrl+1")
        title("A")
        x("keydown", "ctrl", "key", "Tab", "key", "shift+Tab", "keyup", "ctrl")
        x("key", "ctrl+alt+shift+x", "ctrl+alt+shift+super+y")
        wait_for(lambda: all("/" + name in requests for name in names))
        title("A")
        assert [r[1:] for r in requests if r[1:] in names] == names, requests
        print("PASS targeted walk, release and three/four modifiers", flush=True)
        x("key", "ctrl+2")
        title("B")
        time.sleep(1)
    with browser(*mods, "--restore-last-session"):
        title("B")
        time.sleep(2)
        assert "/C" not in requests and "/A" not in requests, requests
        x("key", "ctrl+1")
        title("A")
        assert "/A" in requests, requests
        print("PASS deferred background restore and activation", flush=True)

    with browser(*mods, url + "/theme"):
        title("dark")
        x("key", "ctrl+l")
        x("type", url.replace("127.0.0.1", "localhost") + "/theme")
        x("key", "Return")
        title("light")
        x("key", "ctrl+l")
        x("type", url + "/theme")
        x("key", "Return")
        title("dark")
        print("PASS initial dark preference and both navigation directions", flush=True)

    with browser(*mods, url + "/opener"):
        title("opener")
        x("key", "Return")
        wait_for(lambda: "/child" in requests)
        time.sleep(.4)
        title("opener")
        x("key", "ctrl+2")
        title("child")
        print("PASS opener stays active while child loads", flush=True)
