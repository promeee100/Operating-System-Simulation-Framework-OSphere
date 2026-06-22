"""
gui_helpers.py — Shared GUI utilities for Mini OS Simulator.
Blue dark theme — applied across all modules.
"""

import tkinter as tk
from tkinter import ttk, messagebox

# ─── Color Palette ────────────────────────────────────────────────────────────
COLORS = {
    "bg_dark":       "#050d1a",
    "bg_card":       "#0a1628",
    "bg_input":      "#0f2040",
    "accent_blue":   "#1e90ff",
    "accent_green":  "#00d4aa",
    "accent_red":    "#ff4d6d",
    "accent_orange": "#f4a261",
    "accent_cyan":   "#00cfff",
    "accent_pink":   "#a78bfa",
    "accent_purple": "#60a5fa",
    "accent_yellow": "#fde68a",
    "text_primary":  "#e8f4fd",
    "text_secondary":"#7ab3d4",
    "text_dim":      "#3a6080",
    "border":        "#1a3a5c",
    "free_block":    "#162840",
    "hover":         "#1a3a5c",
}

GANTT_COLORS = [
    "#1e90ff","#00cfff","#00d4aa","#60a5fa","#a78bfa",
    "#38bdf8","#34d399","#818cf8","#06b6d4","#f472b6",
    "#2563eb","#0ea5e9","#14b8a6","#6366f1","#3b82f6",
]

FONTS = {
    "title":      ("Segoe UI", 18, "bold"),
    "subtitle":   ("Segoe UI", 14, "bold"),
    "heading":    ("Segoe UI", 12, "bold"),
    "body":       ("Segoe UI", 11),
    "body_bold":  ("Segoe UI", 11, "bold"),
    "small":      ("Segoe UI", 9),
    "mono":       ("Consolas", 11),
    "mono_small": ("Consolas", 9),
    "button":     ("Segoe UI", 11, "bold"),
}


def configure_styles():
    style = ttk.Style()
    style.theme_use("clam")

    style.configure("TNotebook", background=COLORS["bg_dark"], borderwidth=0)
    style.configure("TNotebook.Tab",
                    background=COLORS["bg_card"],
                    foreground=COLORS["text_secondary"],
                    padding=[18, 10],
                    font=FONTS["body_bold"])
    style.map("TNotebook.Tab",
              background=[("selected", COLORS["accent_blue"]),
                          ("active",   COLORS["hover"])],
              foreground=[("selected", COLORS["bg_dark"]),
                          ("active",   COLORS["text_primary"])])

    style.configure("TFrame",      background=COLORS["bg_dark"])
    style.configure("Card.TFrame", background=COLORS["bg_card"])

    style.configure("TLabel",
                    background=COLORS["bg_card"],
                    foreground=COLORS["text_primary"],
                    font=FONTS["body"])

    # Buttons
    for name, bg, fg, hover in [
        ("TButton",        COLORS["accent_blue"],  COLORS["bg_dark"],      "#3da8ff"),
        ("Danger.TButton", COLORS["accent_red"],   COLORS["text_primary"], "#ff3333"),
        ("Success.TButton",COLORS["accent_green"], COLORS["bg_dark"],      "#33ffcc"),
    ]:
        style.configure(name, background=bg, foreground=fg,
                        font=FONTS["button"], padding=[14,6], borderwidth=0)
        style.map(name, background=[("active", hover)])

    # Entry / Combobox
    style.configure("TEntry",
                    fieldbackground=COLORS["bg_input"],
                    foreground=COLORS["text_primary"],
                    insertcolor=COLORS["text_primary"],
                    borderwidth=0)
    style.configure("TCombobox",
                    fieldbackground=COLORS["bg_input"],
                    background=COLORS["bg_input"],
                    foreground=COLORS["text_primary"],
                    selectbackground=COLORS["accent_blue"],
                    selectforeground=COLORS["bg_dark"],
                    font=FONTS["body"])
    style.map("TCombobox",
              fieldbackground=[("readonly", COLORS["bg_input"])],
              foreground=[("readonly", COLORS["text_primary"])])

    # Treeview
    style.configure("Treeview",
                    background=COLORS["bg_card"],
                    foreground=COLORS["text_primary"],
                    fieldbackground=COLORS["bg_card"],
                    font=FONTS["body"],
                    rowheight=30,
                    borderwidth=0)
    style.configure("Treeview.Heading",
                    background=COLORS["accent_blue"],
                    foreground=COLORS["bg_dark"],
                    font=FONTS["body_bold"],
                    borderwidth=0,
                    relief="flat")
    style.map("Treeview",
              background=[("selected", COLORS["accent_blue"])],
              foreground=[("selected", COLORS["bg_dark"])])

    style.configure("Vertical.TScrollbar",
                    background=COLORS["bg_input"],
                    troughcolor=COLORS["bg_dark"],
                    borderwidth=0,
                    arrowcolor=COLORS["accent_blue"])


def show_error(msg):   messagebox.showerror("Error", msg)
def show_info(msg):    messagebox.showinfo("Info", msg)
def show_warning(msg): messagebox.showwarning("Warning", msg)