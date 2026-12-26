#!/usr/bin/env python3
"""Build a learner pack page from pack.json.

Usage: python build_pack.py path/to/pack.json path/to/output.html
A pack with light and full versions makes output-light.html and output-full.html.
theme.fonts_css, theme.logo and theme.hero may be file paths relative to pack.json; they are embedded.
"""
import base64, json, mimetypes, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
UNREVIEWED = "No person has reviewed this pack yet."
LABELS = {"light": "Want it short and plain? Open the light version", "full": "Want the full lesson? Open the full version"}


def data_uri(path):
    kind = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    return f"data:{kind};base64,{base64.b64encode(path.read_bytes()).decode()}"


def main(src, out, name=None, reviewed=None, other=None):
    src = Path(src)
    pack = json.loads(src.read_text(encoding="utf-8"))
    if name:
        from check_pack import version  # needed only for light and full, so a one-version pack builds without it
        pack = version(pack, name)
    pack["reviewed"] = f"A script matched every quoted passage to its source file. {reviewed}" if reviewed else "This page was built without running the source check."
    if other:
        pack["other"] = other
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


def build_all(src, out, names=None, reviewed=None):
    """Build each version beside the others, linked to each other. A pack with one version makes one page."""
    out = Path(out)
    if not names and json.loads(Path(src).read_text(encoding="utf-8")).get("versions"):
        from check_pack import version_names
        names = version_names(json.loads(Path(src).read_text(encoding="utf-8")))
    names = names or [None]
    page = lambda n: out.with_name(f"{out.stem}-{n}{out.suffix}") if n else out
    for n in names:
        rest = [m for m in names if m != n]
        main(src, page(n), n, (reviewed or {}).get(n), {"text": LABELS[rest[0]], "url": page(rest[0]).name} if rest else None)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    build_all(*sys.argv[1:])
