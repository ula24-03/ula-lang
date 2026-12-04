import tkinter as tk
from tkinter import filedialog, messagebox
from pathlib import Path
import subprocess
import threading
import tempfile
import queue
import sys
import re
import os

FROZEN = getattr(sys, "frozen", False)

if FROZEN:
    ROOT = Path(sys.executable).resolve().parent
    ENGINE = ROOT / "ula.exe"
else:
    ROOT = Path(__file__).resolve().parents[1]
    ENGINE = ROOT / "src" / "interpreter.py"


BG = "#0d1117"
PANEL = "#161b22"
TEXT = "#e6edf3"
BLUE = "#58a6ff"
GREEN = "#3fb950"
MUTED = "#8b949e"

class Studio:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("ULA Studio IDE")
        self.root.geometry("1100x720")
        self.root.minsize(720, 480)
        self.root.configure(bg=BG)

        self.file = None
        self.process = None
        self.events = queue.Queue()
        self.highlight_job = None

        self.build()
        self.shortcuts()

        example = ROOT / "examples" / "main.ula"

        if example.exists():
            self.load_file(example)
        else:
            self.editor.insert("1.0", 'print "Hello ULA!"')

        self.root.after(50, self.poll)
        self.root.protocol("WM_DELETE_WINDOW", self.close)

    def button(self, parent, text, command, color=PANEL):
        return tk.Button(
            parent, text=text, command=command,
            bg=color, fg=TEXT, relief="flat",
            activebackground="#30363d",
            activeforeground=TEXT,
            font=("Segoe UI", 10),
            padx=12, pady=7
        )

    def build(self):
        top = tk.Frame(self.root, bg=PANEL)
        top.pack(fill="x")

        tk.Label(
            top, text="ULA STUDIO",
            bg=PANEL, fg=BLUE,
            font=("Segoe UI", 16, "bold"),
            padx=15
        ).pack(side="left")

        for label, action in [
            ("New", self.new_file),
            ("Open", self.open_file),
            ("Save", self.save_file),
            ("Tests", self.run_tests)
        ]:
            self.button(top, label, action).pack(side="left")

        self.button(top, "STOP", self.stop, "#9b3030").pack(
            side="right", padx=5
        )

        self.button(top, "RUN F5", self.run, "#238636").pack(
            side="right", padx=5
        )

        main = tk.PanedWindow(
            self.root, orient="horizontal",
            bg=BG, sashwidth=5
        )
        main.pack(fill="both", expand=True)

        sidebar = tk.Frame(main, bg=PANEL, width=190)
        main.add(sidebar, minsize=140)

        tk.Label(
            sidebar, text="EXPLORER",
            bg=PANEL, fg=MUTED,
            font=("Segoe UI", 10, "bold")
        ).pack(anchor="w", padx=12, pady=12)

        self.files = tk.Listbox(
            sidebar, bg=PANEL, fg=TEXT,
            relief="flat", highlightthickness=0,
            selectbackground="#30363d",
            font=("Consolas", 11)
        )
        self.files.pack(fill="both", expand=True, padx=8)
        self.files.bind("<Double-Button-1>", self.open_selected)

        self.button(
            sidebar, "Refresh", self.refresh_files
        ).pack(fill="x", padx=8, pady=8)

        work = tk.PanedWindow(
            main, orient="vertical", bg=BG, sashwidth=5
        )
        main.add(work)

        editor_frame = tk.Frame(work, bg=BG)
        work.add(editor_frame, minsize=180)

        self.filename = tk.Label(
            editor_frame, text="untitled.ula",
            bg=PANEL, fg=TEXT, anchor="w",
            padx=10, pady=6
        )
        self.filename.pack(fill="x")

        code = tk.Frame(editor_frame, bg=BG)
        code.pack(fill="both", expand=True)

        self.numbers = tk.Canvas(
            code, width=48, bg=PANEL,
            highlightthickness=0
        )
        self.numbers.pack(side="left", fill="y")

        scroll = tk.Scrollbar(code)
        scroll.pack(side="right", fill="y")

        self.editor = tk.Text(
            code, bg=BG, fg=TEXT,
            insertbackground=TEXT,
            selectbackground="#264f78",
            font=("Consolas", 13),
            undo=True, wrap="none",
            relief="flat", padx=8, pady=5,
            yscrollcommand=self.on_scroll
        )
        self.editor.pack(fill="both", expand=True)

        scroll.configure(command=self.editor.yview)
        self.scroll = scroll

        self.editor.tag_configure("keyword", foreground="#ff7b72")
        self.editor.tag_configure("string", foreground="#a5d6ff")
        self.editor.tag_configure("number", foreground="#79c0ff")
        self.editor.tag_configure("comment", foreground=MUTED)

        self.editor.bind("<<Modified>>", self.modified)
        self.editor.bind("<Configure>", lambda e: self.line_numbers())
        self.editor.bind("<Tab>", self.insert_tab)

        console = tk.Frame(work, bg=PANEL)
        work.add(console, minsize=150)

        bar = tk.Frame(console, bg=PANEL)
        bar.pack(fill="x")

        tk.Label(
            bar, text="OUTPUT / TERMINAL",
            bg=PANEL, fg=MUTED,
            font=("Segoe UI", 10, "bold")
        ).pack(side="left", padx=10)

        self.button(bar, "Clear", self.clear_output).pack(side="right")

        self.output = tk.Text(
            console, height=9,
            bg="#090c10", fg=GREEN,
            font=("Consolas", 11),
            relief="flat", state="disabled"
        )
        self.output.pack(fill="both", expand=True)

        entry_bar = tk.Frame(console, bg=PANEL)
        entry_bar.pack(fill="x")

        tk.Label(
            entry_bar, text="Input >",
            bg=PANEL, fg=TEXT
        ).pack(side="left", padx=8)

        self.entry = tk.Entry(
            entry_bar, bg=BG, fg=TEXT,
            insertbackground=TEXT,
            font=("Consolas", 11)
        )
        self.entry.pack(side="left", fill="x", expand=True, pady=6)
        self.entry.bind("<Return>", lambda e: self.send_input())

        self.button(
            entry_bar, "Send", self.send_input
        ).pack(side="right", padx=5)

        self.status = tk.Label(
            self.root, text="Ready | ULA Lang",
            bg="#1f2937", fg=TEXT,
            anchor="w", padx=10
        )
        self.status.pack(fill="x")

        self.refresh_files()

    def shortcuts(self):
        self.root.bind("<F5>", lambda e: self.run())
        self.root.bind("<Control-s>", lambda e: self.save_file())
        self.root.bind("<Control-o>", lambda e: self.open_file())
        self.root.bind("<Control-n>", lambda e: self.new_file())

    def insert_tab(self, event):
        self.editor.insert("insert", "    ")
        return "break"

    def on_scroll(self, first, last):
        if hasattr(self, "scroll"):
            self.scroll.set(first, last)
        self.root.after_idle(self.line_numbers)

    def line_numbers(self):
        self.numbers.delete("all")
        index = self.editor.index("@0,0")

        while True:
            info = self.editor.dlineinfo(index)

            if info is None:
                break

            y = info[1]

            self.numbers.create_text(
                38, y + 2,
                anchor="ne",
                text=index.split(".")[0],
                fill=MUTED,
                font=("Consolas", 11)
            )

            index = self.editor.index(index + "+1line")

    def modified(self, event=None):
        if not self.editor.edit_modified():
            return

        self.editor.edit_modified(False)

        if self.highlight_job:
            self.root.after_cancel(self.highlight_job)

        self.highlight_job = self.root.after(150, self.highlight)

    def highlight(self):
        self.highlight_job = None
        source = self.editor.get("1.0", "end-1c")

        for tag in ["keyword", "string", "number", "comment"]:
            self.editor.tag_remove(tag, "1.0", "end")

        pattern = re.compile(
            r'(?P<comment>#[^\n]*)|'
            r'(?P<string>"(?:\\.|[^"\\\n])*"|'
            r"'(?:\\.|[^'\\\n])*')|"
            r'(?P<keyword>\b(?:let|print|input|if|else|repeat|end|not|True|False)\b)|'
            r'(?P<number>\b\d+(?:\.\d+)?\b)'
        )

        for match in pattern.finditer(source):
            self.editor.tag_add(
                match.lastgroup,
                f"1.0+{match.start()}c",
                f"1.0+{match.end()}c"
            )

        self.line_numbers()

    def refresh_files(self):
        self.paths = sorted(ROOT.rglob("*.ula"))
        self.files.delete(0, "end")

        for path in self.paths:
            self.files.insert("end", str(path.relative_to(ROOT)))

    def open_selected(self, event=None):
        selected = self.files.curselection()

        if selected:
            self.load_file(self.paths[selected[0]])

    def load_file(self, path):
        try:
            source = Path(path).read_text(encoding="utf-8-sig")
        except Exception as error:
            messagebox.showerror("Open error", str(error))
            return

        self.file = Path(path)
        self.editor.delete("1.0", "end")
        self.editor.insert("1.0", source)
        self.filename.configure(text=self.file.name)
        self.highlight()

    def open_file(self):
        path = filedialog.askopenfilename(
            initialdir=ROOT / "examples",
            filetypes=[("ULA files", "*.ula"), ("All files", "*.*")]
        )

        if path:
            self.load_file(path)

    def new_file(self):
        self.file = None
        self.editor.delete("1.0", "end")
        self.filename.configure(text="untitled.ula")

    def save_file(self):
        if self.file is None:
            path = filedialog.asksaveasfilename(
                initialdir=ROOT / "examples",
                defaultextension=".ula",
                filetypes=[("ULA files", "*.ula")]
            )

            if not path:
                return

            self.file = Path(path)

        try:
            self.file.write_text(
                self.editor.get("1.0", "end-1c"),
                encoding="utf-8"
            )
        except Exception as error:
            messagebox.showerror("Save error", str(error))
            return

        self.filename.configure(text=self.file.name)
        self.status.configure(text="Saved: " + str(self.file))
        self.refresh_files()

    def write_output(self, text):
        self.output.configure(state="normal")
        self.output.insert("end", text)
        self.output.see("end")
        self.output.configure(state="disabled")

    def clear_output(self):
        self.output.configure(state="normal")
        self.output.delete("1.0", "end")
        self.output.configure(state="disabled")

    def start_process(self, command, temp=None):
        if self.process is not None:
            return

        self.clear_output()

        env = os.environ.copy()
        env["PYTHONIOENCODING"] = "utf-8"

        try:
            self.process = subprocess.Popen(
                command, cwd=str(ROOT),
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True, encoding="utf-8",
                errors="replace", env=env,
                bufsize=1,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)
            )
        except Exception as error:
            self.write_output(str(error))
            if temp:
                Path(temp).unlink(missing_ok=True)
            return

        self.status.configure(text="Running...")
        process = self.process

        def worker():
            while True:
                char = process.stdout.read(1)
                if not char:
                    break
                self.events.put(("output", char))

            result = process.wait()

            if temp:
                Path(temp).unlink(missing_ok=True)

            self.events.put(("done", result))

        threading.Thread(target=worker, daemon=True).start()

    def run(self):
        if self.process is not None:
            return

        source = self.editor.get("1.0", "end-1c")

        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".ula",
            encoding="utf-8", delete=False
        ) as file:
            file.write(source)
            path = file.name

        self.start_process(
            [str(ENGINE), path] if FROZEN else [sys.executable, "-u", str(ENGINE), path],
            path
        )

    def run_tests(self):
        if FROZEN:
            self.write_output("Source tests require the development edition.\n")
            return
        self.start_process([
            sys.executable, "-u", "-m",
            "unittest", "discover", "-s", "tests", "-v"
        ])

    def send_input(self):
        if self.process and self.process.poll() is None:
            text = self.entry.get()

            try:
                self.process.stdin.write(text + "\n")
                self.process.stdin.flush()
                self.write_output(text + "\n")
                self.entry.delete(0, "end")
            except (OSError, ValueError):
                pass

    def stop(self):
        if self.process and self.process.poll() is None:
            self.process.terminate()

    def poll(self):
        chunks = []

        for _ in range(5000):
            try:
                kind, value = self.events.get_nowait()
            except queue.Empty:
                break

            if kind == "output":
                chunks.append(value)

            elif kind == "done":
                chunks.append(f"\n[Process exited: {value}]\n")
                self.process = None
                self.status.configure(text=f"Finished | Exit code: {value}")

        if chunks:
            self.write_output("".join(chunks))

        self.root.after(50, self.poll)

    def close(self):
        self.stop()
        self.root.destroy()

    def start(self):
        self.root.mainloop()


if __name__ == "__main__":
    Studio().start()
