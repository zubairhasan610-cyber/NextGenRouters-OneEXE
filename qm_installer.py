"""NextGen Routers | LemurLab QManager Installer (Windows GUI)."""
import hashlib, hmac, ipaddress, os, queue, sys, threading, webbrowser
import tkinter as tk
from tkinter import ttk, messagebox
import qm_core as core

# SHA-256 of the installer unlock key. The key is never displayed in the UI.
PASS_SHA256 = "cc12babe53cb30195e4612843f1362b482c1b42120a6bc1cee837ee3da70ff1c"
NAVY = "#0B1F3A"
BLUE = "#1769E0"
CYAN = "#19B6D2"
BG = "#F4F7FB"
TEXT = "#172B4D"
MUTED = "#64748B"
GREEN = "#16845B"
RED = "#C43D4B"
FONT = "Segoe UI"


def resource(name):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, name)


class Installer(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("NextGen Routers | LemurLab Installer")
        self.geometry("960x650")
        self.minsize(900, 610)
        self.configure(bg=BG)
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.events = queue.Queue()
        self.step = "welcome"
        self.host = ""
        self.install_ok = False
        self.password_changed = False
        self.telnet = None
        self._style()
        self._layout()
        self.show_welcome()

    def _style(self):
        s = ttk.Style(self)
        try: s.theme_use("clam")
        except tk.TclError: pass
        s.configure("TFrame", background=BG)
        s.configure("TLabel", background=BG, foreground=TEXT, font=(FONT, 10))
        s.configure("Muted.TLabel", foreground=MUTED, font=(FONT, 9))
        s.configure("Title.TLabel", foreground=TEXT, font=(FONT, 23, "bold"))
        s.configure("Heading.TLabel", foreground=TEXT, font=(FONT, 14, "bold"))
        s.configure("Primary.TButton", font=(FONT, 10, "bold"), padding=(22, 11),
                    background=BLUE, foreground="white", borderwidth=0)
        s.map("Primary.TButton", background=[("active", "#0D55C4"), ("disabled", "#A8B9D1")], foreground=[("disabled", "white")])
        s.configure("Secondary.TButton", font=(FONT, 9), padding=(14, 9), background="#E8EEF7", foreground=NAVY)
        s.map("Secondary.TButton", background=[("active", "#DCE6F4")])
        s.configure("TEntry", padding=11, fieldbackground="white", bordercolor="#CBD5E1")
        s.configure("Horizontal.TProgressbar", troughcolor="#E4EAF2", background=BLUE, thickness=12)
        s.configure("TCheckbutton", background="white", foreground=TEXT, font=(FONT, 9))

    def _layout(self):
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self.side = tk.Frame(self, bg=NAVY, width=238)
        self.side.grid(row=0, column=0, sticky="ns")
        self.side.grid_propagate(False)
        tk.Label(self.side, text="⌁", bg=NAVY, fg=CYAN, font=(FONT, 36, "bold")).pack(anchor="w", padx=26, pady=(24, 0))
        tk.Label(self.side, text="NextGen", bg=NAVY, fg="white", font=(FONT, 24, "bold")).pack(anchor="w", padx=25)
        tk.Label(self.side, text="ROUTERS", bg=NAVY, fg="#9CCBFF", font=(FONT, 10, "bold")).pack(anchor="w", padx=28, pady=(0, 24))
        tk.Frame(self.side, bg="#24415F", height=1).pack(fill="x", padx=24, pady=(0, 24))
        self.step_labels = {}
        for key, label in [("welcome", "01   Welcome"), ("login", "02   Access"), ("router", "03   Router connection"), ("install", "04   Installation"), ("done", "05   Complete")]:
            w = tk.Label(self.side, text=label, bg=NAVY, fg="#A9B8CC", font=(FONT, 10), anchor="w", padx=25, pady=12)
            w.pack(fill="x")
            self.step_labels[key] = w
        spacer = tk.Frame(self.side, bg=NAVY)
        spacer.pack(fill="both", expand=True)
        tk.Label(self.side, text="NEED ASSISTANCE?", bg=NAVY, fg="#9FB2CA", font=(FONT, 8, "bold")).pack(anchor="w", padx=25, pady=(0, 5))
        contact_row = tk.Frame(self.side, bg=NAVY)
        contact_row.pack(anchor="w", padx=24, pady=(0, 0))
        tk.Label(contact_row, text="+8801757986418", bg=NAVY, fg="white", font=(FONT, 10, "bold")).pack(side="left")
        tk.Button(contact_row, text="▶ YouTube", command=self.youtube, bg="#B91C1C", fg="white",
                  activebackground="#991B1B", activeforeground="white", relief="flat", bd=0,
                  font=(FONT, 8, "bold"), padx=7, pady=5, cursor="hand2").pack(side="left", padx=(7, 0))
        tk.Button(self.side, text="WhatsApp Support  ↗", command=self.whatsapp, bg="#123B60", fg="white",
                  activebackground="#1B527E", activeforeground="white", relief="flat", bd=0,
                  font=(FONT, 9, "bold"), padx=12, pady=10, cursor="hand2").pack(anchor="w", padx=24, pady=(10, 24))

        self.main = tk.Frame(self, bg=BG)
        self.main.grid(row=0, column=1, sticky="nsew")
        self.main.grid_rowconfigure(0, weight=1)
        self.main.grid_columnconfigure(0, weight=1)
        self.content = tk.Frame(self.main, bg=BG)
        self.content.grid(row=0, column=0, sticky="nsew", padx=48, pady=(42, 20))
        self.footer = tk.Frame(self.main, bg="white", height=68)
        self.footer.grid(row=1, column=0, sticky="ew")
        self.footer.grid_propagate(False)
        tk.Label(self.footer, text="●  Guided setup", bg="white", fg=MUTED, font=(FONT, 9)).pack(side="left", padx=28)
        tk.Label(self.footer, text="Router upload  ·  SHA-256 package check  ·  NextGen Routers", bg="white", fg=MUTED, font=(FONT, 9)).pack(side="right", padx=24)

    def _mark(self, current):
        order = ["welcome", "login", "router", "install", "done"]
        for key, w in self.step_labels.items():
            if key == current:
                w.configure(bg="#153B63", fg="white", font=(FONT, 10, "bold"))
            elif order.index(key) < order.index(current):
                w.configure(bg=NAVY, fg="#54D6B5", font=(FONT, 10))
            else:
                w.configure(bg=NAVY, fg="#8295AD", font=(FONT, 10))

    def _clear(self):
        for w in self.content.winfo_children(): w.destroy()

    def _header(self, eyebrow, title, subtitle):
        tk.Label(self.content, text=eyebrow.upper(), bg=BG, fg=BLUE, font=(FONT, 9, "bold")).pack(anchor="w", pady=(0, 10))
        tk.Label(self.content, text=title, bg=BG, fg=TEXT, font=(FONT, 24, "bold"), wraplength=620, justify="left").pack(anchor="w")
        tk.Label(self.content, text=subtitle, bg=BG, fg=MUTED, font=(FONT, 10), wraplength=620, justify="left").pack(anchor="w", pady=(9, 22))

    def _card(self):
        card = tk.Frame(self.content, bg="white", highlightbackground="#E1E8F0", highlightthickness=1)
        card.pack(fill="x", pady=(2, 0))
        return card

    def show_welcome(self):
        self.step = "welcome"; self._mark(self.step); self._clear()
        self._header("NextGen Routers  /  LemurLab", "A simpler way to install QManager.",
                     "A guided installer for supported FiberHome OWA500N routers. Connect your PC to the router network before continuing.")
        c = self._card()
        tk.Label(c, text="Q", bg="#EAF2FF", fg=BLUE, font=(FONT, 32, "bold"), width=4, height=2).pack(side="left", padx=22, pady=22)
        info = tk.Frame(c, bg="white"); info.pack(side="left", fill="x", expand=True, pady=22)
        tk.Label(info, text="LemurLab QManager", bg="white", fg=TEXT, font=(FONT, 14, "bold")).pack(anchor="w")
        tk.Label(info, text="Install  ·  Verify  ·  Configure", bg="white", fg=MUTED, font=(FONT, 9)).pack(anchor="w", pady=(5, 0))
        tk.Label(self.content, text="Before you begin", bg=BG, fg=TEXT, font=(FONT, 11, "bold")).pack(anchor="w", pady=(25, 10))
        for line in ["Use only on a router you own or are authorized to administer.", "Keep the PC connected to the router throughout installation.", "Do not disconnect power or network during the installation process."]:
            tk.Label(self.content, text="✓   " + line, bg=BG, fg=MUTED, font=(FONT, 9), anchor="w").pack(anchor="w", pady=4)
        row = tk.Frame(self.content, bg=BG); row.pack(fill="x", pady=(28, 0))
        ttk.Button(row, text="Continue  →", style="Primary.TButton", command=self.show_login).pack(side="right")

    def show_login(self):
        self.step = "login"; self._mark(self.step); self._clear()
        self._header("Step 01  /  Access", "Installer access", "Enter the installer access key to continue. The characters are hidden while typing.")
        c = self._card(); inner = tk.Frame(c, bg="white"); inner.pack(fill="x", padx=24, pady=24)
        tk.Label(inner, text="ACCESS KEY", bg="white", fg=MUTED, font=(FONT, 8, "bold")).pack(anchor="w", pady=(0, 8))
        self.password = ttk.Entry(inner, show="•", font=(FONT, 12))
        self.password.pack(fill="x", ipady=3); self.password.focus_set(); self.password.bind("<Return>", lambda e: self.check_login())
        self.login_msg = tk.Label(inner, text="Access is required before router settings can be changed.", bg="white", fg=MUTED, font=(FONT, 9))
        self.login_msg.pack(anchor="w", pady=(12, 0))
        row = tk.Frame(self.content, bg=BG); row.pack(fill="x", pady=(24, 0))
        ttk.Button(row, text="Back", style="Secondary.TButton", command=self.show_welcome).pack(side="left")
        ttk.Button(row, text="Unlock  →", style="Primary.TButton", command=self.check_login).pack(side="right")

    def check_login(self):
        got = hashlib.sha256(self.password.get().encode()).hexdigest()
        if hmac.compare_digest(got, PASS_SHA256): self.show_router()
        else:
            self.login_msg.configure(text="The access key is incorrect. Try again.", fg=RED)
            self.password.delete(0, "end"); self.password.focus_set()

    def show_router(self):
        self.step = "router"; self._mark(self.step); self._clear()
        self._header("Step 02  /  Connection", "Connect to your router", "Enter the router's LAN IP address. The installer will connect to that address over Telnet.")
        c = self._card(); inner = tk.Frame(c, bg="white"); inner.pack(fill="x", padx=24, pady=24)
        tk.Label(inner, text="ROUTER IP ADDRESS", bg="white", fg=MUTED, font=(FONT, 8, "bold")).pack(anchor="w", pady=(0, 8))
        self.ip_entry = ttk.Entry(inner, font=(FONT, 12)); self.ip_entry.insert(0, "192.168.0.1")
        self.ip_entry.pack(fill="x", ipady=3); self.ip_entry.focus_set(); self.ip_entry.bind("<Return>", lambda e: self.start_install())
        self.router_msg = tk.Label(inner, text="Example: 192.168.0.1", bg="white", fg=MUTED, font=(FONT, 9)); self.router_msg.pack(anchor="w", pady=(10, 0))
        pkg_ok = os.path.isfile(resource(core.PKG_NAME))
        tk.Label(inner, text=("Installer package found" if pkg_ok else "Installer package missing"), bg="white", fg=GREEN if pkg_ok else RED, font=(FONT, 9, "bold")).pack(anchor="w", pady=(14, 0))
        self.authorized = tk.BooleanVar(value=False)
        ttk.Checkbutton(inner, text="I own this router or have permission to administer it.", variable=self.authorized).pack(anchor="w", pady=(18, 0))
        row = tk.Frame(self.content, bg=BG); row.pack(fill="x", pady=(24, 0))
        ttk.Button(row, text="Back", style="Secondary.TButton", command=self.show_login).pack(side="left")
        ttk.Button(row, text="Test & Install  →", style="Primary.TButton", command=self.start_install).pack(side="right")

    def start_install(self):
        host = self.ip_entry.get().strip()
        try: ipaddress.ip_address(host)
        except ValueError:
            self.router_msg.configure(text="Enter a valid IPv4 or IPv6 address.", fg=RED); return
        if not os.path.isfile(resource(core.PKG_NAME)):
            self.router_msg.configure(text="qm_s.tar.gz is missing from the installer package.", fg=RED); return
        if not self.authorized.get():
            self.router_msg.configure(text="Please confirm that you are authorized to administer this router.", fg=RED); return
        self.host = host
        self.show_install()

    def show_install(self):
        self.step = "install"; self._mark(self.step); self._clear()
        self._header("Step 03  /  Installation", "Installing QManager", "Keep this window open and do not disconnect the router while the process is running.")
        c = self._card(); inner = tk.Frame(c, bg="white"); inner.pack(fill="both", padx=22, pady=20)
        self.status = tk.Label(inner, text="Preparing connection…", bg="white", fg=TEXT, font=(FONT, 10, "bold")); self.status.pack(anchor="w")
        self.percent = tk.Label(inner, text="0%", bg="white", fg=BLUE, font=(FONT, 10, "bold")); self.percent.pack(anchor="e")
        self.progress = ttk.Progressbar(inner, maximum=100, style="Horizontal.TProgressbar"); self.progress.pack(fill="x", pady=(4, 16))
        self.log = tk.Text(inner, height=11, bg="#F8FAFC", fg="#334155", relief="flat", font=("Consolas", 9), wrap="word", state="disabled")
        self.log.pack(fill="both", expand=True)
        self.next_btn = ttk.Button(self.content, text="Please wait…", style="Primary.TButton", state="disabled")
        self.next_btn.pack(anchor="e", pady=(18, 0))
        threading.Thread(target=self._worker, daemon=True).start()
        self.after(100, self._poll)

    def _worker(self):
        try:
            ok, tel, changed = core.do_install(self.host, resource(core.PKG_NAME),
                lambda s: self.events.put(("log", s)),
                lambda p, m: self.events.put(("progress", p, m)))
            self.events.put(("done", ok, tel, "", changed))
        except Exception as exc:
            self.events.put(("done", False, None, str(exc) or exc.__class__.__name__, False))

    def _append_log(self, value):
        self.log.configure(state="normal"); self.log.insert("end", value); self.log.see("end"); self.log.configure(state="disabled")

    def _poll(self):
        try:
            while True:
                event = self.events.get_nowait()
                if event[0] == "log": self._append_log(event[1])
                elif event[0] == "progress":
                    self.progress["value"] = event[1]; self.percent.configure(text=f"{event[1]}%"); self.status.configure(text=event[2])
                else:
                    self.finish(*event[1:]); return
        except queue.Empty: pass
        self.after(120, self._poll)

    def finish(self, ok, tel, err, changed):
        self.install_ok, self.telnet, self.password_changed = ok, tel, changed
        if err: self._append_log("\nERROR: " + err + "\n")
        self.step = "done"; self._mark(self.step)
        self.next_btn.configure(text="View result  →", state="normal", command=self.show_done)
        self.status.configure(text="Installation process finished.")

    def show_done(self):
        self.step = "done"; self._mark(self.step); self._clear()
        if self.install_ok and self.password_changed:
            title, color = "QManager is installed.", GREEN
            subtitle = "Installation and router administrator password update were both confirmed."
        elif self.install_ok:
            title, color = "Installation needs attention.", RED
            subtitle = "QManager installation completed, but the administrator password update was not confirmed. Do not reboot until router access is checked."
        else:
            title, color = "Installation was not completed.", RED
            subtitle = "The installer reported an error. Do not reboot the router. Review the installation log or contact support."
        self._header("Step 04  /  Result", title, subtitle)
        c = self._card(); inner = tk.Frame(c, bg="white"); inner.pack(fill="x", padx=24, pady=24)
        tk.Label(inner, text="●", bg="white", fg=color, font=(FONT, 28, "bold")).pack(anchor="w")
        tk.Label(inner, text=("Router dashboard" if self.install_ok else "Support available"), bg="white", fg=TEXT, font=(FONT, 12, "bold")).pack(anchor="w", pady=(8, 4))
        if self.install_ok:
            tk.Label(inner, text=f"http://{self.host}:8888", bg="white", fg=BLUE, font=(FONT, 11, "bold")).pack(anchor="w")
            tk.Label(inner, text="Reboot the router manually only after confirming the new administrator access details.", bg="white", fg=MUTED, font=(FONT, 9), wraplength=560, justify="left").pack(anchor="w", pady=(12, 0))
        row = tk.Frame(self.content, bg=BG); row.pack(fill="x", pady=(24, 0))
        ttk.Button(row, text="View installation log", style="Secondary.TButton", command=self.show_log).pack(side="left")
        ttk.Button(row, text="Finish", style="Primary.TButton", command=self.destroy).pack(side="right")

    def show_log(self):
        win = tk.Toplevel(self); win.title("Installation log"); win.geometry("700x420"); win.configure(bg=BG)
        t = tk.Text(win, bg="white", fg=TEXT, font=("Consolas", 9), wrap="word"); t.pack(fill="both", expand=True, padx=12, pady=12)
        if hasattr(self, "log"):
            t.insert("1.0", self.log.get("1.0", "end"))
        t.configure(state="disabled")

    def whatsapp(self):
        webbrowser.open("https://wa.me/8801757986418")

    def youtube(self):
        webbrowser.open("https://youtube.com/@primejournal1515?si=4-x6W3OZ_a2w1jNh")

    def close(self):
        if self.step == "install":
            messagebox.showwarning("Installation running", "Please wait until installation finishes.")
            return
        self.destroy()


if __name__ == "__main__":
    Installer().mainloop()
