"""Regression tests for evidence boundaries, report references, and verdict rules."""

import copy
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1] / "skills" / "intentweft" / "scripts" / "evidence.py"
SPEC = importlib.util.spec_from_file_location("intentweft_evidence", SCRIPT)
evidence = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(evidence)


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        # Match resolved helper paths when Windows exposes a short temporary-path alias.
        self.root = Path(self.temp.name).resolve()
        (self.root / "policy.md").write_text("Do not upload location.\n", encoding="utf-8")
        self.report = {
            "schema_version": 1,
            "review": {"mode": "review", "scope": "Location upload", "verdict": "ready"},
            "sources": evidence.capture(self.root, ["policy.md"])["sources"],
            "requirements": [{"id": "R1", "text": "Location stays local", "source_ids": ["S1"], "status": "met"}],
            "findings": [], "unknowns": [],
            "checks": [{"id": "C1", "description": "Read upload path", "status": "passed", "source_ids": ["S1"], "detail": "Scope is limited to the supplied fixture."}],
            "next_actions": [],
        }

    def tearDown(self):
        self.temp.cleanup()

    def junit(self, xml):
        (self.root / "results.xml").write_bytes(xml.encode("utf-8"))
        return evidence.junit_summary(self.root, "results.xml")

    def test_junit_counts_leaves_once_and_binds_the_review_to_the_input(self):
        xml = ('<testsuites tests="2"><testsuite tests="1"><testcase name="a"/></testsuite>'
               '<testsuite><testsuite><testcase name="b"><system-err>private log</system-err>'
               '</testcase></testsuite></testsuite></testsuites>')
        report = self.junit(xml)
        self.assertEqual(report["state"], "all_reported_passed")
        self.assertEqual(report["sha256"], hashlib.sha256(xml.encode()).hexdigest())
        self.assertEqual((report["cases"], report["passed"]), (2, 2))
        self.assertNotIn("private log", str(report))

    def test_junit_counts_skips_and_disputed_totals_even_in_green_suites(self):
        report = self.junit('<testsuite tests="3" skipped="0"><testcase name="a"/>'
                            '<testcase name="b"><skipped/></testcase></testsuite>')
        self.assertEqual(report["state"], "review")
        self.assertEqual((report["passed"], report["skipped"], report["counter_warnings"]), (1, 1, 2))
        self.assertEqual(self.junit("<testsuite/>")["state"], "review")

    def test_junit_uncertain_and_retried_cases_do_not_count_as_passes(self):
        report = self.junit('<testsuite><testcase name="a"><flakyError/></testcase>'
                            '<testcase name="b" status="notrun"/><testcase name="c" result="custom"/>'
                            '<testcase name="d"><other/></testcase></testsuite>')
        self.assertEqual(report["state"], "review")
        self.assertEqual((report["uncertain"], report["skipped"], report["retried"], report["passed"]),
                         (3, 1, 1, 0))

    def test_junit_failures_survive_retries_and_conflicting_counters(self):
        report = self.junit('<testsuite failures="0"><testcase name="a"><failure/><rerunFailure/>'
                            '</testcase><testcase name="b"><error/></testcase>'
                            '<testcase name="c" result="failed"/></testsuite>')
        self.assertEqual(report["state"], "failures")
        self.assertEqual((report["cases"], report["failed"], report["errors"], report["retried"]),
                         (3, 2, 1, 1))

    def test_junit_flags_nonstandard_outcomes_but_accepts_html_in_logs(self):
        for attr in ("disabled", "skipped", "failed", "error"):
            xml = ('<testsuite><testcase name="a" ' + attr + '="true">'
                   '<system-out><![CDATA[<!DOCTYPE html>]]></system-out></testcase></testsuite>')
            self.assertEqual(self.junit(xml)["uncertain"], 1)
            self.assertEqual(self.junit(xml.replace('"true"', '"false"'))["passed"], 1)

    def test_junit_rejects_invalid_structure_and_unsupported_xml(self):
        for xml in ('<other/>', '<testsuite>', '<testsuite tests="-1"/>',
                    '<testsuite><testcase/></testsuite>', '<testsuite><custom/></testsuite>',
                    '<testsuite><properties><testcase name="a"/></properties></testsuite>',
                    '<!DOCTYPE testsuite [<!ENTITY note "secret">]><testsuite/>',
                    '<testsuite>' * 35 + '</testsuite>' * 35, '<testsuite/>\x00',
                    ' ' * (8 * 1024 * 1024) + '<testsuite/>'):
            with self.subTest(size=len(xml)), self.assertRaises(evidence.EvidenceError):
                self.junit(xml)
        with self.assertRaises(evidence.EvidenceError):
            evidence.junit_summary(self.root, "../results.xml")

    def test_junit_cli_suppresses_logs_and_returns_nonzero_on_review(self):
        for marker, code in [("", 0), ("<skipped/>", 1), ("<failure/>", 1)]:
            self.junit('<testsuite><testcase name="private name">' + marker +
                       '<system-out>private output</system-out></testcase></testsuite>')
            output = io.StringIO()
            with redirect_stdout(output):
                self.assertEqual(evidence.main(["junit", "results.xml", "--root", str(self.root)]), code)
            self.assertEqual(json.loads(output.getvalue())["cases"], 1)
            self.assertNotIn("private", output.getvalue())

    def test_snapshot_contains_only_fingerprints(self):
        result = evidence.capture(self.root, ["policy.md"])
        self.assertEqual(result["sources"][0]["id"], "S1")
        self.assertEqual(result["sources"][0]["locator"], "policy.md")
        self.assertNotIn("Do not upload", json.dumps(result))
        self.assertEqual(len(result["sources"][0]["sha256"]), 64)

    def test_snapshot_and_report_cli(self):
        snapshot = self.root / "sources.json"
        report = self.root / "review.json"
        report.write_text(json.dumps(self.report), encoding="utf-8")
        with redirect_stdout(io.StringIO()):
            self.assertEqual(evidence.main(["snapshot", "--root", str(self.root), "--out", str(snapshot), "policy.md"]), 0)
            self.assertEqual(evidence.main(["check", str(report), "--root", str(self.root)]), 0)
        self.assertEqual(json.loads(snapshot.read_text())["sources"], self.report["sources"])

    def test_cli_unicode_output_path_with_ascii_stdout(self):
        output = self.root / "\u03a9-sources.json"
        result = subprocess.run(
            [sys.executable, "-B", str(SCRIPT), "snapshot", "--root", str(self.root),
             "--out", str(output), "policy.md"],
            env=dict(os.environ, PYTHONIOENCODING="ascii", PYTHONDONTWRITEBYTECODE="1"),
            capture_output=True, text=True, encoding="ascii", timeout=30,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(r"\u03a9-sources.json", result.stdout)
        self.assertNotIn("Traceback", result.stderr)
        self.assertEqual(json.loads(output.read_text(encoding="utf-8"))["sources"], self.report["sources"])

    def test_coverage_cli_identifies_a_missing_link_without_changing_legacy_checks(self):
        self.report["requirements"].append({
            "id": "R2", "text": "Keep the region code", "source_ids": ["S1"], "status": "met",
        })
        check = self.report["checks"][0]
        check["requirement_ids"] = ["R1"]
        path = self.root / "review.json"
        path.write_text(json.dumps(self.report), encoding="utf-8")
        before = path.read_bytes()
        args = ["check", str(path), "--root", str(self.root)]
        with redirect_stdout(io.StringIO()) as out:
            self.assertEqual(evidence.main(args), 0)
        legacy = json.loads(out.getvalue().splitlines()[0])
        self.assertEqual(legacy["verdict"], "ready")
        self.assertNotIn("covered_requirement_ids", legacy)
        with redirect_stderr(io.StringIO()) as err, redirect_stdout(io.StringIO()) as out:
            self.assertEqual(evidence.main(args + ["--require-coverage"]), 1)
        self.assertIn("missing a required passing check: R2", err.getvalue())
        self.assertEqual(out.getvalue(), "")
        self.assertEqual(path.read_bytes(), before)

        check["detail"] = "The test event omitted both coordinates and retained the region code."
        check["requirement_ids"] = ["R2", "R1"]
        path.write_text(json.dumps(self.report), encoding="utf-8")
        with redirect_stdout(io.StringIO()) as out:
            self.assertEqual(evidence.main(args + ["--require-coverage"]), 0)
        result = json.loads(out.getvalue().splitlines()[0])
        self.assertEqual(result.pop("covered_requirement_ids"), ["R1", "R2"])
        self.assertEqual(result, legacy)

    def test_coverage_does_not_infer_links_or_use_optional_failed_or_skipped_checks(self):
        for status, required, linked, verdict in (
            ("passed", True, False, "ready"),
            ("passed", False, True, "ready"),
            ("failed", True, True, "needs-action"),
            ("not-run", True, True, "insufficient-evidence"),
        ):
            with self.subTest(status=status, required=required, linked=linked):
                report = copy.deepcopy(self.report)
                check = report["checks"][0]
                check.update(status=status, required=required)
                if linked:
                    check["requirement_ids"] = ["R1"]
                report["review"]["verdict"] = verdict
                with self.assertRaisesRegex(evidence.EvidenceError, "missing a required passing check: R1"):
                    evidence.validate_report(report, self.root, require_coverage=True)

    def test_coverage_only_applies_to_met_requirements_and_preserves_other_verdicts(self):
        self.report["requirements"].append(dict(self.report["requirements"][0], id="R2", status="unknown"))
        self.report["checks"][0]["requirement_ids"] = ["R1", "R2"]
        for status, verdict in (("unknown", "insufficient-evidence"), ("unmet", "needs-action")):
            self.report["requirements"][1]["status"] = status
            self.report["review"]["verdict"] = verdict
            summary = evidence.validate_report(self.report, self.root, require_coverage=True)
            self.assertEqual(summary["verdict"], verdict)
            self.assertEqual(summary["covered_requirement_ids"], ["R1"])

    def test_coverage_lists_all_gaps_in_report_order_and_allows_no_met_claims(self):
        self.report["requirements"].insert(0, dict(self.report["requirements"][0], id="R3"))
        with self.assertRaisesRegex(evidence.EvidenceError, "missing a required passing check: R3, R1$"):
            evidence.validate_report(self.report, self.root, require_coverage=True)
        for requirement in self.report["requirements"]:
            requirement["status"] = "unknown"
        self.report["review"]["verdict"] = "insufficient-evidence"
        result = evidence.validate_report(self.report, self.root, require_coverage=True)
        self.assertEqual(result["covered_requirement_ids"], [])
        self.assertEqual(result["verdict"], "insufficient-evidence")

    def test_coverage_keeps_file_freshness_checks(self):
        self.report["checks"][0]["requirement_ids"] = ["R1"]
        (self.root / "policy.md").write_text("Changed scope", encoding="utf-8")
        with self.assertRaisesRegex(evidence.EvidenceError, "fingerprint changed"):
            evidence.validate_report(self.report, self.root, require_coverage=True)

    def test_changed_file_invalidates_report(self):
        (self.root / "policy.md").write_text("Upload location.\n", encoding="utf-8")
        with self.assertRaisesRegex(evidence.EvidenceError, "fingerprint changed"):
            evidence.validate_report(self.report, self.root)

    def test_recheck_flags_omitted_export_without_expanding_file_access(self):
        package = self.root / "pkg"
        package.mkdir()
        (package / "api.py").write_text("def total(a, b): return a + b\n", encoding="utf-8")
        facade = package / "__init__.py"
        facade.write_text("from .api import total\n", encoding="utf-8")
        self.report["sources"] = evidence.capture(self.root, ["pkg/api.py"])["sources"]
        self.report["requirements"][0]["text"] = "Expose total from pkg"
        self.report["checks"][0]["description"] = "Import total"
        facade.write_text("# export removed\n", encoding="utf-8")
        before = evidence.recheck_report(self.report, self.root)
        self.assertNotIn("change_scope", before)
        self.assertEqual(before["affected_check_ids"], [])
        with patch.object(evidence, "project_file", wraps=evidence.project_file) as read:
            after = evidence.recheck_report(self.report, self.root, changed_paths=["pkg/__init__.py"])
        read.assert_called_once_with(self.root, "pkg/api.py")
        self.assertEqual(after.pop("change_scope")["unrecorded_paths"], ["pkg/__init__.py"])
        self.assertEqual(after, before)

    def test_recheck_change_scope_cli_handles_renames_and_unlinked_evidence(self):
        (self.root / "old name.txt").write_text("Example", encoding="utf-8")
        self.report["sources"] = evidence.capture(self.root, ["policy.md", "old name.txt"])["sources"]
        (self.root / "old name.txt").rename(self.root / "new name.txt")
        report = self.root / "report.json"
        report.write_text(json.dumps(self.report), encoding="utf-8")
        paths = ["old name.txt", "new name.txt", "policy.md", "Policy.md", "new name.txt"]
        args = ["recheck", str(report), "--root", str(self.root)]
        for name in paths:
            args.extend(["--changed-path", name])
        stdout = io.StringIO()
        with redirect_stdout(stdout):
            self.assertEqual(evidence.main(args), 0)
        result = json.loads(stdout.getvalue())
        self.assertEqual(result["file_sources"][1]["status"], "missing")
        self.assertEqual(result["change_scope"], {
            "matched_source_ids": ["S1", "S2"], "unrecorded_paths": ["new name.txt", "Policy.md"],
            "current_source_ids": ["S1"], "unlinked_source_ids": ["S2"],
        })

    def test_recheck_checks_all_supplied_names_before_accessing_evidence(self):
        with patch.object(evidence, "project_file") as read:
            for paths in ([], "policy.md", [None], ["policy.md", "../outside"], ["NUL"], [r"C:\app"]):
                with self.subTest(paths=paths), self.assertRaises(evidence.EvidenceError):
                    evidence.recheck_report(self.report, self.root, changed_paths=paths)
            read.assert_not_called()

    def test_recheck_maps_all_stale_files_to_affected_records_without_writing(self):
        for name in ("acceptance.md", "unrelated.md", "runner.log"):
            (self.root / name).write_text("Original fixture evidence\n", encoding="utf-8")
        self.report["sources"] = evidence.capture(
            self.root, ["policy.md", "acceptance.md", "unrelated.md", "runner.log"]
        )["sources"]
        self.report["sources"].append({"id": "S5", "kind": "statement", "locator": "Synthetic decision",
                                       "observed_at": "2026-11-12"})
        self.report["requirements"].append({"id": "R2", "text": "Unrelated rule", "source_ids": ["S3"],
                                            "status": "met"})
        self.report["checks"].append({"id": "C2", "description": "Read runtime log", "status": "passed",
                                      "source_ids": ["S4"], "detail": "Synthetic log"})
        for finding_id, requirement, status in (("F1", "R1", "resolved"),
                                                ("F2", "R2", "accepted"),
                                                ("F3", "R2", "resolved")):
            finding = {"id": finding_id, "title": "Fixture finding", "scenario": "Fixture scenario",
                       "impact": "Fixture impact", "action": "Inspect", "verification": "Repeat fixture",
                       "source_ids": ["S5"], "requirement_ids": [requirement], "status": status,
                       "severity": "medium", "confidence": "confirmed"}
            if status == "accepted":
                finding["acceptance_source_ids"] = ["S2"]
            self.report["findings"].append(finding)
        report_path = self.root / "review.json"
        original = json.dumps(self.report).encode("utf-8")
        report_path.write_bytes(original)
        (self.root / "policy.md").write_text("Changed fixture evidence\n", encoding="utf-8")
        (self.root / "acceptance.md").unlink()
        (self.root / "runner.log").unlink()
        (self.root / "runner.log").mkdir()

        stdout = io.StringIO()
        with redirect_stdout(stdout):
            self.assertEqual(evidence.main(["recheck", str(report_path), "--root", str(self.root)]), 0)
        output = json.loads(stdout.getvalue())
        scoped = evidence.recheck_report(self.report, self.root, changed_paths=["acceptance.md", "runner.log"])
        self.assertEqual(scoped["change_scope"]["unlinked_source_ids"], [])
        self.assertEqual(scoped["affected_requirement_ids"], output["affected_requirement_ids"])
        self.assertEqual(scoped["affected_finding_ids"], output["affected_finding_ids"])
        self.assertEqual({item["id"]: item["status"] for item in output["file_sources"]},
                         {"S1": "changed", "S2": "missing", "S3": "current", "S4": "unavailable"})
        self.assertEqual(output["recorded_verdict"], "ready")
        self.assertEqual(output["affected_requirement_ids"], ["R1"])
        self.assertEqual(output["affected_finding_ids"], ["F1", "F2"])
        self.assertEqual(output["affected_check_ids"], ["C1", "C2"])
        self.assertEqual(output["non_file_source_ids"], ["S5"])
        self.assertEqual(report_path.read_bytes(), original)
        self.assertNotIn("Changed fixture evidence", stdout.getvalue())
        with self.assertRaisesRegex(evidence.EvidenceError, "fingerprint changed"):
            evidence.validate_report(self.report, self.root)

    def test_recheck_rejects_unsafe_locators_or_bad_references_before_reading_files(self):
        for mutation in (
            {"id": "S2", "kind": "file", "locator": "../private.md", "sha256": "0" * 64},
            None,
        ):
            with self.subTest(mutation=mutation), patch.object(evidence, "fingerprint") as fingerprint:
                report = copy.deepcopy(self.report)
                if mutation:
                    report["sources"].append(mutation)
                else:
                    report["checks"][0]["source_ids"] = ["S2"]
                with self.assertRaises(evidence.EvidenceError):
                    evidence.recheck_report(report, self.root)
                fingerprint.assert_not_called()

    def test_recheck_associations_connect_required_evidence_and_changed_requirements(self):
        (self.root / "verification.log").write_text("Required fixture passed\n", encoding="utf-8")
        (self.root / "extra.log").write_text("Optional fixture passed\n", encoding="utf-8")
        (self.root / "unrelated.md").write_text("Separate requirement\n", encoding="utf-8")
        self.report["sources"] = evidence.capture(
            self.root, ["policy.md", "verification.log", "extra.log", "unrelated.md"]
        )["sources"]
        self.report["requirements"].append({"id": "R2", "text": "Separate requirement",
                                            "source_ids": ["S4"], "status": "met"})
        required_check = self.report["checks"][0]
        required_check.update(source_ids=["S2"], requirement_ids=["R1"])
        self.report["checks"].append({"id": "C2", "description": "Cross-platform follow-up",
                                      "status": "passed", "required": False, "source_ids": ["S3"],
                                      "detail": "Optional fixture", "requirement_ids": ["R2"]})
        clean = evidence.recheck_report(self.report, self.root)
        self.assertEqual(clean["affected_requirement_ids"], [])
        self.assertEqual(clean["affected_check_ids"], [])

        (self.root / "verification.log").unlink()
        (self.root / "extra.log").unlink()
        missing = evidence.recheck_report(self.report, self.root)
        self.assertEqual(missing["affected_requirement_ids"], ["R1"])
        self.assertEqual(missing["affected_check_ids"], ["C1", "C2"])

        (self.root / "verification.log").write_text("Required fixture passed\n", encoding="utf-8")
        (self.root / "extra.log").write_text("Optional fixture passed\n", encoding="utf-8")
        (self.root / "policy.md").write_text("New retention requirement\n", encoding="utf-8")
        changed = evidence.recheck_report(self.report, self.root)
        self.assertEqual(changed["affected_requirement_ids"], ["R1"])
        self.assertEqual(changed["affected_check_ids"], ["C1"])

    def test_check_requirement_associations_validate_supplied_ids(self):
        for links in ([], ["R2"], ["R1", "R1"]):
            with self.subTest(links=links):
                self.report["checks"][0]["requirement_ids"] = links
                with self.assertRaisesRegex(evidence.EvidenceError, "C1.requirement_ids"):
                    evidence.validate_report(self.report, self.root)

    def test_traversal_and_absolute_paths_rejected(self):
        for locator in ("../policy.md", "folder/../policy.md", str(self.root / "policy.md"), "C:\\secrets.txt", "\\\\server\\share\\secrets", "/etc/passwd", "policy.md:stream"):
            with self.subTest(locator=locator), self.assertRaises(evidence.EvidenceError):
                evidence.capture(self.root, [locator])

    def test_nonportable_file_components_rejected_before_lookup(self):
        locators = (
            "folder./policy.md", "folder /policy.md", "NUL", "aux.txt",
            "folder/COM1.log", "LPT\u00b2", "NUL .txt", "CONIN$", "CONOUT$",
            'invalid"name.md', "invalid<name.md", "invalid>name.md",
            "invalid|name.md", "invalid?name.md", "invalid*name.md",
            "invalid\x00name.md", "invalid\x1fname.md", "invalid\x7fname.md", "invalid\x85name.md",
        )
        for locator in locators:
            with self.subTest(locator=locator), self.assertRaises(evidence.EvidenceError):
                evidence.capture(self.root, [locator])

    def test_backslash_locator_is_not_reinterpreted_as_a_separator(self):
        folder = self.root / "folder"
        folder.mkdir()
        (folder / "policy.md").write_text("Nested file.\n", encoding="utf-8")
        if os.name != "nt":
            # POSIX permits both distinct names; silently replacing the slash
            # would fingerprint the wrong explicitly named file.
            literal = self.root / "folder\\policy.md"
            literal.write_text("Literal backslash file.\n", encoding="utf-8")
            self.assertNotEqual(literal.read_bytes(), (folder / "policy.md").read_bytes())
        with self.assertRaisesRegex(evidence.EvidenceError, "POSIX '/' separators"):
            evidence.capture(self.root, ["folder\\policy.md"])

    def test_trailing_dot_and_space_file_aliases_rejected(self):
        for suffix in (".", " "):
            locator = "policy.md" + suffix
            alias = self.root / locator
            if os.name == "nt":
                self.assertTrue(alias.samefile(self.root / "policy.md"))
            else:
                alias.write_text("Distinct POSIX file.\n", encoding="utf-8")
                self.assertNotEqual(alias.read_bytes(), (self.root / "policy.md").read_bytes())
            with self.subTest(locator=locator):
                with self.assertRaisesRegex(evidence.EvidenceError, "unsafe path component"):
                    evidence.capture(self.root, [locator])
                self.report["sources"][0]["locator"] = locator
                with self.assertRaisesRegex(evidence.EvidenceError, "unsafe path component"):
                    evidence.validate_report(self.report, self.root)

    def test_unicode_and_embedded_spaces_remain_valid_locators(self):
        folder = self.root / "drafts & notes"
        folder.mkdir()
        (folder / "na\u00efve plan.md").write_text("Synthetic content.\n", encoding="utf-8")
        result = evidence.capture(self.root, ["drafts & notes/na\u00efve plan.md"])
        self.assertEqual(result["sources"][0]["locator"], "drafts & notes/na\u00efve plan.md")

    def test_symlink_escape_rejected(self):
        link = self.root / "link.md"
        try:
            link.symlink_to(self.root / "policy.md")
        except (OSError, NotImplementedError):
            self.skipTest("symlink creation unavailable on this host")
        with self.assertRaisesRegex(evidence.EvidenceError, "symlink"):
            evidence.capture(self.root, ["link.md"])

    def test_missing_reference(self):
        self.report["requirements"][0]["source_ids"] = ["S99"]
        with self.assertRaisesRegex(evidence.EvidenceError, "unknown reference"):
            evidence.validate_report(self.report, self.root)

    def test_duplicate_ids(self):
        self.report["sources"].append(copy.deepcopy(self.report["sources"][0]))
        with self.assertRaisesRegex(evidence.EvidenceError, "duplicate id"):
            evidence.validate_report(self.report, self.root)

    def test_malformed_top_types(self):
        for value in (None, [], "report", 1):
            with self.subTest(value=value), self.assertRaises(evidence.EvidenceError):
                evidence.validate_report(value, self.root)
        for field in ("sources", "requirements", "findings", "unknowns", "checks", "next_actions"):
            malformed = copy.deepcopy(self.report)
            malformed[field] = {}
            with self.subTest(field=field), self.assertRaises(evidence.EvidenceError):
                evidence.validate_report(malformed, self.root)

    def test_ready_requires_evidence(self):
        self.report["checks"] = []
        with self.assertRaisesRegex(evidence.EvidenceError, "insufficient-evidence"):
            evidence.validate_report(self.report, self.root)

    def test_known_failure_has_priority_over_unknowns(self):
        self.report["requirements"][0]["status"] = "unmet"
        self.report["unknowns"] = [{"id": "U1", "question": "Production setting?", "blocking": True, "next_step": "Inspect config"}]
        self.report["review"]["verdict"] = "needs-action"
        self.assertEqual(evidence.validate_report(self.report, self.root)["verdict"], "needs-action")

    def test_blocking_unknown_prevents_ready(self):
        self.report["unknowns"] = [{"id": "U1", "question": "Production setting?", "blocking": True, "next_step": "Inspect config"}]
        with self.assertRaisesRegex(evidence.EvidenceError, "insufficient-evidence"):
            evidence.validate_report(self.report, self.root)

    def test_high_open_finding_prevents_ready(self):
        self.report["findings"] = [self.finding()]
        with self.assertRaisesRegex(evidence.EvidenceError, "needs-action"):
            evidence.validate_report(self.report, self.root)

    def test_accepted_risk_reported(self):
        finding = self.finding()
        finding["status"] = "accepted"
        self.report["sources"].append({"id": "S2", "kind": "statement", "locator": "Authorized owner accepted F1 for this release", "observed_at": "2026-11-13"})
        finding["acceptance_source_ids"] = ["S2"]
        self.report["findings"] = [finding]
        self.assertEqual(evidence.validate_report(self.report, self.root)["accepted_risks"], 1)

    def test_accepted_risk_requires_decision_source(self):
        finding = self.finding()
        finding["status"] = "accepted"
        self.report["findings"] = [finding]
        for references in (None, [], ["S99"]):
            with self.subTest(references=references):
                if references is None:
                    finding.pop("acceptance_source_ids", None)
                else:
                    finding["acceptance_source_ids"] = references
                with self.assertRaisesRegex(evidence.EvidenceError, "acceptance_source_ids"):
                    evidence.validate_report(self.report, self.root)

    def test_execution_source_cannot_accept_risk(self):
        finding = self.finding()
        finding.update(status="accepted", acceptance_source_ids=["S2"])
        self.report["sources"].append({"id": "S2", "kind": "execution", "locator": "test command passed", "observed_at": "2026-11-13"})
        self.report["findings"] = [finding]
        with self.assertRaisesRegex(evidence.EvidenceError, "cannot authorize acceptance"):
            evidence.validate_report(self.report, self.root)

    def test_unknown_open_finding_prevents_ready(self):
        finding = self.finding()
        finding["confidence"] = "unknown"
        self.report["findings"] = [finding]
        with self.assertRaisesRegex(evidence.EvidenceError, "insufficient-evidence"):
            evidence.validate_report(self.report, self.root)
        self.report["review"]["verdict"] = "insufficient-evidence"
        self.assertEqual(evidence.validate_report(self.report, self.root)["verdict"], "insufficient-evidence")
        self.report["requirements"][0]["status"] = "unmet"
        self.report["review"]["verdict"] = "needs-action"
        self.assertEqual(evidence.validate_report(self.report, self.root)["verdict"], "needs-action")

    def test_required_unrun_check_prevents_ready(self):
        self.report["checks"].append({"id": "C2", "description": "Run integration check", "status": "not-run", "source_ids": [], "detail": "Environment unavailable"})
        with self.assertRaisesRegex(evidence.EvidenceError, "insufficient-evidence"):
            evidence.validate_report(self.report, self.root)
        self.report["checks"][-1]["required"] = False
        self.assertEqual(evidence.validate_report(self.report, self.root)["verdict"], "ready")

    def test_check_required_flag_must_be_boolean(self):
        for value in (None, "false", 0, 1, []):
            with self.subTest(value=value):
                self.report["checks"][0]["required"] = value
                with self.assertRaisesRegex(evidence.EvidenceError, "required: expected a boolean"):
                    evidence.validate_report(self.report, self.root)

    def test_optional_failed_check_still_requires_action(self):
        self.report["checks"][0].update(required=False, status="failed")
        self.report["review"]["verdict"] = "needs-action"
        self.assertEqual(evidence.validate_report(self.report, self.root)["verdict"], "needs-action")

    def test_failed_check_prevents_ready(self):
        self.report["checks"][0]["status"] = "failed"
        with self.assertRaisesRegex(evidence.EvidenceError, "needs-action"):
            evidence.validate_report(self.report, self.root)

    def test_non_file_source_requires_date(self):
        self.report["sources"].append({"id": "S2", "kind": "statement", "locator": "User instruction"})
        with self.assertRaisesRegex(evidence.EvidenceError, "observed_at"):
            evidence.validate_report(self.report, self.root)
        self.report["sources"][-1]["observed_at"] = "2026-11-13"
        evidence.validate_report(self.report, self.root)

    def test_observation_dates_use_a_portable_extended_grammar(self):
        source = {"id": "S2", "kind": "statement", "locator": "Synthetic observation"}
        self.report["sources"].append(source)
        for value in (
            "2024-02-29", "2026-11-13", "2026-11-13T01:02:03Z", "2026-11-13T23:59:59Z",
            "2026-11-13T01:02:03.1+05:30", "2026-11-13T01:02:03.123456-04:00",
            "2026-11-13T01:02:03.12Z", "2026-11-13T01:02:03.123Z",
            "2026-11-13T01:02:03.1234Z", "2026-11-13T01:02:03.12345Z",
        ):
            with self.subTest(value=value):
                source["observed_at"] = value
                evidence.validate_report(self.report, self.root)
        for value in (
            "20261113", "2026-W46-5", "2026W465", "2026-317",
            "2026-11-13T01:02:03", "2026-11-13T01:02Z", "2026-11-13t01:02:03Z",
            "2026-11-13T01:02:03.1234567Z", "2026-11-13T01:02:03,5Z",
            "2026-11-13T01:02:03+0530", "2026-11-13T01:02:03+00:00:30",
            "2026-11-13T01:02:03+00:60", "2026-11-13T01:02:03+24:00",
            "2026-11-13T24:00:00Z", "2026-11-13T01:60:00Z", "2026-11-13T01:02:60Z", "2026-02-29",
        ):
            with self.subTest(value=value), self.assertRaisesRegex(evidence.EvidenceError, "observed_at"):
                source["observed_at"] = value
                evidence.validate_report(self.report, self.root)

    def test_duplicate_reference_rejected(self):
        self.report["requirements"][0]["source_ids"] = ["S1", "S1"]
        with self.assertRaisesRegex(evidence.EvidenceError, "duplicate reference"):
            evidence.validate_report(self.report, self.root)

    def test_snapshot_no_overwrite_without_force(self):
        output = self.root / "out.json"
        output.write_text("keep me", encoding="utf-8")
        args = ["snapshot", "--root", str(self.root), "--out", str(output), "policy.md"]
        with redirect_stderr(io.StringIO()):
            self.assertEqual(evidence.main(args), 1)
        self.assertEqual(output.read_text(), "keep me")
        with redirect_stdout(io.StringIO()):
            self.assertEqual(evidence.main(args + ["--force"]), 0)

    def test_snapshot_cannot_overwrite_evidence(self):
        output = self.root / "policy.md"
        args = ["snapshot", "--root", str(self.root), "--out", str(output), "--force", "policy.md"]
        with redirect_stderr(io.StringIO()):
            self.assertEqual(evidence.main(args), 1)
        self.assertEqual(output.read_text(), "Do not upload location.\n")

    def test_malformed_json_cli_no_traceback(self):
        report = self.root / "bad.json"
        report.write_text("{broken", encoding="utf-8")
        stderr = io.StringIO()
        with redirect_stderr(stderr):
            self.assertEqual(evidence.main(["check", str(report), "--root", str(self.root)]), 1)
        self.assertIn("Error:", stderr.getvalue())
        self.assertNotIn("Traceback", stderr.getvalue())

    def test_duplicate_json_keys_rejected_at_every_depth(self):
        document = json.dumps(self.report)
        cases = [
            document.replace('"schema_version": 1', '"schema_version": 999, "schema_version": 1', 1),
            document.replace('"status": "met"', '"status": "unmet", "status": "met"', 1),
        ]
        report = self.root / "duplicate.json"
        for raw in cases:
            with self.subTest(raw=raw):
                report.write_text(raw, encoding="utf-8")
                stderr = io.StringIO()
                with redirect_stderr(stderr):
                    self.assertEqual(evidence.main(["check", str(report), "--root", str(self.root)]), 1)
                self.assertIn("duplicate JSON object key", stderr.getvalue())
                self.assertNotIn("Traceback", stderr.getvalue())

    def test_nonstandard_json_constants_rejected(self):
        report = self.root / "constants.json"
        for constant in ("NaN", "Infinity", "-Infinity"):
            with self.subTest(constant=constant):
                document = json.dumps(self.report)[:-1] + ', "extra": ' + constant + '}'
                report.write_text(document, encoding="utf-8")
                with self.assertRaisesRegex(evidence.EvidenceError, "nonstandard JSON constant"):
                    evidence.load_report(report)

    def test_failed_force_write_preserves_existing_snapshot(self):
        output = self.root / "sources.json"
        output.write_text("previous valid snapshot", encoding="utf-8")
        args = ["snapshot", "--root", str(self.root), "--out", str(output), "--force", "policy.md"]
        with patch.object(evidence.os, "fsync", side_effect=OSError("Simulated storage failure")), redirect_stderr(io.StringIO()):
            self.assertEqual(evidence.main(args), 1)
        self.assertEqual(output.read_text(encoding="utf-8"), "previous valid snapshot")
        self.assertEqual(list(self.root.glob(".sources.json.*.tmp")), [])

    def test_failed_new_snapshot_write_removes_partial_file(self):
        output = self.root / "sources.json"
        args = ["snapshot", "--root", str(self.root), "--out", str(output), "policy.md"]
        with patch.object(evidence.os, "fsync", side_effect=OSError("Simulated storage failure")), redirect_stderr(io.StringIO()):
            self.assertEqual(evidence.main(args), 1)
        self.assertFalse(output.exists())

    def test_failed_atomic_replace_preserves_existing_snapshot(self):
        output = self.root / "sources.json"
        output.write_text("previous valid snapshot", encoding="utf-8")
        args = ["snapshot", "--root", str(self.root), "--out", str(output), "--force", "policy.md"]
        with patch.object(evidence.os, "replace", side_effect=OSError("Simulated replacement failure")), redirect_stderr(io.StringIO()):
            self.assertEqual(evidence.main(args), 1)
        self.assertEqual(output.read_text(encoding="utf-8"), "previous valid snapshot")
        self.assertEqual(list(self.root.glob(".sources.json.*.tmp")), [])

    def test_output_directory_and_special_file_rejected(self):
        with self.assertRaisesRegex(evidence.EvidenceError, "regular file"):
            evidence.write_snapshot(self.root, {}, force=True)
        output = self.root / "sources.json"
        output.write_text("keep", encoding="utf-8")
        # Simulate a FIFO/device mode without creating a host special file.
        real_stat = Path.stat
        def special_mode(path, *args, **kwargs):
            result = real_stat(path, *args, **kwargs)
            return SimpleNamespace(st_mode=evidence.stat.S_IFIFO) if path == output else result
        with patch.object(Path, "stat", special_mode), self.assertRaisesRegex(evidence.EvidenceError, "regular file"):
            evidence.write_snapshot(output, {}, force=True)
        self.assertEqual(output.read_text(encoding="utf-8"), "keep")

    def test_reserved_device_output_rejected(self):
        with self.assertRaisesRegex(evidence.EvidenceError, "reserved Windows device"):
            evidence.write_snapshot(self.root / "NUL", {}, force=True)

    def test_output_validation_does_not_require_legacy_is_reserved(self):
        output = self.root / "sources.json"
        with patch.object(evidence.PureWindowsPath, "is_reserved", create=True,
                          side_effect=AssertionError("Legacy pathlib API must not be called")):
            evidence.write_snapshot(output, {"sources": []}, force=False)
            with self.assertRaisesRegex(evidence.EvidenceError, "reserved Windows device"):
                evidence.write_snapshot(self.root / "NUL", {}, force=True)
        self.assertEqual(json.loads(output.read_text(encoding="utf-8")), {"sources": []})

    def test_alternate_data_stream_output_rejected_without_orphan_files(self):
        before = set(self.root.iterdir())
        for locator in ("sources.json:stream", "reports:stream/sources.json"):
            for force in (False, True):
                with self.subTest(locator=locator, force=force):
                    with self.assertRaisesRegex(evidence.EvidenceError, "alternate data stream"):
                        evidence.write_snapshot(self.root / locator, {}, force=force)
                    self.assertEqual(set(self.root.iterdir()), before)

    def test_nonportable_output_components_rejected_without_mutation(self):
        output = self.root / "sources.json"
        output.write_text("Keep the original snapshot.\n", encoding="utf-8")
        before = {path.name: path.read_bytes() for path in self.root.iterdir()}
        for locator in (
            "sources.json.", "sources.json ", "folder./sources.json", "folder /sources.json",
            "NUL.json", "reports/COM1.log", "invalid|name.json", 'invalid"name.json',
            "invalid<name.json", "invalid>name.json", "invalid?name.json", "invalid*name.json",
            "invalid\x00name.json", "invalid\x1fname.json", "invalid\x7fname.json", "invalid\x85name.json",
        ):
            for force in (False, True):
                with self.subTest(locator=locator, force=force), self.assertRaises(evidence.EvidenceError):
                    evidence.write_snapshot(self.root / locator, {}, force=force)
                self.assertEqual({path.name: path.read_bytes() for path in self.root.iterdir()}, before)

    def test_output_parent_navigation_remains_supported(self):
        folder = self.root / "reports"
        folder.mkdir()
        output = folder / ".." / "sources.json"
        evidence.write_snapshot(output, {"sources": []}, force=False)
        self.assertEqual(json.loads((self.root / "sources.json").read_text(encoding="utf-8")), {"sources": []})

    def test_reparse_detection_without_is_junction(self):
        target = self.root / "policy.md"
        real_lstat = Path.lstat
        def reparse_stat(path, *args, **kwargs):
            result = real_lstat(path, *args, **kwargs)
            return SimpleNamespace(st_file_attributes=0x400) if path == target else result
        with patch.object(Path, "is_symlink", return_value=False), \
                patch.object(Path, "is_junction", return_value=False, create=True), \
                patch.object(Path, "lstat", reparse_stat), \
                patch.object(evidence.stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400, create=True):
            self.assertTrue(evidence.is_link(target))
            with self.assertRaisesRegex(evidence.EvidenceError, "symlink or junction"):
                evidence.capture(self.root, ["policy.md"])

    def test_output_reparse_ancestor_rejected(self):
        ancestor = self.root / "reports"
        ancestor.mkdir()
        real_is_link = evidence.is_link
        with patch.object(evidence, "is_link", side_effect=lambda path: path == ancestor or real_is_link(path)):
            with self.assertRaisesRegex(evidence.EvidenceError, "paths must not contain"):
                evidence.write_snapshot(ancestor / "sources.json", {}, force=True)
        self.assertEqual(list(ancestor.iterdir()), [])

    @staticmethod
    def finding():
        return {"id": "F1", "title": "Upload risk", "requirement_ids": ["R1"], "source_ids": ["S1"],
                "severity": "high", "confidence": "inferred", "status": "open", "scenario": "Location leaves device",
                "impact": "Promise violated", "action": "Inspect sender", "verification": "Observe outgoing payload"}


if __name__ == "__main__":
    unittest.main()
