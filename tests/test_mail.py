"""邮件跨记录校验，使用内存中的最小样本，不查询真实档案。"""

from copy import deepcopy
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
spec = spec_from_file_location("check_mail", ROOT / "skills/marketing-calendar/scripts/check_mail.py")
mail_check = module_from_spec(spec)
spec.loader.exec_module(mail_check)


def sent(original, zone=None, local=None):
    return {"original": original, "original_timezone": zone, "local": local,
            "timezone_status": "confirmed" if zone else "unknown"}


class MailTests(unittest.TestCase):
    def setUp(self):
        self.mail = {
            "id": "M001", "subject": "Sale", "preheader": None, "cta": None,
            "market_scope": "single_market", "collection_status": "complete",
            "email_type": {"primary": "brand_marketing", "secondary": []},
            "milled_url": "https://milled.example/brand/promo?id=5&utm_source=list",
            "campaign_id": None, "new_release_id": None, "screenshot": None,
            "sent_at": sent("2026-02-01T03:00:00Z", "UTC", "2026-01-31T19:00:00-08:00"),
        }
        self.archive = {"status": "complete", "gaps": []}
        self.data = {
            "metadata": {"period": {"start": "2026-01-01", "end": "2026-01-31"},
                         "timezone": "America/Los_Angeles"},
            "campaigns": [{"id": "C1", "level": "L1"}, {"id": "C2", "level": "L2"}],
            "new_releases": [{"id": "R1"}], "emails": [self.mail],
            "coverage": {"milled": self.archive},
        }

    def issues(self, *, depth="standard", root=None):
        before = deepcopy(self.data)
        findings = []
        mail_check.check_mail(self.data, lambda *item: findings.append(item), depth=depth, root=root)
        self.assertEqual(before, self.data)
        return [(level, rule) for level, rule, path, message in findings]

    def add_gap(self, reason, fields):
        self.mail["collection_status"] = "partial"
        self.archive["gaps"].append({"scope": "email", "email_id": "M001", "reason": reason,
                                    "missing_fields": fields, "note": None})

    def test_associations_and_local_boundary(self):
        self.assertEqual(self.issues(), [])
        self.mail["sent_at"] = sent("2026-01-01T03:00:00Z", "UTC", "2025-12-31T19:00:00-08:00")
        self.assertIn(("error", "Q218"), self.issues())
        self.mail.update(campaign_id="C1", new_release_id="R1")
        self.assertEqual(self.issues(), [])
        self.mail.update(campaign_id="C2", new_release_id="missing")
        self.assertEqual(self.issues().count(("error", "Q218")), 2)

    def test_uncertain_boundary_and_date_only(self):
        self.mail["sent_at"] = sent("2026-01-01", "UTC")
        self.assertIn(("error", "Q218"), self.issues())
        self.mail["sent_at"] = sent("2026-01-01", "America/Los_Angeles")
        self.assertEqual(self.issues(), [])
        self.mail["sent_at"] = sent("2026-01-12T15:30")
        self.assertEqual(self.issues(), [])

    def test_invalid_calendar_time_or_offset(self):
        self.mail["campaign_id"] = "C1"
        for value in [
            sent("2026-02-01T03:00:00Z", "UTC", "2026-01-31T20:00:00-07:00"),
            sent("2026-02-01T03:00:00Z", "UTC", "2026-01-31T18:00:00-08:00"),
            sent("2026-01-31T19:00:00-08:00", "UTC", "2026-01-31T19:00:00-08:00"),
            sent("2026-02-30T09:15"), sent("2026-03-08T02:30", "America/Los_Angeles"),
        ]:
            with self.subTest(value=value):
                self.mail["sent_at"] = value
                self.assertIn(("error", "Q219"), self.issues())

    def test_dst_fold_and_explicit_offsets(self):
        self.mail["campaign_id"] = "C1"
        self.mail["sent_at"] = sent("2026-11-01T01:30", "America/Los_Angeles")
        self.assertIn(("warning", "Q219"), self.issues())
        self.mail["sent_at"]["local"] = "2026-11-01T01:30:00-08:00"
        self.assertIn(("error", "Q219"), self.issues())
        self.mail["sent_at"]["original"] = "2026-11-01T01:30:00-08:00"
        self.assertEqual(self.issues(), [])
        self.mail["sent_at"] = sent("2026-02-01T11:00", "UTC+08:00", "2026-01-31T19:00:00-08:00")
        self.assertEqual(self.issues(), [])

    def test_send_identity_sorting_and_numbering(self):
        other = dict(self.mail, id="M002", milled_url="https://milled.example/brand/promo?id=6")
        self.data["emails"].append(other)
        self.assertEqual(self.issues(), [])
        other["milled_url"] = "https://MILLED.EXAMPLE/brand/promo/?id=5#details"
        self.assertIn(("error", "Q220"), self.issues())
        other.update(id="M003", milled_url="https://milled.example/brand/other")
        self.assertIn(("error", "Q220"), self.issues())
        other.update(id="M002", sent_at=sent("2026-01-03", "UTC"))
        self.assertEqual(self.issues(), [])
        self.mail["sent_at"] = sent("2026-01-04", "UTC")
        self.assertIn(("error", "Q220"), self.issues())

    def test_milled_display_mode_does_not_change_send_identity(self):
        url = "https://milled.com/store/promo?id=7"
        self.mail["milled_url"] = url
        other = dict(self.mail, id="M002", milled_url=url + "&view=expanded")
        self.data["emails"].append(other)
        self.assertIn(("error", "Q220"), self.issues())
        for variant in ("&variant=2", "&view=other", "&id=8", "&empty="):
            other["milled_url"] = url + variant
            self.assertEqual(self.issues(), [])
        self.mail["milled_url"] = "https://example.org/store/promo"
        other["milled_url"] = self.mail["milled_url"] + "?view=expanded"
        self.assertEqual(self.issues(), [])

    def test_screenshot_depth_and_filename(self):
        self.assertIn(("skip", "Q221"), self.issues(depth=None))
        self.assertIn(("error", "Q221"), self.issues(depth="deep"))
        self.add_gap("screenshot_failed", ["screenshot"])
        self.assertEqual(self.issues(depth="deep"), [])
        self.mail["screenshot"] = "screenshots/emails/M002.png"
        errors = self.issues(depth="deep")
        self.assertIn(("error", "Q221"), errors)
        self.assertIn(("skip", "Q221"), errors)
        self.assertIn(("error", "Q222"), errors)

    def test_screenshot_file_and_symlink_escape(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp) / "delivery"
            root.mkdir()
            self.mail["screenshot"] = "M001.png"
            self.assertIn(("error", "Q221"), self.issues(depth="deep", root=root))
            (root / "M001.png").write_bytes(b"test")
            self.assertEqual(self.issues(depth="deep", root=root), [])
            (Path(tmp) / "M001.png").write_bytes(b"outside")
            try:
                (root / "images").symlink_to(tmp, target_is_directory=True)
            except OSError:
                self.skipTest("文件系统不支持符号链接")
            self.mail["screenshot"] = "images/M001.png"
            self.assertIn(("error", "Q221"), self.issues(depth="deep", root=root))

    def test_partial_email_can_exist_in_complete_archive(self):
        self.mail.update(sent_at=sent(None), campaign_id="C1", collection_status="partial")
        self.assertIn(("error", "Q222"), self.issues())
        self.add_gap("sent_at_missing", ["sent_at.original", "sent_at.local", "sent_at.original_timezone"])
        self.assertEqual(self.issues(), [])
        self.archive["gaps"][0]["missing_fields"].append("subject")
        self.assertIn(("error", "Q222"), self.issues())

    def test_duplicate_or_orphan_gaps(self):
        self.add_gap("detail_unavailable", ["preheader"])
        self.add_gap("detail_unavailable", ["cta"])
        self.assertIn(("error", "Q222"), self.issues())
        self.archive["gaps"][-1]["email_id"] = "M009"
        self.assertIn(("error", "Q222"), self.issues())
        self.archive["gaps"].pop()
        self.mail["collection_status"] = "complete"
        self.assertIn(("error", "Q222"), self.issues())

    def test_gap_reason_and_missing_field_must_agree(self):
        self.mail["milled_url"] = None
        self.add_gap("detail_unavailable", ["milled_url"])
        self.assertIn(("error", "Q222"), self.issues())
        gap = self.archive["gaps"][0]
        gap.update(reason="milled_url_missing", note="https://milled.example/brand")
        self.assertEqual(self.issues(), [])
        gap["missing_fields"] = ["preheader"]
        self.assertIn(("error", "Q222"), self.issues())

    def test_expired_cta_is_not_an_unresolved_url(self):
        self.mail["cta"] = {"text": "Shop", "url": "https://example.org/promo", "status": "expired"}
        self.assertEqual(self.issues(), [])
        self.mail["cta"].update(url=None, status="unresolved")
        self.assertIn(("error", "Q222"), self.issues())
        self.add_gap("cta_unresolved", ["cta.url"])
        self.assertEqual(self.issues(), [])

    def test_archive_and_unresolved_gaps(self):
        self.archive["status"] = "partial"
        self.assertIn(("error", "Q223"), self.issues())
        gap = {"scope": "archive", "reason": "pagination_failed", "note": None, "source_url": None,
               "start_date": "2025-12-25", "end_date": "2026-02-07"}
        self.archive["gaps"].append(gap)
        self.assertEqual(self.issues(), [])
        gap["start_date"] = "2026-02-08"
        self.assertIn(("error", "Q202"), self.issues())
        self.archive.update(status="complete", gaps=[{
            "scope": "unresolved", "reason": "date_uncertain", "subject": "Unknown",
            "sent_at": sent("2026-02-01"), "note": None, "milled_url": None}])
        self.assertEqual(self.issues(), [])
        self.archive["gaps"][0]["sent_at"] = sent("2026-02-29T13:00")
        self.assertIn(("error", "Q219"), self.issues())


if __name__ == "__main__":
    unittest.main()
