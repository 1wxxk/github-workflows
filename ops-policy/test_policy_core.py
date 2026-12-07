import unittest
import policy_core as p

class PolicyTests(unittest.TestCase):
    def test_profiles(self):
        for profile in p.PROFILES:
            self.assertIn("security / scan",p.required_checks(profile))
        self.assertEqual(p.minimum_reviews("team"),1)
        self.assertEqual(p.quality_options("production",stack="gradle"),(70,True))
        with self.assertRaises(ValueError):
            p.quality_options("production",69)
    def test_detection(self):
        self.assertEqual(p.select_stack(["pom.xml","target/package.json"]),("maven","."))
        self.assertEqual(p.detect_stacks(["backend/pom.xml","frontend/package.json"]),[("maven","backend"),("node","frontend")])
        for paths in ([],["pom.xml","package.json"]):
            with self.assertRaises(ValueError):
                p.select_stack(paths)
    def test_config(self):
        self.assertEqual(p.validate_project({"stack":"maven","java_version":"17"})["java_version"],"17")
        for config in ({"stack":"maven","unknown":True},{"stack":"maven","java_version":"17;evil"},
                       {"stack":"maven","working_directory":"../x"},{"stack":"maven","coverage_min":True},
                       {"stack":"maven","working_directory":"backend"},{"stack":"maven","osv":"false"},
                       {"stack":"maven","node_version":"24"}):
            with self.assertRaises(ValueError):
                p.validate_project(config)
        with self.assertRaises(ValueError):
            p.validate_project({"profile":"lite","stack":"node"},controller="team")
    def test_capability(self):
        self.assertEqual(p.protection_availability(200),"available")
        self.assertEqual(p.protection_availability(403,"Upgrade to GitHub Pro or make this repository public"),"plan-restricted")
        self.assertEqual(p.protection_availability(403,"Forbidden"),"unknown")
    def test_pr_checks(self):
        pr={"state":"OPEN","isDraft":False,"isCrossRepository":False,"baseRefName":"main","headRefOid":"a"*40,
            "title":"ci: \ubcc0\uacbd","body":"\uac80\uc99d"}
        self.assertTrue(p.same_repo_pr(pr,"main") and p.korean_pr(pr))
        self.assertFalse(p.same_repo_pr({**pr,"isDraft":True},"main"))
        self.assertFalse(p.same_repo_pr({**pr,"isCrossRepository":None},"main"))
        self.assertEqual(p.passed_checks([{"name":"gate","conclusion":"SUCCESS"}],{"gate"}),{"gate"})
        for bad in ("FAILURE","SKIPPED","NEUTRAL",None):
            with self.assertRaises(ValueError):
                p.passed_checks([{"name":"gate","conclusion":bad}],{"gate"},lambda *_:True)
        with self.assertRaises(ValueError):
            p.passed_checks([],{"gate"})
        with self.assertRaises(ValueError):
            p.passed_checks([{"name":"gate","conclusion":"SUCCESS"},{"name":"gate","conclusion":"FAILURE"}],{"gate"})
