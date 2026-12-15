"""The dependency audit must not report a clean result on missing data."""
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import audit_vendor as audit


class AuditTests(unittest.TestCase):
    def test_inventory_requires_exact_versions(self):
        with tempfile.TemporaryDirectory() as folder:
            payload = Path(folder) / "runtime.zip"
            manifest = {"packages": {name: {"version": version} for name, version in audit.PACKAGES.items()},
                        "deno": {"version": audit.DENO_VERSION, "archive_sha256": audit.DENO_ARCHIVE_SHA256}}
            with ZipFile(payload, "w") as archive:
                archive.writestr("runtime-info.json", json.dumps(manifest))
            self.assertEqual(audit.inventory(payload), sorted(audit.PACKAGES.items()))
            manifest["packages"].pop(next(iter(audit.PACKAGES)))
            with ZipFile(payload, "w") as archive:
                archive.writestr("runtime-info.json", json.dumps(manifest))
            with self.assertRaises(ValueError):
                audit.inventory(payload)

    def reply(self, body, url=audit.URL):
        response = io.BytesIO(json.dumps(body).encode())
        response.geturl = lambda: url
        return response

    def test_batch_maps_findings_to_correct_package(self):
        with patch.object(audit, "build_opener") as opener:
            opener.return_value.open.return_value = self.reply({"results": [{}, {"vulns": [{"id": "TEST-1"}]}]})
            result = audit.query_osv([("a", "1"), ("b", "2")])
            request = opener.return_value.open.call_args.args[0]
            self.assertEqual(json.loads(request.data)["queries"][1]["version"], "2")
        self.assertEqual(result[0]["advisories"], [])
        self.assertEqual(result[1]["advisories"], ["TEST-1"])

    def test_incomplete_or_paginated_results_are_rejected(self):
        for response in ({"results": []}, {"results": [{"next_page_token": "next"}]},
                         {"results": [{"error": "failed"}]}, {"results": [{"vulns": None}]}):
            with self.subTest(response=response), patch.object(audit, "build_opener") as opener:
                opener.return_value.open.return_value = self.reply(response)
                with self.assertRaises(ValueError):
                    audit.query_osv([("a", "1")])

    def test_failed_network_is_not_a_clean_audit(self):
        with patch.object(audit, "inventory", return_value=[("a", "1")]), \
             patch.object(audit, "query_osv", side_effect=OSError("offline")):
            self.assertEqual(audit.main([]), 2)

    def test_redirected_response_is_rejected(self):
        with patch.object(audit, "build_opener") as opener:
            opener.return_value.open.return_value = self.reply({"results": [{}]}, "https://example.invalid/")
            with self.assertRaises(ValueError):
                audit.query_osv([("a", "1")])
