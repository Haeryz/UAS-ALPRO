#!/usr/bin/env python3
import os
import sys
import math
import random
import re
import heapq
import time
import textwrap
from collections import deque

def enable_virtual_terminal():
    if os.name != "nt":
        return True
    try:
        import ctypes
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.GetStdHandle(-11)
        mode = ctypes.c_uint()
        if kernel32.GetConsoleMode(handle, ctypes.byref(mode)) == 0:
            return False
        mode = ctypes.c_uint(mode.value | 0x0004)
        if kernel32.SetConsoleMode(handle, mode) == 0:
            return False
        return True
    except Exception:
        return False

USE_COLOR = sys.stdout.isatty() and enable_virtual_terminal()
USE_ANSI = USE_COLOR
ANIMATIONS = USE_ANSI
BOX_WIDTH = 64

class Style:
    RESET = "\033[0m"
    BOLD = "\033[1m"
    DIM = "\033[2m"
    CYAN = "\033[36m"
    GREEN = "\033[32m"
    YELLOW = "\033[33m"
    RED = "\033[31m"
    MAGENTA = "\033[35m"
    BLUE = "\033[34m"

def stylize(text, *codes):
    if not USE_COLOR:
        return text
    return "".join(codes) + text + Style.RESET

def flush():
    sys.stdout.flush()

def sleep(seconds):
    if ANIMATIONS:
        time.sleep(seconds)

def clear_screen():
    if USE_ANSI:
        print("\033[2J\033[H", end="")
        flush()
    else:
        os.system("cls" if os.name == "nt" else "clear")

def hide_cursor():
    if USE_ANSI:
        print("\033[?25l", end="")
        flush()

def show_cursor():
    if USE_ANSI:
        print("\033[?25h", end="")
        flush()

def typewriter(text, delay=0.01, newline=True):
    if not ANIMATIONS:
        if newline:
            print(text)
        else:
            print(text, end="")
        return
    for ch in text:
        print(ch, end="", flush=True)
        sleep(delay)
    if newline:
        print("")

def header(title, subtitle=None):
    print(stylize("=" * 64, Style.DIM))
    print(stylize(title, Style.BOLD, Style.CYAN))
    if subtitle:
        print(stylize(subtitle, Style.DIM))
    print(stylize("=" * 64, Style.DIM))

def wrap_text(text, width):
    lines = textwrap.wrap(text, width=width)
    return lines if lines else [""]

def draw_box(title, lines, width=BOX_WIDTH):
    content_width = max([len(line) for line in lines] + [0])
    title_width = len(title) + 2 if title else 0
    width = max(width, content_width + 4, title_width + 2, 20)
    border = "+" + "-" * (width - 2) + "+"
    print(border)
    if title:
        print("|" + f" {title} ".center(width - 2) + "|")
        print(border)
    for line in lines:
        print("| " + line.ljust(width - 4) + " |")
    print(border)

def progress_bar(label, current, total, width=24):
    total = max(total, 1)
    filled = int(width * current / total)
    bar = "#" * filled + "-" * (width - filled)
    return f"{label} [{bar}] {current}/{total}"

def animate_progress(label, steps=24, delay=0.02):
    if not ANIMATIONS:
        print(progress_bar(label, steps, steps))
        return
    hide_cursor()
    try:
        for idx in range(steps + 1):
            line = progress_bar(label, idx, steps)
            print("\r" + line, end="", flush=True)
            sleep(delay)
        print("")
    finally:
        show_cursor()

def prompt_step(msg="Enter=next, q=quit> "):
    try:
        value = input(msg).strip().lower()
    except EOFError:
        return False
    return value != "q"

def splash():
    if not ANIMATIONS:
        return
    art = [
        "   ___   _      ____  ____   ____  ",
        "  / _ \\ | |    |  _ \\|  _ \\ |  _ \\ ",
        " | |_| || |    | |_) | |_) || |_) |",
        " |  _  || |___ |  __/|  __/ |  _ < ",
        " |_| |_||_____||_|   |_|    |_| \\_\\",
    ]
    try:
        clear_screen()
        hide_cursor()
        for line in art:
            typewriter(line, delay=0.002)
        print("")
        animate_progress("Booting modules", steps=28, delay=0.015)
        sleep(0.1)
    finally:
        show_cursor()

def pause(msg="Press Enter to continue..."):
    try:
        input(msg)
    except EOFError:
        return

def prompt_menu(prompt, options):
    valid = {key for key, _ in options}
    while True:
        try:
            choice = input(prompt).strip()
        except EOFError:
            print("")
            raise SystemExit(0)
        if choice in valid:
            return choice
        print(stylize("Invalid choice. Try again.", Style.RED))

def prompt_text(prompt, allow_blank=False):
    while True:
        try:
            value = input(prompt)
        except EOFError:
            print("")
            raise SystemExit(0)
        value = value.strip()
        if value or allow_blank:
            return value
        print(stylize("Please enter a value.", Style.YELLOW))

def prompt_yes_no(prompt, default=False):
    suffix = " [Y/n]: " if default else " [y/N]: "
    while True:
        try:
            value = input(prompt + suffix).strip().lower()
        except EOFError:
            print("")
            raise SystemExit(0)
        if not value:
            return default
        if value in ("y", "yes"):
            return True
        if value in ("n", "no"):
            return False
        print(stylize("Please type y or n.", Style.YELLOW))

def prompt_int(prompt, default=None, min_value=None, max_value=None):
    while True:
        raw = prompt_text(prompt, allow_blank=default is not None)
        if raw.lower() in ("back", "b", "0"):
            return None
        if raw == "" and default is not None:
            value = default
        else:
            try:
                value = int(raw)
            except ValueError:
                print(stylize("Please enter a whole number.", Style.YELLOW))
                continue
        if min_value is not None and value < min_value:
            print(stylize(f"Minimum is {min_value}.", Style.YELLOW))
            continue
        if max_value is not None and value > max_value:
            print(stylize(f"Maximum is {max_value}.", Style.YELLOW))
            continue
        return value

def format_number(value):
    if value == math.inf:
        return "inf"
    if float(value).is_integer():
        return str(int(value))
    return f"{value:.3f}".rstrip("0").rstrip(".")

def format_list(values):
    return " ".join(str(v) for v in values) if values else "(empty)"

def parse_int_values(text):
    text = text.strip()
    if not text:
        return None
    lower = text.lower()
    if lower.startswith("rand"):
        parts = lower.split()
        if len(parts) not in (2, 4):
            return None
        try:
            count = int(parts[1])
            low = 1
            high = 100
            if len(parts) == 4:
                low = int(parts[2])
                high = int(parts[3])
        except ValueError:
            return None
        if count <= 0:
            return None
        if low > high:
            low, high = high, low
        return [random.randint(low, high) for _ in range(count)]
    tokens = re.split(r"[,\s]+", text)
    values = []
    for token in tokens:
        if not token:
            continue
        try:
            values.append(int(token))
        except ValueError:
            return None
    return values

def parse_name_list(text):
    tokens = re.split(r"[,\s]+", text.strip())
    return [token for token in tokens if token]

def parse_weight(text):
    try:
        value = float(text)
    except ValueError:
        return None
    if value < 0:
        return None
    return value

class BSTNode:
    __slots__ = ("value", "left", "right")

    def __init__(self, value):
        self.value = value
        self.left = None
        self.right = None

class BinarySearchTree:
    def __init__(self):
        self.root = None

    def clear(self):
        self.root = None

    def insert(self, value):
        if self.root is None:
            self.root = BSTNode(value)
            return True
        current = self.root
        while True:
            if value == current.value:
                return False
            if value < current.value:
                if current.left is None:
                    current.left = BSTNode(value)
                    return True
                current = current.left
            else:
                if current.right is None:
                    current.right = BSTNode(value)
                    return True
                current = current.right

    def insert_many(self, values):
        inserted = 0
        skipped = 0
        for value in values:
            if self.insert(value):
                inserted += 1
            else:
                skipped += 1
        return inserted, skipped

    def contains(self, value):
        current = self.root
        while current:
            if value == current.value:
                return True
            if value < current.value:
                current = current.left
            else:
                current = current.right
        return False

    def delete(self, value):
        self.root, deleted = self._delete_rec(self.root, value)
        return deleted

    def _delete_rec(self, node, value):
        if node is None:
            return None, False
        if value < node.value:
            node.left, deleted = self._delete_rec(node.left, value)
            return node, deleted
        if value > node.value:
            node.right, deleted = self._delete_rec(node.right, value)
            return node, deleted
        if node.left is None:
            return node.right, True
        if node.right is None:
            return node.left, True
        successor = node.right
        while successor.left:
            successor = successor.left
        node.value = successor.value
        node.right, _ = self._delete_rec(node.right, successor.value)
        return node, True

    def inorder(self):
        result = []
        def walk(node):
            if not node:
                return
            walk(node.left)
            result.append(node.value)
            walk(node.right)
        walk(self.root)
        return result

    def preorder(self):
        result = []
        def walk(node):
            if not node:
                return
            result.append(node.value)
            walk(node.left)
            walk(node.right)
        walk(self.root)
        return result

    def postorder(self):
        result = []
        def walk(node):
            if not node:
                return
            walk(node.left)
            walk(node.right)
            result.append(node.value)
        walk(self.root)
        return result

    def levelorder(self):
        if not self.root:
            return []
        result = []
        queue = deque([self.root])
        while queue:
            node = queue.popleft()
            result.append(node.value)
            if node.left:
                queue.append(node.left)
            if node.right:
                queue.append(node.right)
        return result

    def size(self):
        def count(node):
            if not node:
                return 0
            return 1 + count(node.left) + count(node.right)
        return count(self.root)

    def height(self):
        def h(node):
            if not node:
                return 0
            return 1 + max(h(node.left), h(node.right))
        return h(self.root)

    def min_value(self):
        current = self.root
        if not current:
            return None
        while current.left:
            current = current.left
        return current.value

    def max_value(self):
        current = self.root
        if not current:
            return None
        while current.right:
            current = current.right
        return current.value

def format_node_value(value, focus=None, highlight=None):
    text = str(value)
    if focus is not None and value == focus:
        return stylize(f"[{text}]", Style.YELLOW, Style.BOLD) if USE_COLOR else f"[{text}]"
    if highlight and value in highlight:
        return stylize(text, Style.GREEN) if USE_COLOR else text
    return text

def render_tree(node, prefix="", is_left=True, highlight=None, focus=None):
    if node is None:
        return []
    lines = []
    if node.right:
        lines.extend(render_tree(node.right, prefix + ("|   " if is_left else "    "), False, highlight, focus))
    node_text = format_node_value(node.value, focus=focus, highlight=highlight)
    lines.append(prefix + ("|-- " if is_left else "\\-- ") + node_text)
    if node.left:
        lines.extend(render_tree(node.left, prefix + ("    " if is_left else "|   "), True, highlight, focus))
    return lines

class Graph:
    def __init__(self, directed=False):
        self.directed = directed
        self.adj = {}

    def clear(self):
        self.adj = {}

    def add_node(self, node):
        if node not in self.adj:
            self.adj[node] = []

    def _add_edge_one(self, u, v, w):
        for idx, (nbr, _) in enumerate(self.adj[u]):
            if nbr == v:
                self.adj[u][idx] = (v, w)
                return
        self.adj[u].append((v, w))

    def add_edge(self, u, v, w):
        self.add_node(u)
        self.add_node(v)
        self._add_edge_one(u, v, w)
        if not self.directed:
            self._add_edge_one(v, u, w)

    def edge_count(self):
        total = sum(len(nbrs) for nbrs in self.adj.values())
        return total if self.directed else total // 2

    def describe(self):
        if not self.adj:
            return "Graph is empty."
        lines = []
        for node in sorted(self.adj.keys(), key=str):
            neighbors = sorted(self.adj[node], key=lambda x: str(x[0]))
            if neighbors:
                items = ", ".join(f"{nbr}({format_number(w)})" for nbr, w in neighbors)
            else:
                items = "-"
            lines.append(f"{node}: {items}")
        return "\n".join(lines)

    def dijkstra(self, start, log=None):
        if start not in self.adj:
            raise ValueError("Start node not in graph.")
        dist = {node: math.inf for node in self.adj}
        prev = {node: None for node in self.adj}
        dist[start] = 0.0
        heap = [(0.0, start)]
        while heap:
            current_dist, node = heapq.heappop(heap)
            if current_dist != dist[node]:
                continue
            if log:
                log(f"Visit {node} (dist {format_number(current_dist)})")
            for neighbor, weight in self.adj[node]:
                cand = current_dist + weight
                if cand < dist[neighbor]:
                    dist[neighbor] = cand
                    prev[neighbor] = node
                    heapq.heappush(heap, (cand, neighbor))
                    if log:
                        log(f"  Relax {node}->{neighbor} weight {format_number(weight)} new dist {format_number(cand)}")
        return dist, prev

def reconstruct_path(prev, start, end):
    path = []
    current = end
    while current is not None:
        path.append(current)
        if current == start:
            break
        current = prev.get(current)
    if not path or path[-1] != start:
        return []
    path.reverse()
    return path

def dijkstra_trace(graph, start):
    if start not in graph.adj:
        raise ValueError("Start node not in graph.")
    dist = {node: math.inf for node in graph.adj}
    prev = {node: None for node in graph.adj}
    dist[start] = 0.0
    heap = [(0.0, start)]
    visited = set()
    trace = []
    while heap:
        current_dist, node = heapq.heappop(heap)
        if current_dist != dist[node]:
            continue
        visited.add(node)
        trace.append({
            "type": "visit",
            "node": node,
            "dist": current_dist,
            "visited": set(visited),
            "distances": dist.copy(),
            "prev": prev.copy(),
        })
        for neighbor, weight in graph.adj[node]:
            cand = current_dist + weight
            if cand < dist[neighbor]:
                dist[neighbor] = cand
                prev[neighbor] = node
                heapq.heappush(heap, (cand, neighbor))
                trace.append({
                    "type": "relax",
                    "edge": (node, neighbor),
                    "weight": weight,
                    "new_dist": cand,
                    "visited": set(visited),
                    "distances": dist.copy(),
                    "prev": prev.copy(),
                })
    return dist, prev, trace

def bst_summary(tree):
    if tree.root is None:
        return "Tree is empty."
    return (
        f"Root: {tree.root.value} | Size: {tree.size()} | Height: {tree.height()} "
        f"| Min: {tree.min_value()} | Max: {tree.max_value()}"
    )

def bst_animate_walk(tree, value, mode="search"):
    if not ANIMATIONS or tree.root is None:
        return None
    current = tree.root
    path = []
    while current:
        path.append(current.value)
        clear_screen()
        header(f"BST {mode.title()} Trace", f"Target: {value}")
        lines = render_tree(tree.root, highlight=set(path[:-1]), focus=path[-1])
        if not lines:
            print("(empty)")
        else:
            for line in lines:
                print(line)
        if value == current.value:
            print(stylize("Match found.", Style.GREEN))
            sleep(0.2)
            return True
        direction = "left" if value < current.value else "right"
        print(stylize(f"Compare {value} with {current.value}: go {direction}.", Style.DIM))
        sleep(0.4)
        current = current.left if value < current.value else current.right
    sleep(0.2)
    return False

def bst_animate_insert(tree, value):
    if not ANIMATIONS:
        return tree.insert(value)
    if tree.root is None:
        tree.root = BSTNode(value)
        clear_screen()
        header("BST Insert Trace", f"Inserted {value}")
        for line in render_tree(tree.root, focus=value):
            print(line)
        sleep(0.3)
        return True
    current = tree.root
    parent = None
    path = []
    while current:
        path.append(current.value)
        clear_screen()
        header("BST Insert Trace", f"Insert {value}")
        for line in render_tree(tree.root, highlight=set(path[:-1]), focus=path[-1]):
            print(line)
        if value == current.value:
            print(stylize("Duplicate found. Insert skipped.", Style.YELLOW))
            sleep(0.4)
            return False
        direction = "left" if value < current.value else "right"
        print(stylize(f"Compare {value} with {current.value}: go {direction}.", Style.DIM))
        sleep(0.4)
        parent = current
        current = current.left if value < current.value else current.right
    if value < parent.value:
        parent.left = BSTNode(value)
    else:
        parent.right = BSTNode(value)
    clear_screen()
    header("BST Insert Trace", f"Inserted {value}")
    for line in render_tree(tree.root, highlight=set(path), focus=value):
        print(line)
    sleep(0.4)
    return True

def bst_insert_with_progress(tree, values):
    inserted = 0
    skipped = 0
    total = len(values)
    delay = 0.02 if total <= 30 else 0.005
    hide_cursor()
    try:
        for idx, value in enumerate(values, start=1):
            if tree.insert(value):
                inserted += 1
            else:
                skipped += 1
            line = progress_bar("Inserting", idx, total, width=24)
            print("\r" + line, end="", flush=True)
            sleep(delay)
        print("")
    finally:
        show_cursor()
    return inserted, skipped

def bst_insert(tree):
    print("Enter integers separated by spaces or commas.")
    print("Tip: use 'rand N [min max]' for random values.")
    while True:
        raw = prompt_text("values> ")
        if raw.lower() in ("back", "b", "0"):
            return
        values = parse_int_values(raw)
        if values is None or len(values) == 0:
            print(stylize("Invalid input. Example: 7 3 9 or rand 5 1 50", Style.RED))
            continue
        if len(values) == 1 and ANIMATIONS:
            inserted = 1 if bst_animate_insert(tree, values[0]) else 0
            skipped = 0 if inserted else 1
        elif ANIMATIONS and len(values) > 1:
            inserted, skipped = bst_insert_with_progress(tree, values)
        else:
            inserted, skipped = tree.insert_many(values)
        print(stylize(f"Inserted: {inserted}. Skipped duplicates: {skipped}.", Style.GREEN))
        pause()
        return

def bst_delete(tree):
    raw = prompt_text("Delete value (int)> ")
    if raw.lower() in ("back", "b", "0"):
        return
    try:
        value = int(raw)
    except ValueError:
        print(stylize("Not a valid integer.", Style.RED))
        pause()
        return
    if ANIMATIONS and tree.root is not None:
        bst_animate_walk(tree, value, mode="delete")
    deleted = tree.delete(value)
    if deleted:
        print(stylize(f"Deleted {value}.", Style.GREEN))
    else:
        print(stylize(f"Value {value} not found.", Style.YELLOW))
    pause()

def bst_search(tree):
    raw = prompt_text("Search value (int)> ")
    if raw.lower() in ("back", "b", "0"):
        return
    try:
        value = int(raw)
    except ValueError:
        print(stylize("Not a valid integer.", Style.RED))
        pause()
        return
    animated = bst_animate_walk(tree, value, mode="search")
    found = animated if animated is not None else tree.contains(value)
    if found:
        print(stylize(f"Found {value}.", Style.GREEN))
    else:
        print(stylize(f"Value {value} not found.", Style.YELLOW))
    pause()

def bst_traversals(tree):
    print("Inorder  : " + format_list(tree.inorder()))
    print("Preorder : " + format_list(tree.preorder()))
    print("Postorder: " + format_list(tree.postorder()))
    print("Levelorder: " + format_list(tree.levelorder()))
    pause()

def bst_show_tree(tree):
    lines = render_tree(tree.root)
    if not lines:
        print("(empty)")
    else:
        print("Sideways view (root in the middle):")
        for line in lines:
            print(line)
    pause()

def bst_stats(tree):
    if tree.root is None:
        print("Tree is empty.")
    else:
        print(f"Size  : {tree.size()}")
        print(f"Height: {tree.height()} (nodes)")
        print(f"Min   : {tree.min_value()}")
        print(f"Max   : {tree.max_value()}")
        print(f"Root  : {tree.root.value}")
    pause()

def build_sample_bst():
    values = [50, 30, 70, 20, 40, 60, 80, 65, 85]
    tree = BinarySearchTree()
    tree.insert_many(values)
    return tree, values

def bst_loop():
    tree = BinarySearchTree()
    while True:
        clear_screen()
        header("BST Playground", "Binary Search Tree interactive lab")
        summary_lines = wrap_text(bst_summary(tree), BOX_WIDTH - 4)
        draw_box("Status", summary_lines)
        print("")
        options = [
            ("1", "Insert value(s)"),
            ("2", "Delete value"),
            ("3", "Search value"),
            ("4", "Show traversals"),
            ("5", "Show tree (sideways)"),
            ("6", "Show stats"),
            ("7", "Clear tree"),
            ("8", "Load sample tree"),
            ("0", "Back"),
        ]
        menu_lines = [f"{key}) {label}" for key, label in options]
        draw_box("Menu", menu_lines)
        choice = prompt_menu("Select> ", options)
        if choice == "1":
            bst_insert(tree)
        elif choice == "2":
            bst_delete(tree)
        elif choice == "3":
            bst_search(tree)
        elif choice == "4":
            bst_traversals(tree)
        elif choice == "5":
            bst_show_tree(tree)
        elif choice == "6":
            bst_stats(tree)
        elif choice == "7":
            tree.clear()
            print(stylize("Tree cleared.", Style.GREEN))
            pause()
        elif choice == "8":
            if ANIMATIONS:
                animate_progress("Loading sample tree", steps=18)
            tree, values = build_sample_bst()
            print(stylize("Loaded sample tree.", Style.GREEN))
            print("Insert order: " + format_list(values))
            pause()
        elif choice == "0":
            return

def graph_summary(graph):
    if not graph.adj:
        return "Graph is empty."
    return f"Nodes: {len(graph.adj)} | Edges: {graph.edge_count()} | Directed: {graph.directed}"

def graph_add_nodes(graph):
    raw = prompt_text("Node names (space/comma separated)> ")
    if raw.lower() in ("back", "b", "0"):
        return
    names = parse_name_list(raw)
    if not names:
        print("No nodes found.")
        pause()
        return
    before = len(graph.adj)
    for name in names:
        graph.add_node(name)
    added = len(graph.adj) - before
    print(stylize(f"Added {added} new node(s).", Style.GREEN))
    pause()

def graph_add_edge(graph):
    u = prompt_text("From node> ")
    if u.lower() in ("back", "b", "0"):
        return
    v = prompt_text("To node> ")
    if v.lower() in ("back", "b", "0"):
        return
    w_raw = prompt_text("Weight (>=0)> ")
    weight = parse_weight(w_raw)
    if weight is None:
        print(stylize("Invalid weight. Use a non-negative number.", Style.RED))
        pause()
        return
    graph.add_edge(u, v, weight)
    print(stylize("Edge added or updated.", Style.GREEN))
    pause()

def graph_add_edges_bulk(graph):
    print("Enter edges one per line: <from> <to> <weight>")
    print("Blank line to finish.")
    count = 0
    while True:
        line = prompt_text("edge> ", allow_blank=True)
        if not line:
            break
        parts = line.split()
        if len(parts) != 3:
            print("Format: <from> <to> <weight>")
            continue
        u, v, w_raw = parts
        weight = parse_weight(w_raw)
        if weight is None:
            print("Weight must be a non-negative number.")
            continue
        graph.add_edge(u, v, weight)
        count += 1
    print(stylize(f"Added or updated {count} edge(s).", Style.GREEN))
    pause()

def graph_show(graph):
    print(graph.describe())
    pause()

def format_dist_table(dist, visited=None, focus=None):
    lines = []
    visited = visited or set()
    for node in sorted(dist.keys(), key=str):
        marker = ">" if focus == node else " "
        visit_mark = "v" if node in visited else " "
        value = format_number(dist[node])
        lines.append(f"{marker}{visit_mark} {str(node):<8} {value}")
    return lines

def print_trace_log(trace):
    for event in trace:
        if event["type"] == "visit":
            node = event["node"]
            dist = format_number(event["dist"])
            print(stylize(f"Visit {node} (dist {dist})", Style.DIM))
        else:
            u, v = event["edge"]
            weight = format_number(event["weight"])
            new_dist = format_number(event["new_dist"])
            print(stylize(f"  Relax {u}->{v} weight {weight} new dist {new_dist}", Style.DIM))

def show_dijkstra_trace(graph, start, trace, step_mode):
    if not trace:
        return
    total = len(trace)
    for idx, event in enumerate(trace, start=1):
        clear_screen()
        header("Dijkstra Trace", f"Start: {start} | Step {idx}/{total}")
        if event["type"] == "visit":
            msg = f"Visit {event['node']} (dist {format_number(event['dist'])})"
            focus = event["node"]
            color = Style.GREEN
        else:
            u, v = event["edge"]
            msg = f"Relax {u}->{v} weight {format_number(event['weight'])} new dist {format_number(event['new_dist'])}"
            focus = v
            color = Style.YELLOW
        print(stylize(msg, color))
        print("")
        dist_lines = format_dist_table(event["distances"], event["visited"], focus=focus)
        draw_box("Distances (marker: > focus, v visited)", dist_lines, width=42)
        visited_list = sorted(event["visited"], key=str)
        print("")
        print("Visited: " + (" ".join(visited_list) if visited_list else "(none)"))
        if step_mode:
            if not prompt_step():
                break
        else:
            sleep(0.35)

def graph_run_dijkstra(graph):
    if not graph.adj:
        print("Graph is empty.")
        pause()
        return
    start = prompt_text("Start node> ")
    if start not in graph.adj:
        print(stylize(f"Node '{start}' not found.", Style.YELLOW))
        pause()
        return
    end = prompt_text("End node (blank for all)> ", allow_blank=True)
    if end and end not in graph.adj:
        print(stylize(f"Node '{end}' not found.", Style.YELLOW))
        pause()
        return
    verbose = prompt_yes_no("Show step-by-step relaxations?", default=False)
    step_mode = False
    if verbose and ANIMATIONS:
        step_mode = prompt_yes_no("Step mode (press Enter for each step)?", default=True)
    if verbose:
        dist, prev, trace = dijkstra_trace(graph, start)
        if ANIMATIONS:
            show_dijkstra_trace(graph, start, trace, step_mode)
            clear_screen()
            header("Dijkstra Result", f"Start: {start}")
        else:
            print_trace_log(trace)
    else:
        dist, prev = graph.dijkstra(start)
    if end:
        path = reconstruct_path(prev, start, end)
        if not path:
            print(stylize(f"No path from {start} to {end}.", Style.YELLOW))
        else:
            print(stylize("Shortest path:", Style.GREEN))
            print(" " + " -> ".join(path))
            print(" Distance: " + format_number(dist[end]))
    else:
        print(stylize("Distances:", Style.GREEN))
        for node in sorted(dist.keys(), key=str):
            print(f" {node}: {format_number(dist[node])}")
    pause()

def build_sample_graph():
    graph = Graph(directed=False)
    edges = [
        ("A", "B", 4),
        ("A", "C", 2),
        ("B", "C", 5),
        ("B", "D", 10),
        ("C", "E", 3),
        ("E", "D", 4),
        ("D", "F", 11),
        ("E", "F", 5),
    ]
    for u, v, w in edges:
        graph.add_edge(u, v, w)
    return graph, edges

def generate_node_names(count):
    names = []
    for idx in range(count):
        if idx < 26:
            names.append(chr(ord("A") + idx))
        else:
            names.append(f"N{idx + 1}")
    return names

def print_edges_list(edges, directed, limit=14):
    if not edges:
        print("Edges: (none)")
        return
    arrow = "->" if directed else "--"
    for u, v, w in edges[:limit]:
        print(f" {u} {arrow} {v} ({format_number(w)})")
    if len(edges) > limit:
        print(f" ...and {len(edges) - limit} more edges.")

def build_random_graph(directed, node_count, edge_count, weight_min, weight_max):
    nodes = generate_node_names(node_count)
    graph = Graph(directed=directed)
    for node in nodes:
        graph.add_node(node)
    edges = []
    used = set()
    def add_edge(u, v):
        if u == v:
            return False
        key = (u, v) if directed else tuple(sorted((u, v)))
        if key in used:
            return False
        used.add(key)
        weight = random.randint(weight_min, weight_max)
        edges.append((u, v, weight))
        graph.add_edge(u, v, weight)
        return True
    if edge_count >= node_count - 1:
        for idx in range(node_count - 1):
            add_edge(nodes[idx], nodes[idx + 1])
    if directed:
        candidates = [(u, v) for u in nodes for v in nodes if u != v and (u, v) not in used]
    else:
        candidates = []
        for i in range(node_count):
            for j in range(i + 1, node_count):
                key = tuple(sorted((nodes[i], nodes[j])))
                if key not in used:
                    candidates.append((nodes[i], nodes[j]))
    random.shuffle(candidates)
    remaining = max(0, edge_count - len(edges))
    for u, v in candidates[:remaining]:
        add_edge(u, v)
    return graph, edges

def build_instant_graph(directed, node_count, density):
    nodes = generate_node_names(node_count)
    graph = Graph(directed=directed)
    for node in nodes:
        graph.add_node(node)
    edges = []
    used = set()
    def add_edge(u, v, weight):
        if u == v:
            return False
        key = (u, v) if directed else tuple(sorted((u, v)))
        if key in used:
            return False
        used.add(key)
        edges.append((u, v, weight))
        graph.add_edge(u, v, weight)
        return True
    for idx in range(node_count - 1):
        add_edge(nodes[idx], nodes[idx + 1], 1 + (idx % 9))
    if density >= 2:
        for idx in range(node_count - 2):
            add_edge(nodes[idx], nodes[idx + 2], 2 + (idx % 8))
    if density >= 3:
        hub = nodes[node_count // 2]
        for idx, node in enumerate(nodes):
            if node == hub:
                continue
            if idx % 2 == 0:
                add_edge(hub, node, 3 + (idx % 6))
    return graph, edges

def graph_random_fill(current_graph):
    directed = prompt_yes_no(
        f"Directed graph? (current: {'yes' if current_graph.directed else 'no'})",
        default=current_graph.directed,
    )
    node_count = prompt_int("Number of nodes [default 6]> ", default=6, min_value=2)
    if node_count is None:
        return current_graph
    max_edges = node_count * (node_count - 1) if directed else node_count * (node_count - 1) // 2
    default_edges = min(max_edges, max(node_count, 3))
    edge_count = prompt_int(
        f"Number of edges (max {max_edges}) [default {default_edges}]> ",
        default=default_edges,
        min_value=1,
        max_value=max_edges,
    )
    if edge_count is None:
        return current_graph
    weight_min = prompt_int("Min weight [default 1]> ", default=1, min_value=0)
    if weight_min is None:
        return current_graph
    weight_max = prompt_int("Max weight [default 9]> ", default=9, min_value=0)
    if weight_max is None:
        return current_graph
    if weight_min > weight_max:
        weight_min, weight_max = weight_max, weight_min
    if ANIMATIONS:
        animate_progress("Generating graph", steps=20)
    graph, edges = build_random_graph(directed, node_count, edge_count, weight_min, weight_max)
    print(stylize("Random graph created.", Style.GREEN))
    print(f"Nodes: {len(graph.adj)} | Edges: {graph.edge_count()} | Directed: {graph.directed}")
    print_edges_list(edges, graph.directed)
    pause()
    return graph

def graph_instant_fill(current_graph):
    directed = prompt_yes_no(
        f"Directed graph? (current: {'yes' if current_graph.directed else 'no'})",
        default=current_graph.directed,
    )
    node_count = prompt_int("Number of nodes [default 8]> ", default=8, min_value=2)
    if node_count is None:
        return current_graph
    density_options = [
        ("1", "Chain (sparse)"),
        ("2", "Chain + skip (medium)"),
        ("3", "Chain + skip + hub (dense)"),
        ("0", "Back"),
    ]
    print("Density options:")
    for key, label in density_options:
        print(f" {key}) {label}")
    density_choice = prompt_menu("Select> ", density_options)
    if density_choice == "0":
        return current_graph
    density = int(density_choice)
    if ANIMATIONS:
        animate_progress("Building instant graph", steps=16)
    graph, edges = build_instant_graph(directed, node_count, density)
    print(stylize("Instant graph created.", Style.GREEN))
    print(f"Nodes: {len(graph.adj)} | Edges: {graph.edge_count()} | Directed: {graph.directed}")
    print_edges_list(edges, graph.directed)
    pause()
    return graph

def dijkstra_loop():
    graph = Graph(directed=False)
    while True:
        clear_screen()
        header("Dijkstra Lab", "Shortest path with non-negative weights")
        summary_lines = wrap_text(graph_summary(graph), BOX_WIDTH - 4)
        draw_box("Status", summary_lines)
        print("")
        options = [
            ("1", "New graph (choose directed/undirected)"),
            ("2", "Add node(s)"),
            ("3", "Add edge"),
            ("4", "Add edges (bulk)"),
            ("5", "Show graph"),
            ("6", "Run Dijkstra"),
            ("7", "Load sample graph"),
            ("8", "Clear graph"),
            ("9", "Random graph"),
            ("10", "Instant fill"),
            ("0", "Back"),
        ]
        menu_lines = [f"{key}) {label}" for key, label in options]
        draw_box("Menu", menu_lines)
        choice = prompt_menu("Select> ", options)
        if choice == "1":
            directed = prompt_yes_no("Directed graph?", default=False)
            graph = Graph(directed=directed)
            print(stylize("New graph created.", Style.GREEN))
            pause()
        elif choice == "2":
            graph_add_nodes(graph)
        elif choice == "3":
            graph_add_edge(graph)
        elif choice == "4":
            graph_add_edges_bulk(graph)
        elif choice == "5":
            graph_show(graph)
        elif choice == "6":
            graph_run_dijkstra(graph)
        elif choice == "7":
            if ANIMATIONS:
                animate_progress("Loading sample graph", steps=18)
            graph, edges = build_sample_graph()
            print(stylize("Loaded sample graph.", Style.GREEN))
            for u, v, w in edges:
                print(f" {u} -- {v} ({format_number(w)})")
            pause()
        elif choice == "8":
            graph = Graph(directed=graph.directed)
            print(stylize("Graph cleared.", Style.GREEN))
            pause()
        elif choice == "9":
            graph = graph_random_fill(graph)
        elif choice == "10":
            graph = graph_instant_fill(graph)
        elif choice == "0":
            return

def quick_demo():
    clear_screen()
    header("Quick Demo", "BST + Dijkstra with sample data")
    tree, values = build_sample_bst()
    print(stylize("BST sample insert order:", Style.GREEN))
    print(" " + format_list(values))
    print(stylize("Inorder traversal:", Style.GREEN))
    print(" " + format_list(tree.inorder()))
    print(stylize("Sideways tree:", Style.GREEN))
    for line in render_tree(tree.root):
        print(" " + line)
    print("")
    graph, edges = build_sample_graph()
    print(stylize("Graph edges:", Style.GREEN))
    for u, v, w in edges:
        print(f" {u} -- {v} ({format_number(w)})")
    dist, prev = graph.dijkstra("A")
    end = "F"
    path = reconstruct_path(prev, "A", end)
    print("")
    if path:
        print(stylize("Shortest path A to F:", Style.GREEN))
        print(" " + " -> ".join(path))
        print(" Distance: " + format_number(dist[end]))
    else:
        print(stylize("No path from A to F.", Style.YELLOW))
    pause()

def settings_loop():
    global ANIMATIONS
    while True:
        clear_screen()
        header("Settings", "Tune the CLI experience")
        status_lines = [
            f"Animations: {'ON' if ANIMATIONS else 'OFF'}",
            f"ANSI available: {'yes' if USE_ANSI else 'no'}",
        ]
        draw_box("Status", status_lines, width=50)
        print("")
        options = [
            ("1", "Toggle animations"),
            ("0", "Back"),
        ]
        menu_lines = [f"{key}) {label}" for key, label in options]
        draw_box("Menu", menu_lines, width=50)
        choice = prompt_menu("Select> ", options)
        if choice == "1":
            if ANIMATIONS:
                ANIMATIONS = False
                print(stylize("Animations disabled.", Style.YELLOW))
            else:
                if not USE_ANSI:
                    print(stylize("Animations require ANSI terminal support.", Style.RED))
                else:
                    ANIMATIONS = True
                    print(stylize("Animations enabled.", Style.GREEN))
            pause()
        elif choice == "0":
            return

def main():
    splash()
    while True:
        clear_screen()
        header("ALPRO Interactive Lab", "Binary Search Tree and Dijkstra")
        options = [
            ("1", "BST Playground"),
            ("2", "Dijkstra Lab"),
            ("3", "Quick Demo"),
            ("4", "Settings"),
            ("0", "Exit"),
        ]
        menu_lines = [f"{key}) {label}" for key, label in options]
        draw_box("Main Menu", menu_lines, width=50)
        choice = prompt_menu("Select> ", options)
        if choice == "1":
            bst_loop()
        elif choice == "2":
            dijkstra_loop()
        elif choice == "3":
            quick_demo()
        elif choice == "4":
            settings_loop()
        elif choice == "0":
            break
    print("Goodbye.")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nGoodbye.")
    finally:
        show_cursor()
