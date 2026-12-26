#!/usr/bin/env python3
"""Check a learner pack before delivery.

Usage: python check_pack.py path/to/pack.json [--sources DIR]
       python check_pack.py --review-text transcript.txt --topic library-loans
       python check_pack.py --self-test
Add --rules FILE_OR_FOLDER to any of these to load rule sets kept outside this folder.

Checks structure, that every quoted passage is on the cited page, and known past errors. Rule sets
in references/regression/ and any add-on given with --rules apply when a pack matches their applies_to
pattern; pack.json can add regression_rules. Add-ons are optional. If pack.json names a rule set in
rule_sets that isn't loaded, the other checks still run and a CHECK line says what was skipped. Needs node, and pdftotext or pypdf for PDFs.
A pack with light and full versions is checked once for each. Both need an Audio Overview, Site, Comic,
Infographic and Slide Deck prompt, unless pack.json gives the learner's reason for leaving one out.
Core size, time, formats, recall and later review are defaults. Leaving one prints DEFAULT, or OVERRIDE
when pack.json gives the learner's reason in default_exceptions. Neither fails the check.
--review-text checks words transcribed from a generated output, narration included, against the same known errors. It can't
see arrows, order or icons, so it is a first pass only.
A pass means the listed quotes exist and known errors are absent. It does not prove that a claim
follows from its quote, or that generated media is right. A person still has to read both.
"""
import argparse, hashlib, json, re, subprocess, sys, unicodedata
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
REGRESSION = HERE.parent / "references/regression"
RECALL = {"pretest", "quiz"}
DEFAULTS = {"steps", "time", "formats", "recall", "later_review", "visuals", "eli5", "source_count", "required_formats"}
# A pack can hold a light and a full version of one set of checked facts
VERSIONS = ("light", "full")
STEPS = {None: (3, 7), "light": (5, 7), "full": (8, 16)}
REQUIRED = {"audio": "Audio Overview", "site": "Site", "comic": "Comic", "infographic": "Infographic", "deck": "Slide Deck"}
VISUAL = {"site", "comic", "infographic", "deck", "video"}
OWN = {"title", "subtitle", "learner", "objectives", "setup", "setup_minutes", "time_basis", "path_title", "path_lead", "library", "library_lead",
       "library_open", "core", "briefings", "default_audience", "default_exceptions", "agent", "source_ids"}
# What a full review of each output covers
FULL_REVIEW = {"audio": ("narration",), "video": ("narration", "screen", "match"), "infographic": ("screen",), "deck": ("screen", "notes"),
               "comic": ("screen",), "site": ("screen", "controls"),
               **dict.fromkeys(("quiz", "flashcards", "report", "mind map", "table"), ("content",))}
ACCESS = ("open", "sign-in", "file")
DECISIONS = ("approved", "needs correction", "rejected")
UNLISTED = "Only outputs listed in pack.json are covered. The checker can't find an output nobody listed, here or in the cloud"


def squash(text):
    """Ignore spacing, line-break hyphens and quote style, which PDF extraction changes."""
    text = unicodedata.normalize("NFKC", text)
    return re.sub(r"[\s\-\u2010-\u2015\u2212\u00ad'\"\u2018\u2019\u201c\u201d]", "", text)


def pages(path):
    if path.suffix.lower() != ".pdf":
        return [path.read_text(encoding="utf-8")]
    try:
        return subprocess.run(["pdftotext", str(path), "-"], capture_output=True, text=True, check=True).stdout.split("\f")
    except FileNotFoundError:
        from pypdf import PdfReader
        return [p.extract_text() or "" for p in PdfReader(str(path)).pages]


def composed(pack, items):
    code = (HERE / "compose.js").read_text() + """
    const {P,items}=JSON.parse(require('fs').readFileSync(0,'utf8'));
    console.log(JSON.stringify(items.map(p=>Object.keys(P.audiences).map(l=>compose(P,p,l)))));"""
    run = subprocess.run(["node", "-e", code], input=json.dumps({"P": pack, "items": items}), capture_output=True, text=True, check=True)
    return json.loads(run.stdout)


def rule_errors(rules, text):
    """Return ids of rules the text breaks."""
    bad = []
    for r in rules:
        if r.get("when") and not re.search(r["when"], text, re.I):
            continue
        if any(re.search(p, text, re.I) for p in r.get("forbid", [])):
            bad.append(r["id"])
        elif r.get("require") and not all(re.search(p, text, re.I) for p in r["require"]):
            bad.append(r["id"])
    return bad


def rule_sets(extra=()):
    """Load bundled rule sets, then optional add-ons. An add-on replaces a bundled set with the same file name."""
    sets = {}
    for place in (REGRESSION, *map(Path, extra)):
        if place != REGRESSION and not place.exists():
            sys.exit(f"Rules add-on not found: {place}")
        found = [place] if place.is_file() else sorted(place.glob("*.json"))
        if place != REGRESSION and not found:
            sys.exit(f"No rule sets in {place}")
        for f in found:
            sets[f.stem] = json.loads(f.read_text(encoding="utf-8"))
    return sets


def self_test(extra=()):
    failures = 0
    sets = rule_sets(extra)
    for r in [r for group in sets.values() for r in group["rules"]]:
        for text in r["bad"]:
            if not rule_errors([r], text):
                failures += 1
                print(f"MISSED {r['id']}: {text}")
        for text in r["good"]:
            if rule_errors([r], text):
                failures += 1
                print(f"FALSE ALARM {r['id']}: {text}")
    print("Self-test", "failed" if failures else "passed", f"({', '.join(sets) or 'no rule sets'})")
    return failures


def version(pack, name):
    """Return one version as an ordinary pack. Facts, limits, open questions and the review step are always shared."""
    if name is None:
        return pack
    own = pack["versions"][name]
    out = {k: v for k, v in pack.items() if k != "versions"} | {k: v for k, v in own.items() if k in OWN and k != "source_ids"}
    out["version"] = name
    if own.get("source_ids"):
        out["sources"] = [s for s in pack["sources"] if s["id"] in own["source_ids"]]
        kept = {s["id"] for s in out["sources"]}
        out["claims"] = [c for c in pack["claims"] if c["source"] in kept]
        here = {c["id"] for c in out["claims"]}
        # An open question is never dropped, even when one side's source is only in the other version
        out["conflicts"] = [dict(c, claims=[x for x in c.get("claims", []) if x in here]) for c in pack["conflicts"]]
    used = used_claims(out)
    out["claims"] = [c for c in out["claims"] if c["id"] in used]
    return out


def used_claims(pack):
    items = pack["core"] + [p for g in pack["library"] for p in g["items"]]
    points = [x for b in pack.get("briefings", []) for x in b.get("points", [])]
    return {c for x in items + points + pack["conflicts"] for c in x.get("claims", [])}


def version_names(pack):
    """Return the versions to build, or [None] for a pack with one version."""
    found = pack.get("versions")
    if not found:
        return [None]
    if not isinstance(found, dict) or not set(found) <= set(VERSIONS):
        sys.exit("versions can only name light and full")
    for name, own in found.items():
        extra = set(own) - OWN
        if extra:
            sys.exit(f"The {name} version can't have its own {', '.join(sorted(extra))}. Both versions share facts, limits, open questions and review")
        known = {s["id"] for s in pack["sources"]}
        if set(own.get("source_ids", [])) - known:
            sys.exit(f"The {name} version names unknown sources: {', '.join(sorted(set(own['source_ids']) - known))}")
    return [n for n in VERSIONS if n in found]


def version_defaults(pack, core):
    """Extra defaults for a light or full version."""
    found, name = [], pack["version"]
    if 2 * sum(p["kind"] in VISUAL for p in core) < len(core):
        found.append(("visuals", "Fewer than half of the core steps are visual. These packs lean toward visuals"))
    if name == "light" and pack.get("default_audience") != "eli5":
        found.append(("eli5", "The light version doesn't open in ELI5"))
    if name == "light" and len(pack["sources"]) > 7:
        found.append(("source_count", f"The light version has {len(pack['sources'])} sources. Keep the few that control the answer"))
    return found


def design_defaults(core, total, limit, name=None):
    """Return (name, message) where the core leaves a learning default. These are advice, never errors."""
    found, (low, high) = [], STEPS[name]
    if len(core) < low:
        found.append(("steps", f"Core has {len(core)} step{'s' if len(core) != 1 else ''}; {low} to {high} is the default. Check that it still covers what the learner needs"))
    if len(core) > high:
        found.append(("steps", f"Core has {len(core)} steps; {low} to {high} is the default. A long core can overload the learner"))
    if total > limit:
        found.append(("time", f"Core takes {total} minutes and the learner has {limit}. This can overload the learner"))
    if len({p["kind"] for p in core}) < 2:
        found.append(("formats", "Core uses one format; two that do different jobs is the default"))
    if not any(p["kind"] in RECALL for p in core):
        found.append(("recall", "Core has no retrieval practice"))
    if not any(p["kind"] in RECALL and p.get("delay_days", 0) >= 1 for p in core):
        found.append(("later_review", "Core has no later review"))
    return found


def check_claims(pack, source_dir):
    """Check source details and that every quote is on its cited page. Works before any prompt exists."""
    errors, cache = [], {}
    sources = {s["id"]: s for s in pack["sources"]}
    for s in pack["sources"]:
        errors += [f"Source {s['id']} is missing {key}" for key in ("title", "url", "version", "date", "status", "tier", "checked") if not s.get(key)]
        if s.get("why"):
            errors += [f"Recommended source {s['id']} needs a publisher"] * (not s.get("publisher"))
            errors += [f"Recommended source {s['id']} needs access: {', '.join(ACCESS)}"] * (s.get("access") not in ACCESS)
    for c in pack["claims"]:
        s = sources.get(c["source"])
        if not s or not s.get("file"):
            errors.append(f"Claim {c['id']} has no source file to check")
            continue
        if s["id"] not in cache:
            cache[s["id"]] = pages(source_dir / s["file"])
        text = cache[s["id"]]
        if c.get("page"):
            start = c.get("pdf_page") or int(c["page"]) + s.get("page_offset", 0)
            if not 1 <= start <= len(text):
                errors.append(f"Claim {c['id']}: page {c['page']} is outside the file")
            text = text[start - 1:start + (1 if c.get("spans_pages") else 0)]
        if not all(squash(q) in squash("".join(text)) for q in c["quote"].split(" ... ")):
            errors.append(f"Claim {c['id']}: quote not found at {s['id']} {c.get('page') or ''}")
    return errors


def is_date(text):
    try:
        return bool(re.fullmatch(r"\d{4}-\d\d-\d\d", text)) and bool(date.fromisoformat(text))
    except (TypeError, ValueError):
        return False


def file_id(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def output_log(pack, folder):
    """Compare each logged output with the file or cloud version that was reviewed.

    Returns [(label, [problems])], one for every flagged entry, and [(label, what the log says)]. Anything it can't
    read counts as a problem. It compares bytes and reads the log. It never opens a cloud item, plays anything or
    confirms that a review took place.
    """
    log = pack.get("review", {}).get("outputs", [])
    if not isinstance(log, list):
        return [("Output log", ["can't be read: outputs must be a list, so nothing in it counts as reviewed"])], []
    words = lambda v: " ".join(v.split()) if isinstance(v, str) else ""
    show = lambda v: words(v) or json.dumps(v, ensure_ascii=False)
    names = [words(o.get("name")) if isinstance(o, dict) else "" for o in log]
    problems, notes = [], []
    for n, (o, name) in enumerate(zip(log, names), 1):
        same = [k for k, other in enumerate(names, 1) if name and other.lower() == name.lower()]
        label = f"{name} (output {n})" if len(same) > 1 else name or f"Output {n}"
        if not isinstance(o, dict):
            problems.append((label, ["can't be read: each entry must be an object with its own fields"]))
            continue
        found = []
        if not name:
            found.append("has no name. Give it one as text")
        if len(same) > 1:
            found.append(f"has a name that outputs {', '.join(map(str, same))} share. Give each its own name")

        # What was reviewed
        kind = words(o.get("kind")).lower()
        parts = FULL_REVIEW.get(kind, ())
        if not parts:
            found.append(("has no kind" if o.get("kind") in (None, "") else f"has an unknown kind: {show(o['kind'])}") + f", so a full review can't be confirmed. Use {', '.join(FULL_REVIEW)}")
        checked, gaps = o.get("checked"), o.get("gaps")
        if not all(words(o.get(k)) for k in ("reviewed_by", "reviewed_on", "decision")):
            found.append("has not been reviewed. Do not share it. It needs reviewed_by, reviewed_on and decision as text")
        else:
            if checked is not None and not (isinstance(checked, list) and all(isinstance(x, str) for x in checked)):
                found.append("has a checked field that isn't a list of parts, so none of it counts")
                checked = []
            checked = [words(x).lower() for x in checked or []]
            strange = [x for x in checked if parts and x not in parts]
            if strange:
                found.append(f"lists parts that don't apply to this kind: {', '.join(strange)}")
            missed = [x for x in parts if x not in checked]
            if missed or words(gaps):
                detail = [f"not checked in full: {', '.join(missed)}"] * bool(missed) + [f"gaps: {words(gaps)}"] * bool(words(gaps))
                found.append(f"is only partly reviewed ({'; '.join(detail)}). Say so wherever it appears")
            if gaps is not None and not isinstance(gaps, str):
                found.append(f"has a gaps field that isn't text: {show(gaps)}. Treat the review as partial until it's fixed")
            if not is_date(o["reviewed_on"]):
                found.append(f"has a reviewed_on that isn't a YYYY-MM-DD date: {show(o['reviewed_on'])}")
            decision = words(o["decision"])
            if decision.lower() not in DECISIONS:
                found.append(f"has an unclear decision: {decision}. Use Approved, Needs correction or Rejected. It doesn't count as approved")
            elif decision.lower() != "approved":
                found.append(f"is marked {decision}. Do not share it")

        # Which file or cloud version it was
        file, sha, cloud = o.get("file"), o.get("sha256"), o.get("cloud")
        if not file and not cloud:
            found.append("isn't tied to a file or cloud version, so nobody can tell what was reviewed. Add file and sha256, or cloud")
        if file and not words(file):
            found.append("has a file field that isn't a path")
        elif file:
            path = folder / file
            try:
                now = file_id(path) if path.is_file() and path.stat().st_size else ""
                if not path.is_file():
                    found.append(f"points to a missing file: {file}. Its review can't be matched to anything")
                elif not now:
                    found.append(f"points to an empty file: {file}")
                elif not sha:
                    found.append("has no sha256 from the time of review, so later changes can't be seen")
                elif not (isinstance(sha, str) and re.fullmatch(r"[0-9a-fA-F]{64}", sha.strip())):
                    found.append("has a sha256 that isn't 64 hex characters, so the file can't be matched")
                elif now != sha.strip().lower():
                    found.append(f"has changed since its review: {file}. Review the current file")
                else:
                    notes.append((label, "the file matches the one logged"))
            except (OSError, ValueError) as e:
                found.append(f"points to a file that can't be read: {file} ({type(e).__name__})")
        if cloud and not isinstance(cloud, dict):
            found.append("has a cloud field that isn't an object with id, version and identity")
        elif cloud:
            version = words(cloud.get("version"))
            lacking = [k for k in ("id", "version") if not words(cloud.get(k))]
            if lacking:
                found.append(f"is a cloud item with no {' or '.join(lacking)} given as text")
            elif version.lower() in ("latest", "current", "newest"):
                lacking = ["fixed version"]
                found.append(f"gives \"{version}\" as its cloud version, which doesn't stay fixed. Use a version number, revision or creation time")
            if words(cloud.get("identity")).lower() == "manually verified" and words(cloud.get("verified_by")) and is_date(cloud.get("verified_on")):
                if not lacking:
                    notes.append((label, f"cloud identity manually verified by {words(cloud['verified_by'])} on {cloud['verified_on']}. The checker didn't open it and can't see later changes"))
            else:
                found.append("has an unverified cloud identity. Someone needs to open it, compare the id and version, and log their name and the date")
        if found:
            problems.append((label, found))
    return problems, notes


def check(pack_path, source_dir, extra=(), only=None):
    """Check a pack, or each of its versions. Returns the number of errors."""
    pack = json.loads(pack_path.read_text(encoding="utf-8"))
    total = 0
    names = [n for n in version_names(pack) if only in (None, n)]
    if not names:
        sys.exit(f"This pack has no {only} version")
    for name in names:
        if name:
            print(f"== {name} version")
        total += check_one(version(pack, name), pack_path, source_dir, extra)
    if names != [None] and only is None:
        used = set().union(*(used_claims(version(pack, n)) for n in names))
        for c in pack["claims"]:
            if c["id"] not in used:
                print("CHECK  ", f"Claim {c['id']} is mapped but unused in every version")
    return total


def check_one(pack, pack_path, source_dir, extra=()):
    errors, warnings = [], []
    name = pack.get("version")
    need = lambda ok, msg: None if ok else errors.append(msg)
    if not isinstance(pack.get("review", {}), dict):
        errors.append("review can't be read: it must be an object with steps, prompt and outputs")
        pack["review"] = {}
    core = pack["core"]
    library = [p for g in pack["library"] for p in g["items"]]
    items = core + library
    objectives = {o["id"] for o in pack["objectives"]}

    # Learning design
    need(pack.get("learner") and objectives, "Name the learner and at least one objective")
    need(core, "Core needs at least one step")
    need({o for p in core for o in p.get("objectives", [])} == objectives, "Core steps and objectives don't match")
    total = sum(p.get("minutes") or 0 for p in core)
    basis = pack.get("time_basis") if isinstance(pack.get("time_basis"), dict) else {}
    if any(p.get("minutes") for p in items) and not str(basis.get("learner") or "").strip():
        warnings.append("Prompts show minutes with nothing to support them. Leave minutes out, or say what supports them in time_basis.learner")
    need(not pack.get("setup_minutes") or str(basis.get("setup") or "").strip(), "setup_minutes needs time_basis.setup, such as a timed run. Otherwise leave it out")
    if any(p.get("minutes") for p in core) and not all(p.get("minutes") for p in core):
        warnings.append("Some core steps have no minutes, so the total is incomplete")
    reasons = pack.get("default_exceptions", {})
    defaults = design_defaults(core, total, pack["learner"]["minutes_available"], name)
    briefings = pack.get("briefings", [])
    points = [(b.get("title"), x) for b in briefings for x in b.get("points", [])]
    if name:
        defaults += version_defaults(pack, core)
        missing = [label for kind, label in REQUIRED.items() if kind not in {p["kind"] for p in core}]
        if missing and str(reasons.get("required_formats") or "").strip():
            defaults.append(("required_formats", f"The {name} core leaves out {', '.join(missing)}"))
        else:
            need(not missing, f"The {name} core needs {', '.join(missing)}. If the learner asked to leave one out, say why in default_exceptions.required_formats")
        need(points, f"The {name} version needs a briefing")
        need(name != "light" or "eli5" in pack["audiences"], "The light version needs an eli5 audience")
        for s in pack["sources"]:
            need(s.get("why"), f"Source {s['id']} needs a why line, so the page can show it with its status")
            if name == "light" and re.search(r"older|superseded|withdrawn|expired|replaced", s["status"], re.I):
                warnings.append(f"The light version includes {s['id']}, which is marked {s['status']}. Leave it to the full version unless the learner needs it")
    for p in items:
        if p["kind"] == "site" and not re.match(r"make (me )?an? .*?\bsite\b", p["core"], re.I):
            warnings.append(f"{p['id']}: a site starts in the chat, so begin its prompt with \"Make a site\"")
    need(set(reasons) <= DEFAULTS, f"default_exceptions can only name {', '.join(sorted(DEFAULTS))}")
    need(all(p.get("use_when") for p in library), "Every optional prompt needs a use_when line")
    need(len({p["id"] for p in items}) == len(items), "Prompt ids repeat")

    # Agent instruction
    agent = pack.get("agent")
    if agent is not None:
        ok = isinstance(agent, dict) and isinstance(agent.get("prompt"), str) and agent["prompt"].strip()
        need(ok, "agent needs a prompt as text")
        limits = agent.get("limits") if isinstance(agent, dict) else None
        need(isinstance(limits, list) and limits and all(isinstance(x, str) and x.strip() for x in limits), "agent needs limits: say what hasn't been tested or may not work")
        if not all(s.get("why") for s in pack["sources"]):
            warnings.append("Some sources have no why line, so the page won't show them as recommended")

    # Sources, claims and conflicts
    claims = {c["id"]: c for c in pack["claims"]}
    for p in items:
        need(p.get("claims"), f"{p['id']} has no claims")
        for c in p.get("claims", []):
            need(c in claims, f"{p['id']} cites unknown claim {c}")
    for title, x in points:
        need(str(x.get("text") or "").strip() and x.get("claims") and all(c in claims for c in x["claims"]), f"Briefing '{title}' has a point without text or mapped claims")
    status = {s["id"]: s["status"] for s in pack["sources"]}
    unsettled = lambda x: any(c in claims and re.search(r"propos|draft", status.get(claims[c]["source"], ""), re.I) for c in x.get("claims", []))
    for label, text, x in [(p["id"], " ".join([p["core"], *(pack["guards"].get(g, "") for g in p.get("guards", []))]), p) for p in items] + [(f"Briefing '{t}'", str(x.get("text") or ""), x) for t, x in points]:
        if unsettled(x) and not re.search(r"propos|draft", text, re.I):
            warnings.append(f"{label} uses a proposed or draft source without saying so")
    for c in pack["conflicts"]:
        need(c.get("status") and len(c.get("claims", [])) >= 1 and all(x in claims for x in c["claims"]), f"Conflict '{c['title']}' needs a status and mapped claims")
    need(pack.get("review", {}).get("steps") and pack["review"].get("prompt"), "Add the review step for generated outputs")
    problems, notes = output_log(pack, pack_path.parent)
    warnings += [f"'{name}' {text}" for name, found in problems for text in found]
    review_words = " ".join(pack.get("review", {}).get("steps", []) + [pack.get("review", {}).get("prompt", "")]).lower()
    if {"audio", "video"} & {p["kind"] for p in items} and "narration" not in review_words:
        warnings.append("The pack makes audio or video, but its review step doesn't cover the narration")
    errors += check_claims(pack, source_dir)
    used = used_claims(pack)
    warnings += [f"Claim {c} is mapped but unused" for c in claims if c not in used]

    # Known errors, in every audience version
    rules = list(pack.get("regression_rules", []))
    about = " ".join([pack["title"], pack.get("subtitle", "")] + [s["title"] for s in pack["sources"]])
    sets = rule_sets(extra)
    named = pack.get("rule_sets", [])
    applied = [name for name, group in sets.items() if name in named or re.search(group["applies_to"], about)]
    for name in applied:
        rules += sets[name]["rules"]
    for name in named:
        if name not in sets:
            warnings.append(f"Rule set '{name}' is not loaded, so its known errors were not checked. Add it with --rules")
    for p, versions in zip(items, composed(pack, items)):
        for text in versions:
            for r in rule_errors(rules, p["title"] + "\n" + text):
                errors.append(f"{p['id']} breaks {r}")
        if max(map(len, versions)) > 2600:
            warnings.append(f"{p['id']} is long ({max(map(len, versions))} characters)")
    reading = [(c["title"], c["text"]) for c in pack["conflicts"]] + [(p["id"], " ".join(p.get(k) or "" for k in ("why", "after", "answer", "use_when"))) for p in items] + [(c["id"], c["claim"]) for c in pack["claims"]] + [("review", pack.get("review", {}).get("prompt", ""))]
    reading += [(f"briefing {t}", str(x.get("text") or "")) for t, x in points] + [(p["id"], " ".join(p.get(k) or "" for k in ("settings", "fallback"))) for p in items]
    reading += [(f"source {s['id']}", s["why"]) for s in pack["sources"] if s.get("why")]
    if agent is not None and ok:
        # The rest of the instruction is built from parts checked above
        reading += [("agent instruction", agent["prompt"]), ("agent limits", " ".join(map(str, limits or [])))]
    for name, text in reading:
        errors += [f"{name} breaks {r}" for r in rule_errors([dict(r, require=[]) for r in rules], text)]

    # Numbers a person should trace by hand
    quoted = squash(" ".join(c["quote"] + c["claim"] for c in pack["claims"]))
    for p in items:
        loose = sorted({n for n in re.findall(r"\d+", p["core"]) if n not in quoted})
        if loose:
            warnings.append(f"{p['id']}: trace these numbers by hand: {', '.join(loose)}")

    for title, x in points:
        loose = sorted({n for n in re.findall(r"\d+", str(x.get("text") or "")) if n not in quoted})
        if loose:
            warnings.append(f"Briefing '{title}': trace these numbers by hand: {', '.join(loose)}")

    for e in dict.fromkeys(errors):
        print("ERROR  ", e)
    for name, message in defaults:
        reason = str(reasons.get(name) or "").strip()
        print("OVERRIDE" if reason else "DEFAULT", f"{message}. " + (f"Reason: {reason}" if reason else f"Change it, or give the learner's reason in default_exceptions.{name}"))
    for w in warnings:
        print("CHECK  ", w)
    print("NOTE   ", UNLISTED)
    for name, text in notes:
        print("NOTE   ", f"'{name}': {text}. Playback and the review itself aren't checked")
    print(f"{len(core)} core steps, {f"about {total} learner minutes" if total else "no learner time given"}; {len(library)} optional; {len(claims)} passages; rule sets: {', '.join(applied) or 'none'}; {len(set(errors))} errors")
    return len(errors)


def review_text(path, topic, extra=()):
    sets = rule_sets(extra)
    if topic not in sets:
        sys.exit(f"No rule set named '{topic}'. Loaded: {', '.join(sets) or 'none'}. Add one with --rules, or review by hand")
    rules = [r for r in sets[topic]["rules"] if not r.get("prompt_only")]
    broken = rule_errors(rules, " ".join(path.read_text(encoding="utf-8").split()))
    for r in rules:
        if r["id"] in broken:
            print(f"ERROR   {r['id']}: {r['why']} ({r['passage']})")
    print("Needs correction" if broken else "No known errors found in these words. Review the full output too: all narration, everything on screen, and whether they agree.")
    return len(broken)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pack", nargs="?", type=Path)
    ap.add_argument("--sources", type=Path)
    ap.add_argument("--review-text", type=Path)
    ap.add_argument("--topic")
    ap.add_argument("--rules", type=Path, action="append", default=[], help="optional rule set file or folder; repeat for more")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--version", choices=VERSIONS, help="check only this version of a pack that has two")
    ap.add_argument("--file-id", type=Path, metavar="FILE", help="print the sha256 to log when you review a generated file")
    a = ap.parse_args()
    if a.review_text:
        if not a.topic:
            ap.error("--review-text needs --topic")
        sys.exit(bool(review_text(a.review_text, a.topic, a.rules)))
    if a.file_id:
        if not a.file_id.is_file():
            ap.error(f"no such file: {a.file_id}")
        print(file_id(a.file_id))
        sys.exit(0)
    if a.self_test:
        sys.exit(bool(self_test(a.rules)))
    if not a.pack:
        ap.error("give a pack.json or --self-test")
    sys.exit(bool(check(a.pack, a.sources or a.pack.parent / "sources", a.rules, a.version)))
