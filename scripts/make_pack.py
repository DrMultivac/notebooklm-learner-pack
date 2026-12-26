#!/usr/bin/env python3
"""Check a pack, build its page and list only what still needs a person's reading.

Usage: python make_pack.py pack.json --sources DIR --facts           before writing prompts
       python make_pack.py pack.json --sources DIR --out page.html   after writing or changing prompts
       python make_pack.py pack.json --sources DIR --reviewed-by "Name" [--only id,id]
Add --rules FILE_OR_FOLDER for optional rule sets.

Every run repeats every automatic check on the whole pack. Only the reading list gets shorter.
A pack with light and full versions gets a page and a reading list for each.
It writes to-review.md beside pack.json. An item stays on the list until someone reads it and you record
that with --reviewed-by. It returns if its words, limits, quotes or source file change. Record a
name only when that person says they reviewed the item. The record is reviewed.json.
"""
import argparse, hashlib, json, re, sys
from datetime import date
from pathlib import Path

import build_pack
from check_pack import HERE, UNLISTED, VERSIONS, check, check_claims, composed, output_log, version, version_names

# Words in a quote that often carry a condition. If the claim has none of them, a person should compare the two.
LIMITS = r"\b(unless|except|excluding|only|if|at least|at most|more than|fewer than|less than|within|preceding|prior to|regardless|may|must)\b|[<>≥≤]"


def digest(*parts):
    return hashlib.sha256(json.dumps(parts, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]


def fingerprints(pack, source_dir, pack_dir):
    """Return {item id: digest of everything a reader relied on}."""
    files = {s["id"]: hashlib.sha256((source_dir / s["file"]).read_bytes()).hexdigest() for s in pack["sources"] if s.get("file")}
    details = {s["id"]: s for s in pack["sources"]}
    claims = {c["id"]: digest(c, details.get(c["source"]), files.get(c["source"])) for c in pack["claims"]}
    marks = {f"fact:{i}": d for i, d in claims.items()}
    items = pack.get("core", []) + [p for g in pack.get("library", []) for p in g["items"]]
    for p, versions in zip(items, composed(pack, items) if items else []):
        marks[f"prompt:{p['id']}"] = digest(p, versions, [claims.get(c) for c in p.get("claims", [])])
    for c in pack.get("conflicts", []):
        marks[f"open:{c['title']}"] = digest(c, [claims.get(x) for x in c.get("claims", [])])
    for b in pack.get("briefings", []):
        marks[f"briefing:{b['title']}"] = digest(b, [claims.get(c) for x in b["points"] for c in x["claims"]])
    if items:
        rest = {k: v for k, v in pack.items() if k not in ("briefings", "core", "library", "claims", "sources", "conflicts", "guards", "formats", "rule", "regression_rules")}
        rest["review"] = {k: v for k, v in rest.get("review", {}).items() if k != "outputs"}
        code = [(HERE / "compose.js").read_text(), (HERE / "build_pack.py").read_text(), (HERE.parent / "assets/pack-template.html").read_text()]
        order = [[p["id"] for p in pack["core"]], [[g["need"], [p["id"] for p in g["items"]]] for g in pack.get("library", [])]]
        theme = [hashlib.sha256((pack_dir / pack["theme"][k]).read_bytes()).hexdigest() for k in ("fonts_css", "logo", "hero") if pack["theme"].get(k)]
        shown = [[s.get(k) for k in ("id", "short", "title", "url", "version", "date", "status", "checked", "publisher", "why", "access", "file")] for s in pack["sources"]]
        marks["page"] = digest(rest, code, order, theme, shown)
    return marks


def reading_list(pack, todo, total):
    """Write the facts and prompts that nobody has reviewed in their current form."""
    cell = lambda s: str(s).replace("|", "\\|").replace("\n", " ")
    short = {s["id"]: s.get("short") or s["title"] for s in pack["sources"]}
    items = [(p, True) for p in pack.get("core", [])] + [(p, False) for g in pack.get("library", []) for p in g["items"]]
    lines = [f"# To review: {pack['title']}", "", f"{len(todo)} of {total} items are new or changed since someone last reviewed them. The automatic checks ran on the whole pack.", ""]
    facts = [c for c in pack["claims"] if f"fact:{c['id']}" in todo]
    core_use = {c for p, core in items if core for c in p.get("claims", [])}
    compare = lambda c: bool(re.search(LIMITS, c["quote"], re.I)) and not re.search(LIMITS, c["claim"], re.I)
    if facts:
        lines += ["## Sources", "", "Is each one the right document, from its publisher, and still current?", "", "| Status | Source | Publisher | Version and date | Link | Checked | Why |", "|---|---|---|---|---|---|---|"]
        lines += ["| " + " | ".join(cell(x or "") for x in (s["status"], s["title"], s.get("publisher"), f"{s['version']}, {s['date']}", s["url"], s["checked"], s.get("why"))) + " |" for s in pack["sources"]] + [""]
        lines += ["## Facts", "", "Does each claim say exactly what its quote says, including who, when and any exception?", "", "| ID | Claim | Exact quote | Where | Look closely |", "|---|---|---|---|---|"]
        for c in sorted(facts, key=lambda c: (not compare(c), c["id"] not in core_use)):
            lines.append(f"| {c['id']} | {cell(c['claim'])} | {cell(c['quote'])} | {cell(short.get(c['source'], c['source']))}, {c.get('page') or c.get('section') or ''} | {'The quote has a limit the claim may leave out' if compare(c) else ''} |")
        lines.append("")
    if any(f"open:{c['title']}" in todo for c in pack.get("conflicts", [])):
        lines += ["## Open questions", ""] + [f"- **{c['title']}** {c['status']}. {c['text']}" for c in pack["conflicts"] if f"open:{c['title']}" in todo] + [""]
    briefings = [b for b in pack.get("briefings", []) if f"briefing:{b['title']}" in todo]
    if briefings:
        lines += ["## Briefings", "", "Does each line say only what its facts support, with its status?", ""]
        for b in briefings:
            lines += [f"### {b['title']}", ""] + [f"- {x['text']} (Facts: {', '.join(x['claims'])})" for x in b["points"]] + [""]
    prompts = [(p, core) for p, core in items if f"prompt:{p['id']}" in todo]
    if prompts:
        lines += ["## Prompts", "", "Read the words, the visual idea and the answer against the facts named.", ""]
        for p, core in prompts:
            lines += [f"### {p['id']}: {p['title']} ({'core' if core else 'optional'})", "", p["core"], ""]
            lines += [f"- {name}: {p[key]}" for name, key in (("Visual idea", "look"), ("Settings", "settings"), ("Then", "after"), ("Answer", "answer")) if p.get(key)]
            lines += [f"- Facts: {', '.join(p.get('claims', []))}"] + ([f"- Limits added: {', '.join(p['guards'])}"] if p.get("guards") else []) + [""]
        named = [g for g in pack.get("guards", {}) if any(g in p.get("guards", []) for p, _ in prompts)]
        if named:
            lines += ["### Limits used above", ""] + [f"- **{g}:** {pack['guards'][g]}" for g in named] + [""]
    if "page" in todo:
        lines += ["## Page", "", "The page design, images, setup, step order, source details, headings or wording is new or changed. Open it, copy a prompt in each audience and look at it on a phone width.", ""]
    return "\n".join(lines)


def person_line(marks, done, key):
    """Say on the page who has read this pack in its current form."""
    read = [done[key(m)] for m, d in marks.items() if done.get(key(m), {}).get("digest") == d]
    if not read:
        return build_pack.UNREVIEWED
    who = f"{', '.join(sorted({r['by'] for r in read}))}, latest on {max(r['on'] for r in read)}"
    return f"Facts, prompts and page read by {who}." if len(read) == len(marks) else f"{len(read)} of {len(marks)} items read by {who}. The rest haven't been reviewed by a person."


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pack", type=Path)
    ap.add_argument("--sources", type=Path)
    ap.add_argument("--rules", type=Path, action="append", default=[])
    ap.add_argument("--out", type=Path, help="page to write; default learner-pack.html beside pack.json")
    ap.add_argument("--version", choices=VERSIONS, help="make only this version of a pack that has two")
    ap.add_argument("--facts", action="store_true", help="check and list sources and claims only")
    ap.add_argument("--reviewed-by", metavar="NAME", help="record that this person reviewed the current items")
    ap.add_argument("--only", help="with --reviewed-by: comma-separated ids, such as a prompt or fact id")
    a = ap.parse_args(argv)
    if a.only and not a.reviewed_by:
        ap.error("--only needs --reviewed-by")
    source_dir = a.sources or a.pack.parent / "sources"
    pack = json.loads(a.pack.read_text(encoding="utf-8"))
    if a.facts:
        errors = check_claims(pack, source_dir)
        for e in errors:
            print("ERROR  ", e)
        print(f"{len(pack['claims'])} facts from {len(pack['sources'])} sources; {len(errors)} errors")
        pack = {k: pack[k] for k in ("title", "sources", "claims")}
        failed = bool(errors)
    else:
        failed = bool(check(a.pack, source_dir, a.rules, a.version))
    if failed:
        print("Stopped. Fix the errors first; no page or reading list was written. Any earlier ones in this folder are out of date")
        return 1
    names = [None] if a.facts else [n for n in version_names(pack) if a.version in (None, n)]
    # Facts are shared, so reading one covers both versions. Everything else is read in the version that shows it
    key = lambda n: lambda m: f"{n}/{m}" if n and not m.startswith("fact:") else m
    packs = {n: version(pack, n) for n in names}
    marks = {n: fingerprints(p, source_dir, a.pack.parent) for n, p in packs.items()}
    record = a.pack.parent / "reviewed.json"
    done = json.loads(record.read_text(encoding="utf-8")) if record.exists() else {}
    if a.reviewed_by:
        only = [n.strip() for n in a.only.split(",")] if a.only else None
        match = lambda x, m: x in (m, m.split(":", 1)[-1])
        missing = [x for x in only or [] if not any(match(x, m) for d in marks.values() for m in d)]
        if missing:
            print(f"Nothing recorded. Not in this pack: {', '.join(missing)}")
            return 1
        for n, d in marks.items():
            done.update({key(n)(m): {"digest": v, "by": a.reviewed_by, "on": date.today().isoformat()} for m, v in d.items() if not only or any(match(x, m) for x in only)})
        record.write_text(json.dumps(done, ensure_ascii=False, indent=1), encoding="utf-8")
    outputs = pack.get("review", {}).get("outputs", [])
    problems = output_log(pack, a.pack.parent)[0]
    for n, d in marks.items():
        todo = {m for m, v in d.items() if done.get(key(n)(m), {}).get("digest") != v}
        text = reading_list(packs[n], todo, len(d))
        if not a.facts:
            text += "\n## Generated outputs\n\n" + "".join(f"- **{name}** {t}.\n" for name, found in problems for t in found) + f"- {UNLISTED}.\n"
        path = a.pack.parent / (f"to-review-{n}.md" if n else "to-review.md")
        path.write_text(text, encoding="utf-8")
        print(f"To review: {len(todo)} of {len(d)} items, listed in {path}")
    if not a.facts:
        build_pack.build_all(a.pack, a.out or a.pack.parent / "learner-pack.html", names, {n: person_line(d, done, key(n)) for n, d in marks.items()})
    if outputs or problems:
        print(f"Generated outputs with something to fix or review: {len(problems)} of {len(outputs) if isinstance(outputs, list) else 'an unreadable log'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
