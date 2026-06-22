import tkinter as tk
from tkinter import ttk, messagebox
import heapq
from collections import deque
from dataclasses import dataclass, field
from typing import List, Optional
import matplotlib
matplotlib.use("TkAgg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg


@dataclass
class Process:
    pid: str
    arrival_time: int
    burst_time: int
    priority: int
    remaining_time: int = field(init=False)
    start_time: int = field(init=False, default=-1)
    finish_time: int = field(init=False, default=0)
    waiting_time: int = field(init=False, default=0)
    turnaround_time: int = field(init=False, default=0)

    def __post_init__(self):
        self.remaining_time = self.burst_time

    def __lt__(self, other):
        return self.burst_time < other.burst_time


# ── Scheduling Algorithms ──────────────────────────────────────────────────

def run_fcfs(processes: List[Process]):
    """First Come First Served — sorted by arrival time."""
    procs = sorted(processes, key=lambda p: (p.arrival_time, p.pid))
    gantt = []
    time = 0
    for p in procs:
        if time < p.arrival_time:
            time = p.arrival_time
        p.start_time = time
        gantt.append((p.pid, time, time + p.burst_time))
        time += p.burst_time
        p.finish_time = time
        p.turnaround_time = p.finish_time - p.arrival_time
        p.waiting_time = p.turnaround_time - p.burst_time
    return procs, gantt


def run_sjf(processes: List[Process]):
    """Shortest Job First (non-preemptive) — heapq on burst_time."""
    procs = [Process(p.pid, p.arrival_time, p.burst_time, p.priority) for p in processes]
    result = []
    gantt = []
    time = 0
    heap = []   # (burst_time, arrival_time, Process)
    remaining = list(sorted(procs, key=lambda p: p.arrival_time))
    idx = 0

    while remaining or heap:
        # push all arrived processes
        while idx < len(remaining) and remaining[idx].arrival_time <= time:
            p = remaining[idx]
            heapq.heappush(heap, (p.burst_time, p.arrival_time, p))
            idx += 1

        if heap:
            _, _, p = heapq.heappop(heap)
            if time < p.arrival_time:
                time = p.arrival_time
            p.start_time = time
            gantt.append((p.pid, time, time + p.burst_time))
            time += p.burst_time
            p.finish_time = time
            p.turnaround_time = p.finish_time - p.arrival_time
            p.waiting_time = p.turnaround_time - p.burst_time
            result.append(p)
        else:
            # CPU idle — jump to next arrival
            if idx < len(remaining):
                time = remaining[idx].arrival_time

    return result, gantt


def run_round_robin(processes: List[Process], quantum: int):
    """Round Robin — collections.deque, rotates by time quantum."""
    procs = [Process(p.pid, p.arrival_time, p.burst_time, p.priority) for p in processes]
    procs.sort(key=lambda p: p.arrival_time)
    gantt = []
    time = 0
    ready: deque = deque()
    remaining = list(procs)
    idx = 0
    result_map = {}

    # seed first arrival
    while idx < len(remaining) and remaining[idx].arrival_time <= time:
        ready.append(remaining[idx])
        idx += 1

    if not ready and remaining:
        time = remaining[0].arrival_time
        ready.append(remaining[0])
        idx = 1

    while ready:
        p = ready.popleft()
        if p.start_time == -1:
            p.start_time = time

        run = min(quantum, p.remaining_time)
        gantt.append((p.pid, time, time + run))
        time += run
        p.remaining_time -= run

        # enqueue newly arrived
        while idx < len(remaining) and remaining[idx].arrival_time <= time:
            ready.append(remaining[idx])
            idx += 1

        if p.remaining_time > 0:
            ready.append(p)
        else:
            p.finish_time = time
            p.turnaround_time = p.finish_time - p.arrival_time
            p.waiting_time = p.turnaround_time - p.burst_time
            result_map[p.pid] = p

        # idle gap
        if not ready and idx < len(remaining):
            time = remaining[idx].arrival_time
            ready.append(remaining[idx])
            idx += 1

    result = [result_map[p.pid] for p in procs if p.pid in result_map]
    return result, gantt


def run_priority(processes: List[Process]):
    """Priority Scheduling (non-preemptive) — heapq on priority (lower = higher priority)."""
    procs = [Process(p.pid, p.arrival_time, p.burst_time, p.priority) for p in processes]
    result = []
    gantt = []
    time = 0
    heap = []   # (priority, arrival_time, Process)
    remaining = list(sorted(procs, key=lambda p: p.arrival_time))
    idx = 0

    while remaining or heap:
        while idx < len(remaining) and remaining[idx].arrival_time <= time:
            p = remaining[idx]
            heapq.heappush(heap, (p.priority, p.arrival_time, p))
            idx += 1

        if heap:
            _, _, p = heapq.heappop(heap)
            if time < p.arrival_time:
                time = p.arrival_time
            p.start_time = time
            gantt.append((p.pid, time, time + p.burst_time))
            time += p.burst_time
            p.finish_time = time
            p.turnaround_time = p.finish_time - p.arrival_time
            p.waiting_time = p.turnaround_time - p.burst_time
            result.append(p)
        else:
            if idx < len(remaining):
                time = remaining[idx].arrival_time

    return result, gantt


# ── Gantt Chart ────────────────────────────────────────────────────────────

COLORS = ["#1e90ff", "#00d4aa", "#fde68a", "#a78bfa",
          "#ff4d6d", "#00cfff", "#f4a261", "#60a5fa"]


def draw_gantt(parent_frame, gantt: list, title: str):
    """Draw a Gantt chart inside parent_frame using matplotlib."""
    for w in parent_frame.winfo_children():
        w.destroy()

    fig, ax = plt.subplots(figsize=(9, 2.4))
    fig.patch.set_facecolor("#050d1a")
    ax.set_facecolor("#0a1628")

    pids = list(dict.fromkeys(seg[0] for seg in gantt))
    color_map = {pid: COLORS[i % len(COLORS)] for i, pid in enumerate(pids)}

    for seg in gantt:
        pid, start, end = seg
        ax.barh(0, end - start, left=start, height=0.5,
                color=color_map[pid], edgecolor="#0f2040", linewidth=0.8)
        ax.text((start + end) / 2, 0, pid,
                ha="center", va="center",
                color="#050d1a", fontsize=9, fontweight="bold",
                fontfamily="monospace")

    # time ticks
    times = sorted(set([s for _, s, _ in gantt] + [e for _, _, e in gantt]))
    ax.set_xticks(times)
    ax.set_xticklabels([str(t) for t in times],
                       color="#e8f4fd", fontsize=8, fontfamily="monospace")
    ax.set_yticks([])
    ax.set_xlabel("Time", color="#3a6080", fontsize=9)
    ax.set_title(title, color="#1e90ff", fontsize=10, pad=8, fontfamily="monospace")
    ax.spines[:].set_color("#0f2040")
    ax.tick_params(colors="#3a6080")
    fig.tight_layout(pad=1.2)

    canvas = FigureCanvasTkAgg(fig, master=parent_frame)
    canvas.draw()
    canvas.get_tk_widget().pack(fill="both", expand=True)
    plt.close(fig)


# ── GUI ────────────────────────────────────────────────────────────────────

class CPUSchedulingApp:
    def __init__(self, parent):
        self.parent = parent
        self.processes: List[Process] = []

        outer = tk.Frame(parent, bg="#050d1a")
        outer.pack(fill="both", expand=True, padx=0, pady=0)

        # Left panel: inputs + process list
        left = tk.Frame(outer, bg="#0a1628", width=360)
        left.pack(side="left", fill="y", padx=0, pady=0)
        left.pack_propagate(False)

        # Right panel: output + gantt
        right = tk.Frame(outer, bg="#050d1a")
        right.pack(side="left", fill="both", expand=True)

        self._build_input_panel(left)
        self._build_process_table(left)
        self._build_output_panel(right)
        self._build_gantt_panel(right)

    # ── Input ──────────────────────────────────────────────────────────────
    def _build_input_panel(self, parent):
        sec = tk.Frame(parent, bg="#0a1628", padx=16, pady=14)
        sec.pack(fill="x")

        tk.Label(sec, text="CPU SCHEDULING", bg="#0a1628",
                 fg="#1e90ff", font=("Consolas", 12, "bold")).grid(
                     row=0, column=0, columnspan=2, sticky="w", pady=(0, 10))

        fields = [
            ("Process ID", "pid_var", "P1"),
            ("Arrival Time", "at_var", "0"),
            ("Burst Time", "bt_var", "5"),
            ("Priority (1=high)", "pr_var", "1"),
        ]
        for i, (label, attr, default) in enumerate(fields, start=1):
            tk.Label(sec, text=label, bg="#0a1628",
                     fg="#7ab3d4", font=("Consolas", 9)).grid(
                         row=i, column=0, sticky="w", pady=3)
            var = tk.StringVar(value=default)
            setattr(self, attr, var)
            ent = ttk.Entry(sec, textvariable=var, width=16)
            ent.grid(row=i, column=1, sticky="ew", pady=3, padx=(8, 0))
        sec.columnconfigure(1, weight=1)

        # Algorithm + Quantum
        tk.Label(sec, text="Algorithm", bg="#0a1628",
                 fg="#7ab3d4", font=("Consolas", 9)).grid(
                     row=5, column=0, sticky="w", pady=3)
        self.algo_var = tk.StringVar(value="FCFS")
        algo_cb = ttk.Combobox(sec, textvariable=self.algo_var, width=14,
                                values=["FCFS", "SJF", "Round Robin", "Priority"],
                                state="readonly")
        algo_cb.grid(row=5, column=1, sticky="ew", pady=3, padx=(8, 0))
        algo_cb.bind("<<ComboboxSelected>>", self._toggle_quantum)

        tk.Label(sec, text="Time Quantum", bg="#0a1628",
                 fg="#7ab3d4", font=("Consolas", 9)).grid(
                     row=6, column=0, sticky="w", pady=3)
        self.quantum_var = tk.StringVar(value="2")
        self.quantum_entry = ttk.Entry(sec, textvariable=self.quantum_var, width=16,
                                        state="disabled")
        self.quantum_entry.grid(row=6, column=1, sticky="ew", pady=3, padx=(8, 0))

        # Buttons
        btn_row = tk.Frame(sec, bg="#0a1628")
        btn_row.grid(row=7, column=0, columnspan=2, pady=(12, 4), sticky="ew")
        ttk.Button(btn_row, text="Add Process",
                   command=self._add_process).pack(side="left", padx=(0, 6))
        ttk.Button(btn_row, text="Run Simulation",
                   command=self._run_simulation).pack(side="left", padx=6)
        ttk.Button(btn_row, text="Clear All",
                   style="Danger.TButton",
                   command=self._clear_all).pack(side="left", padx=6)

    def _toggle_quantum(self, _event=None):
        if self.algo_var.get() == "Round Robin":
            self.quantum_entry.config(state="normal")
        else:
            self.quantum_entry.config(state="disabled")

    # ── Process Table ──────────────────────────────────────────────────────
    def _build_process_table(self, parent):
        sec = tk.Frame(parent, bg="#0a1628", padx=16, pady=6)
        sec.pack(fill="both", expand=True)

        tk.Label(sec, text="Process Queue", bg="#0a1628",
                 fg="#3a6080", font=("Consolas", 9, "bold")).pack(anchor="w")

        cols = ("PID", "AT", "BT", "Priority")
        self.proc_tree = ttk.Treeview(sec, columns=cols, show="headings", height=8)
        for col in cols:
            self.proc_tree.heading(col, text=col)
            self.proc_tree.column(col, width=70, anchor="center")

        vsb = ttk.Scrollbar(sec, orient="vertical",
                             command=self.proc_tree.yview)
        self.proc_tree.configure(yscrollcommand=vsb.set)
        self.proc_tree.pack(side="left", fill="both", expand=True, pady=6)
        vsb.pack(side="right", fill="y", pady=6)

        # Delete selected
        ttk.Button(parent, text="Remove Selected",
                   style="Danger.TButton",
                   command=self._remove_selected).pack(
                       padx=16, pady=(0, 10), anchor="w")

    # ── Output Table ───────────────────────────────────────────────────────
    def _build_output_panel(self, parent):
        sec = tk.Frame(parent, bg="#050d1a", padx=16, pady=12)
        sec.pack(fill="x")

        header = tk.Frame(sec, bg="#050d1a")
        header.pack(fill="x")
        tk.Label(header, text="Simulation Results", bg="#050d1a",
                 fg="#1e90ff", font=("Consolas", 11, "bold")).pack(side="left")

        self.avg_label = tk.Label(header, text="", bg="#050d1a",
                                   fg="#00d4aa", font=("Consolas", 10))
        self.avg_label.pack(side="right")

        cols = ("PID", "Arrival", "Burst", "Priority",
                "Start", "Finish", "Waiting Time", "Turnaround Time")
        self.res_tree = ttk.Treeview(sec, columns=cols, show="headings", height=7)
        widths = [50, 60, 50, 60, 55, 55, 90, 110]
        for col, w in zip(cols, widths):
            self.res_tree.heading(col, text=col)
            self.res_tree.column(col, width=w, anchor="center")

        vsb2 = ttk.Scrollbar(sec, orient="vertical",
                              command=self.res_tree.yview)
        self.res_tree.configure(yscrollcommand=vsb2.set)
        self.res_tree.pack(side="left", fill="x", expand=True, pady=6)
        vsb2.pack(side="right", fill="y", pady=6)

    # ── Gantt Panel ────────────────────────────────────────────────────────
    def _build_gantt_panel(self, parent):
        sec = tk.Frame(parent, bg="#050d1a", padx=16, pady=0)
        sec.pack(fill="both", expand=True)
        tk.Label(sec, text="Gantt Chart", bg="#050d1a",
                 fg="#1e90ff", font=("Consolas", 11, "bold")).pack(anchor="w")
        self.gantt_frame = tk.Frame(sec, bg="#0a1628", height=140)
        self.gantt_frame.pack(fill="both", expand=True, pady=6)

    # ── Logic ──────────────────────────────────────────────────────────────
    def _add_process(self):
        try:
            pid = self.pid_var.get().strip()
            at = int(self.at_var.get())
            bt = int(self.bt_var.get())
            pr = int(self.pr_var.get())
        except ValueError:
            messagebox.showerror("Input Error",
                                 "Arrival Time, Burst Time, Priority must be integers.")
            return
        if not pid:
            messagebox.showerror("Input Error", "Process ID cannot be empty.")
            return
        if at < 0 or bt <= 0 or pr < 1:
            messagebox.showerror("Input Error",
                                 "AT ≥ 0, BT > 0, Priority ≥ 1 required.")
            return
        if any(p.pid == pid for p in self.processes):
            messagebox.showerror("Duplicate", f"Process '{pid}' already exists.")
            return

        p = Process(pid, at, bt, pr)
        self.processes.append(p)
        self.proc_tree.insert("", "end", values=(pid, at, bt, pr))

        # auto-increment PID
        num = "".join(filter(str.isdigit, pid))
        prefix = "".join(filter(str.isalpha, pid))
        if num:
            self.pid_var.set(f"{prefix}{int(num)+1}")

    def _remove_selected(self):
        sel = self.proc_tree.selection()
        for item in sel:
            pid = self.proc_tree.item(item)["values"][0]
            self.processes = [p for p in self.processes if p.pid != str(pid)]
            self.proc_tree.delete(item)

    def _clear_all(self):
        self.processes.clear()
        for item in self.proc_tree.get_children():
            self.proc_tree.delete(item)
        for item in self.res_tree.get_children():
            self.res_tree.delete(item)
        self.avg_label.config(text="")
        for w in self.gantt_frame.winfo_children():
            w.destroy()

    def _run_simulation(self):
        if not self.processes:
            messagebox.showwarning("No Processes", "Please add at least one process.")
            return

        algo = self.algo_var.get()
        procs_copy = [Process(p.pid, p.arrival_time, p.burst_time, p.priority)
                      for p in self.processes]

        if algo == "FCFS":
            result, gantt = run_fcfs(procs_copy)
        elif algo == "SJF":
            result, gantt = run_sjf(procs_copy)
        elif algo == "Round Robin":
            try:
                q = int(self.quantum_var.get())
                if q <= 0:
                    raise ValueError
            except ValueError:
                messagebox.showerror("Input Error",
                                     "Time Quantum must be a positive integer.")
                return
            result, gantt = run_round_robin(procs_copy, q)
        elif algo == "Priority":
            result, gantt = run_priority(procs_copy)
        else:
            return

        self._populate_results(result, algo)
        draw_gantt(self.gantt_frame, gantt, f"{algo} — Gantt Chart")

    def _populate_results(self, result: List[Process], algo: str):
        for item in self.res_tree.get_children():
            self.res_tree.delete(item)

        total_wt = total_tat = 0
        for p in result:
            self.res_tree.insert("", "end", values=(
                p.pid, p.arrival_time, p.burst_time, p.priority,
                p.start_time, p.finish_time,
                p.waiting_time, p.turnaround_time
            ))
            total_wt += p.waiting_time
            total_tat += p.turnaround_time

        n = len(result)
        if n:
            avg_wt = total_wt / n
            avg_tat = total_tat / n
            self.avg_label.config(
                text=f"Avg WT: {avg_wt:.2f}   Avg TAT: {avg_tat:.2f}")