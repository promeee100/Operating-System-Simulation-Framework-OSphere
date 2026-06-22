import tkinter as tk
from tkinter import ttk, messagebox
import heapq, math, re
from dataclasses import dataclass, field
from typing import List, Tuple, Optional, Dict
import matplotlib
matplotlib.use("TkAgg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

# ═══════════════════════════════════════════════════════════════
#  SIMULATED FILE SYSTEM
# ═══════════════════════════════════════════════════════════════

class FSNode:
    def __init__(self, name, is_dir=True, parent=None):
        self.name     = name
        self.is_dir   = is_dir
        self.parent   = parent
        self.children: Dict[str, "FSNode"] = {}  # only for dirs
        self.size     = 0   # for files

    def path(self) -> str:
        parts = []
        node = self
        while node:
            parts.append(node.name)
            node = node.parent
        parts.reverse()
        return "/".join(parts) if parts[0] != "" else "/" + "/".join(parts[1:])


class FileSystem:
    def __init__(self):
        self.root = FSNode("~", is_dir=True)
        self.cwd  = self.root

    def _resolve(self, path: str) -> Optional[FSNode]:
        """Resolve absolute (~/..) or relative path."""
        if path in ("~", "/"):
            return self.root
        parts = [p for p in path.replace("~","").strip("/").split("/") if p]
        node = self.root if path.startswith("~") or path.startswith("/") else self.cwd
        for part in parts:
            if part == "..":
                node = node.parent if node.parent else node
            elif part == ".":
                pass
            else:
                if part not in node.children:
                    return None
                node = node.children[part]
        return node

    def pwd(self) -> str:
        parts, node = [], self.cwd
        while node:
            parts.append(node.name)
            node = node.parent
        parts.reverse()
        return "~/" + "/".join(parts[1:]) if len(parts) > 1 else "~"

    def ls(self, path: str = ".") -> Tuple[bool, str]:
        node = self._resolve(path) if path != "." else self.cwd
        if node is None:
            return False, f"ls: '{path}': No such directory"
        if not node.is_dir:
            return True, node.name
        if not node.children:
            return True, "(empty)"
        items = []
        for name, child in sorted(node.children.items()):
            tag = "📁 " if child.is_dir else "📄 "
            items.append(tag + name)
        return True, "\n".join(items)

    def mkdir(self, name: str) -> Tuple[bool, str]:
        if "/" in name:
            return False, "mkdir: directory name cannot contain '/'"
        if name in self.cwd.children:
            return False, f"mkdir: '{name}': Already exists"
        self.cwd.children[name] = FSNode(name, is_dir=True, parent=self.cwd)
        return True, f"Directory '{name}' created"

    def touch(self, name: str, size: int = 1) -> Tuple[bool, str]:
        if "/" in name:
            return False, "touch: file name cannot contain '/'"
        if name in self.cwd.children:
            return False, f"touch: '{name}': Already exists"
        node = FSNode(name, is_dir=False, parent=self.cwd)
        node.size = size
        self.cwd.children[name] = node
        return True, f"File '{name}' created (size: {size} KB)"

    def cd(self, path: str) -> Tuple[bool, str]:
        node = self._resolve(path)
        if node is None:
            return False, f"cd: '{path}': No such directory"
        if not node.is_dir:
            return False, f"cd: '{path}': Not a directory"
        self.cwd = node
        return True, self.pwd()

    def rm(self, name: str, recursive: bool = False) -> Tuple[bool, str]:
        if "/" in name:
            parts = name.rsplit("/", 1)
            parent = self._resolve(parts[0])
            if parent is None or not parent.is_dir:
                return False, f"rm: '{parts[0]}': No such directory"
            target_name = parts[1]
            target_parent = parent
        else:
            target_name = name
            target_parent = self.cwd
        if target_name not in target_parent.children:
            return False, f"rm: '{name}': No such file or directory"
        node = target_parent.children[target_name]
        if node.is_dir and node.children and not recursive:
            return False, f"rm: '{name}': Directory not empty (use rm -r)"
        del target_parent.children[target_name]
        kind = "Directory" if node.is_dir else "File"
        return True, f"{kind} '{name}' removed successfully"

    def mv(self, src: str, dst: str) -> Tuple[bool, str]:
        if src not in self.cwd.children:
            return False, f"mv: '{src}': No such file or directory"
        node = self.cwd.children[src]
        # rename in same dir
        if "/" not in dst:
            if dst in self.cwd.children:
                return False, f"mv: '{dst}': Already exists"
            del self.cwd.children[src]
            node.name = dst
            self.cwd.children[dst] = node
            return True, f"Renamed '{src}' → '{dst}'"
        # move to another dir
        target_dir = self._resolve(dst)
        if target_dir is None or not target_dir.is_dir:
            return False, f"mv: '{dst}': No such directory"
        if src in target_dir.children:
            return False, f"mv: '{src}' already exists in target"
        del self.cwd.children[src]
        node.parent = target_dir
        target_dir.children[src] = node
        return True, f"Moved '{src}' → '{dst}/'"

    def tree(self) -> str:
        lines = []
        def _walk(node, prefix="", is_last=True):
            connector = "└── " if is_last else "├── "
            icon = "📁 " if node.is_dir else "📄 "
            lines.append(prefix + connector + icon + node.name)
            if node.is_dir:
                children = list(node.children.values())
                for i, child in enumerate(children):
                    ext = "    " if is_last else "│   "
                    _walk(child, prefix + ext, i == len(children)-1)
        lines.append("📁 ~")
        children = list(self.root.children.values())
        for i, child in enumerate(children):
            _walk(child, "", i == len(children)-1)
        return "\n".join(lines)

    def get_all_nodes(self):
        """Return list of (path, node) for tree widget."""
        result = []
        def _walk(node, path="~"):
            for name, child in sorted(node.children.items()):
                child_path = path + "/" + name
                result.append((child_path, child))
                if child.is_dir:
                    _walk(child, child_path)
        _walk(self.root)
        return result

    def cp(self, src: str, dst: str) -> Tuple[bool, str]:
        """Copy a file to a new name or directory."""
        if src not in self.cwd.children:
            return False, f"cp: '{src}': No such file"
        node = self.cwd.children[src]
        if node.is_dir:
            return False, f"cp: '{src}': Is a directory (use cp -r not supported yet)"
        # destination is a dir path?
        if "/" in dst:
            target_dir = self._resolve(dst)
            if target_dir is None or not target_dir.is_dir:
                return False, f"cp: '{dst}': No such directory"
            if src in target_dir.children:
                return False, f"cp: '{src}' already exists in target"
            new_node = FSNode(src, is_dir=False, parent=target_dir)
            new_node.size = node.size
            new_node.content = getattr(node, "content", "")
            target_dir.children[src] = new_node
            return True, f"Copied '{src}' → '{dst}/'"
        else:
            if dst in self.cwd.children:
                return False, f"cp: '{dst}': Already exists"
            new_node = FSNode(dst, is_dir=False, parent=self.cwd)
            new_node.size = node.size
            new_node.content = getattr(node, "content", "")
            self.cwd.children[dst] = new_node
            return True, f"Copied '{src}' → '{dst}'"

    def cat(self, name: str) -> Tuple[bool, str]:
        """Show file content."""
        if name not in self.cwd.children:
            return False, f"cat: '{name}': No such file"
        node = self.cwd.children[name]
        if node.is_dir:
            return False, f"cat: '{name}': Is a directory"
        content = getattr(node, "content", "")
        if not content:
            return True, f"(empty file — {node.size} KB)"
        return True, content

    def echo(self, text: str, filename: str = "", append: bool = False) -> Tuple[bool, str]:
        """Echo text to terminal or write/append to file."""
        if not filename:
            return True, text
        if filename not in self.cwd.children:
            # create new file
            node = FSNode(filename, is_dir=False, parent=self.cwd)
            node.size = max(1, len(text) // 100)
            node.content = text
            self.cwd.children[filename] = node
            return True, f"Written to '{filename}'"
        else:
            node = self.cwd.children[filename]
            if node.is_dir:
                return False, f"echo: '{filename}': Is a directory"
            if append:
                node.content = getattr(node, "content", "") + "\n" + text
            else:
                node.content = text
            node.size = max(1, len(node.content) // 100)
            action = "Appended to" if append else "Written to"
            return True, f"{action} '{filename}'"

    def chmod(self, mode: str, name: str) -> Tuple[bool, str]:
        """Simulate chmod — store permission string."""
        if name not in self.cwd.children:
            return False, f"chmod: '{name}': No such file or directory"
        node = self.cwd.children[name]
        node.permissions = mode
        return True, f"chmod {mode} '{name}'"

    def stat(self, name: str) -> Tuple[bool, str]:
        """Show file/directory info."""
        if name not in self.cwd.children:
            return False, f"stat: '{name}': No such file or directory"
        node = self.cwd.children[name]
        ftype = "Directory" if node.is_dir else "File"
        perm  = getattr(node, "permissions", "rwxr-xr-x" if node.is_dir else "rw-r--r--")
        size  = f"{node.size} KB" if not node.is_dir else f"{len(node.children)} items"
        lines = [
            f"  Name:        {node.name}",
            f"  Type:        {ftype}",
            f"  Size:        {size}",
            f"  Permissions: {perm}",
            f"  Path:        {self.pwd()}/{node.name}",
        ]
        return True, "\n".join(lines)

    def find(self, name_pattern: str) -> Tuple[bool, str]:
        """Find files/dirs matching a pattern anywhere in the tree."""
        import fnmatch
        results = []
        def _walk(node, path):
            for cname, child in node.children.items():
                child_path = path + "/" + cname
                if fnmatch.fnmatch(cname, name_pattern):
                    icon = "📁" if child.is_dir else "📄"
                    results.append(f"  {icon} {child_path}")
                if child.is_dir:
                    _walk(child, child_path)
        _walk(self.root, "~")
        if not results:
            return False, f"find: no match for '{name_pattern}'"
        return True, "\n".join(results)

    def du(self, path: str = ".") -> Tuple[bool, str]:
        """Show disk usage of directory."""
        node = self._resolve(path) if path != "." else self.cwd
        if node is None:
            return False, f"du: '{path}': No such directory"
        lines = []
        total = [0]
        def _walk(n, indent=0):
            size = n.size if not n.is_dir else 0
            for child in n.children.values():
                size += _walk(child, indent+1)
            total[0] += n.size if not n.is_dir else 0
            icon = "📁" if n.is_dir else "📄"
            lines.append(f"  {'  '*indent}{icon} {n.name:<20} {size} KB")
            return size
        _walk(node)
        lines.append(f"  {'─'*35}")
        lines.append(f"  Total: {total[0]} KB")
        return True, "\n".join(lines)

    def history_list(self, history: list) -> Tuple[bool, str]:
        """Show command history."""
        if not history:
            return True, "(no history yet)"
        lines = [f"  {i+1:>3}  {cmd}" for i, cmd in enumerate(history)]
        return True, "\n".join(lines)

    def rename(self, src: str, dst: str) -> Tuple[bool, str]:
        """Rename a file (alias for mv within same dir)."""
        return self.mv(src, dst)

    def touch_update(self, name: str) -> Tuple[bool, str]:
        """Update existing file or create new (standard touch behaviour)."""
        if name in self.cwd.children:
            return True, f"'{name}' timestamp updated"
        return self.touch(name, 1)


# ═══════════════════════════════════════════════════════════════
#  FILE SYSTEM GUI TAB
# ═══════════════════════════════════════════════════════════════

class FileSystemTab:
    COMMANDS = ["ls","pwd","mkdir","touch","cd","rm","mv","tree","clear","help",
                "cp","cat","echo","chmod","stat","find","du","history","rename"]

    def __init__(self, parent):
        self.fs = FileSystem()

        outer = tk.Frame(parent, bg="#050d1a")
        outer.pack(fill="both", expand=True)

        # Left: terminal
        left = tk.Frame(outer, bg="#0a1628", width=480)
        left.pack(side="left", fill="y")
        left.pack_propagate(False)

        # Right: visual tree
        right = tk.Frame(outer, bg="#050d1a")
        right.pack(side="left", fill="both", expand=True)

        self._build_terminal(left)
        self._build_tree_panel(right)
        self._print_welcome()

    def _build_terminal(self, parent):
        hdr = tk.Frame(parent, bg="#030a12", padx=12, pady=8)
        hdr.pack(fill="x")
        tk.Label(hdr, text="● ● ●", bg="#030a12",
                 fg="#ff4d6d", font=("Consolas",10)).pack(side="left")
        tk.Label(hdr, text="  OS Simulator — File System Terminal",
                 bg="#030a12", fg="#3a6080",
                 font=("Consolas",9)).pack(side="left", padx=8)

        # Output area
        out_frame = tk.Frame(parent, bg="#0a1628")
        out_frame.pack(fill="both", expand=True, padx=0, pady=0)

        self.output = tk.Text(out_frame, bg="#0a1628", fg="#e8f4fd",
                               font=("Consolas",10), state="disabled",
                               relief="flat", highlightthickness=0,
                               wrap="word", padx=12, pady=8,
                               insertbackground="#e8f4fd")
        vsb = ttk.Scrollbar(out_frame, orient="vertical",
                             command=self.output.yview)
        self.output.configure(yscrollcommand=vsb.set)
        self.output.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")

        # Color tags
        self.output.tag_configure("prompt",  foreground="#1e90ff")
        self.output.tag_configure("success", foreground="#00d4aa")
        self.output.tag_configure("error",   foreground="#ff4d6d")
        self.output.tag_configure("info",    foreground="#fde68a")
        self.output.tag_configure("dir",     foreground="#1e90ff")
        self.output.tag_configure("file",    foreground="#e8f4fd")
        self.output.tag_configure("tree",    foreground="#a78bfa",
                                   font=("Consolas",9))
        self.output.tag_configure("dim",     foreground="#3a6080")

        # Input row
        inp_row = tk.Frame(parent, bg="#030a12", padx=8, pady=8)
        inp_row.pack(fill="x")

        self.prompt_label = tk.Label(inp_row, text="~/  $",
                                      bg="#030a12", fg="#1e90ff",
                                      font=("Consolas",10,"bold"))
        self.prompt_label.pack(side="left", padx=(4,6))

        self.cmd_var = tk.StringVar()
        self.cmd_entry = tk.Entry(inp_row, textvariable=self.cmd_var,
                                   bg="#030a12", fg="#e8f4fd",
                                   font=("Consolas",10),
                                   relief="flat", insertbackground="#e8f4fd",
                                   highlightthickness=0)
        self.cmd_entry.pack(side="left", fill="x", expand=True)
        self.cmd_entry.bind("<Return>", lambda e: self._execute())
        self.cmd_entry.bind("<Tab>",    self._autocomplete)
        self.cmd_entry.focus()

        ttk.Button(inp_row, text="Run",
                   command=self._execute).pack(side="left", padx=(6,4))

        # Quick buttons
        quick = tk.Frame(parent, bg="#0a1628", padx=8, pady=6)
        quick.pack(fill="x")
        tk.Label(quick, text="Quick:", bg="#0a1628",
                 fg="#3a6080", font=("Consolas",8)).pack(side="left")
        for cmd in ["ls","pwd","tree","mkdir docs","touch readme.txt","cd ..","help"]:
            tk.Button(quick, text=cmd, bg="#0f2040", fg="#e8f4fd",
                      font=("Consolas",8), relief="flat", padx=6, pady=2,
                      activebackground="#1a3a5c", activeforeground="#e8f4fd",
                      command=lambda c=cmd: self._quick_run(c)).pack(
                          side="left", padx=2)

        self._history: List[str] = []
        self._hist_idx = -1
        self.cmd_entry.bind("<Up>",   self._hist_up)
        self.cmd_entry.bind("<Down>", self._hist_down)

    def _build_tree_panel(self, parent):
        hdr = tk.Frame(parent, bg="#050d1a", padx=16, pady=12)
        hdr.pack(fill="x")
        tk.Label(hdr, text="File Tree", bg="#050d1a",
                 fg="#1e90ff", font=("Consolas",11,"bold")).pack(side="left")
        ttk.Button(hdr, text="↻ Refresh",
                   command=self._refresh_tree).pack(side="right")

        frame = tk.Frame(parent, bg="#0a1628")
        frame.pack(fill="both", expand=True, padx=16, pady=(0,16))

        self.tree_widget = ttk.Treeview(frame, show="tree",
                                         selectmode="browse")
        vsb = ttk.Scrollbar(frame, orient="vertical",
                             command=self.tree_widget.yview)
        self.tree_widget.configure(yscrollcommand=vsb.set)
        self.tree_widget.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")

        self.tree_widget.tag_configure("dir",  foreground="#1e90ff")
        self.tree_widget.tag_configure("file", foreground="#7ab3d4")
        self.tree_widget.tag_configure("cwd",  foreground="#fde68a")

        self._refresh_tree()

    # ── Terminal helpers ───────────────────────────────────────

    def _print(self, text, tag=""):
        self.output.config(state="normal")
        if tag:
            self.output.insert("end", text + "\n", tag)
        else:
            self.output.insert("end", text + "\n")
        self.output.config(state="disabled")
        self.output.see("end")

    def _print_welcome(self):
        self._print("╔══════════════════════════════════════╗", "dim")
        self._print("║   OS Simulator — File System Shell   ║", "info")
        self._print("╚══════════════════════════════════════╝", "dim")
        self._print("Type 'help' to see all commands.\n", "dim")
        self._update_prompt()

    def _update_prompt(self):
        pwd = self.fs.pwd()
        self.prompt_label.config(text=f"{pwd}  $")

    def _quick_run(self, cmd):
        self.cmd_var.set(cmd)
        self._execute()

    def _execute(self):
        raw = self.cmd_var.get().strip()
        if not raw:
            return
        self._history.append(raw)
        self._hist_idx = -1

        # echo command
        self._print(f"{self.fs.pwd()}  $ {raw}", "prompt")
        self.cmd_var.set("")

        parts = raw.split()
        cmd   = parts[0].lower()
        args  = parts[1:]

        # ── dispatch ──
        if cmd == "help":
            self._cmd_help()
        elif cmd == "pwd":
            self._print(self.fs.pwd(), "success")

        elif cmd == "ls":
            ok, msg = self.fs.ls(args[0] if args else ".")
            tag = "success" if ok else "error"
            for line in msg.split("\n"):
                t = "dir" if line.startswith("📁") else ("file" if line.startswith("📄") else tag)
                self._print(line, t)

        elif cmd == "mkdir":
            if not args:
                self._print("Usage: mkdir <name>", "error")
            else:
                ok, msg = self.fs.mkdir(args[0])
                self._print(msg, "success" if ok else "error")

        elif cmd == "touch":
            if not args:
                self._print("Usage: touch <name> [size_kb]", "error")
            else:
                size = int(args[1]) if len(args) > 1 and args[1].isdigit() else 1
                ok, msg = self.fs.touch(args[0], size)
                self._print(msg, "success" if ok else "error")

        elif cmd == "cd":
            path = args[0] if args else "~"
            ok, msg = self.fs.cd(path)
            self._print(msg, "success" if ok else "error")

        elif cmd == "rm":
            recursive = "-r" in args
            names = [a for a in args if not a.startswith("-")]
            if not names:
                self._print("Usage: rm [-r] <name>", "error")
            else:
                ok, msg = self.fs.rm(names[0], recursive)
                self._print(msg, "success" if ok else "error")

        elif cmd == "mv":
            if len(args) < 2:
                self._print("Usage: mv <src> <dst>", "error")
            else:
                ok, msg = self.fs.mv(args[0], args[1])
                self._print(msg, "success" if ok else "error")

        elif cmd == "cp":
            if len(args) < 2:
                self._print("Usage: cp <src> <dst>", "error")
            else:
                ok, msg = self.fs.cp(args[0], args[1])
                self._print(msg, "success" if ok else "error")

        elif cmd == "cat":
            if not args:
                self._print("Usage: cat <filename>", "error")
            else:
                ok, msg = self.fs.cat(args[0])
                for line in msg.split("\n"):
                    self._print(line, "success" if ok else "error")

        elif cmd == "echo":
            # echo "text" > file   or   echo "text" >> file   or just echo text
            raw_rest = raw[5:].strip()  # everything after 'echo '
            if ">>" in raw_rest:
                parts2 = raw_rest.split(">>", 1)
                text = parts2[0].strip().strip('"').strip("'")
                fname = parts2[1].strip()
                ok, msg = self.fs.echo(text, fname, append=True)
            elif ">" in raw_rest:
                parts2 = raw_rest.split(">", 1)
                text = parts2[0].strip().strip('"').strip("'")
                fname = parts2[1].strip()
                ok, msg = self.fs.echo(text, fname, append=False)
            else:
                text = raw_rest.strip('"').strip("'")
                ok, msg = self.fs.echo(text)
            self._print(msg, "success" if ok else "error")

        elif cmd == "chmod":
            if len(args) < 2:
                self._print("Usage: chmod <mode> <name>  e.g. chmod 755 file.txt", "error")
            else:
                ok, msg = self.fs.chmod(args[0], args[1])
                self._print(msg, "success" if ok else "error")

        elif cmd == "stat":
            if not args:
                self._print("Usage: stat <name>", "error")
            else:
                ok, msg = self.fs.stat(args[0])
                for line in msg.split("\n"):
                    self._print(line, "info" if ok else "error")

        elif cmd == "find":
            pattern = args[0] if args else "*"
            ok, msg = self.fs.find(pattern)
            for line in msg.split("\n"):
                t = "dir" if "📁" in line else ("file" if "📄" in line else ("success" if ok else "error"))
                self._print(line, t)

        elif cmd == "du":
            path = args[0] if args else "."
            ok, msg = self.fs.du(path)
            for line in msg.split("\n"):
                self._print(line, "info" if ok else "error")

        elif cmd == "history":
            ok, msg = self.fs.history_list(self._history[:-1])
            for line in msg.split("\n"):
                self._print(line, "dim")

        elif cmd == "rename":
            if len(args) < 2:
                self._print("Usage: rename <old> <new>", "error")
            else:
                ok, msg = self.fs.rename(args[0], args[1])
                self._print(msg, "success" if ok else "error")

        elif cmd == "tree":
            self._print(self.fs.tree(), "tree")

        elif cmd == "clear":
            self.output.config(state="normal")
            self.output.delete("1.0","end")
            self.output.config(state="disabled")

        else:
            self._print(f"'{cmd}': command not found. Type 'help'.", "error")

        self._print("", "")   # blank line
        self._update_prompt()
        self._refresh_tree()

    def _cmd_help(self):
        help_text = [
            ("── File Operations ──────────────────────────────", ""),
            ("mkdir <name>",              "Create a new directory"),
            ("touch <name> [sizeKB]",     "Create a new file"),
            ("cp <src> <dst>",            "Copy a file"),
            ("mv <src> <dst>",            "Move or rename file/directory"),
            ("rm [-r] <name>",            "Delete file (-r for non-empty dir)"),
            ("rename <old> <new>",        "Rename file or directory"),
            ("── Navigation ──────────────────────────────────", ""),
            ("cd <path>",                 "Change directory  (cd .. = go up)"),
            ("pwd",                       "Show current directory path"),
            ("ls [path]",                 "List files in directory"),
            ("tree",                      "Show full directory tree"),
            ("── File Content ────────────────────────────────", ""),
            ('echo "text"',               "Print text to terminal"),
            ('echo "text" > file',        "Write text to file (overwrite)"),
            ('echo "text" >> file',       "Append text to file"),
            ("cat <file>",                "Show file content"),
            ("── File Info ───────────────────────────────────", ""),
            ("stat <name>",               "Show file/dir details"),
            ("du [path]",                 "Show disk usage of directory"),
            ("find <pattern>",            "Search files  e.g. find *.txt"),
            ("chmod <mode> <name>",       "Change permissions  e.g. chmod 755 f"),
            ("── System ──────────────────────────────────────", ""),
            ("history",                   "Show command history"),
            ("clear",                     "Clear terminal screen"),
            ("help",                      "Show this help"),
        ]
        self._print("", "")
        for cmd, desc in help_text:
            if desc == "":
                self._print(f"  {cmd}", "info")
            else:
                self._print(f"    {cmd:<36} {desc}", "dim")

    def _autocomplete(self, event):
        typed = self.cmd_var.get()
        parts = typed.split()
        if not parts:
            return "break"
        if len(parts) == 1:
            # complete command
            matches = [c for c in self.COMMANDS if c.startswith(parts[0])]
            if len(matches) == 1:
                self.cmd_var.set(matches[0] + " ")
                self.cmd_entry.icursor("end")
        elif len(parts) >= 2:
            # complete filename
            prefix = parts[-1]
            matches = [n for n in self.fs.cwd.children if n.startswith(prefix)]
            if len(matches) == 1:
                new = " ".join(parts[:-1]) + " " + matches[0]
                self.cmd_var.set(new)
                self.cmd_entry.icursor("end")
        return "break"

    def _hist_up(self, event):
        if not self._history: return
        self._hist_idx = min(self._hist_idx+1, len(self._history)-1)
        self.cmd_var.set(self._history[-(self._hist_idx+1)])
        self.cmd_entry.icursor("end")

    def _hist_down(self, event):
        if self._hist_idx <= 0:
            self._hist_idx = -1
            self.cmd_var.set("")
            return
        self._hist_idx -= 1
        self.cmd_var.set(self._history[-(self._hist_idx+1)])
        self.cmd_entry.icursor("end")

    def _refresh_tree(self):
        tv = self.tree_widget
        tv.delete(*tv.get_children())
        root_id = tv.insert("", "end", text="📁 ~", open=True,
                             tags=("dir",))
        cwd_path = self.fs.pwd()

        def _walk(node, parent_id, path):
            for name, child in sorted(node.children.items()):
                child_path = path + "/" + name
                icon = "📁 " if child.is_dir else "📄 "
                tag = "cwd" if child_path == cwd_path else (
                       "dir" if child.is_dir else "file")
                size_str = f"  ({child.size} KB)" if not child.is_dir else ""
                iid = tv.insert(parent_id, "end",
                                text=icon + name + size_str,
                                open=True, tags=(tag,))
                if child.is_dir:
                    _walk(child, iid, child_path)

        _walk(self.fs.root, root_id, "~")


# ═══════════════════════════════════════════════════════════════
#  FILE ALLOCATION TAB
# ═══════════════════════════════════════════════════════════════

TOTAL_BLOCKS = 32
BLOCK_COLORS = [
    "#1e90ff","#00d4aa","#fde68a","#a78bfa",
    "#ff4d6d","#00cfff","#f4a261","#60a5fa",
]

@dataclass
class FileEntry:
    name: str
    size: int
    method: str
    blocks: List[int] = field(default_factory=list)
    index_block: Optional[int] = None

class FileAllocationManager:
    def __init__(self):
        self.disk: List[Optional[str]] = [None] * TOTAL_BLOCKS
        self.files: Dict[str, FileEntry] = {}

    def free_blocks(self):
        return [i for i, b in enumerate(self.disk) if b is None]

    def allocate_contiguous(self, name, size):
        start, count = -1, 0
        for i in range(TOTAL_BLOCKS):
            if self.disk[i] is None:
                if count == 0: start = i
                count += 1
                if count == size: break
            else:
                count = 0; start = -1
        if count < size:
            return False, f"No contiguous run of {size} blocks."
        blocks = list(range(start, start+size))
        for b in blocks: self.disk[b] = name
        self.files[name] = FileEntry(name, size, "Contiguous", blocks)
        return True, f"Blocks {start}–{start+size-1} allocated"

    def allocate_linked(self, name, size):
        free = self.free_blocks()
        if len(free) < size:
            return False, f"Need {size}, only {len(free)} free."
        blocks = free[:size]
        for b in blocks: self.disk[b] = name
        self.files[name] = FileEntry(name, size, "Linked", blocks)
        return True, f"Linked: {' → '.join(str(b) for b in blocks)} → NULL"

    def allocate_indexed(self, name, size):
        free = self.free_blocks()
        if len(free) < size+1:
            return False, f"Need {size+1}, only {len(free)} free."
        idx_blk = free[0]; data = free[1:size+1]
        self.disk[idx_blk] = name+"_idx"
        for b in data: self.disk[b] = name
        self.files[name] = FileEntry(name, size, "Indexed", data, idx_blk)
        return True, f"Index block: {idx_blk}, Data: {data}"

    def delete_file(self, name):
        if name not in self.files: return False
        e = self.files[name]
        for b in e.blocks: self.disk[b] = None
        if e.index_block is not None: self.disk[e.index_block] = None
        del self.files[name]; return True

    def reset(self):
        self.disk = [None]*TOTAL_BLOCKS
        self.files.clear()

class FileAllocationTab:
    def __init__(self, parent):
        self.mgr = FileAllocationManager()
        self._colors: Dict[str,str] = {}
        self._cidx = 0

        outer = tk.Frame(parent, bg="#050d1a")
        outer.pack(fill="both", expand=True)

        left = tk.Frame(outer, bg="#0a1628", width=360)
        left.pack(side="left", fill="y"); left.pack_propagate(False)
        right = tk.Frame(outer, bg="#050d1a")
        right.pack(side="left", fill="both", expand=True)

        self._build_input(left)
        self._build_table(left)
        self._build_visual(right)

    def _build_input(self, p):
        sec = tk.Frame(p, bg="#0a1628", padx=16, pady=14)
        sec.pack(fill="x")
        tk.Label(sec, text="FILE ALLOCATION", bg="#0a1628",
                 fg="#1e90ff", font=("Consolas",12,"bold")).grid(
                 row=0,column=0,columnspan=2,sticky="w",pady=(0,10))

        for i,(lbl,attr,dflt) in enumerate([
            ("File Name","fa_name","file_A"),
            ("Size (blocks)","fa_size","3")],1):
            tk.Label(sec,text=lbl,bg="#0a1628",fg="#7ab3d4",
                     font=("Consolas",9)).grid(row=i,column=0,sticky="w",pady=3)
            var = tk.StringVar(value=dflt); setattr(self,attr,var)
            ttk.Entry(sec,textvariable=var,width=18).grid(
                row=i,column=1,sticky="ew",pady=3,padx=(8,0))

        tk.Label(sec,text="Method",bg="#0a1628",fg="#7ab3d4",
                 font=("Consolas",9)).grid(row=3,column=0,sticky="w",pady=3)
        self.fa_method = tk.StringVar(value="Contiguous")
        ttk.Combobox(sec,textvariable=self.fa_method,width=16,
                     values=["Contiguous","Linked","Indexed"],
                     state="readonly").grid(row=3,column=1,sticky="ew",pady=3,padx=(8,0))
        sec.columnconfigure(1,weight=1)

        bf = tk.Frame(sec,bg="#0a1628")
        bf.grid(row=4,column=0,columnspan=2,pady=(12,4),sticky="ew")
        ttk.Button(bf,text="Create File",command=self._create).pack(side="left",padx=(0,6))
        ttk.Button(bf,text="Delete",style="Danger.TButton",
                   command=self._delete).pack(side="left",padx=6)
        ttk.Button(bf,text="Reset",style="Danger.TButton",
                   command=self._reset).pack(side="left",padx=6)

    def _build_table(self, p):
        sec = tk.Frame(p, bg="#0a1628", padx=16, pady=6)
        sec.pack(fill="both", expand=True)
        tk.Label(sec,text="Allocated Files",bg="#0a1628",
                 fg="#3a6080",font=("Consolas",9,"bold")).pack(anchor="w")

        cols=("Name","Size","Method","Blocks","Idx")
        self.tbl = ttk.Treeview(sec,columns=cols,show="headings",height=8)
        for col,w in zip(cols,[65,45,90,140,45]):
            self.tbl.heading(col,text=col)
            self.tbl.column(col,width=w,anchor="center")
        vsb=ttk.Scrollbar(sec,orient="vertical",command=self.tbl.yview)
        self.tbl.configure(yscrollcommand=vsb.set)
        self.tbl.pack(side="left",fill="both",expand=True,pady=6)
        vsb.pack(side="right",fill="y",pady=6)

        self.info = tk.Label(p,text="Free: 32/32",bg="#0a1628",
                              fg="#00d4aa",font=("Consolas",9))
        self.info.pack(padx=16,anchor="w",pady=(0,8))

    def _build_visual(self, p):
        hdr = tk.Frame(p, bg="#050d1a", padx=16, pady=12)
        hdr.pack(fill="x")
        tk.Label(hdr,text="Disk Block Map (32 blocks)",bg="#050d1a",
                 fg="#1e90ff",font=("Consolas",11,"bold")).pack(side="left")

        cw = tk.Frame(p, bg="#0a1628")
        cw.pack(fill="both", expand=True, padx=16, pady=(0,8))
        self.canvas = tk.Canvas(cw, bg="#0a1628", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)

        det = tk.Frame(p, bg="#0a1628", padx=16, pady=8)
        det.pack(fill="x")
        tk.Label(det,text="Block Detail",bg="#0a1628",
                 fg="#3a6080",font=("Consolas",9,"bold")).pack(anchor="w")
        self.detail = tk.Text(det,bg="#0a1628",fg="#e8f4fd",
                               font=("Consolas",9),height=4,
                               relief="flat",state="disabled",
                               highlightthickness=0)
        self.detail.pack(fill="x")
        self._draw()

    def _color(self, name):
        if name not in self._colors:
            self._colors[name]=BLOCK_COLORS[self._cidx%len(BLOCK_COLORS)]
            self._cidx+=1
        return self._colors[name]

    def _create(self):
        name=self.fa_name.get().strip()
        method=self.fa_method.get()
        if not name: messagebox.showerror("Error","File name empty"); return
        if name in self.mgr.files: messagebox.showerror("Error",f"'{name}' exists"); return
        try:
            size=int(self.fa_size.get())
            if size<=0: raise ValueError
        except ValueError:
            messagebox.showerror("Error","Size must be positive int"); return

        if method=="Contiguous": ok,msg=self.mgr.allocate_contiguous(name,size)
        elif method=="Linked":   ok,msg=self.mgr.allocate_linked(name,size)
        else:                    ok,msg=self.mgr.allocate_indexed(name,size)

        if not ok: messagebox.showwarning("Failed",msg); return
        e=self.mgr.files[name]
        self.tbl.insert("","end",values=(name,size,method,str(e.blocks),
                          e.index_block if e.index_block is not None else "—"))
        self._draw(); self._upd_info()
        self._show_detail(name,method,msg,e)
        m=re.match(r"^(.*?)(\d+)$",name)
        if m: self.fa_name.set(f"{m.group(1)}{int(m.group(2))+1}")

    def _delete(self):
        sel=self.tbl.selection()
        if not sel: messagebox.showinfo("Info","Select a file"); return
        for item in sel:
            name=str(self.tbl.item(item)["values"][0])
            self.mgr.delete_file(name); self.tbl.delete(item)
            self._colors.pop(name,None)
        self._draw(); self._upd_info()

    def _reset(self):
        self.mgr.reset(); self._colors.clear(); self._cidx=0
        for i in self.tbl.get_children(): self.tbl.delete(i)
        self._draw(); self._upd_info()

    def _upd_info(self):
        free=len(self.mgr.free_blocks())
        self.info.config(text=f"Free: {free}/{TOTAL_BLOCKS}   Used: {TOTAL_BLOCKS-free}/{TOTAL_BLOCKS}")

    def _show_detail(self, name, method, msg, e: FileEntry):
        txt=self.detail; txt.config(state="normal"); txt.delete("1.0","end")
        if method=="Contiguous":
            d=(f"Contiguous: '{name}'  blocks {e.blocks[0]}–{e.blocks[-1]}\n"
               f"Access: block[i] = start + i  (fast random access)\n{msg}")
        elif method=="Linked":
            chain=" → ".join(str(b) for b in e.blocks)+" → NULL"
            d=f"Linked: '{name}'  chain: {chain}\nEach block has pointer to next\n{msg}"
        else:
            d=(f"Indexed: '{name}'  index block={e.index_block}\n"
               f"Index contains: {e.blocks}\n{msg}")
        txt.insert("end",d); txt.config(state="disabled")

    def _draw(self):
        c=self.canvas; c.update_idletasks(); c.delete("all")
        W=c.winfo_width() or 580
        COLS=8; PAD=10; cell_w=(W-PAD*2)/COLS; cell_h=52
        rows=math.ceil(TOTAL_BLOCKS/COLS)
        c.config(height=rows*cell_h+PAD*2)
        for i in range(TOTAL_BLOCKS):
            r=i//COLS; col=i%COLS
            x1=PAD+col*cell_w; y1=PAD+r*cell_h
            x2=x1+cell_w-3;    y2=y1+cell_h-3
            owner=self.mgr.disk[i]
            if owner is None:
                fill="#0f2040"; fc="#3a6080"; lbl="free"
            else:
                base=owner.replace("_idx","")
                fill=self._color(base); fc="#050d1a"
                lbl=owner
            c.create_rectangle(x1,y1,x2,y2,fill=fill,outline="#1a3a5c",width=1)
            c.create_text((x1+x2)/2,y1+14,text=str(i),fill=fc,font=("Consolas",9,"bold"))
            c.create_text((x1+x2)/2,y1+32,text=lbl,fill=fc,font=("Consolas",7))


# ═══════════════════════════════════════════════════════════════
#  DISK SCHEDULING TAB
# ═══════════════════════════════════════════════════════════════

def disk_fcfs(r,h):
    o=list(r); t,p=0,h
    for x in o: t+=abs(x-p); p=x
    return o,t

def disk_sstf(r,h):
    rem=list(r); o,t,p=[],0,h
    while rem:
        n=min(rem,key=lambda x:abs(x-p))
        t+=abs(n-p); p=n; o.append(n); rem.remove(n)
    return o,t

def disk_scan(r,h,d="right"):
    L=sorted([x for x in r if x<h],reverse=True)
    R=sorted([x for x in r if x>=h])
    o,t,p=[],0,h
    for x in(R+L if d=="right" else L+R):
        t+=abs(x-p); p=x; o.append(x)
    return o,t

def disk_cscan(r,h):
    R=sorted([x for x in r if x>=h])
    L=sorted([x for x in r if x<h])
    o,t,p=[],0,h
    for x in R: t+=abs(x-p); p=x; o.append(x)
    if L:
        t+=p+L[0]; p=L[0]; o.append(L[0])
        for x in L[1:]: t+=abs(x-p); p=x; o.append(x)
    return o,t

DISK_ALGOS={
    "FCFS":         disk_fcfs,
    "SSTF":         disk_sstf,
    "SCAN (Right)": lambda r,h: disk_scan(r,h,"right"),
    "SCAN (Left)":  lambda r,h: disk_scan(r,h,"left"),
    "C-SCAN":       disk_cscan,
}

def draw_disk_chart(frame, head, order, algo, total):
    for w in frame.winfo_children(): w.destroy()
    full=[head]+order
    fig,ax=plt.subplots(figsize=(9,3.2))
    fig.patch.set_facecolor("#050d1a"); ax.set_facecolor("#0a1628")
    ax.plot(range(len(full)),full,color="#1e90ff",linewidth=2,zorder=2)
    ax.scatter(range(len(full)),full,color="#a78bfa",s=50,zorder=3)
    ax.scatter([0],[head],color="#fde68a",s=80,zorder=4,label=f"Head:{head}")
    for i,(xi,yi) in enumerate(zip(range(len(full)),full)):
        ax.annotate(str(yi),(xi,yi),textcoords="offset points",xytext=(0,8),
                    ha="center",fontsize=7,color="#e8f4fd",fontfamily="monospace")
    ax.set_xlabel("Service Order",color="#3a6080",fontsize=9)
    ax.set_ylabel("Track Number",color="#3a6080",fontsize=9)
    ax.set_title(f"{algo}  —  Total: {total} tracks",
                 color="#1e90ff",fontsize=10,pad=8,fontfamily="monospace")
    ax.tick_params(colors="#3a6080"); ax.spines[:].set_color("#0f2040")
    ax.legend(facecolor="#050d1a",edgecolor="#0f2040",labelcolor="#e8f4fd",fontsize=8)
    fig.tight_layout(pad=1.2)
    canvas=FigureCanvasTkAgg(fig,master=frame)
    canvas.draw(); canvas.get_tk_widget().pack(fill="both",expand=True)
    plt.close(fig)

class DiskSchedulingTab:
    def __init__(self, parent):
        self.requests: List[int]=[]
        outer=tk.Frame(parent,bg="#050d1a"); outer.pack(fill="both",expand=True)
        left=tk.Frame(outer,bg="#0a1628",width=370)
        left.pack(side="left",fill="y"); left.pack_propagate(False)
        right=tk.Frame(outer,bg="#050d1a")
        right.pack(side="left",fill="both",expand=True)
        self._build_input(left); self._build_list(left)
        self._build_table(left); self._build_chart(right)

    def _build_input(self,p):
        sec=tk.Frame(p,bg="#0a1628",padx=16,pady=14); sec.pack(fill="x")
        tk.Label(sec,text="DISK SCHEDULING",bg="#0a1628",
                 fg="#1e90ff",font=("Consolas",12,"bold")).grid(
                 row=0,column=0,columnspan=2,sticky="w",pady=(0,10))
        tk.Label(sec,text="Requests (comma-separated):",bg="#0a1628",
                 fg="#7ab3d4",font=("Consolas",9)).grid(row=1,column=0,columnspan=2,sticky="w")
        self.batch=tk.StringVar(value="98,183,37,122,14,124,65,67")
        ttk.Entry(sec,textvariable=self.batch,width=26).grid(row=2,column=0,sticky="ew",pady=(4,0))
        ttk.Button(sec,text="Load",command=self._load).grid(row=2,column=1,padx=(6,0),pady=(4,0))
        sep=tk.Frame(sec,bg="#0f2040",height=1)
        sep.grid(row=3,column=0,columnspan=2,sticky="ew",pady=10)
        tk.Label(sec,text="Add Single Track:",bg="#0a1628",
                 fg="#7ab3d4",font=("Consolas",9)).grid(row=4,column=0,sticky="w")
        self.single=tk.StringVar(value="50")
        ttk.Entry(sec,textvariable=self.single,width=14).grid(row=5,column=0,sticky="ew",pady=3)
        ttk.Button(sec,text="Add",command=self._add).grid(row=5,column=1,padx=(6,0))
        sep2=tk.Frame(sec,bg="#0f2040",height=1)
        sep2.grid(row=6,column=0,columnspan=2,sticky="ew",pady=10)
        tk.Label(sec,text="Head Position:",bg="#0a1628",
                 fg="#7ab3d4",font=("Consolas",9)).grid(row=7,column=0,sticky="w",pady=3)
        self.head=tk.StringVar(value="53")
        ttk.Entry(sec,textvariable=self.head,width=14).grid(row=8,column=0,sticky="ew",pady=3)
        tk.Label(sec,text="Algorithm:",bg="#0a1628",
                 fg="#7ab3d4",font=("Consolas",9)).grid(row=9,column=0,sticky="w",pady=3)
        self.algo=tk.StringVar(value="FCFS")
        ttk.Combobox(sec,textvariable=self.algo,width=18,
                     values=list(DISK_ALGOS.keys()),state="readonly").grid(
                     row=10,column=0,columnspan=2,sticky="ew",pady=3)
        sec.columnconfigure(0,weight=1)
        bf=tk.Frame(sec,bg="#0a1628")
        bf.grid(row=11,column=0,columnspan=2,pady=(12,4),sticky="ew")
        ttk.Button(bf,text="Run",command=self._run).pack(side="left",padx=(0,6))
        ttk.Button(bf,text="Clear",style="Danger.TButton",command=self._clear).pack(side="left")

    def _build_list(self,p):
        sec=tk.Frame(p,bg="#0a1628",padx=16,pady=6); sec.pack(fill="x")
        tk.Label(sec,text="Request Queue",bg="#0a1628",
                 fg="#3a6080",font=("Consolas",9,"bold")).pack(anchor="w")
        self.lb=tk.Listbox(sec,bg="#0a1628",fg="#e8f4fd",
                            selectbackground="#1e90ff",selectforeground="#050d1a",
                            font=("Consolas",10),height=4,relief="flat",
                            highlightthickness=0,activestyle="none")
        vsb=ttk.Scrollbar(sec,orient="vertical",command=self.lb.yview)
        self.lb.configure(yscrollcommand=vsb.set)
        self.lb.pack(side="left",fill="x",expand=True,pady=4)
        vsb.pack(side="right",fill="y",pady=4)
        ttk.Button(sec,text="Remove",style="Danger.TButton",
                   command=self._remove).pack(pady=(4,0),anchor="w")

    def _build_table(self,p):
        sec=tk.Frame(p,bg="#0a1628",padx=16,pady=6); sec.pack(fill="both",expand=True)
        hdr=tk.Frame(sec,bg="#0a1628"); hdr.pack(fill="x")
        tk.Label(hdr,text="Service Order",bg="#0a1628",
                 fg="#3a6080",font=("Consolas",9,"bold")).pack(side="left")
        self.mvlbl=tk.Label(hdr,text="",bg="#0a1628",fg="#00d4aa",font=("Consolas",9))
        self.mvlbl.pack(side="right")
        cols=("Step","From","To","Move")
        self.otbl=ttk.Treeview(sec,columns=cols,show="headings",height=7)
        for col,w in zip(cols,[40,65,65,75]):
            self.otbl.heading(col,text=col); self.otbl.column(col,width=w,anchor="center")
        vsb=ttk.Scrollbar(sec,orient="vertical",command=self.otbl.yview)
        self.otbl.configure(yscrollcommand=vsb.set)
        self.otbl.pack(side="left",fill="both",expand=True,pady=4)
        vsb.pack(side="right",fill="y",pady=4)

    def _build_chart(self,p):
        hdr=tk.Frame(p,bg="#050d1a",padx=16,pady=12); hdr.pack(fill="x")
        tk.Label(hdr,text="Head Movement Chart",bg="#050d1a",
                 fg="#1e90ff",font=("Consolas",11,"bold")).pack(side="left")
        self.chart=tk.Frame(p,bg="#0a1628")
        self.chart.pack(fill="both",expand=True,padx=16,pady=(0,16))

    def _load(self):
        try:
            tracks=[int(x.strip()) for x in self.batch.get().split(",") if x.strip()]
            if any(t<0 for t in tracks): raise ValueError
        except ValueError:
            messagebox.showerror("Error","Non-negative integers only"); return
        self.requests.clear(); self.lb.delete(0,"end")
        for t in tracks: self.requests.append(t); self.lb.insert("end",f"  Track {t:>4}")

    def _add(self):
        try:
            t=int(self.single.get())
            if t<0: raise ValueError
        except ValueError:
            messagebox.showerror("Error","Non-negative integer required"); return
        self.requests.append(t); self.lb.insert("end",f"  Track {t:>4}")

    def _remove(self):
        for i in reversed(self.lb.curselection()):
            self.lb.delete(i); self.requests.pop(i)

    def _clear(self):
        self.requests.clear(); self.lb.delete(0,"end")
        for i in self.otbl.get_children(): self.otbl.delete(i)
        self.mvlbl.config(text="")
        for w in self.chart.winfo_children(): w.destroy()

    def _run(self):
        if not self.requests:
            messagebox.showwarning("Empty","Add requests first"); return
        try:
            h=int(self.head.get())
            if h<0: raise ValueError
        except ValueError:
            messagebox.showerror("Error","Head must be non-negative"); return
        algo=self.algo.get()
        order,total=DISK_ALGOS[algo](list(self.requests),h)
        for i in self.otbl.get_children(): self.otbl.delete(i)
        path=[h]+order
        for i in range(len(order)):
            self.otbl.insert("","end",values=(i+1,path[i],path[i+1],abs(path[i+1]-path[i])))
        self.mvlbl.config(text=f"Total: {total} tracks")
        draw_disk_chart(self.chart,h,order,algo,total)


# ═══════════════════════════════════════════════════════════════
#  MAIN — 3 sub-tabs
# ═══════════════════════════════════════════════════════════════

class FileManagementApp:
    def __init__(self, parent):
        nb=ttk.Notebook(parent); nb.pack(fill="both",expand=True)

        f1=ttk.Frame(nb); nb.add(f1,text="  🖥  File System Shell  ")
        FileSystemTab(f1)

        f2=ttk.Frame(nb); nb.add(f2,text="  📁  File Allocation  ")
        FileAllocationTab(f2)

        f3=ttk.Frame(nb); nb.add(f3,text="  💿  Disk Scheduling  ")
        DiskSchedulingTab(f3)