"""Failure-oriented tests for the public coverage contract."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
import check_coverage

ROOT = Path(__file__).resolve().parents[1]

class CoverageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((ROOT / "website/data/ignite-coverage.json").read_text(encoding="utf-8"))
        cls.modules = check_coverage.load_modules(ROOT / "website/data/modules")

    def errors(self, change):
        fixture = copy.deepcopy(self.data)
        change(fixture)
        return check_coverage.validate_coverage(fixture, self.modules)

    def test_current_inventory_maps_every_public_id(self):
        self.assertEqual([], check_coverage.validate_coverage(self.data, self.modules))

    def test_removed_mapping_is_detected(self):
        self.assertTrue(any("Unmapped public ID" in e for e in self.errors(lambda d: d["entries"].pop())))

    def test_removing_inventory_and_mapping_cannot_hide_missing_id(self):
        def change(data):
            item_id = data["sourceInventory"].pop()["id"]
            data["entries"] = [r for r in data["entries"] if r["id"] != item_id]
        self.assertTrue(any("baseline" in e for e in self.errors(change)))

    def test_unknown_module_is_detected(self):
        def change(data):
            data["entries"][0].update(moduleIds=["T9-99"], exclusionReason=None)
        self.assertTrue(any("unknown module" in e for e in self.errors(change)))

    def test_internal_classification_is_rejected(self):
        self.assertTrue(any("public CODE/PARTIAL" in e for e in self.errors(lambda d: d["sourceInventory"][0].update(classification="INTERNAL-ONLY"))))

    def test_nonpublic_flag_is_rejected(self):
        self.assertTrue(any("public CODE/PARTIAL" in e for e in self.errors(lambda d: d["sourceInventory"][0].update(public=False))))

    def test_internal_id_is_rejected(self):
        def change(data):
            data["sourceInventory"].append({**data["sourceInventory"][0], "id": "INT-FIXTURE"})
            data["entries"].append({"id": "INT-FIXTURE", "moduleIds": ["T0-01"], "exclusionReason": None})
        errors = self.errors(change)
        self.assertTrue(any("invalid public ID" in e for e in errors))
        self.assertTrue(any("Unknown or non-public" in e for e in errors))

    def test_internal_title_is_rejected(self):
        self.assertTrue(any("internal-only labels" in e for e in self.errors(lambda d: d["sourceInventory"][0].update(title="INTERNAL-ONLY synthetic fixture"))))

    def test_duplicate_inventory_and_mapping_are_rejected(self):
        def change(data):
            data["sourceInventory"].append(copy.deepcopy(data["sourceInventory"][0]))
            data["entries"].append(copy.deepcopy(data["entries"][0]))
        errors = self.errors(change)
        self.assertTrue(any("Duplicate inventory" in e for e in errors))
        self.assertTrue(any("Duplicate coverage" in e for e in errors))

    def test_exclusion_requires_a_reason(self):
        def change(data):
            data["entries"][0].update(moduleIds=[], exclusionReason=None)
        self.assertTrue(any("exclusively" in e for e in self.errors(change)))

    def test_cannot_both_map_and_exclude(self):
        def change(data):
            data["entries"][0].update(moduleIds=["T0-01"], exclusionReason="Excluded")
        self.assertTrue(any("exclusively" in e for e in self.errors(change)))

    def test_blank_status_is_rejected(self):
        self.assertTrue(any("status is required" in e for e in self.errors(lambda d: d["sourceInventory"][0].update(status="  "))))

    def test_local_reference_is_rejected(self):
        def change(data):
            data["sourceInventory"][0]["sources"] = [{"label": "Private", "url": "file:///private.md"}]
        self.assertTrue(any("public HTTPS" in e for e in self.errors(change)))

    def test_invalid_json_shapes_return_errors(self):
        for value in (None, [], {}, {"schemaVersion": 1, "entries": {}, "sourceInventory": []}):
            self.assertTrue(check_coverage.validate_coverage(value, self.modules))

    def test_empty_module_directory_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(ValueError, "empty or missing"):
                check_coverage.load_modules(Path(directory))

if __name__ == "__main__":
    unittest.main()
