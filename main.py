import tkinter as tk
from tkinter import ttk
from gui_helpers import configure_styles, COLORS, FONTS
from cpu_scheduling import CPUSchedulingApp
from memory_management import MemoryManagementApp
from file_management import FileManagementApp


class MainApp:
    def __init__(self, root):
        self.root = root
        self.root.title("OSphere")
        self.root.geometry("1150x720")
        self.root.configure(bg=COLORS["bg_dark"])
        self.root.resizable(True, True)

        configure_styles()
        self._build_header()
        self._build_notebook()

    def _build_header(self):
        hdr = tk.Frame(self.root, bg=COLORS["bg_card"], pady=16)
        hdr.pack(fill="x")

        # Left — title
        left = tk.Frame(hdr, bg=COLORS["bg_card"])
        left.pack(side="left", padx=28)

        tk.Label(left,
                 text="⚙  OSphere",
                 bg=COLORS["bg_card"],
                 fg=COLORS["accent_purple"],
                 font=FONTS["title"]).pack(anchor="w")

        tk.Label(left,
                 text="CPU Scheduling  •  Memory Management  •  File Management",
                 bg=COLORS["bg_card"],
                 fg=COLORS["text_dim"],
                 font=FONTS["small"]).pack(anchor="w", pady=(2, 0))

        # Right — info badges
        right = tk.Frame(hdr, bg=COLORS["bg_card"])
        right.pack(side="right", padx=28)

        for label, color in [
            ("Python 3.x", COLORS["accent_cyan"]),
            ("Tkinter GUI", COLORS["accent_purple"]),
            ("OS Algorithms", COLORS["accent_green"]),
        ]:
            tk.Label(right,
                     text=f"  {label}  ",
                     bg=color,
                     fg=COLORS["bg_dark"],
                     font=FONTS["small"],
                     padx=6, pady=3).pack(side="left", padx=4)

        # Separator
        tk.Frame(self.root, bg=COLORS["accent_purple"], height=2).pack(fill="x")

    def _build_notebook(self):
        nb = ttk.Notebook(self.root)
        nb.pack(fill="both", expand=True, padx=0, pady=0)

        tabs = [
            ("  🖥  CPU Scheduling  ",     CPUSchedulingApp),
            ("  🧠  Memory Management  ",  MemoryManagementApp),
            ("  💾  File Management  ",    FileManagementApp),
        ]
        for title, AppClass in tabs:
            frame = ttk.Frame(nb)
            nb.add(frame, text=title)
            AppClass(frame)


if __name__ == "__main__":
    root = tk.Tk()
    app = MainApp(root)
    root.mainloop()