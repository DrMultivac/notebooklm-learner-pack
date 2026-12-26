"""Run from the repository root: python -m unittest discover tests"""
import copy, hashlib, importlib.util, io, json, re, shutil, subprocess, sys, tempfile, unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SAMPLE = ROOT / "examples/sample-pack"
spec = importlib.util.spec_from_file_location("check_pack", ROOT / "scripts/check_pack.py")
check_pack = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check_pack)
sys.path.insert(0, str(ROOT / "scripts"))
import make_pack

LOANS = json.loads((ROOT / "references/regression/library-loans.json").read_text(encoding="utf-8"))["rules"]
ADDON = {"applies_to": "Harbor Kayak", "rules": [{
    "id": "kayak-count-is-not-a-limit", "why": "The trip count sets staffing. It limits no one.",
    "passage": "Invented Harbor Kayak Policy, Section 4", "forbid": ["trip limit"],
    "bad": ["Four trips is the trip limit."], "good": ["The trip count sets staffing."]}]}


def run(change=lambda p: None, rules=()):
    pack = json.loads((SAMPLE / "pack.json").read_text(encoding="utf-8"))
    change(pack)
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "pack.json"
        path.write_text(json.dumps(pack), encoding="utf-8")
        out = io.StringIO()
        with redirect_stdout(out):
            errors = check_pack.check(path, SAMPLE / "sources", rules)
    return errors, out.getvalue()


class Structure(unittest.TestCase):
    def fails(self, change, message):
        errors, out = run(change)
        self.assertGreater(errors, 0)
        self.assertIn(message, out)

    def test_sample_passes(self):
        self.assertEqual(run()[0], 0)

    def off_default(self, change, name, message):
        """Leaving a default warns, a reason turns the warning into a note, and neither is an error."""
        errors, out = run(change)
        self.assertEqual(errors, 0, out)
        self.assertRegex(out, rf"DEFAULT .*{message}")

        def explained(p):
            change(p)
            p["default_exceptions"] = {name: "The learner asked for this"}
        errors, out = run(explained)
        self.assertEqual(errors, 0, out)
        self.assertRegex(out, rf"OVERRIDE .*{message}.*Reason: The learner asked for this")

    @staticmethod
    def size(n):
        def change(p):
            last = p["core"].pop()
            extra = [dict(copy.deepcopy(p["core"][0]), id=f"X{i}", minutes=1) for i in range(max(0, n - 3))]
            p["core"] = (p["core"] + extra)[:n - 1] + [last]
        return change

    def test_core_size_is_a_default(self):
        for n in range(3, 8):
            errors, out = run(self.size(n))
            self.assertEqual(errors, 0, n)
            self.assertNotIn("DEFAULT", out)
        self.off_default(self.size(2), "steps", "Core has 2 steps")
        self.off_default(self.size(8), "steps", "Core has 8 steps.*overload")

    def test_29_step_core_still_shows_overload(self):
        self.off_default(self.size(29), "steps", "Core has 29 steps.*overload")

    def test_empty_core_fails(self):
        self.fails(lambda p: p.update(core=[]), "at least one step")

    def test_one_format_is_allowed(self):
        def audio_only(p):
            for step in p["core"]:
                step["kind"] = "audio"
        self.off_default(audio_only, "formats", "one format")
        self.off_default(audio_only, "recall", "no retrieval practice")

    def test_later_review_is_a_default(self):
        self.off_default(lambda p: p["core"][2].pop("delay_days"), "later_review", "no later review")

    def test_core_over_time_shows_overload(self):
        self.off_default(lambda p: p["core"][1].update(minutes=90), "time", "minutes and the learner has 20.*overload")

    def test_blank_reason_does_not_count(self):
        def change(p):
            self.size(2)(p)
            p["default_exceptions"] = {"steps": " "}
        self.assertIn("DEFAULT", run(change)[1])

    def test_exceptions_cannot_waive_accuracy(self):
        self.fails(lambda p: p.update(default_exceptions={"accuracy": "Skip"}), "can only name")

        def change(p):
            p["default_exceptions"] = dict.fromkeys(("steps", "time", "formats", "recall", "later_review"), "Asked for")
            p["claims"][0]["quote"] = "Not in the source."
        self.fails(change, "quote not found")

    def test_large_optional_library_passes(self):
        def grow(p):
            item = p["library"][0]["items"][0]
            p["library"][0]["items"] = [dict(copy.deepcopy(item), id=f"L{i}") for i in range(29)]
            p["library_open"] = True
        self.assertEqual(run(grow)[0], 0)

    def test_empty_library_passes(self):
        self.assertEqual(run(lambda p: p.update(library=[]))[0], 0)

    def test_uncovered_objective_fails(self):
        self.fails(lambda p: p["objectives"].append({"id": "new", "text": "New"}), "objectives don't match")

    def test_source_needs_date(self):
        self.fails(lambda p: p["sources"][0].pop("date"), "missing date")

    def test_altered_quote_fails(self):
        self.fails(lambda p: p["claims"][0].update(quote="A cardholder may borrow one telescope for 21 days."), "quote not found")

    def test_unmapped_claim_fails(self):
        self.fails(lambda p: p["core"][0].update(claims=["nope"]), "unknown claim")

    def test_conflict_needs_status(self):
        self.fails(lambda p: p["conflicts"][0].pop("status"), "needs a status")

    def test_review_step_required(self):
        self.fails(lambda p: p.pop("review"), "Add the review step")

    def test_unreviewed_output_is_flagged(self):
        _, out = run(lambda p: p["review"].update(outputs=[{"name": "Slide draft"}]))
        self.assertIn("Do not share it", out)

    def test_video_review_must_cover_narration_screen_and_match(self):
        done = {"name": "Loan video", "kind": "video", "reviewed_by": "Ana", "reviewed_on": "2026-01-02", "decision": "Approved",
                "file": str(ROOT / "SKILL.md"), "sha256": check_pack.file_id(ROOT / "SKILL.md")}  # any real file will do
        def check(**extra):
            errors, out = run(lambda p: p["review"].update(outputs=[dict(done, **extra)]))
            self.assertEqual(errors, 0, out)  # a gap is reported; it doesn't block the pack
            return out
        self.assertIn("not checked in full: narration, screen, match", check())
        self.assertIn("not checked in full: narration, match", check(checked=["screen"]))
        full = ["narration", "screen", "match"]
        self.assertNotIn("CHECK   'Loan video'", check(checked=full))
        self.assertIn("gaps: last two minutes", check(checked=full, gaps="last two minutes"))
        self.assertIn("not checked in full: narration)", check(kind="audio"))
        self.assertNotIn("CHECK   'Loan video'", check(kind="audio", checked=["narration"]))

    def test_audio_pack_needs_narration_in_review_step(self):
        def change(p):
            p["core"][1]["kind"] = "audio"
            p["review"] = {"steps": ["Match every number and label."], "prompt": "List every claim in the visual."}
        self.assertIn("doesn't cover the narration", run(change)[1])
        self.assertNotIn("doesn't cover the narration", run(lambda p: p["core"][1].update(kind="audio"))[1])


class Regression(unittest.TestCase):
    def test_every_rule_example(self):
        for r in LOANS:
            self.assertTrue(r["bad"] and r["good"] and r["passage"], r["id"])
            for text in r["bad"]:
                self.assertTrue(check_pack.rule_errors([r], text), f"{r['id']} missed: {text}")
            for text in r["good"]:
                self.assertFalse(check_pack.rule_errors([r], text), f"{r['id']} false alarm: {text}")

    def test_rules_apply_only_to_their_topic(self):
        def change(p, title):
            p["title"] = title
            p["core"][1]["core"] += " Three late returns block the next loan."
        errors, out = run(lambda p: change(p, "Learn the telescope loan policy"))
        self.assertGreater(errors, 0)
        self.assertIn("loan-late-count-is-not-a-limit", out)
        errors, out = run(lambda p: change(p, "Learn the garden policy"))
        self.assertEqual(errors, 0, out)
        self.assertIn("rule sets: none", out)

    def test_generated_text_review(self):
        def review(text):
            with tempfile.TemporaryDirectory() as d:
                path = Path(d) / "words.txt"
                path.write_text(text, encoding="utf-8")
                out = io.StringIO()
                with redirect_stdout(out):
                    return check_pack.review_text(path, "library-loans"), out.getvalue()
        errors, out = review("The loan period is 10 days. One renewal each. Penalty for every late return.")
        self.assertEqual(errors, 3, out)
        # prompt_only rules don't apply to a finished visual.
        self.assertEqual(review("Late-return count: used to plan purchases.")[0], 0)


class AddOn(unittest.TestCase):
    """Rule sets kept outside the skill are optional."""
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.folder = Path(d.name)
        self.file = self.folder / "kayak.json"
        self.file.write_text(json.dumps(ADDON), encoding="utf-8")

    @staticmethod
    def kayak(p):
        p["title"] = "Harbor Kayak rules"
        p["rule_sets"] = ["kayak"]
        p["core"][1]["core"] += " Show the trip limit."

    def test_add_on_applies_from_a_file_or_folder(self):
        for place in (self.file, self.folder):
            errors, out = run(self.kayak, [place])
            self.assertGreater(errors, 0)
            self.assertIn("kayak-count-is-not-a-limit", out)
            self.assertNotIn("is not loaded", out)

    def test_without_add_on_other_checks_run_and_the_gap_is_stated(self):
        errors, out = run(self.kayak)
        self.assertEqual(errors, 0, out)
        self.assertIn("Rule set 'kayak' is not loaded, so its known errors were not checked", out)

        def broken(p):
            self.kayak(p)
            p["claims"][0]["quote"] = "Not in the source."
        errors, out = run(broken)
        self.assertGreater(errors, 0)
        self.assertIn("quote not found", out)

    def test_add_on_leaves_other_topics_alone(self):
        errors, out = run(rules=[self.file])
        self.assertEqual(errors, 0, out)
        self.assertIn("rule sets: library-loans;", out)

    def test_command_line(self):
        def cli(*args):
            r = subprocess.run([sys.executable, ROOT / "scripts/check_pack.py", *args], capture_output=True, text=True)
            return r.returncode, r.stdout + r.stderr
        words = self.folder / "words.txt"
        words.write_text("Trip limit: four", encoding="utf-8")
        self.assertEqual(cli("--self-test")[0], 0)
        code, out = cli("--self-test", "--rules", self.file)
        self.assertEqual(code, 0, out)
        self.assertIn("kayak", out)
        code, out = cli("--review-text", words, "--topic", "kayak", "--rules", self.file)
        self.assertEqual(code, 1)
        self.assertIn("kayak-count-is-not-a-limit", out)
        code, out = cli("--review-text", words, "--topic", "kayak")
        self.assertEqual(code, 1)
        self.assertIn("No rule set named 'kayak'", out)
        code, out = cli("--self-test", "--rules", self.folder / "missing.json")
        self.assertEqual(code, 1)
        self.assertIn("not found", out)

    def test_works_with_no_rule_sets_at_all(self):
        bundled = check_pack.REGRESSION
        self.addCleanup(setattr, check_pack, "REGRESSION", bundled)
        check_pack.REGRESSION = self.folder / "none"
        errors, out = run()
        self.assertEqual(errors, 0, out)
        self.assertIn("rule sets: none", out)


class MakePack(unittest.TestCase):
    """One command checks everything, and lists only what still needs reading."""

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.dir)
        shutil.copytree(SAMPLE / "sources", self.dir / "sources")
        self.pack = json.loads((SAMPLE / "pack.json").read_text(encoding="utf-8"))
        self.save()

    def save(self):
        (self.dir / "pack.json").write_text(json.dumps(self.pack), encoding="utf-8")

    def run_it(self, *args):
        out = io.StringIO()
        with redirect_stdout(out):
            code = make_pack.main([str(self.dir / "pack.json"), *args])
        return code, out.getvalue()

    def todo(self):
        code, out = self.run_it()
        self.assertEqual(code, 0, out)
        return int(re.search(r"To review: (\d+) of", out)[1]), (self.dir / "to-review.md").read_text(encoding="utf-8")

    def test_everything_is_listed_until_someone_reviews_it(self):
        count, _ = self.todo()
        self.assertGreater(count, len(self.pack["claims"]))
        self.assertEqual(self.todo()[0], count)  # building twice is not a review
        self.run_it("--reviewed-by", "Sam")
        self.assertEqual(self.todo()[0], 0)

    def test_changed_limit_returns_every_prompt_that_uses_it(self):
        self.run_it("--reviewed-by", "Sam")
        self.pack["guards"]["late"] += " It covers all branches."
        self.save()
        items = self.pack["core"] + [p for g in self.pack["library"] for p in g["items"]]
        count, text = self.todo()
        self.assertEqual(count, sum("late" in p.get("guards", []) for p in items))
        self.assertIn("It covers all branches.", text)

    def test_changed_fact_returns_with_its_prompts(self):
        self.run_it("--reviewed-by", "Sam")
        claim = self.pack["claims"][0]
        claim["claim"] += " This is new."
        self.save()
        _, text = self.todo()
        self.assertIn("This is new.", text)
        for p in self.pack["core"]:
            self.assertEqual(f"### {p['id']}:" in text, claim["id"] in p["claims"], p["id"])

    def test_changed_source_file_returns_its_facts(self):
        self.run_it("--reviewed-by", "Sam")
        source = next(s for s in self.pack["sources"] if s["id"] == self.pack["claims"][0]["source"])
        with open(self.dir / "sources" / source["file"], "a", encoding="utf-8") as f:
            f.write("\nA later note.\n")
        _, text = self.todo()
        for c in self.pack["claims"]:
            self.assertEqual(f"| {c['id']} |" in text, c["source"] == source["id"], c["id"])

    def test_changed_page_input_returns_only_the_page(self):
        (self.dir / "logo.svg").write_text("<svg/>")
        self.pack["theme"]["logo"] = "logo.svg"
        self.pack["sources"].append(dict(self.pack["sources"][0], id="extra", short="Extra"))  # no fact cites it
        start = copy.deepcopy(self.pack)
        def order(p): p["core"].insert(0, p["core"].pop(1))
        def heading(p): p["library"][0]["need"] += " today"
        def uncited(p): p["sources"][-1]["status"] = "Older"
        def logo(p): (self.dir / "logo.svg").write_text("<svg></svg>")
        for change in (order, heading, uncited, logo):
            self.pack = copy.deepcopy(start)
            self.save()
            self.run_it("--reviewed-by", "Sam")
            change(self.pack)
            self.save()
            count, text = self.todo()
            self.assertEqual((count, "## Page" in text), (1, True), change.__name__)

    def test_cited_source_details_return_the_page_and_its_facts(self):
        for key in ("status", "version", "date", "checked", "title", "url"):
            self.pack["sources"][0][key] = "before"
            self.save()
            self.run_it("--reviewed-by", "Sam")
            self.pack["sources"][0][key] = "after"
            self.save()
            _, text = self.todo()
            self.assertIn("## Page", text, key)
            for c in self.pack["claims"]:
                self.assertEqual(f"| {c['id']} |" in text, c["source"] == self.pack["sources"][0]["id"], (key, c["id"]))

    def log(self, **entry):
        """Build with one fully reviewed video in the log and return its CHECK lines, NOTE lines and reading list."""
        self.pack["review"]["outputs"] = [dict({"name": "Clip", "kind": "video", "reviewed_by": "Sam", "reviewed_on": "2026-01-02",
                                                "decision": "Approved", "checked": ["narration", "screen", "match"]}, **entry)]
        self.save()
        code, out = self.run_it("--reviewed-by", "Sam")
        self.assertEqual(code, 0, out)  # flagged, but the page still builds
        lines = out.splitlines()
        return ([x for x in lines if x.startswith("CHECK   'Clip'")], [x for x in lines if x.startswith("NOTE    'Clip'")],
                (self.dir / "to-review.md").read_text(encoding="utf-8"))

    def test_local_output_is_tied_to_its_bytes(self):
        clip = self.dir / "clip.mp4"
        clip.write_bytes(b"first cut")
        local = {"file": "clip.mp4", "sha256": check_pack.file_id(clip)}
        checks, notes, text = self.log(**local)
        self.assertEqual((checks, len(notes)), ([], 1))
        self.assertNotIn("**Clip**", text)
        checks, _, text = self.log(**local, checked=["screen"])
        self.assertIn("partly reviewed", checks[0])
        clip.write_bytes(b"other cut")  # same length
        checks, notes, text = self.log(**local)
        self.assertIn("has changed since its review", checks[0])
        self.assertEqual(notes, [])
        self.assertIn("has changed since its review", text)
        self.assertEqual(len(self.log(**local, checked=["screen"])[0]), 2)  # partial and changed are both reported
        clip.write_bytes(b"")
        self.assertIn("empty file", self.log(**local)[0][0])
        clip.unlink()
        self.assertIn("missing file", self.log(**local)[0][0])
        clip.write_bytes(b"first cut")
        self.assertIn("no sha256", self.log(file="clip.mp4")[0][0])
        self.assertIn("isn't tied to a file or cloud version", self.log()[0][0])

    def test_bad_log_entries_are_flagged_one_by_one(self):
        (self.dir / "clip.mp4").write_bytes(b"cut")
        good = {"name": "Clip", "kind": "video", "reviewed_by": "Sam", "reviewed_on": "2026-01-02", "decision": "Approved",
                "checked": ["narration", "screen", "match"], "file": "clip.mp4", "sha256": check_pack.file_id(self.dir / "clip.mp4")}
        def flagged(log):
            found, _ = check_pack.output_log({"review": {"outputs": log}}, self.dir)
            return found
        self.assertEqual(flagged([good]), [])
        for kind, parts in check_pack.FULL_REVIEW.items():
            self.assertEqual(flagged([dict(good, kind=kind, checked=list(parts))]), [], kind)
            self.assertEqual(len(flagged([dict(good, kind=kind, checked=[])])), 1, kind)
        junk = (None, 0, 1, 1.5, True, False, "", "  ", "x", [], ["x"], [None], {}, {"x": 1}, "narration, screen, match")
        optional = {("gaps", repr(v)) for v in (None, "", "  ")} | {("cloud", repr(v)) for v in (None, 0, False, "", [], {})}
        for field in (*good, "gaps", "cloud"):
            for value in junk:
                if (field, repr(value)) in optional or (field in ("name", "reviewed_by") and isinstance(value, str) and value.strip()):
                    continue  # these are allowed values
                self.assertEqual(len(flagged([dict(good, **{field: value})])), 1, (field, value))
        for value in junk:
            self.assertEqual(len(flagged([value])), 1, value)
            if not isinstance(value, list):
                self.assertEqual(len(flagged(value)), 1, value)
        for decision in ("Needs correction", "Rejected", "Not approved", "Approved with changes"):
            self.assertEqual(len(flagged([dict(good, decision=decision)])), 1, decision)

    def test_shared_names_never_hide_an_entry(self):
        done = {"kind": "audio", "reviewed_by": "Sam", "reviewed_on": "2026-01-02", "decision": "Approved"}
        log = [dict(done, name="Clip", gaps="first minute"), dict(done, name=" clip ", gaps="last minute"), dict(done, gaps="middle")]
        found, _ = check_pack.output_log({"review": {"outputs": log}}, self.dir)
        self.assertEqual([label for label, _ in found], ["Clip (output 1)", "clip (output 2)", "Output 3"])
        for (_, text), words in zip(found, ("first minute", "last minute", "middle")):
            self.assertIn(words, " ".join(text))

    def test_unreadable_review_block_stops_the_build_plainly(self):
        for value in (None, [], "x", 3):
            self.pack["review"] = value
            self.save()
            code, out = self.run_it()
            self.assertEqual(code, 1, value)
            self.assertIn("review can't be read", out)

    def test_every_run_says_unlisted_outputs_are_not_covered(self):
        _, out = self.run_it()
        self.assertIn("can't find an output nobody listed", out)
        self.assertIn("can't find an output nobody listed", (self.dir / "to-review.md").read_text(encoding="utf-8"))

    def test_cloud_output_needs_fixed_version_and_says_who_verified_it(self):
        good = {"id": "clip-1", "version": "created 2026-01-02 09:14", "identity": "manually verified", "verified_by": "Sam", "verified_on": "2026-01-02"}
        checks, notes, _ = self.log(cloud=good)
        self.assertEqual(checks, [])
        self.assertIn("manually verified by Sam", notes[0])
        self.assertIn("didn't open it", notes[0])
        for change, words in (({"version": ""}, "no version"), ({"id": None}, "no id"), ({"version": "Latest"}, "doesn't stay fixed"),
                              ({"identity": "unverified"}, "unverified cloud identity"), ({"identity": "verified"}, "unverified cloud identity"), ({"verified_by": ""}, "unverified cloud identity")):
            checks, notes, _ = self.log(cloud=dict(good, **change))
            self.assertIn(words, " ".join(checks), change)
            self.assertEqual(notes, [], change)

    def test_file_id_matches_sha256(self):
        r = subprocess.run([sys.executable, str(ROOT / "scripts/check_pack.py"), "--file-id", str(self.dir / "pack.json")], capture_output=True, text=True)
        self.assertEqual((r.returncode, r.stdout.strip()), (0, hashlib.sha256((self.dir / "pack.json").read_bytes()).hexdigest()))

    def test_partial_review_records_only_what_was_named(self):
        total, _ = self.todo()
        first = self.pack["core"][0]["id"]
        self.run_it("--reviewed-by", "Sam", "--only", first)
        self.assertEqual(self.todo()[0], total - 1)
        code, out = self.run_it("--reviewed-by", "Sam", "--only", "no-such-id")
        self.assertEqual(code, 1, out)
        self.assertEqual(self.todo()[0], total - 1)

    def test_past_review_never_skips_a_check(self):
        self.run_it("--reviewed-by", "Sam")
        (self.dir / "learner-pack.html").unlink()
        rule = self.dir / "extra.json"
        word = self.pack["core"][0]["core"].split()[0]
        rule.write_text(json.dumps({"applies_to": ".", "rules": [{"id": "new-rule", "why": "x", "passage": "x", "forbid": [word], "bad": [word], "good": [""]}]}))
        code, out = self.run_it("--rules", str(rule))
        self.assertEqual(code, 1)
        self.assertIn("breaks new-rule", out)
        self.pack["claims"][0]["quote"] += " with words that are not there"
        self.save()
        code, out = self.run_it()
        self.assertEqual(code, 1)
        self.assertIn("quote not found", out)
        self.assertFalse((self.dir / "learner-pack.html").exists())

    def test_facts_can_be_checked_before_prompts_exist(self):
        self.pack = {k: self.pack[k] for k in ("title", "sources", "claims")}
        self.save()
        code, out = self.run_it("--facts")
        self.assertEqual(code, 0, out)
        text = (self.dir / "to-review.md").read_text(encoding="utf-8")
        for c in self.pack["claims"]:
            self.assertIn(c["quote"], text)
        self.pack["claims"][0]["quote"] = "Never written"
        self.save()
        self.assertEqual(self.run_it("--facts")[0], 1)

    def test_dropped_limit_is_pointed_out(self):
        c = self.pack["claims"][0]
        pack = {"title": "T", "sources": self.pack["sources"], "claims": [dict(c, claim="Loans renew.", quote="Loans renew only if nobody is waiting.")]}
        self.assertIn("may leave out", make_pack.reading_list(pack, {f"fact:{c['id']}"}, 1))


class Agent(unittest.TestCase):
    """The agent instruction, recommended sources and honest times."""
    @staticmethod
    def brief(change=lambda p: None, lens="newbie"):
        pack = json.loads((SAMPLE / "pack.json").read_text(encoding="utf-8"))
        change(pack)
        code = (ROOT / "scripts/compose.js").read_text(encoding="utf-8") + "const [P,l]=JSON.parse(require('fs').readFileSync(0,'utf8'));console.log(JSON.stringify([agentBrief(P,l),P.core.map(p=>compose(P,p,l))]))"
        done = subprocess.run(["node", "-e", code], input=json.dumps([pack, lens]), capture_output=True, text=True, check=True)
        return pack, *json.loads(done.stdout)

    def test_instruction_carries_sources_limits_prompts_and_review(self):
        for lens in ("newbie", "staff"):
            pack, text, prompts = self.brief(lens=lens)
            for s in pack["sources"]:
                for part in (s["title"], s["publisher"], "version " + s["version"], s["date"], s["status"], s["file"]):
                    self.assertIn(part, text)
            for part in prompts + [pack["guards"]["late"], pack["source_check"], pack["conflicts"][0]["text"], pack["review"]["prompt"]]:
                self.assertIn(part, text)

    def test_instruction_gives_link_unless_learner_supplies_file(self):
        def change(p):
            p["sources"][0].update(access="open", url="https://example.org/policy")
            p["sources"][1].update(access="sign-in", url="https://example.org/guide")
        text = self.brief(change)[1]
        self.assertIn("https://example.org/policy", text)
        self.assertNotIn("I’ll give you this file", text)
        self.assertIn("https://example.org/guide (needs a sign-in, so ask me)", text)

    def test_instruction_keeps_recall_review_and_generation_honest(self):
        text = self.brief()[1]
        for part in ("for me: start it in chat", "leave the answers for me", "may not generate outputs", "Don’t approve your own outputs", "private notebook", "Ask me before you sign in"):
            self.assertIn(part, text)

    def test_agent_needs_prompt_and_limits(self):
        for bad in ({}, "run it", {"prompt": " ", "limits": ["x"]}, {"prompt": "Run it", "limits": []}, {"prompt": "Run it", "limits": "none"}):
            errors, out = run(lambda p: p.update(agent=bad))
            self.assertGreater(errors, 0, bad)
            self.assertIn("agent needs", out)

    def test_agent_text_is_checked_against_known_errors(self):
        rule = {"id": "no-cap", "why": "", "passage": "", "forbid": ["loan cap"], "bad": [], "good": []}
        for place in ("prompt", "limits", "why"):
            def change(p):
                p["regression_rules"] = [rule]
                if place == "why":
                    p["sources"][0]["why"] = "Sets the loan cap."
                else:
                    p["agent"][place] = "Explain the loan cap." if place == "prompt" else ["The loan cap is untested."]
            errors, out = run(change)
            self.assertGreater(errors, 0, place)
            self.assertIn("breaks no-cap", out)

    def test_recommended_source_needs_publisher_and_access(self):
        for key, value in (("publisher", ""), ("access", ""), ("access", "somewhere")):
            errors, out = run(lambda p: p["sources"][0].update({key: value}))
            self.assertGreater(errors, 0)
            self.assertIn(f"needs {'a publisher' if key == 'publisher' else 'access'}", out)

    def test_unsupported_times_are_flagged(self):
        self.assertIn("no learner time given", run()[1])
        timed = lambda p: [s.update(minutes=4) for s in p["core"]]
        self.assertIn("nothing to support them", run(timed)[1])

        def supported(p):
            timed(p)
            p["time_basis"] = {"learner": "One timed run by a volunteer"}
        errors, out = run(supported)
        self.assertEqual(errors, 0)
        self.assertNotIn("nothing to support them", out)
        self.assertIn("about 12 learner minutes", out)
        self.assertIn("total is incomplete", run(lambda p: p["core"][0].update(minutes=4))[1])

    def test_setup_time_is_separate_and_needs_a_basis(self):
        errors, out = run(lambda p: p.update(setup_minutes=30, time_basis={"learner": "Timed"}))
        self.assertGreater(errors, 0)
        self.assertIn("setup_minutes needs time_basis.setup", out)
        errors, out = run(lambda p: p.update(setup_minutes=30, time_basis={"setup": "Timed run"}))
        self.assertEqual(errors, 0)
        self.assertIn("no learner time given", out)

    def test_older_pack_without_new_fields_passes(self):
        def older(p):
            p.pop("agent")
            for s in p["sources"]:
                for k in ("why", "publisher", "access"):
                    s.pop(k)
            for s in p["core"]:
                s["minutes"] = 5
        self.assertEqual(run(older)[0], 0)

    def test_sample_page_is_current(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "page.html"
            subprocess.run([sys.executable, ROOT / "scripts/build_pack.py", SAMPLE / "pack.json", out], check=True, capture_output=True)
            self.assertIn("without running the source check", out.read_text(encoding="utf-8"))
            shutil.copytree(SAMPLE, Path(d) / "s")
            subprocess.run([sys.executable, ROOT / "scripts/make_pack.py", Path(d) / "s/pack.json", "--out", out], check=True, capture_output=True)
            self.assertEqual(out.read_text(encoding="utf-8"), (SAMPLE / "learner-pack.html").read_text(encoding="utf-8"))

    def test_one_version_page_builds_without_the_checker(self):
        with tempfile.TemporaryDirectory() as d:
            for f in ("scripts/build_pack.py", "scripts/compose.js", "assets/pack-template.html"):
                (Path(d) / f).parent.mkdir(exist_ok=True)
                shutil.copy(ROOT / f, Path(d) / f)
            subprocess.run([sys.executable, Path(d) / "scripts/build_pack.py", SAMPLE / "pack.json", Path(d) / "page.html"], check=True, capture_output=True)

    def test_skill_does_not_claim_connector_generation(self):
        guide = (ROOT / "references/agent-workflow.md").read_text(encoding="utf-8")
        self.assertIn("None of those tools makes Studio outputs", guide)
        self.assertIn("refused as early access only", guide)
        self.assertIn("Don't say the connector can, or that it did", guide)


PAIR = ROOT / "examples/light-and-full"
FIVE = {"audio", "site", "comic", "infographic", "deck"}


class Versions(unittest.TestCase):
    """One set of checked facts, a light version and a full lesson."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name) / "pair"
        shutil.copytree(PAIR, self.dir)
        self.pack = json.loads((self.dir / "pack.json").read_text(encoding="utf-8"))

    def run_check(self, change=lambda p: None, only=None):
        pack = copy.deepcopy(self.pack)
        change(pack)
        (self.dir / "pack.json").write_text(json.dumps(pack), encoding="utf-8")
        out = io.StringIO()
        with redirect_stdout(out):
            errors = check_pack.check(self.dir / "pack.json", self.dir / "sources", (), only)
        return errors, out.getvalue()

    def make(self, *args):
        out = io.StringIO()
        with redirect_stdout(out):
            code = make_pack.main([str(self.dir / "pack.json"), *args])
        return code, out.getvalue()

    def drop(self, name, kind):
        def change(p):
            v = p["versions"][name]
            v["core"] = [s for s in v["core"] if s["kind"] != kind]
        return change

    def test_both_versions_pass_on_their_defaults(self):
        errors, out = self.run_check()
        self.assertEqual(errors, 0, out)
        self.assertNotIn("DEFAULT", out)
        self.assertNotIn("without saying so", out)

    def test_each_required_format_is_enforced_in_each_version(self):
        for name in ("light", "full"):
            for kind in FIVE:
                errors, out = self.run_check(self.drop(name, kind), name)
                self.assertGreater(errors, 0)
                self.assertIn(f"needs {check_pack.REQUIRED[kind]}", out)

    def test_learner_can_ask_to_leave_a_format_out(self):
        def change(p):
            self.drop("light", "comic")(p)
            p["versions"]["light"]["default_exceptions"] = {"required_formats": "The learner asked for no comics"}
        errors, out = self.run_check(change, "light")
        self.assertEqual(errors, 0, out)
        self.assertRegex(out, "OVERRIDE .*Comic.*no comics")

    def test_light_is_curated_plain_and_keeps_every_open_question(self):
        light, full = (check_pack.version(self.pack, n) for n in ("light", "full"))
        self.assertEqual(light["default_audience"], "eli5")
        self.assertNotIn("Older", {s["status"] for s in light["sources"]})
        self.assertIn("Older", {s["status"] for s in full["sources"]})
        self.assertEqual([c["title"] for c in light["conflicts"]], [c["title"] for c in full["conflicts"]])
        self.assertGreater(len(full["core"]), len(light["core"]))
        self.assertEqual({b["sitting"] for b in full["briefings"]} - {p["sitting"] for p in full["core"]}, set())

    def test_prompt_cannot_use_a_source_the_version_leaves_out(self):
        errors, out = self.run_check(lambda p: p["versions"]["light"]["core"][1]["claims"].append("oldrate"), "light")
        self.assertGreater(errors, 0)
        self.assertIn("unknown claim oldrate", out)

    def test_versions_cannot_change_shared_parts(self):
        for key in ("claims", "guards", "conflicts", "review"):
            with self.assertRaises(SystemExit):
                self.run_check(lambda p: p["versions"]["light"].update({key: []}))
        with self.assertRaises(SystemExit):
            self.run_check(lambda p: p["versions"]["light"].update(source_ids=["policy", "nope"]))

    def test_briefing_lines_need_checked_facts(self):
        errors, out = self.run_check(lambda p: p["versions"]["full"].update(briefings=[]))
        self.assertIn("needs a briefing", out)
        errors, out = self.run_check(lambda p: p["versions"]["full"]["briefings"][0]["points"][0].update(claims=[]))
        self.assertGreater(errors, 0)
        self.assertIn("point without text or mapped claims", out)

    def test_proposed_source_must_be_called_proposed(self):
        def change(p):
            p["versions"]["light"]["briefings"][0]["points"][2]["text"] = "The yearly limit is 30."
        self.assertIn("proposed or draft source without saying so", self.run_check(change, "light")[1])

    def test_site_prompt_starts_in_chat(self):
        for name in ("light", "full"):
            for p in self.pack["versions"][name]["core"]:
                if p["kind"] == "site":
                    self.assertTrue(p["core"].startswith("Make a site"))
        def change(p):
            next(s for s in p["versions"]["light"]["core"] if s["kind"] == "site")["core"] = "Show a calculator."
        self.assertIn('begin its prompt with "Make a site"', self.run_check(change, "light")[1])

    def test_pages_are_current_linked_and_show_their_limits(self):
        self.assertEqual(self.make()[0], 0)
        for name, other in (("light", "full"), ("full", "light")):
            page = (self.dir / f"learner-pack-{name}.html").read_text(encoding="utf-8")
            self.assertEqual(page, (PAIR / f"learner-pack-{name}.html").read_text(encoding="utf-8"))
            for text in (f"learner-pack-{other}.html", "No person has reviewed this pack yet", "Plus MCP", "On your own", "has no tool that makes audio, sites, comics, infographics or slides"):
                self.assertIn(text, page)

    def test_reading_a_fact_counts_for_both_versions_but_a_prompt_only_for_its_own(self):
        self.make("--reviewed-by", "Test Reader", "--only", "earn,L4")
        light, full = ((self.dir / f"to-review-{n}.md").read_text(encoding="utf-8") for n in ("light", "full"))
        self.assertNotIn("| earn |", light + full)
        self.assertNotIn("### L4:", light)
        self.assertIn("### F4:", full)
        page = (self.dir / "learner-pack-light.html").read_text(encoding="utf-8")
        self.assertRegex(page, r"2 of \d+ items read by Test Reader")
        self.assertIn("The rest haven't been reviewed by a person", page)

    def test_every_step_says_where_to_paste_it(self):
        code = (ROOT / "scripts/compose.js").read_text() + "console.log(JSON.stringify(JSON.parse(require('fs').readFileSync(0)).map(howTo)))"
        steps = [p for v in self.pack["versions"].values() for p in v["core"]]
        for p, how in zip(steps, json.loads(subprocess.run(["node", "-e", code], input=json.dumps(steps), capture_output=True, text=True, check=True).stdout)):
            self.assertIn("chat" if p["kind"] in ("site", "chat", "pretest") else "Studio", how[0])
            if p["kind"] in FIVE:
                self.assertEqual(len(how), 3, p["id"])

    def test_original_eli5_wording_is_kept(self):
        guide = (ROOT / "references/audience-lenses.md").read_text(encoding="utf-8")
        saved = json.loads(guide.split("```json\n")[1].split("```")[0])["eli5"]
        self.assertEqual(saved, self.pack["audiences"]["eli5"])
        for key, words in (("all", "concrete analogies (recipes, schools, neighborhoods, sports)"), ("deck", "Use a concrete analogy on every slide."),
                           ("audio", "Conversational, plain language."), ("video", "a ball game, a recipe, a neighborhood"), ("quiz", "obviously wrong rather than tricky")):
            self.assertIn(words, saved[key])


class Files(unittest.TestCase):
    def test_page_builds_without_review_log(self):
        with tempfile.TemporaryDirectory() as d:
            pack = json.loads((SAMPLE / "pack.json").read_text(encoding="utf-8"))
            pack["review"]["outputs"] = [{"name": "PRIVATE LOG"}]
            src, out = Path(d) / "pack.json", Path(d) / "pack.html"
            src.write_text(json.dumps(pack), encoding="utf-8")
            subprocess.run([sys.executable, ROOT / "scripts/build_pack.py", src, out], check=True, capture_output=True)
            page = out.read_text(encoding="utf-8")
        self.assertIn(pack["title"], page)
        self.assertNotIn("PRIVATE LOG", page)
        self.assertNotRegex(page, r"/\*(DATA|FONTS|THEME|COMPOSE)\*/")

    def test_skill_has_no_quota_or_dead_paths(self):
        text = "".join(p.read_text(encoding="utf-8") for p in [ROOT / "SKILL.md", *(ROOT / "references").glob("*.md")])
        self.assertNotRegex(text, r"/sessions/|computer://|exactly 29|YOUR-HANDLE")
        for name in re.findall(r"`((?:references|scripts|assets)/[\w./-]+)`", text):
            self.assertTrue((ROOT / name).exists(), name)


if __name__ == "__main__":
    unittest.main()
