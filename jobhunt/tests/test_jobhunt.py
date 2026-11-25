"""python3 -B -m unittest discover -s jobhunt/tests   (no network, fictional data only)

Runs against a throwaway workspace in a temp folder and the fictional
jobhunt/config/*.example.json files, so it never reads or writes a real
workspace.
"""
import json
import os
import shutil
import sys
import tempfile
import unittest

WS = tempfile.mkdtemp(prefix="jobhunt-test-")
os.environ["JOBHUNT_WORKSPACE"] = WS
sys.dont_write_bytecode = True

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)
sys.path[:0] = [PKG, os.path.join(PKG, "sources")]

import bank  # noqa: E402
import boards  # noqa: E402
import common  # noqa: E402
import discover  # noqa: E402
import gmail_alerts  # noqa: E402
import triage  # noqa: E402
from common import example_config, norm_company, norm_title  # noqa: E402

EMPTY_IDX = {"li": {}, "pair": {}, "url": {}}
APPLY_CFG = {"home_base": "Boulder, CO", "city_state": "Denver, CO",
             "nearby_places": ["Denver", "Boulder", "Longmont"], "remote_scope": "anywhere in the United States"}


def rec(**kw):
    base = {"title": "Senior Data Engineer", "company": "Acme Logistics", "location": "Remote (United States)",
            "remote": True, "url": "https://jobs.ashbyhq.com/acme-logistics/1111-2222-3333", "source": "test"}
    base.update(kw)
    return base


def scorer(apps=None, caps=None):
    return triage.Scorer(cfg=example_config("scoring.json"), caps=caps or example_config("caps.json"),
                         apply_cfg=APPLY_CFG, apps=apps or [])


def tearDownModule():
    shutil.rmtree(WS, ignore_errors=True)


class Paths(unittest.TestCase):
    def test_workspace_from_env(self):
        self.assertEqual(common.ROOT, os.path.abspath(WS))
        self.assertEqual(common.BANK_FILE, os.path.join(os.path.abspath(WS), "_jobbank", "jobs.json"))

    def test_missing_user_config_points_to_setup(self):
        with self.assertRaises(SystemExit) as cm:
            common.config("scoring.json", required=True)
        self.assertIn("SETUP_JOBHUNT.md", str(cm.exception))

    def test_examples_are_valid(self):
        for name in ("scoring", "queries", "watchlist", "caps", "approval"):
            self.assertIsInstance(example_config(name + ".json"), dict, name)


class BankTests(unittest.TestCase):
    def test_same_company_title_merges_across_sources(self):
        data = {"jobs": {}}
        c1 = bank.upsert(data, [rec()], idx=EMPTY_IDX)
        c2 = bank.upsert(data, [rec(url="https://www.linkedin.com/jobs/view/4490000001/", company="Acme Logistics, Inc.",
                                    title="Senior Data Engineer - Remote")], idx=EMPTY_IDX)
        self.assertEqual((c1["new"], c2["merged"]), (1, 1))
        self.assertEqual(len(data["jobs"]), 1)
        self.assertEqual(len(next(iter(data["jobs"].values()))["sources"]), 2)

    def test_two_requisitions_same_board_stay_separate(self):
        data = {"jobs": {}}
        bank.upsert(data, [rec(ats="ashby", ats_board="acme", ats_job_id="a1")], idx=EMPTY_IDX)
        c = bank.upsert(data, [rec(ats="ashby", ats_board="acme", ats_job_id="a2",
                                   url="https://jobs.ashbyhq.com/acme-logistics/a2")], idx=EMPTY_IDX)
        self.assertEqual(c["new"], 1)

    def test_history_marks_already_applied(self):
        idx = {"li": {"4490000002": {"where": "_applications", "state": "submitted", "folder": "x"}},
               "pair": {}, "url": {}}
        c = bank.upsert({"jobs": {}}, [rec(linkedin_id="4490000002", url="")], idx=idx)
        self.assertEqual(c["already_applied"], 1)

    def test_invalid_records_rejected(self):
        c = bank.upsert({"jobs": {}}, [{"title": "x"}], idx=EMPTY_IDX)
        self.assertEqual(c["invalid"], 1)

    def test_normalizers(self):
        self.assertEqual(norm_company("Acme Logistics, Inc."), norm_company("acme logistics"))
        self.assertEqual(norm_title("Sr. Data Engineer (Remote)"), norm_title("Senior Data Engineer"))

    def test_history_index_reads_applications_folder(self):
        folder = os.path.join(WS, "_applications", "acme-analytics-data-engineer")
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, "posting.md"), "w", encoding="utf-8") as fh:
            fh.write("# Data Engineer — Acme Analytics\nURL: https://boards.greenhouse.io/acmeanalytics/jobs/123\n")
        with open(os.path.join(folder, "state.json"), "w", encoding="utf-8") as fh:
            json.dump({"state": "submitted", "history": [{"at": "2026-01-10T10:00:00+00:00", "state": "submitted"}]}, fh)
        try:
            idx = bank.history_index()
            hit = bank.history_match(rec(title="Data Engineer", company="Acme Analytics",
                                         url="https://boards.greenhouse.io/acmeanalytics/jobs/123"), idx)
            self.assertEqual(hit["state"], "submitted")
            apps = bank.applications()
            self.assertEqual(apps[0]["submitted"], "2026-01-10")
        finally:
            shutil.rmtree(os.path.join(WS, "_applications"))


    def test_history_index_reads_shipped_pipeline_layout(self):
        """A submitted row in the shipped pipeline header (Date | Company — Role | Location |
        Status | ...) is seen by dedupe (upsert) and by sync-history's history_match."""
        logs = os.path.join(WS, "_logs")
        os.makedirs(logs, exist_ok=True)
        with open(os.path.join(logs, "OPPORTUNITY_PIPELINE.md"), "w", encoding="utf-8") as fh:
            fh.write("# Opportunity Pipeline\n\n"
                     "| Date | Company — Role | Location | Status | Next action | Follow-up | Link | Notes |\n"
                     "|---|---|---|---|---|---|---|---|\n"
                     "| 2026-01-12 | Globex (fictional) — Analytics Engineer | Remote (United States) | submitted "
                     "| Wait for response | 2026-01-22 | https://jobs.example.com/globex/confirmation/12345 "
                     "| Jordan Lee applied as guest. |\n")
        try:
            idx = bank.history_index()
            hit = bank.history_match(rec(title="Analytics Engineer", company="Globex",
                                         url="https://boards.example.com/globex/999"), idx)
            self.assertIsNotNone(hit)
            self.assertEqual(hit["where"], "pipeline")
            self.assertEqual(hit["state"], "submitted")
            c = bank.upsert({"jobs": {}}, [rec(title="Analytics Engineer", company="Globex",
                                              url="https://boards.example.com/globex/999")], idx=idx)
            self.assertEqual(c["already_applied"], 1)
            # sync-history path: an open bank job matching the row is re-marked as already applied
            r = rec(title="Analytics Engineer", company="Globex", url="https://boards.example.com/globex/999")
            r["status"] = "new"
            self.assertEqual(bank._history_status(bank.history_match(r, idx)), "already_applied")
        finally:
            shutil.rmtree(logs)

    def test_pipeline_rows_tolerates_older_header(self):
        text = ("| Date | Source | Type | Company / Opportunity | Fit | Next | Status | Notes / Blockers |\n"
                "|---|---|---|---|---|---|---|---|\n"
                "| 2026-01-05 | https://jobs.example.com/acme/1 | job | Acme Corp — Data Engineer | high | wait "
                "| submitted | none |\n")
        rows = bank.pipeline_rows(text)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["company_role"], "Acme Corp — Data Engineer")
        self.assertEqual(rows[0]["status"], "submitted")
        self.assertEqual(rows[0]["link"], "https://jobs.example.com/acme/1")

class TriageTests(unittest.TestCase):
    def setUp(self):
        self.s = scorer()

    def test_target_remote_with_skills_is_apply(self):
        t = self.s.score(rec(description="Build Python and SQL pipelines in Airflow and dbt on Snowflake for "
                                         "our freight and logistics platform.", posted_at="2099-01-01"))
        self.assertEqual(t["bucket"], "apply", t)
        self.assertIn("logistics", t["reasons"])

    def test_local_from_apply_config(self):
        t = self.s.score(rec(location="Longmont, CO (Hybrid)", remote=None))
        self.assertEqual(t["location_fit"], "local")

    def test_home_region_pattern(self):
        t = self.s.score(rec(location="Fort Collins, CO", remote=None))
        self.assertEqual(t["location_fit"], "local")

    def test_onsite_elsewhere_is_skip(self):
        t = self.s.score(rec(location="Austin, TX (On-site)", remote=None))
        self.assertEqual((t["location_fit"], t["bucket"]), ("out", "skip"))

    def test_remote_outside_scope_blocks(self):
        t = self.s.score(rec(location="Remote - Canada"))
        self.assertEqual(t["bucket"], "skip")

    def test_nationwide_listing_flagged(self):
        t = self.s.score(rec(location="United States", remote=None))
        self.assertEqual(t["location_fit"], "remote?")

    def test_local_only_scope_rejects_remote(self):
        cfg = example_config("scoring.json")
        cfg["location"]["remote_ok"] = False
        s = triage.Scorer(cfg=cfg, caps={}, apply_cfg=APPLY_CFG, apps=[])
        self.assertEqual(s.score(rec())["location_fit"], "out")

    def test_missing_remote_ok_means_review_not_apply(self):
        cfg = example_config("scoring.json")
        cfg["location"].pop("remote_ok", None)
        s = triage.Scorer(cfg=cfg, caps={}, apply_cfg=APPLY_CFG, apps=[])
        t = s.score(rec(description="Build Python and SQL pipelines in Airflow and dbt on Snowflake for "
                                    "analytics; Spark and Kafka streaming; AWS."))
        self.assertEqual(t["location_fit"], "remote?")
        self.assertNotEqual(t["bucket"], "apply")

    def test_skip_blocker(self):
        t = self.s.score(rec(description="Active TS/SCI security clearance required."))
        self.assertEqual(t["bucket"], "skip")

    def test_review_blocker_caps_bucket(self):
        t = self.s.score(rec(description="SQL Python dbt Airflow Snowflake. Travel up to 60% to customer sites.",
                             posted_at="2099-01-01"))
        self.assertEqual(t["bucket"], "review", t)

    def test_unrelated_title_low(self):
        t = self.s.score(rec(title="Store Associate", description=""))
        self.assertNotEqual(t["bucket"], "apply")

    def test_company_cap(self):
        import datetime as dt
        d = dt.date.today().isoformat()
        apps = [{"company": "Acme Logistics", "state": "submitted", "submitted": d}] * 3
        t = scorer(apps=apps).score(rec())
        self.assertTrue(any("company cap" in f for f in t["blockers"]), t)
        t2 = scorer(apps=apps[:1]).score(rec(company="Other Example Co"))
        self.assertFalse(any("company cap" in f for f in t2["blockers"]))


class SourceParsers(unittest.TestCase):
    def test_gmail_alert_parse(self):
        text = ("Jordan,\nYour job alert for data engineer\n\n"
                "Senior Data Engineer\nAcme Analytics\nDenver, CO (Hybrid)\n"
                "View job: https://www.linkedin.com/comm/jobs/view/4490000123/?trk=x\n"
                "\n----------------------------------------\n"
                "Analytics Engineer\nExample Freight Co\nUnited States (Remote)\n"
                "View job: https://www.linkedin.com/comm/jobs/view/4490000456/\n")
        out = gmail_alerts.parse(text)
        self.assertEqual([r["linkedin_id"] for r in out], ["4490000123", "4490000456"])
        self.assertEqual(out[0]["company"], "Acme Analytics")
        self.assertTrue(out[1]["remote"])

    def test_rss_parse(self):
        import re
        xml = ("<rss><channel><item><title>Acme Analytics: Senior Data Engineer</title>"
               "<link>https://weworkremotely.com/remote-jobs/acme-senior-data-engineer</link>"
               "<region>Anywhere in the World</region><pubDate>Mon, 05 Jan 2026 10:00:00 +0000</pubDate>"
               "<description>&lt;p&gt;Pipelines&lt;/p&gt;</description></item></channel></rss>")
        orig = boards.http_get
        boards.http_get = lambda url, **kw: xml
        try:
            out = boards.rss([{"name": "weworkremotely", "url": "https://weworkremotely.com/x.rss"}],
                             re.compile("data engineer", re.I), None, spacing=0)
        finally:
            boards.http_get = orig
        self.assertEqual((out[0]["company"], out[0]["title"]), ("Acme Analytics", "Senior Data Engineer"))


class BrowserPlan(unittest.TestCase):
    def test_rotation_and_urls(self):
        q = example_config("queries.json")
        state = {}
        p1 = discover.browser_plan(q, state, "week", advance=True)
        p2 = discover.browser_plan(q, state, "week", advance=True)
        self.assertTrue(p1["linkedin"])
        self.assertNotEqual(p1["linkedin"][0]["id"], p2["linkedin"][0]["id"])
        self.assertIn("f_TPR=r604800", p1["linkedin"][0]["url"])
        self.assertTrue(all(s["source"] != "builtin_browser" for s in p1["sites"]))  # disabled site skipped


if __name__ == "__main__":
    unittest.main()
