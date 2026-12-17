import json
from pathlib import Path
import unittest

from tools import route


class WorkflowTests(unittest.TestCase):
    def test_stage_beats_subject_and_keeps_risks(self):
        for text, skill, marker in (
            ("Lập kế hoạch schema drift", "plan", "[schema]"),
            ("Review dbt build trước publish", "evidence-review", "[artifact]"),
            ("Rà soát lại Airflow DAG, chưa sửa", "evidence-review", "[dag]"),
            ("Review backfill payload", "evidence-review", "[stale]"),
            ("Propose a plan for SCD2", "plan", "[time]"),
        ):
            with self.subTest(text=text):
                r = route.route(text)
                self.assertEqual(r["skill"], f"skills/de-{skill}/SKILL.md")
                self.assertTrue(r["read_only"])
                self.assertIn(marker, r["prompt"])
                self.assertIn("Chỉ đọc", r["prompt"])
                for forbidden in ("Gộp patch", "Viết test để", "An toàn thì sửa"):
                    self.assertNotIn(forbidden, r["prompt"])

    def test_scope_and_order(self):
        cases = (
            ("Lập kế hoạch rồi triển khai rồi review code", "plan code review"),
            ("Review và fix lỗi ở parser", "review code"),
            ("Review rồi lên kế hoạch sửa dbt", "review plan"),
            ("Review plan triển khai", "review"),
            ("Review query plan", "review"),
            ("Triển khai theo spec đã duyệt", "code"),
            ("Implement parser, then review the diff", "code review"),
            ("Chỉ review và đề xuất sửa, chưa code", "review"),
            ("Plan migration and fix bugs, read only", "plan"),
            ("Chỉ lập kế hoạch, không triển khai", "plan"),
            ("Thiết kế kế hoạch thay đổi KPI", "plan"),
            ("Plan a code review", "plan"),
            ("Lập kế hoạch sửa join và thêm test", "plan"),
            ("Plan tests and code changes", "plan"),
            ("Chỉ review dbt rồi sửa sau khi tui xác nhận", "review"),
            ("Chỉ đề xuất cách tối ưu SQL, chờ xác nhận mới làm", "plan"),
            ("Review then fix after my approval", "review"),
            ("Review then fix if approved", "review"),
            ("Review rồi fix sau khi tui đồng ý", "review"),
            ("Sửa lỗi theo code review", "code"),
            ("Viết test theo review", "code"),
            ("Giải thích code dbt", "review"),
            ("Xin plan cho dbt", "plan"),
            ("Review PR và đề xuất fix", "review"),
            ("Lập kế hoạch rồi sửa ingestion", "plan code"),
            ("Plan: implement dbt, test it", "plan"),
            ("Sửa typo README về code review", "code"),
            ("Tối ưu SQL theo kế hoạch đã phê duyệt", "code"),
            ("Xem xét PR", "review"),
            ("Review then fix, không sửa file", "review"),
            ("Fix dbt model and run tests", "code"),
        )
        for text, stages in cases:
            with self.subTest(text=text):
                r = route.route(text)
                self.assertEqual(r["workflow"], stages.split())
                self.assertEqual(r["read_only"], "code" not in stages)
                if len(r["workflow"]) > 1:
                    self.assertIn(" → ".join(r["workflow"]), r["prompt"])

    def test_observation_changes_risk_not_the_assignment(self):
        for intent in ("plan", "review"):
            r = route.route("Sửa join và thêm test", topic=intent)
            self.assertTrue(r["read_only"])
            self.assertEqual(r["workflow"], [intent])
        r = route.route("Sửa logic dbt, chờ tôi xác nhận mới làm")
        self.assertTrue(r["read_only"])
        self.assertNotIn("sửa gọn tại gốc", r["prompt"])
        for intent in ("Review", "Plan"):
            for signal, level in (("state", "critical"), ("display_only", "standard")):
                r = route.route(intent + " parser", observed=[signal])
                self.assertEqual(r["mode"], level)
                self.assertEqual(r["workflow"], [intent.lower()])
                self.assertTrue(r["read_only"])
                self.assertNotIn("chỉ đổi lớp hiển thị", r["prompt"])
        r = route.route("Review replay, chỉ đọc", topic="pipeline", mode="fast")
        self.assertEqual(r["mode"], "critical")
        self.assertTrue(r["read_only"])
        self.assertIn("[stale]", r["prompt"])
        self.assertNotIn("Gộp patch", r["prompt"])

    def test_domains_are_scoped_and_resolve(self):
        root = Path(__file__).resolve().parents[1]
        for name, words in route.DOMAINS.items():
            with self.subTest(name=name):
                r = route.route("Review " + words[0] + " private_xyz")
                self.assertIn(name, r["domains"])
                self.assertNotIn("private_xyz", json.dumps(r))
                path, _, anchor = route.domain_ref(name).partition("#")
                body = (root / path).read_text(encoding="utf8").casefold()
                if anchor:
                    self.assertIn("## " + anchor + "\n", body)
                self.assertIn(route.domain_ref(name), r["prompt"])
        self.assertEqual(route.route("Fix typo in healthcare README")["domains"], [])
        self.assertEqual(route.route("Review docs/social/shop.md")["domains"], [])
        self.assertEqual(route.route("Review social_id and marketplace_key")["domains"], [])
        self.assertEqual(set(route.route("Review e-commerce và logistics")["domains"]),
                         {"ecommerce", "logistics"})
        self.assertEqual(route.route("Review patient identifiers for healthcare")["mode"], "critical")

    def test_preview_and_dry_run_separated_from_real_writes(self):
        # Preview / dry-run thuần -> Standard, không nạp toàn bộ skill và không bơm bộ REPLAY ghi thật.
        pure_preview = (
            "Lập plan rồi code rồi review thay đổi CLI ingestion backfill. Thêm cờ --preview-backfill "
            "để người vận hành biết cách chia khoảng [start,end) thành cửa sổ 24 giờ liên tiếp tính từ start.",
            "Thêm chế độ --dry-run cho lệnh backfill CLI, không ghi dữ liệu",
            "Thêm cờ preview backfill cho CLI ingestion, chỉ tính kế hoạch cửa sổ",
            "Review tính năng --preview-backfill, chỉ đọc",
            "Plan and implement dry-run mode for replay CLI without writing data",
        )
        for task in pure_preview:
            with self.subTest(task=task):
                r = route.route(task)
                self.assertEqual(r["mode"], "standard")
                self.assertFalse(r["load_skill"])
                self.assertEqual(r["reason"], "preview_dry_run")
                self.assertNotIn("[stale]", r["prompt"])
                self.assertIn("Preview/dry-run", r["prompt"])
                self.assertIn("caller trực tiếp", r["prompt"])
                self.assertNotIn("stage_skills", r)

        # Ca hỗn hợp preview + sửa ghi thật / watermark / upsert / --apply vẫn bắt buộc Critical.
        real_write_mixed = (
            "Thêm --preview-backfill và đổi điều kiện watermark từ > thành >=",
            "Sửa lệnh chạy backfill trong README.md từ --dry-run sang --apply",
            "Thêm --dry-run và sửa logic backfill ghi vào đích",
            "Thêm --preview-backfill và sửa logic upsert dedup",
            "Add --dry-run flag and change primary key on raw.events",
            "Thêm --preview-backfill và đổi lịch chạy DAG production",
        )
        for task in real_write_mixed:
            with self.subTest(task=task):
                r = route.route(task, mode="fast")
                self.assertEqual(r["mode"], "critical")
                self.assertTrue(r["load_skill"])

        # Preview thuần đọc source thấy chạm state -> nâng thẳng Standard -> Critical và có stage_skills.
        escalated = route.reassess(pure_preview[0], observed=["state"])
        self.assertEqual(escalated["initial_mode"], "standard")
        self.assertEqual(escalated["mode"], "critical")
        self.assertTrue(escalated["load_skill"])
        self.assertEqual(
            escalated["stage_skills"],
            {
                "plan": "skills/de-plan/SKILL.md",
                "code": "skills/de-pipeline/SKILL.md",
                "review": "skills/de-evidence-review/SKILL.md",
            },
        )

    def test_preview_does_not_mask_an_independent_replay(self):
        for task in (
            "Thêm --dry-run và thực hiện replay",
            "Tắt preview và backfill 30 ngày",
            "Thêm --preview-backfill sau đó backfill 7 ngày vào bảng raw",
            "Review --preview-backfill rồi chạy lại dữ liệu",
            "Run backfill after preview",
            "Preview replay and run the actual backfill",
            "Implement --dry-run for backfill and then execute backfill",
            "Backfill 30 ngày rồi thêm preview",
            "Backfill 7 ngày không dùng `--dry-run`",
            "Giữ nguyên CLI và thực hiện replay sau khi preview",
            "Thêm preview, giữ nguyên CLI, thực hiện replay",
            "Thực hiện replay sau preview",
            "Thêm preview và sửa replay",
            "Preview rồi chạy `backfill` thật",
        ):
            with self.subTest(task=task):
                result = route.route(task, mode="fast")
                self.assertEqual(result["mode"], "critical")
                self.assertEqual(result["risk"], "high")
                self.assertTrue(result["load_skill"])
                self.assertIn("[stale]", result["prompt"])
                self.assertNotIn("Preview/dry-run", result["prompt"])

    def test_preview_with_explicit_writes_is_critical_even_without_replay_keyword(self):
        for task in ("Thêm --dry-run rồi ghi thật", "Preview xong ghi dữ liệu", "Preview rồi chạy job thật"):
            with self.subTest(task=task):
                self.assertEqual(route.route(task)["mode"], "critical")

    def test_preview_only_keeps_standard(self):
        for task in (
            "Chỉ xem trước backfill 30 ngày, không ghi dữ liệu",
            "Run backfill --dry-run",
            "Chạy backfill --dry-run",
            "Chỉ preview, không chạy replay",
            "Thêm `--preview-backfill`, không thực hiện replay",
            "Thêm chế độ preview cho CLI backfill, không chạy job thật",
        ):
            with self.subTest(task=task):
                result = route.route(task)
                self.assertEqual(result["mode"], "standard")
                self.assertEqual(result["reason"], "preview_dry_run")
                self.assertFalse(result["load_skill"])

    def test_scoped_review_preserves_requested_implementation(self):
        for task, stages in (
            ("Lập plan rồi code rồi review thay đổi CLI ingestion backfill. "
             "Thêm cờ --preview-backfill. Chỉ review diff trong phạm vi bài này.", "plan code review"),
            ("Code xong chỉ review diff trong phạm vi bài này", "code review"),
            ("Implement parser, then review only the diff", "code review"),
        ):
            with self.subTest(task=task):
                result = route.route(task)
                self.assertEqual(result["workflow"], stages.split())
                self.assertFalse(result["read_only"])
                self.assertNotIn("Chỉ đọc", result["prompt"])

    def test_review_scope_does_not_authorize_edits(self):
        for task in (
            "Chỉ review diff trong phạm vi bài này",
            "Chỉ review diff và sửa sau khi tui xác nhận",
            "Chỉ review diff, thêm nhận xét về lỗi",
            "Lập plan rồi code, chỉ review diff, chưa triển khai",
            "Sửa parser rồi chỉ review diff, không sửa file",
            "Review only the diff and fix after approval",
            "Tôi chỉ review diff và sửa sau",
            "Lập plan rồi code, chỉ review diff, chờ xác nhận",
            "Code xong chỉ review, chưa sửa code",
        ):
            with self.subTest(task=task):
                result = route.route(task)
                self.assertTrue(result["read_only"])
                self.assertNotIn("code", result["workflow"])
                self.assertIn("Chỉ đọc", result["prompt"])

    def test_multistage_shared_evidence_and_stage_skills(self):
        # Standard đa bước: không tự cài lỗi thừa, dùng chung bằng chứng, không nạp cả bộ skill.
        std = route.route("Lập plan rồi code rồi review thay đổi parser")
        self.assertEqual(std["mode"], "standard")
        self.assertFalse(std["load_skill"])
        self.assertNotIn("stage_skills", std)
        self.assertIn("dùng chung bằng chứng", std["prompt"])
        self.assertIn("caller trực tiếp", std["prompt"])
        self.assertIn("không tự cài lỗi thừa", std["prompt"])

        # Critical đa bước: có stage_skills theo từng bước để chỉ nạp đúng lúc vào bước đó.
        crit = route.route("Lập plan rồi code rồi review sửa watermark backfill")
        self.assertEqual(crit["mode"], "critical")
        self.assertTrue(crit["load_skill"])
        self.assertEqual(
            crit["stage_skills"],
            {
                "plan": "skills/de-plan/SKILL.md",
                "code": "skills/de-pipeline/SKILL.md",
                "review": "skills/de-evidence-review/SKILL.md",
            },
        )
        self.assertIn("Nạp skill đúng bước", crit["prompt"])
        self.assertNotIn("không tự cài lỗi thừa", crit["prompt"])
