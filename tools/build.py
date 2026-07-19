#!/usr/bin/env python3
"""Inject a diagram spec JSON into the self-contained HTML template.

usage: python3 tools/build.py <template.html> <spec.json> <out.html>
"""
import json
import pathlib
import re
import sys


def main() -> int:
    if len(sys.argv) != 4:
        print(__doc__)
        return 2
    tpl_path, spec_path, out_path = map(pathlib.Path, sys.argv[1:4])
    tpl = tpl_path.read_text(encoding="utf-8")
    spec = json.loads(spec_path.read_text(encoding="utf-8"))

    # `</` must not appear inside an inline <script> block — escape it.
    payload = json.dumps(spec, ensure_ascii=False, indent=1).replace("</", "<\\/")

    out, n = re.subn(
        r'(<script id="diagram-spec" type="application/json">).*?(</script>)',
        lambda m: m.group(1) + "\n" + payload + "\n" + m.group(2),
        tpl,
        flags=re.S,
    )
    if n != 1:
        print("error: diagram-spec placeholder not found in template")
        return 1
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(out, encoding="utf-8")
    print(f"built {out_path} ({len(out) // 1024} KB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
