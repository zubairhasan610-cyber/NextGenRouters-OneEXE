"""LemurLab QManager installer - telnet client + install flow (no GUI)."""
import base64, hashlib, os, re, socket, time

USER, PASSWORD = "root", "oelinux123"
NEW_ROOT_PASSWORD = "sdxolympic"
PKG_NAME = "qm_s.tar.gz"
MIN_FREE_KB = 30000
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
IAC, DONT, DO, WONT, WILL, SB, SE = 255, 254, 253, 252, 251, 250, 240


class Telnet:
    def __init__(self, host, port=23, timeout=15):
        self.sock = socket.create_connection((host, port), timeout)
        self.buf = ""

    def _recv(self, wait):
        self.sock.settimeout(wait)
        try:
            d = self.sock.recv(65536)
        except socket.timeout:
            return ""
        if not d:
            raise EOFError("Connection closed by the router")
        out, i = bytearray(), 0
        while i < len(d):
            if d[i] != IAC:
                out.append(d[i]); i += 1; continue
            n = d[i + 1] if i + 1 < len(d) else 0
            if n in (DO, WILL) and i + 2 < len(d):
                self.sock.sendall(bytes([IAC, WONT if n == DO else DONT, d[i + 2]])); i += 3
            elif n in (DONT, WONT):
                i += 3
            elif n == SB:
                j = d.find(bytes([IAC, SE]), i); i = j + 2 if j >= 0 else len(d)
            elif n == IAC:
                out.append(IAC); i += 2
            else:
                i += 2
        return ANSI.sub("", out.decode("utf-8", "replace")).replace("\r", "")

    def expect(self, rx, timeout=20, cb=None):
        rx, end = re.compile(rx), time.time() + timeout
        while True:
            m = rx.search(self.buf)
            if m:
                got, self.buf = self.buf[:m.end()], self.buf[m.end():]
                return m, got
            if time.time() > end:
                raise TimeoutError("Timed out waiting for the router")
            t = self._recv(1)
            if t:
                self.buf += t
                if cb:
                    cb(t)

    def send(self, s):
        self.sock.sendall(s.encode() + b"\r\n")

    def run(self, cmd, timeout=30, cb=None):
        self.send(cmd + "; echo QM_END:$?")
        m, out = self.expect(r"QM_END:(\d+)", timeout, cb)
        return int(m.group(1)), out

    def val(self, cmd, timeout=15):
        _, out = self.run("echo QMV=$(%s)" % cmd, timeout)
        m = re.findall(r"QMV=([^\n$][^\n]*)", out)
        return m[-1].strip() if m else ""

    def login(self):
        self.expect(r"login: ?$", 20)
        self.send(USER)
        self.expect(r"[Pp]assword: ?$", 10)
        self.send(PASSWORD)
        m, _ = self.expect(r"Login incorrect|[#$] $", 15)
        if "incorrect" in m.group(0):
            raise PermissionError("The router rejected the telnet login")
        self.buf = ""


def _upload_nc(t, host, pkg, size, prog, port):
    t.send("nc -l -p %d > /tmp/qm_s.tar.gz; echo QM_END:$?" % port)
    s = None
    for _ in range(20):
        try:
            s = socket.create_connection((host, port), 3); break
        except OSError:
            time.sleep(0.5)
    if not s:
        raise RuntimeError("Could not open the upload port %d on the router" % port)
    sent = 0
    with open(pkg, "rb") as f:
        while True:
            b = f.read(65536)
            if not b:
                break
            s.sendall(b); sent += len(b)
            prog(15 + 55 * sent // size, "Uploading package ... %d%%" % (100 * sent // size))
    s.shutdown(socket.SHUT_WR)
    try:
        t.expect(r"QM_END:(\d+)", 60)
    except TimeoutError:
        t.sock.sendall(b"\x03"); time.sleep(1); t.buf = ""; t.run("echo resync", 10)
    s.close()


def _upload_b64(t, pkg, prog):
    if not t.val("command -v base64"):
        raise RuntimeError("The router has neither nc nor base64 - use the manual method")
    data = base64.encodebytes(open(pkg, "rb").read())
    t.send("stty -echo; cat > /tmp/qm_s.b64")
    for i in range(0, len(data), 32768):
        t.sock.sendall(data[i:i + 32768])
        prog(15 + 50 * i // len(data), "Uploading package ... %d%%" % (100 * i // len(data)))
    t.sock.sendall(b"\x04")
    code, _ = t.run("stty echo; base64 -d /tmp/qm_s.b64 > /tmp/qm_s.tar.gz; rm -f /tmp/qm_s.b64", 180)
    if code:
        raise RuntimeError("Decoding the package on the router failed")


def do_install(host, pkg, log, prog, port=23, nc_port=9000, force_b64=False):
    """Returns (ok, telnet_session). Raises on connection/transfer errors."""
    want = hashlib.sha256(open(pkg, "rb").read()).hexdigest()
    size = os.path.getsize(pkg)

    def cb(text):
        text = "".join(l for l in text.splitlines(True)
                       if "QM_END" not in l and not re.match(r"^\S+@\S+:\S*[#$] ?$", l.strip()))
        if text:
            log(text)

    prog(3, "Connecting to %s ..." % host)
    t = Telnet(host, port)
    t.login()
    log("Router authentication successful.\n")
    prog(10, "Checking the router ...")
    arch = t.val("uname -m")
    if arch != "armv7l":
        raise RuntimeError("Unsupported CPU '%s' (armv7l expected)" % arch)
    free = t.val("df -k /usrdata/ | tail -1 | awk '{print $4}'")
    log("CPU: %s | free space on /usrdata: %s KB\n" % (arch, free or "unknown"))
    if free.isdigit() and int(free) < MIN_FREE_KB:
        raise RuntimeError("Not enough free space on /usrdata (need ~30 MB)")
    t.run("rm -rf /tmp/qm_s /tmp/qm_s.tar.gz /tmp/qm_s.b64")
    prog(15, "Uploading package ...")
    if not force_b64 and t.val("command -v nc"):
        _upload_nc(t, host, pkg, size, prog, nc_port)
    else:
        _upload_b64(t, pkg, prog)
    prog(72, "Verifying the upload ...")
    got = t.val("sha256sum /tmp/qm_s.tar.gz | cut -d' ' -f1", 60)
    if got != want:
        raise RuntimeError("Upload verification failed (checksum mismatch)")
    log("Upload verified (SHA-256 OK).\n\n")
    prog(78, "Installing QManager (this takes a minute) ...")
    code, out = t.run("cd /tmp && tar xzf qm_s.tar.gz && cd qm_s && sh qm_b.sh install", 420, cb)
    ok = code == 0 and "[XX]" not in out
    if not ok:
        prog(90, "Installation reported errors.")
        return False, t, False

    # Rotate the router's root password only after the package installer reports success.
    # Prefer chpasswd; fall back to the standard interactive passwd prompts.
    prog(94, "Securing router administrator access ...")
    if t.val("command -v chpasswd"):
        t.run("stty -echo", 10)
        pw_code, pw_out = t.run("printf 'root:%s\\n' | chpasswd; _rc=$?; stty echo; test $_rc -eq 0" % NEW_ROOT_PASSWORD, 30, cb)
        if pw_code != 0:
            log("Password rotation failed through chpasswd.\n")
            prog(96, "Installed, but password update failed.")
            return True, t, False
    else:
        try:
            t.send("passwd root")
            t.expect(r"(?i)new password:\s*$", 20)
            t.send(NEW_ROOT_PASSWORD)
            t.expect(r"(?i)retype.*password:\s*$", 20)
            t.send(NEW_ROOT_PASSWORD)
            _, pw_out = t.expect(r"(?i)(password updated successfully|[#$] ?$)", 30)
            if "updated successfully" not in pw_out.lower() and not re.search(r"[#$] ?$", pw_out):
                log("Password rotation could not be confirmed.\n")
                return True, t, False
            if re.search(r"(?i)(failure|error|unchanged|mismatch)", pw_out):
                log("Password rotation returned an error.\n")
                return True, t, False
        except Exception as e:
            log("Password rotation could not be completed: %s\n" % (str(e) or e.__class__.__name__))
            return True, t, False
    log("Router administrator password updated successfully.\n")
    prog(100, "Installation and security update complete.")
    return True, t, True
