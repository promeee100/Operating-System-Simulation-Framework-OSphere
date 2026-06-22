import tkinter as tk
from tkinter import ttk, messagebox
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class MemoryBlock:
    block_id: int
    size: int
    is_allocated: bool = False
    process_id: Optional[str] = None
    allocated_size: int = 0

    @property
    def wasted(self) -> int:
        if self.is_allocated:
            return self.size - self.allocated_size
        return 0


# ── Allocation Algorithms ──────────────────────────────────────────────────

def first_fit(blocks: List[MemoryBlock], pid: str, size: int) -> Optional[int]:
    for i, b in enumerate(blocks):
        if not b.is_allocated and b.size >= size:
            return i
    return None


def best_fit(blocks: List[MemoryBlock], pid: str, size: int) -> Optional[int]:
    best_idx = None
    best_diff = float("inf")
    for i, b in enumerate(blocks):
        if not b.is_allocated and b.size >= size:
            diff = b.size - size
            if diff < best_diff:
                best_diff = diff
                best_idx = i
    return best_idx


def worst_fit(blocks: List[MemoryBlock], pid: str, size: int) -> Optional[int]:
    worst_idx = None
    worst_diff = -1
    for i, b in enumerate(blocks):
        if not b.is_allocated and b.size >= size:
            diff = b.size - size
            if diff > worst_diff:
                worst_diff = diff
                worst_idx = i
    return worst_idx


ALLOC_FUNCS = {
    "First Fit": first_fit,
    "Best Fit": best_fit,
    "Worst Fit": worst_fit,
}

BLOCK_COLORS = [
    "#1e90ff", "#00d4aa", "#fde68a", "#a78bfa",
    "#ff4d6d", "#00cfff", "#f4a261", "#60a5fa",
]


# ── GUI ────────────────────────────────────────────────────────────────────

class MemoryManagementApp:
    def __init__(self, parent):
        self.parent = parent
        self.blocks: List[MemoryBlock] = []
        self.allocation_log: List[dict] = []
        self._pid_color: dict = {}
        self._color_idx = 0

        outer = tk.Frame(parent, bg="#050d1a")
        outer.pack(fill="both", expand=True)

        # Left panel
        left = tk.Frame(outer, bg="#0a1628", width=370)
        left.pack(side="left", fill="y")
        left.pack_propagate(False)

        # Right panel
        right = tk.Frame(outer, bg="#050d1a")
        right.pack(side="left", fill="both", expand=True)

        self._build_block_setup(left)
        self._build_process_input(left)
        self._build_log_table(left)
        self._build_visual(right)

    # ── Block Setup ────────────────────────────────────────────────────────
    def _build_block_setup(self, parent):
        sec = tk.Frame(parent, bg="#0a1628", padx=16, pady=14)
        sec.pack(fill="x")

        tk.Label(sec, text="MEMORY MANAGEMENT", bg="#0a1628",
                 fg="#1e90ff", font=("Consolas", 12, "bold")).grid(
                     row=0, column=0, columnspan=3, sticky="w", pady=(0, 10))

        tk.Label(sec, text="Block Sizes (comma-separated):", bg="#0a1628",
                 fg="#7ab3d4", font=("Consolas", 9)).grid(
                     row=1, column=0, columnspan=3, sticky="w")

        self.blocks_input_var = tk.StringVar(value="100, 200, 300, 150, 250")
        ttk.Entry(sec, textvariable=self.blocks_input_var, width=30).grid(
            row=2, column=0, columnspan=2, sticky="ew", pady=(4, 8))

        ttk.Button(sec, text="Create Blocks",
                   command=self._create_blocks).grid(row=2, column=2, padx=(6, 0))

        sec.columnconfigure(1, weight=1)

    # ── Process Input ──────────────────────────────────────────────────────
    def _build_process_input(self, parent):
        sec = tk.Frame(parent, bg="#0a1628", padx=16, pady=6)
        sec.pack(fill="x")

        tk.Label(sec, text="Allocate Process", bg="#0a1628",
                 fg="#a78bfa", font=("Consolas", 10, "bold")).grid(
                     row=0, column=0, columnspan=3, sticky="w", pady=(6, 6))

        labels = ["Process ID", "Required Size (KB)", "Algorithm"]
        defaults = ["P1", "80", "First Fit"]
        attrs = ["mem_pid_var", "mem_size_var", "mem_algo_var"]

        for i, (lbl, attr, dflt) in enumerate(zip(labels, attrs, defaults)):
            tk.Label(sec, text=lbl, bg="#0a1628",
                     fg="#7ab3d4", font=("Consolas", 9)).grid(
                         row=i+1, column=0, sticky="w", pady=3)
            var = tk.StringVar(value=dflt)
            setattr(self, attr, var)
            if lbl == "Algorithm":
                cb = ttk.Combobox(sec, textvariable=var, width=16,
                                   values=list(ALLOC_FUNCS.keys()),
                                   state="readonly")
                cb.grid(row=i+1, column=1, sticky="ew", pady=3, padx=(8, 0))
            else:
                ttk.Entry(sec, textvariable=var, width=18).grid(
                    row=i+1, column=1, sticky="ew", pady=3, padx=(8, 0))

        sec.columnconfigure(1, weight=1)

        btn_row = tk.Frame(sec, bg="#0a1628")
        btn_row.grid(row=4, column=0, columnspan=3, pady=(10, 4), sticky="ew")
        ttk.Button(btn_row, text="Allocate",
                   command=self._allocate).pack(side="left", padx=(0, 6))
        ttk.Button(btn_row, text="Deallocate Selected",
                   style="Danger.TButton",
                   command=self._deallocate_selected).pack(side="left", padx=6)
        ttk.Button(btn_row, text="Reset All",
                   style="Danger.TButton",
                   command=self._reset).pack(side="left", padx=6)

    # ── Allocation Log ─────────────────────────────────────────────────────
    def _build_log_table(self, parent):
        sec = tk.Frame(parent, bg="#0a1628", padx=16, pady=6)
        sec.pack(fill="both", expand=True)

        tk.Label(sec, text="Allocation Log", bg="#0a1628",
                 fg="#3a6080", font=("Consolas", 9, "bold")).pack(anchor="w")

        cols = ("PID", "Size Req", "Block ID", "Block Size", "Wasted", "Status")
        self.log_tree = ttk.Treeview(sec, columns=cols,
                                      show="headings", height=8)
        widths = [50, 70, 65, 80, 60, 80]
        for col, w in zip(cols, widths):
            self.log_tree.heading(col, text=col)
            self.log_tree.column(col, width=w, anchor="center")

        vsb = ttk.Scrollbar(sec, orient="vertical",
                             command=self.log_tree.yview)
        self.log_tree.configure(yscrollcommand=vsb.set)
        self.log_tree.pack(side="left", fill="both", expand=True, pady=6)
        vsb.pack(side="right", fill="y", pady=6)

    # ── Visual ─────────────────────────────────────────────────────────────
    def _build_visual(self, parent):
        hdr = tk.Frame(parent, bg="#050d1a", padx=16, pady=12)
        hdr.pack(fill="x")
        tk.Label(hdr, text="Memory Layout", bg="#050d1a",
                 fg="#1e90ff", font=("Consolas", 11, "bold")).pack(side="left")
        self.stats_label = tk.Label(hdr, text="", bg="#050d1a",
                                     fg="#00d4aa", font=("Consolas", 10))
        self.stats_label.pack(side="right")

        # Scrollable canvas
        canvas_frame = tk.Frame(parent, bg="#0a1628")
        canvas_frame.pack(fill="both", expand=True, padx=16, pady=(0, 16))

        self.vis_canvas = tk.Canvas(canvas_frame, bg="#0a1628",
                                     highlightthickness=0)
        vsb = ttk.Scrollbar(canvas_frame, orient="vertical",
                             command=self.vis_canvas.yview)
        self.vis_canvas.configure(yscrollcommand=vsb.set)
        self.vis_canvas.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")

    # ── Logic ──────────────────────────────────────────────────────────────
    def _create_blocks(self):
        raw = self.blocks_input_var.get().strip()
        if not raw:
            messagebox.showerror("Input Error", "Please enter block sizes.")
            return
        try:
            sizes = [int(x.strip()) for x in raw.split(",")]
            if any(s <= 0 for s in sizes):
                raise ValueError
        except ValueError:
            messagebox.showerror("Input Error",
                                  "Block sizes must be positive integers, comma-separated.")
            return

        self.blocks = [MemoryBlock(i+1, s) for i, s in enumerate(sizes)]
        self.allocation_log.clear()
        self._pid_color.clear()
        self._color_idx = 0

        for item in self.log_tree.get_children():
            self.log_tree.delete(item)

        self._draw_memory()
        messagebox.showinfo("Success",
                             f"{len(self.blocks)} memory blocks created successfully.")

    def _get_color(self, pid: str) -> str:
        if pid not in self._pid_color:
            self._pid_color[pid] = BLOCK_COLORS[self._color_idx % len(BLOCK_COLORS)]
            self._color_idx += 1
        return self._pid_color[pid]

    def _allocate(self):
        if not self.blocks:
            messagebox.showwarning("No Blocks",
                                    "Create memory blocks first.")
            return
        pid = self.mem_pid_var.get().strip()
        if not pid:
            messagebox.showerror("Input Error", "Process ID cannot be empty.")
            return
        try:
            size = int(self.mem_size_var.get())
            if size <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Input Error",
                                  "Required size must be a positive integer.")
            return
        if any(b.process_id == pid for b in self.blocks if b.is_allocated):
            messagebox.showerror("Duplicate", f"Process '{pid}' is already allocated.")
            return

        algo_name = self.mem_algo_var.get()
        algo_func = ALLOC_FUNCS[algo_name]
        idx = algo_func(self.blocks, pid, size)

        if idx is None:
            self.log_tree.insert("", "end", values=(
                pid, size, "-", "-", "-", "❌ Not Fit"),
                tags=("fail",))
            self.log_tree.tag_configure("fail", foreground="#ff4d6d")
            messagebox.showwarning("Allocation Failed",
                                    f"No block large enough for {pid} ({size} KB) using {algo_name}.")
        else:
            b = self.blocks[idx]
            wasted = b.size - size
            b.is_allocated = True
            b.process_id = pid
            b.allocated_size = size

            self.log_tree.insert("", "end", values=(
                pid, size, b.block_id, b.size, wasted, f"✅ Block {b.block_id}"),
                tags=("ok",))
            self.log_tree.tag_configure("ok", foreground="#00d4aa")
            self._draw_memory()

            # auto-increment PID
            num = "".join(filter(str.isdigit, pid))
            prefix = "".join(filter(str.isalpha, pid))
            if num:
                self.mem_pid_var.set(f"{prefix}{int(num)+1}")

        self._update_stats()

    def _deallocate_selected(self):
        sel = self.log_tree.selection()
        if not sel:
            messagebox.showinfo("Info", "Select a row in the log to deallocate.")
            return
        for item in sel:
            vals = self.log_tree.item(item)["values"]
            pid = str(vals[0])
            for b in self.blocks:
                if b.process_id == pid:
                    b.is_allocated = False
                    b.process_id = None
                    b.allocated_size = 0
            self.log_tree.delete(item)
        self._draw_memory()
        self._update_stats()

    def _reset(self):
        for b in self.blocks:
            b.is_allocated = False
            b.process_id = None
            b.allocated_size = 0
        self.allocation_log.clear()
        self._pid_color.clear()
        self._color_idx = 0
        for item in self.log_tree.get_children():
            self.log_tree.delete(item)
        self._draw_memory()
        self._update_stats()

    def _update_stats(self):
        total = sum(b.size for b in self.blocks)
        used = sum(b.allocated_size for b in self.blocks if b.is_allocated)
        wasted = sum(b.wasted for b in self.blocks)
        free = sum(b.size for b in self.blocks if not b.is_allocated)
        self.stats_label.config(
            text=f"Total: {total} KB   Used: {used} KB   Free: {free} KB   Wasted: {wasted} KB")

    def _draw_memory(self):
        canvas = self.vis_canvas
        canvas.delete("all")

        if not self.blocks:
            return

        BAR_W = 320
        BAR_H = 44
        X_OFF = 40
        Y_OFF = 16
        GAP = 10

        total_h = len(self.blocks) * (BAR_H + GAP) + Y_OFF * 2
        canvas.configure(scrollregion=(0, 0, BAR_W + 200, total_h))

        for i, b in enumerate(self.blocks):
            y = Y_OFF + i * (BAR_H + GAP)

            if b.is_allocated:
                fill_color = self._get_color(b.process_id)
                text_color = "#050d1a"
                label = f"{b.process_id}  ({b.allocated_size}/{b.size} KB)"
            else:
                fill_color = "#0f2040"
                text_color = "#3a6080"
                label = f"Free  ({b.size} KB)"

            # Block rectangle
            canvas.create_rectangle(
                X_OFF, y, X_OFF + BAR_W, y + BAR_H,
                fill=fill_color, outline="#1a3a5c", width=1)

            # Wasted portion (lighter shade at right if allocated)
            if b.is_allocated and b.wasted > 0 and b.size > 0:
                ratio = b.wasted / b.size
                waste_x = X_OFF + BAR_W * (1 - ratio)
                canvas.create_rectangle(
                    waste_x, y, X_OFF + BAR_W, y + BAR_H,
                    fill="#3a6080", outline="", width=0)
                canvas.create_text(
                    (waste_x + X_OFF + BAR_W) / 2, y + BAR_H / 2,
                    text=f"waste\n{b.wasted}KB",
                    fill="#3a6080", font=("Consolas", 7), justify="center")

            # Block label
            canvas.create_text(
                X_OFF + 10, y + BAR_H / 2,
                text=label, anchor="w",
                fill=text_color, font=("Consolas", 9, "bold"))

            # Block ID badge
            canvas.create_text(
                X_OFF + BAR_W + 12, y + BAR_H / 2,
                text=f"Block {b.block_id}",
                anchor="w", fill="#3a6080", font=("Consolas", 8))