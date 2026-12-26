#!/usr/bin/env python3
"""Build a learner pack page from pack.json.

Usage: python build_pack.py path/to/pack.json path/to/output.html
theme.fonts_css, theme.logo and theme.hero may be file paths relative to pack.json; they are embedded.
"""
import base64, json, mimetypes, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def data_uri(path):
    kind = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    return f"data:{kind};base64,{base64.b64encode(path.read_bytes()).decode()}"


def main(src, out):
    src = Path(src)
    pack = json.loads(src.read_text(encoding="utf-8"))
    pack["review"].pop("outputs", None)  # internal review log, never part of the page
    theme = pack["theme"]
    fonts = ""
    if theme.get("fonts_css"):
        fonts = (src.parent / theme.pop("fonts_css")).read_text(encoding="utf-8")
    for key in ("logo", "hero"):
        if theme.get(key):
            theme[key] = data_uri(src.parent / theme[key])
    css = ";".join(f"--{k}:{v}" for k, v in theme.pop("css").items())
    data = json.dumps(pack, ensure_ascii=False).replace("</", "<\\/")
    page = (HERE.parent / "assets/pack-template.html").read_text(encoding="utf-8")
    for mark, text in (("/*FONTS*/", fonts), ("/*THEME*/", css),
                       ("/*COMPOSE*/", (HERE / "compose.js").read_text(encoding="utf-8")),
                       ("/*DATA*/", data)):
        assert page.count(mark) == 1, f"template should contain {mark} once"
        page = page.replace(mark, text)
    Path(out).write_text(page, encoding="utf-8")
    print(f"Wrote {out} ({len(page) // 1024} KB)")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
