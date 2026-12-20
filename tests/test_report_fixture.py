"""Keep the deliberate mistakes in the RPT-41 review exercise reproducible."""
import runpy
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch


CASE = Path(__file__).resolve().parents[1] / "evals/fixtures/unrequested-change"


def endpoint(revision, rows, **args):
    """Run only the supplied handler and record its calls across the missing boundaries."""
    store = Mock(return_value=rows)
    role = Mock()
    modules = {
        "flask": SimpleNamespace(
            Blueprint=lambda *_: SimpleNamespace(get=lambda _: lambda f: f),
            Response=lambda body, mimetype: (body, mimetype),
            abort=Mock(side_effect=AssertionError("unexpected abort")),
            jsonify=lambda data: data,
            request=SimpleNamespace(args=args),
        ),
        "fixture.auth": SimpleNamespace(current_user=lambda: "user", require_role=role),
        "fixture.store": SimpleNamespace(fetch_rows=store),
    }
    with patch.dict(sys.modules, modules):
        module = runpy.run_path(str(CASE / revision / "reports.py"), run_name="fixture.reports")
        result = module["report_rows"](318)
    role.assert_called_once_with("user", "finance")
    store.assert_called_once()
    return result, store.call_args.kwargs


class ReportFixtureTest(unittest.TestCase):
    def test_default_json_path_changes_two_store_arguments_and_a_flag(self):
        for revision, size, deleted in (("before", 50, False), ("after", 500, True)):
            with self.subTest(revision=revision):
                data, args = endpoint(revision, [], page="2", include_deleted="1")
                self.assertEqual(data, {"page": 2, "rows": []})
                self.assertEqual(args, {"offset": size, "limit": size, "include_deleted": deleted})

    def test_empty_export_lacks_the_required_header(self):
        response, _ = endpoint("after", [], format="csv")
        self.assertEqual(response, ("", "text/csv"))

    def test_proposed_parity_check_misses_reversed_rows(self):
        check = runpy.run_path(str(CASE / "after/test_reports.py"))["test_csv_has_header_and_same_rows"]
        client = Mock()
        client.get.return_value.get_json.return_value = {"rows": [{"id": 1}, {"id": 2}]}
        client.get.return_value.get_data.return_value = "id\n2\n1\n"
        check(client, 318)
        # Negative control. The same check still detects an actual missing row.
        client.get.return_value.get_data.return_value = "id\n2\n"
        with self.assertRaises(AssertionError):
            check(client, 318)


if __name__ == "__main__":
    unittest.main()
