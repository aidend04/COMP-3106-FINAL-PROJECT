"""Click on the campus map to build data/campus.json.

    python tools/make_graph.py

Mouse
  left-click empty spot     add a node. Asks for an id and a name; leave the id blank for an
                            automatic one (J1, J2, ...) for junctions and bends.
  left-click a node         select it (orange). Then:
                              - click another node   -> edge between them
                              - click an empty spot  -> new node + edge to it
                            The new end becomes selected, so you can trace a whole tunnel
                            click by click. Esc stops.
  right-click               delete the node (and its edges) or the edge under the mouse
  mouse wheel               scroll (hold Shift to scroll sideways)
Keys
  o                         new edges are outdoor (green)
  a b c d e f g             new edges are in that tunnel (blue)
  s                         the NEXT edge has stairs (dashed)
  m                         set the scale: click two points, then type the real distance in
                            metres (Google Maps: right-click > Measure distance)
  Ctrl+Z                    undo
  Esc                       cancel the selection / measuring
Every change is saved to campus.json immediately.
"""

import copy
import json
import math
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, simpledialog

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
JSON_FILE = DATA_DIR / "campus.json"
R = 6  # node radius in pixels
EDGE_COLOURS = {"outdoor": "#00a000", "tunnel": "#0050ff"}


def to_text(data):
    """JSON with one node / edge per line, so the file stays easy to read and edit by hand."""
    parts = [f"  {json.dumps(k)}: {json.dumps(v)}" for k, v in data.items()
             if k not in ("nodes", "edges")]
    for key in ("nodes", "edges"):
        rows = ",\n".join("    " + json.dumps(item) for item in data[key])
        parts.append(f'  "{key}": [\n{rows}\n  ]' if rows else f'  "{key}": []')
    return "{\n" + ",\n".join(parts) + "\n}\n"


def point_segment_dist(p, a, b):
    ax, ay = a
    dx, dy = b[0] - ax, b[1] - ay
    if dx == dy == 0:
        return math.dist(p, a)
    t = max(0, min(1, ((p[0] - ax) * dx + (p[1] - ay) * dy) / (dx * dx + dy * dy)))
    return math.dist(p, (ax + t * dx, ay + t * dy))


class Editor:
    def __init__(self, root, json_file=JSON_FILE):
        self.root, self.json_file = root, json_file
        self.data = json.loads(json_file.read_text(encoding="utf-8"))
        self.history = []        # snapshots of self.data, for undo
        self.tunnel = None       # None = outdoor, else the tunnel letter
        self.stairs = 0          # stairs on the next edge only
        self.selected = None     # node id
        self.measure = None      # list of clicked points while setting the scale

        self.img = tk.PhotoImage(file=str(DATA_DIR / self.data["image"]))
        w, h = self.img.width(), self.img.height()
        frame = tk.Frame(root)
        frame.pack(fill="both", expand=True)
        self.canvas = tk.Canvas(frame, scrollregion=(0, 0, w, h),
                                width=min(w, root.winfo_screenwidth() - 80),
                                height=min(h, root.winfo_screenheight() - 160))
        sx = tk.Scrollbar(frame, orient="horizontal", command=self.canvas.xview)
        sy = tk.Scrollbar(frame, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(xscrollcommand=sx.set, yscrollcommand=sy.set)
        sy.pack(side="right", fill="y")
        sx.pack(side="bottom", fill="x")
        self.canvas.pack(side="left", fill="both", expand=True)

        self.canvas.bind("<Button-1>", self.left_click)
        self.canvas.bind("<Button-3>", self.right_click)
        self.canvas.bind("<MouseWheel>",
                         lambda e: self.canvas.yview_scroll(-e.delta // 120, "units"))
        self.canvas.bind("<Shift-MouseWheel>",
                         lambda e: self.canvas.xview_scroll(-e.delta // 120, "units"))
        root.bind("<Key>", self.key)
        root.bind("<Control-z>", lambda e: self.undo())
        self.redraw()

    # ---- helpers -------------------------------------------------------------------------

    def point(self, event):
        return round(self.canvas.canvasx(event.x)), round(self.canvas.canvasy(event.y))

    def positions(self):
        return {n["id"]: (n["x"], n["y"]) for n in self.data["nodes"]}

    def node_at(self, p):
        for n in self.data["nodes"]:
            if math.dist(p, (n["x"], n["y"])) <= R + 3:
                return n["id"]
        return None

    def edge_at(self, p):
        pos = self.positions()
        for e in self.data["edges"]:
            if e["from"] in pos and e["to"] in pos and \
                    point_segment_dist(p, pos[e["from"]], pos[e["to"]]) <= 5:
                return e
        return None

    def auto_id(self):
        ids = {n["id"] for n in self.data["nodes"]}
        i = 1
        while f"J{i}" in ids:
            i += 1
        return f"J{i}"

    def checkpoint(self):
        """Call before every change, so it can be undone."""
        self.history.append(copy.deepcopy(self.data))

    def save(self):
        self.json_file.write_text(to_text(self.data), encoding="utf-8")
        self.redraw()

    # ---- editing -------------------------------------------------------------------------

    def add_edge(self, u, v):
        exists = any({e["from"], e["to"]} == {u, v} for e in self.data["edges"])
        if u != v and not exists:
            edge = {"from": u, "to": v, "type": "tunnel" if self.tunnel else "outdoor"}
            if self.tunnel:
                edge["tunnel"] = self.tunnel
            edge["stairs"] = self.stairs
            self.data["edges"].append(edge)
            self.stairs = 0

    def add_node(self, p):
        node_id = simpledialog.askstring("New node", "Id (blank = automatic, for junctions"
                                         " and bends):", parent=self.root)
        if node_id is None:
            return
        node_id = node_id.strip()
        if not node_id:
            node_id = name = self.auto_id()
        else:
            if node_id in self.positions():
                messagebox.showerror("New node", f"{node_id} already exists", parent=self.root)
                return
            name = simpledialog.askstring("New node", "Name (blank = same as id):",
                                          parent=self.root)
            if name is None:
                return
            name = name.strip() or node_id
        self.checkpoint()
        self.data["nodes"].append({"id": node_id, "name": name, "x": p[0], "y": p[1]})
        if self.selected:
            self.add_edge(self.selected, node_id)
            self.selected = node_id
        self.save()

    def left_click(self, event):
        p = self.point(event)
        if self.measure is not None:
            self.measure.append(p)
            if len(self.measure) == 2:
                pixels = math.dist(*self.measure)
                metres = simpledialog.askfloat(
                    "Scale", f"Those points are {pixels:.0f} pixels apart.\n"
                    "Real distance in metres?", parent=self.root)
                self.measure = None
                if metres and pixels:
                    self.checkpoint()
                    self.data["metres_per_pixel"] = round(metres / pixels, 4)
                    self.save()
            self.redraw()
            return

        node = self.node_at(p)
        if node is None:
            self.add_node(p)
        elif self.selected is None or node == self.selected:
            self.selected = node
            self.redraw()
        else:
            self.checkpoint()
            self.add_edge(self.selected, node)
            self.selected = node
            self.save()

    def right_click(self, event):
        p = self.point(event)
        node, edge = self.node_at(p), None
        if node is None:
            edge = self.edge_at(p)
            if edge is None:
                return
        self.checkpoint()
        if node:
            self.data["nodes"] = [n for n in self.data["nodes"] if n["id"] != node]
            self.data["edges"] = [e for e in self.data["edges"] if node not in (e["from"], e["to"])]
            if self.selected == node:
                self.selected = None
        else:
            self.data["edges"].remove(edge)
        self.save()

    def undo(self):
        if self.history:
            self.data = self.history.pop()
            self.selected = None
            self.save()

    def key(self, event):
        k = event.keysym.lower()
        if len(k) == 1 and k in "abcdefg":
            self.tunnel = k.upper()
        elif k == "o":
            self.tunnel = None
        elif k == "s":
            self.stairs = 0 if self.stairs else 1
        elif k == "m":
            self.measure, self.selected = [], None
        elif k == "escape":
            self.measure, self.selected = None, None
        self.redraw()

    # ---- drawing -------------------------------------------------------------------------

    def redraw(self):
        c = self.canvas
        c.delete("all")
        c.create_image(0, 0, image=self.img, anchor="nw")
        pos = self.positions()
        for e in self.data["edges"]:
            if e["from"] not in pos or e["to"] not in pos:
                continue
            (x1, y1), (x2, y2) = pos[e["from"]], pos[e["to"]]
            c.create_line(x1, y1, x2, y2, width=3, fill=EDGE_COLOURS[e["type"]],
                          dash=(6, 3) if e.get("stairs") else None)
            if e.get("tunnel"):
                c.create_text((x1 + x2) / 2, (y1 + y2) / 2 - 8, text=e["tunnel"],
                              fill=EDGE_COLOURS["tunnel"], font=("Arial", 9, "bold"))
        for n in self.data["nodes"]:
            x, y = n["x"], n["y"]
            junction = n["id"].startswith("J")   # junctions: small and unlabelled
            r = 3 if junction else R
            c.create_oval(x - r, y - r, x + r, y + r, outline="white", width=1 if junction else 2,
                          fill="orange" if n["id"] == self.selected else "black")
            if not junction or n["id"] == self.selected:
                c.create_text(x + r + 3, y, text=n["id"], anchor="w", font=("Arial", 8, "bold"))
        for x, y in self.measure or []:
            c.create_line(x - 8, y, x + 8, y, fill="magenta", width=2)
            c.create_line(x, y - 8, x, y + 8, fill="magenta", width=2)

        kind = f"Tunnel {self.tunnel}" if self.tunnel else "outdoor"
        stairs = " + STAIRS" if self.stairs else ""
        scale = self.data.get("metres_per_pixel")
        mode = "SETTING SCALE: click two points" if self.measure is not None else \
            f"selected: {self.selected or '-'}"
        self.root.title(f"{len(self.data['nodes'])} nodes, {len(self.data['edges'])} edges  |  "
                        f"next edge: {kind}{stairs}  |  "
                        f"scale: {scale or 'NOT SET (press m)'} m/px  |  {mode}")


def main():
    root = tk.Tk()
    Editor(root)
    root.mainloop()


if __name__ == "__main__":
    main()
