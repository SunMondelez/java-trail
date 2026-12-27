#!/usr/bin/env python3
"""Loopback Java runner. This is a trusted-code developer tool, NOT a sandbox."""
import argparse, hmac, json, os, secrets, shutil, signal, subprocess, tempfile, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
FILES = {"/": "index.html", "/index.html": "index.html", "/style.css": "style.css",
         "/curriculum.js": "curriculum.js", "/app.js": "app.js"}
MIME = {".html":"text/html", ".css":"text/css", ".js":"text/javascript"}
LIMIT = 64 * 1024
JAVA = shutil.which("java")
JAVAC = shutil.which("javac")
LOCK = threading.Lock()

def run_process(cmd, cwd, data="", timeout=10):
    # Output is bounded; process group is stopped on timeout on Unix.
    with tempfile.TemporaryFile() as inp, tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        inp.write(data.encode()); inp.seek(0)
        p = subprocess.Popen(cmd, cwd=cwd, stdin=inp, stdout=out, stderr=err,
                             start_new_session=(os.name == "posix"))
        deadline = time.monotonic()+timeout
        problem = None
        while p.poll() is None:
            if time.monotonic() > deadline:
                problem = "Time limit exceeded."
                break
            if os.fstat(out.fileno()).st_size + os.fstat(err.fileno()).st_size > LIMIT:
                problem = "Output limit exceeded."
                break
            time.sleep(.04)
        if problem:
            try:
                if os.name == "posix": os.killpg(p.pid, signal.SIGKILL)
                else: p.kill()
            except ProcessLookupError: pass
        p.wait()
        if os.fstat(out.fileno()).st_size + os.fstat(err.fileno()).st_size > LIMIT:
            problem = "Output limit exceeded."
        out.seek(0); err.seek(0)
        return {"stdout":out.read(LIMIT).decode("utf-8","replace"),
                "stderr":err.read(LIMIT).decode("utf-8","replace"),
                "exitCode":p.returncode,"error":problem}

def execute(code, inputs):
    with tempfile.TemporaryDirectory(prefix="java-trail-") as tmp:
        path = Path(tmp)
        (path / "Main.java").write_text(code, encoding="utf-8")
        if JAVAC:
            result = run_process([JAVAC,"-J-Xmx256m","--release","17","-encoding","UTF-8","-proc:none","Main.java"],tmp,timeout=15)
            if result["exitCode"] != 0 or result["error"]:
                return {"compileError":result["stderr"] or result["error"] or "Compilation failed."}
            command = [JAVA,"-Xmx128m","-cp",tmp,"Main"]
        else:
            # Source-file launcher compiles in memory. Requires the java compiler module.
            command = [JAVA,"-Xmx128m","Main.java"]
        return {"runs":[run_process(command,tmp,data,timeout=8) for data in inputs]}

class Handler(BaseHTTPRequestHandler):
    def origin_allowed(self):
        return self.headers.get("Origin") in self.server.origins
    def headers_common(self, content_type):
        self.send_header("Content-Type",content_type)
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        if self.origin_allowed():
            self.send_header("Access-Control-Allow-Origin",self.headers["Origin"])
            self.send_header("Vary","Origin")
            self.send_header("Access-Control-Allow-Methods","POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers","Content-Type, X-Java-Trail-Token")
            self.send_header("Access-Control-Allow-Private-Network","true")
    def reply(self,status,obj):
        data=json.dumps(obj).encode()
        self.send_response(status);self.headers_common("application/json; charset=utf-8")
        self.send_header("Content-Length",str(len(data)));self.end_headers();self.wfile.write(data)
    def valid_host(self):
        return self.headers.get("Host") in {f"127.0.0.1:{self.server.server_port}",f"localhost:{self.server.server_port}"}
    def do_OPTIONS(self):
        if not self.valid_host() or not self.origin_allowed():
            return self.reply(403,{"error":"Origin not allowed."})
        self.send_response(204);self.headers_common("application/json");self.end_headers()
    def do_GET(self):
        if not self.valid_host(): return self.reply(403,{"error":"Invalid host."})
        filename=FILES.get(urlsplit(self.path).path)
        if not filename: return self.reply(404,{"error":"Not found."})
        file=ROOT/filename; data=file.read_bytes()
        self.send_response(200);self.headers_common(MIME[file.suffix]+"; charset=utf-8")
        self.send_header("Content-Length",str(len(data)));self.end_headers();self.wfile.write(data)
    def do_POST(self):
        if not self.valid_host() or not self.origin_allowed():
            return self.reply(403,{"error":"Origin not allowed. Start the runner with --origin for your exact GitHub Pages origin."})
        if not hmac.compare_digest(self.headers.get("X-Java-Trail-Token","").encode(),self.server.token.encode()):
            return self.reply(403,{"error":"Invalid session token."})
        if self.path not in ("/health","/run"):return self.reply(404,{"error":"Not found."})
        try:
            size=int(self.headers.get("Content-Length","0"))
            if not 0<size<=160000: raise ValueError()
            body=json.loads(self.rfile.read(size))
            if not isinstance(body,dict):raise ValueError()
        except (ValueError,UnicodeError):return self.reply(400,{"error":"Invalid request."})
        if self.path=="/health":return self.reply(200,{"ok":True,"java":True})
        code=body.get("code"); inputs=body.get("inputs")
        if not isinstance(code,str) or len(code)>60000 or not isinstance(inputs,list) or not 1<=len(inputs)<=4 or any(not isinstance(x,str) or len(x)>10000 for x in inputs):
            return self.reply(400,{"error":"Invalid code or test inputs."})
        if not LOCK.acquire(blocking=False):return self.reply(429,{"error":"Runner busy. Try again shortly."})
        try:self.reply(200,execute(code,inputs))
        except (OSError,ValueError) as exc:self.reply(500,{"error":str(exc)})
        finally:LOCK.release()

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port",type=int,default=8765)
    parser.add_argument("--origin",action="append",default=[],help="Exact hosted origin, e.g. https://username.github.io")
    args=parser.parse_args()
    if not JAVA:parser.error("Java not found. Install JDK 17+ and add it to PATH.")
    check=subprocess.run([JAVA,"--list-modules"],capture_output=True,text=True)
    if check.returncode or not any(x.startswith("jdk.compiler@") for x in check.stdout.splitlines()):
        parser.error("Install a Java 17+ JDK with compiler tools.")
    for origin in args.origin:
        p=urlsplit(origin)
        if p.scheme not in ("http","https") or not p.hostname or p.path or p.query or p.fragment or p.username or p.password:
            parser.error("--origin must be a scheme and host only (no path or trailing slash).")
    server=ThreadingHTTPServer(("127.0.0.1",args.port),Handler)
    server.token=secrets.token_urlsafe(24)
    server.origins={f"http://127.0.0.1:{args.port}",f"http://localhost:{args.port}",*args.origin}
    print(f"Java Trail running at http://127.0.0.1:{args.port}",flush=True)
    print(f"Session token: {server.token}",flush=True)
    print("Only run Java code you trust. This is not a sandbox. Press Ctrl+C to stop.",flush=True)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()

if __name__=="__main__":main()
