import unittest

from tools import route


class TeamRoutingTests(unittest.TestCase):
    def test_routing(self):
        for task, skill in [("Chia việc cho 3 agent theo Spec Kit", "team")]:
            result = route.route(task)
            self.assertEqual(result["skill"], f"skills/de-{skill}/SKILL.md")
            self.assertTrue(result["load_skill"])
        for task in ("Sửa typo README về diagram", "Kiểm tra agent đơn", "Tối ưu truy vấn SQL"):
            self.assertNotIn("support_skills", route.route(task))
        for task, support in [("Lập plan chia việc cho nhiều agent sửa watermark", "team")]:
            r = route.route(task)
            self.assertTrue(r["read_only"])
            self.assertIn(f"skills/de-{support}/SKILL.md", r["support_skills"])
        r = route.route("Lập plan rồi code rồi review sửa watermark với 2 agent")
        self.assertEqual(r["stage_skills"]["code"], "skills/de-pipeline/SKILL.md")
        self.assertIn("skills/de-team/SKILL.md", r["prompt"])
        self.assertEqual(route.route("Chia việc cho 2 agent", observed=["state"])["mode"], "critical")

    def test_preserve_mixed_workflows(self):
        for task in ("Chia việc cho 3 agent theo Spec Kit", "Phân công 2 agent kiểm watermark"):
            result = route.route(task)
            self.assertTrue(result["read_only"])
            self.assertEqual(result["workflow"], ["plan"])
        mixed = route.route("Sửa hàm pipeline")
        self.assertEqual(mixed["skill"], "skills/de-pipeline/SKILL.md")
        self.assertNotIn("support_skills", mixed)
        self.assertIn("caller", mixed["prompt"])
        self.assertNotIn("support_skills", route.route("Không vẽ diagram, chỉ review code"))
        self.assertIn("skills/de-team/SKILL.md", route.route("Chia việc cho 2 agent rồi code")["support_skills"])
