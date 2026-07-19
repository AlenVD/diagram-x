#!/usr/bin/env python3
"""Validate a diagram file (built .html) or spec (.json).

usage: python3 tools/validate.py <file.html|spec.json>
Exits 0 when valid (warnings allowed), 1 on errors.
"""
import json
import pathlib
import re
import sys

# Keep in sync with KINDS in templates/diagram-template.html
KINDS = {
    "user", "browser", "mobile", "api", "gateway", "service", "function",
    "cache", "db", "queue", "stream", "cloud", "llm", "agent", "auth",
    "search", "doc", "email", "storage", "monitor", "external", "k8s",
}

errors: list[str] = []
warnings: list[str] = []


def err(msg: str) -> None:
    errors.append(msg)


def warn(msg: str) -> None:
    warnings.append(msg)


def load(path: pathlib.Path) -> dict:
    text = path.read_text(encoding="utf-8")
    if path.suffix == ".json":
        return json.loads(text)
    m = re.search(
        r'<script id="diagram-spec" type="application/json">(.*?)</script>',
        text,
        flags=re.S,
    )
    if not m:
        err("no diagram-spec script block found")
        return {}
    return json.loads(m.group(1))


def check(spec: dict) -> None:
    meta = spec.get("meta", {})
    if not meta.get("title"):
        warn("meta.title is missing")

    theme = spec.get("config", {}).get("theme")
    if theme is not None and theme not in ("light", "dark"):
        warn(f"config.theme '{theme}' unknown (engine falls back to light)")

    nodes = spec.get("nodes", [])
    edges = spec.get("edges", [])
    scenarios = spec.get("scenarios", [])

    node_ids: set[str] = set()
    for n in nodes:
        nid = n.get("id")
        if not nid:
            err(f"node without id: {n!r}")
            continue
        if nid in node_ids:
            err(f"duplicate node id: {nid}")
        node_ids.add(nid)
        if not isinstance(n.get("x"), (int, float)) or not isinstance(n.get("y"), (int, float)):
            err(f"node {nid}: x/y missing or not numeric")
        if not n.get("label"):
            warn(f"node {nid}: no label")
        if len(str(n.get("label", ""))) > 24:
            warn(f"node {nid}: label longer than 24 chars")
        if len(str(n.get("sub", ""))) > 32:
            warn(f"node {nid}: sub longer than 32 chars")
        kind = n.get("kind", "service")
        if kind not in KINDS:
            warn(f"node {nid}: unknown kind '{kind}' (falls back to service)")
        if len(str(n.get("desc", ""))) > 600:
            warn(f"node {nid}: desc longer than 600 chars")

    # overlap check (warning only)
    for i, a in enumerate(nodes):
        for b in nodes[i + 1:]:
            ax, ay = a.get("x", 0), a.get("y", 0)
            bx, by = b.get("x", 0), b.get("y", 0)
            aw, ah = a.get("w", 172), a.get("h", 64)
            bw, bh = b.get("w", 172), b.get("h", 64)
            ox = min(ax + aw, bx + bw) - max(ax, bx)
            oy = min(ay + ah, by + bh) - max(ay, by)
            if ox > 8 and oy > 8:
                warn(f"nodes overlap: {a.get('id')} and {b.get('id')}")

    edge_ids: set[str] = set()
    for i, e in enumerate(edges):
        eid = e.get("id") or f"e{i}"
        if eid in edge_ids:
            err(f"duplicate edge id: {eid}")
        edge_ids.add(eid)
        for end in ("from", "to"):
            if e.get(end) not in node_ids:
                err(f"edge {eid}: unknown {end} node '{e.get(end)}'")

    if not scenarios:
        err("no scenarios defined")
    for sc in scenarios:
        sid = sc.get("id", "?")
        steps = sc.get("steps", [])
        if not sc.get("title"):
            warn(f"scenario {sid}: no title")
        if not steps:
            err(f"scenario {sid}: no steps")
        if len(steps) > 12:
            warn(f"scenario {sid}: {len(steps)} steps (>12 is hard to follow)")
        for j, st in enumerate(steps):
            if not st.get("title"):
                warn(f"scenario {sid} step {j + 1}: no title")
            if not st.get("desc"):
                warn(f"scenario {sid} step {j + 1} '{st.get('title', '')}': no desc")
            if not st.get("nodes") and not st.get("edges"):
                warn(f"scenario {sid} step {j + 1}: highlights nothing")
            for nid in st.get("nodes", []):
                if nid not in node_ids:
                    err(f"scenario {sid} step {j + 1}: unknown node '{nid}'")
            for eid in st.get("edges", []):
                if eid not in edge_ids:
                    err(f"scenario {sid} step {j + 1}: unknown edge '{eid}'")


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    path = pathlib.Path(sys.argv[1])
    try:
        spec = load(path)
    except Exception as exc:  # noqa: BLE001
        print(f"error: cannot parse {path}: {exc}")
        return 1
    check(spec)
    for w in warnings:
        print(f"  warn: {w}")
    for e in errors:
        print(f"  ERROR: {e}")
    if errors:
        print(f"{path}: {len(errors)} error(s), {len(warnings)} warning(s)")
        return 1
    print(f"{path}: OK ({len(warnings)} warning(s))")
    return 0


if __name__ == "__main__":
    sys.exit(main())
