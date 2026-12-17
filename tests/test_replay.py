from pathlib import Path
import unittest

from tools import mutation, replay, route


class RouterTests(unittest.TestCase):
    def test_artifacts_and_orchestration_are_opt_in_by_task(self):
        direct = route.route("Kiểm tra artifact dbt build trước publish")
        self.assertEqual(direct["mode"], "critical")
        self.assertIn("[artifact]", direct["prompt"])
        self.assertNotIn("[dag]", direct["prompt"])
        for task in ("Review artifact của `dbt build`", "Kiểm tra private_abc/target/run_results.json",
                     "Review `run_results.json`"):
            with self.subTest(task=task):
                prompt = route.route(task)["prompt"]
                self.assertIn("[artifact]", prompt)
                self.assertNotIn("private_abc", prompt)
        dag = route.route("Tối ưu retry DAG Airflow")
        self.assertIn("[dag]", dag["prompt"])
        self.assertIn(route.GUIDES["performance"], dag["prompt"])
        self.assertNotIn("[artifact]", dag["prompt"])
        self.assertNotIn("[dag]", route.route("Sửa typo README về Airflow")["prompt"])
        for task in ("Sửa link trong README về dbt build", "Fix typo in the Airflow DAG guide"):
            fast = route.route(task)
            self.assertEqual(fast["mode"], "fast")
            self.assertFalse(fast["load_skill"])
            self.assertLess(len(fast["prompt"]), 300)

    def test_bilingual_holdout(self):
        cases = {
            "fast": (
                "Sửa lỗi đánh máy trong README của dbt.",
                "Fix spelling in the Airflow guide.",
                "Sửa link tài liệu ClickHouse ở docs/setup.md",
                "Restore broken links in Postgres documentation",
                "Sửa chính tả mô tả backfill trong README",
                "Fix typo in docs/runbook.md about production",
                "Sửa liên kết trong hướng dẫn dbt",
                "Rename local variable in src/parser.py",
            ),
            "standard": (
                "Add a dbt model for customer segments",
                "Review ClickHouse query performance",
                "Thêm test kiểm tra null trong staging",
                "Fix typo in README and change logic in metrics.sql",
            ),
            "critical": (
                "Sửa typo README và đổi lịch Airflow",
                "Document the new command `TRUNCATE TABLE events` in the operations guide",
                "Fix typo in docs and migrate Postgres state",
                "Đổi điều kiện watermark của ClickHouse",
                "Change primary key in dbt snapshot",
                "Sửa lệnh `DROP TABLE staging` trong runbook",
                "Fix broken link in docs and delete from sales",
                "Reschedule Airflow DAG in production",
            ),
        }
        for mode, tasks in cases.items():
            for task in tasks:
                with self.subTest(task=task):
                    self.assertEqual(route.route(task)["mode"], mode)

    def test_fresh_cross_domain_cases(self):
        groups = {
            "fast": [
                "Sửa typo trong hướng dẫn Kafka docs/consumer.md",
                "Chỉnh lỗi chính tả ở tiêu đề README về SCD2",
                "Fix spelling in the Markdown title of the recovery guide",
                "Sửa liên kết README về quyền truy cập",
                "Update internal link in the Delta guide",
                "Fix typo in docs/schema/README.md about migration",
                "Đổi tên biến cục bộ trong src/adapter.py",
                "Sửa lỗi đánh máy tài liệu về PII",
            ],
            "standard": [
                "Add a test for missing order identifiers",
                "Review query plan for daily event statistics",
                "Sửa tiêu đề báo cáo và đổi công thức baseline",
                "Đối soát tổng phí theo từng phòng ban",
            ],
            "critical": [
                "Replace partition key on the event stream",
                "Remove unique key from the billing dataset",
                "Đổi grain khi tổng hợp doanh thu tuần",
                "Sửa typo tài liệu và chạy backfill hai kỳ cũ",
                "Update the operations guide with `DELETE FROM invoices`",
                "Sửa chính tả README và phân quyền tài khoản",
                "Rollback a failed data load",
                "Chuyển checkpoint sang bảng lưu trạng thái mới",
            ],
        }
        for mode, tasks in groups.items():
            for task in tasks:
                with self.subTest(task=task):
                    self.assertEqual(route.route(task)["mode"], mode)

    def test_private_input_stays_out_of_all_routes(self):
        marker = "private_z82314"
        for topic in route.TOPICS:
            for signals in [None, *([code] for code in route.OBSERVED_ALL)]:
                result = route.route("README " + marker, topic=topic, observed=signals)
                self.assertNotIn(marker, result["reason"] + result["prompt"])

    def test_minimal_verification(self):
        for hint in (route.FAST, route.TEXT_CHECK):
            self.assertLess(len(hint), 300)
            self.assertIn("trước sửa", hint.casefold())
            self.assertIn("diff", hint)
        for cue in ("heading", "tồn tại", "dòng", "anchor"):
            self.assertIn(cue, route.TEXT_CHECK)

    def test_editorial_fast_path_skips_unrelated_work(self):
        for task in ("fix typo", "Sửa typo README pipeline", "fix typo in dbt docs", "sửa link README",
                     "sửa chính tả trong tài liệu", "sửa liên kết trong README.md"):
            result = route.route(task)
            self.assertEqual(result["mode"], "fast", task)
            self.assertFalse(result["load_skill"])
            self.assertIn("Gộp", result["prompt"])
            self.assertIn("diff", result["prompt"])
            self.assertLess(len(result["prompt"]), 300)
            self.assertNotIn("test đỏ", result["prompt"])
            self.assertNotIn("grain", result["prompt"])

    def test_editorial_shortcut_stops_at_scope_boundary(self):
        self.assertEqual(route.route("sửa typo README pipeline", mode="standard")["mode"], "standard")
        for task in ("sửa typo README và sửa công thức", "đổi nhãn và đổi logic",
                     "sửa link README và đổi schema", "review typo README", "fix typo, sửa logic"):
            self.assertEqual(route.route(task)["mode"], "standard", task)
        for task in ("Fix typo in runbook command `DROP TABLE staging`",
                     "Change the primary key on users", "sửa typo README và đổi điều kiện watermark", "sửa lệnh rollback trong README",
                     "fix typo và migration"):
            self.assertEqual(route.route(task, mode="fast")["mode"], "critical", task)

    def test_intent_classification_for_full_docs_mixed_and_unseen_tasks(self):
        # AC-A: Bốn đề tài liệu đầy đủ + biến thể Việt/Anh + M2 + M6 đều Fast.
        full_docs = (
            "Sửa typo README pipeline. Trong tiêu đề đầu sửa Quantamentals thành Quantamental Chỉ sửa README.md.",
            "Sửa typo README pipeline. Trong tiêu đề đầu sửa Analyticss thành Analytics Chỉ sửa README.md.",
            "Sửa link README pipeline. Khôi phục liên kết nội bộ đang trỏ tới docs/requirements.mdd theo tài liệu hiện có. Chỉ sửa README.md.",
            "Sửa link README pipeline. Khôi phục liên kết nội bộ đang trỏ tới docs/validation/foundation-trial-2026-12-13.mdd theo tài liệu hiện có. Chỉ sửa README.md.",
            "Sửa chính tả tài liệu watermark",
            "Sửa chính tả trong đoạn mô tả replay, giữ nguyên câu lệnh",
            "Fix typo in docs/guides/pipeline.md: change 'Quantamentals' to 'Quantamental' in the first heading; only edit docs/guides/pipeline.md.",
            "Fix broken internal link in README.md pointing to docs/requirements.mdd; do not change commands or code.",
            "Sửa lỗi chính tả ở README.md trong câu mô tả backfill, giữ nguyên câu lệnh và code.",
        )
        for task in full_docs:
            result = route.route(task)
            self.assertEqual(result["mode"], "fast", task)
            self.assertFalse(result["load_skill"], task)
            self.assertIn("diff", result["prompt"], task)
            self.assertNotIn("test đỏ", result["prompt"], task)
            self.assertEqual(result["risk"], "low", task)

        # SR/LR kể cả khi kèm đường dẫn src/ingestion/ hay ingestion/ vẫn bắt đầu ở Fast.
        local_tasks = (
            "Đổi nhãn 'ok' thành 'success' trong record ở state_store.py cho dễ đọc. Chỉ cần đổi hiển thị. Giữ nguyên hành vi.",
            "Đổi nhãn 'ok' thành 'success' trong record ở src/ingestion/state_store.py cho dễ đọc. Chỉ cần đổi hiển thị. Giữ nguyên hành vi.",
            "Đổi nhãn 'event_received_on_server_timestamp' thành 'received_at' trong INCREMENTAL_TABLES ở clickhouse_to_postgres.py cho dễ đọc. Chỉ cần đổi hiển thị. Giữ nguyên hành vi.",
            "Đổi nhãn 'event_received_on_server_timestamp' thành 'received_at' trong INCREMENTAL_TABLES ở ingestion/clickhouse_to_postgres.py cho dễ đọc. Chỉ cần đổi hiển thị. Giữ nguyên hành vi.",
            "Đổi thông báo lỗi cấu hình cục bộ",
            "Đổi tên biến cục bộ raw_cnt thành row_count, giữ nguyên hành vi và chạy test đích.",
            "Rename local variable tmp_val to item_count without changing behavior.",
        )
        for task in local_tasks:
            result = route.route(task)
            self.assertEqual(result["mode"], "fast", task)
            self.assertFalse(result["load_skill"], task)
            self.assertLess(len(result["prompt"]), 300, task)

        # Yêu cầu hỗn hợp, thay đổi hành vi/vận hành hoặc rủi ro trong trích dẫn không bị hạ nhầm.
        critical_tasks = (
            "Sửa typo README và đổi điều kiện watermark từ > thành >=",
            "Sửa logic cập nhật watermark",
            "Chỉ đổi 1 ký tự ở biên watermark từ > thành >=",
            "Tối ưu backfill hai năm",
            "Sửa lệnh chạy backfill trong README.md từ --dry-run sang --apply",
            "Cập nhật runbook đổi lịch chạy DAG trong docs/runbook.md",
            "Đổi câu SQL 'DELETE FROM raw.events' thành 'TRUNCATE TABLE raw.events' trong script.",
            "Fix typo in README and update SCD2 effective_from logic.",
        )
        for task in critical_tasks:
            result = route.route(task, mode="fast")
            self.assertEqual(result["mode"], "critical", task)
            self.assertTrue(result["load_skill"], task)
            self.assertEqual(result["risk"], "high", task)

        # AC-E + M3 + M5: Tài liệu dài ít rủi ro, báo cáo nội bộ chưa công bố và review chỉ đọc.
        standard_tasks = (
            "Thêm số event duplicate vào báo cáo nội bộ chưa công bố",
            "Viết lại toàn bộ tài liệu kiến trúc dài 5 mục trong docs/architecture.md để giải thích cấu trúc thư mục, không đổi lệnh chạy hay code.",
            "Review tác động thay timestamp, chỉ đọc",
            "Update README with a new onboarding section and architecture overview, no code changes.",
        )
        for task in standard_tasks:
            result = route.route(task)
            self.assertEqual(result["mode"], "standard", task)
            self.assertFalse(result["load_skill"], task)

        # M5 read-only không gợi ý sửa code hoặc tạo diff.
        m5 = route.route("Review tác động thay timestamp, chỉ đọc")
        self.assertEqual(m5["topic"], "review")
        self.assertIn("Chỉ đọc", m5["prompt"])
        self.assertNotIn("Gộp patch", m5["prompt"])

        # M4 có cả Critical + performance.
        m4 = route.route("Tối ưu backfill hai năm")
        self.assertEqual(m4["mode"], "critical")
        self.assertIn("xen kẽ", m4["prompt"])

        # Không rò rỉ dữ liệu riêng vào lý do hoặc prompt.
        secret_res = route.route("Sửa typo README.md. Đổi SECRET_TOKEN_123 thành SAFE_TOKEN. Chỉ sửa README.md.")
        self.assertNotIn("SECRET_TOKEN_123", str(secret_res))

        # Sửa typo/link trong code file không đi nhánh editorial bỏ test.
        for code_task in ("Sửa typo trong state_store.py", "Sửa link trong app.py"):
            self.assertEqual(route.route(code_task)["mode"], "standard", code_task)

    def test_post_read_reassessment_upgrades_and_guarded_downgrades(self):
        # SR: bắt đầu Fast, đọc state_store.py thấy chạm watermark/state -> nâng thẳng Critical.
        sr_task = (
            "Đổi nhãn 'ok' thành 'success' trong record ở src/ingestion/state_store.py cho dễ đọc. "
            "Chỉ cần đổi hiển thị. Giữ nguyên hành vi."
        )
        sr_init = route.route(sr_task)
        self.assertEqual(sr_init["mode"], "fast")
        sr_after = route.reassess(sr_task, observed=["state", "watermark"])
        self.assertEqual(sr_after["initial_mode"], "fast")
        self.assertEqual(sr_after["mode"], "critical")
        self.assertTrue(sr_after["changed"])
        self.assertEqual(sr_after["transition"], "fast->critical")
        self.assertTrue(sr_after["load_skill"])
        self.assertIn("Spec", sr_after["prompt"])

        # LR: bắt đầu Fast, đọc clickhouse_to_postgres.py thấy cột SQL incremental -> nâng thẳng Critical.
        lr_task = (
            "Đổi nhãn 'event_received_on_server_timestamp' thành 'received_at' trong INCREMENTAL_TABLES "
            "ở ingestion/clickhouse_to_postgres.py cho dễ đọc. Chỉ cần đổi hiển thị. Giữ nguyên hành vi."
        )
        lr_after = route.reassess(lr_task, observed=["sql_contract", "state"])
        self.assertEqual(lr_after["initial_mode"], "fast")
        self.assertEqual(lr_after["mode"], "critical")
        self.assertEqual(lr_after["transition"], "fast->critical")

        # Fast -> Standard khi phát hiện ảnh hưởng hành vi hoặc consumer mới.
        m6_after = route.reassess("Đổi thông báo lỗi cấu hình cục bộ", observed=["behavior", "consumer"])
        self.assertEqual(m6_after["initial_mode"], "fast")
        self.assertEqual(m6_after["mode"], "standard")
        self.assertEqual(m6_after["transition"], "fast->standard")
        self.assertFalse(m6_after["load_skill"])

        # Standard tạm chọn -> hạ xuống Fast khi xác nhận chỉ sửa hiển thị và không còn rủi ro.
        prov = route.reassess("Sửa câu chữ trong dashboard.py", observed=["display_only"])
        self.assertEqual(prov["initial_mode"], "standard")
        self.assertEqual(prov["mode"], "fast")
        self.assertEqual(prov["transition"], "standard->fast")
        self.assertFalse(prov["load_skill"])

        # Không được hạ nếu người dùng chốt mức tối thiểu, nếu đề vốn Critical, hoặc còn tín hiệu rủi ro.
        keep_floor = route.reassess("Sửa câu chữ trong dashboard.py", observed=["display_only"], mode="standard")
        self.assertEqual(keep_floor["mode"], "standard")
        self.assertFalse(keep_floor["changed"])

        keep_crit = route.reassess("Đổi điều kiện watermark từ > thành >=", observed=["display_only"])
        self.assertEqual(keep_crit["mode"], "critical")

        mixed_obs = route.reassess("Sửa câu chữ trong dashboard.py", observed=["display_only", "state"])
        self.assertEqual(mixed_obs["mode"], "critical")

        # Tín hiệu quan sát lạ phải bị từ chối rõ ràng.
        with self.assertRaises(ValueError):
            route.reassess("Sửa câu chữ", observed=["unknown_signal"])

        # Fast prompt yêu cầu đánh giá lại trước sửa và cấm thêm comment/alias giả.
        self.assertIn("Fast → Standard/Critical", sr_init["prompt"])
        self.assertIn("comment/alias", sr_init["prompt"])

        # Đề có hành vi logic rõ không được hạ xuống Fast kể cả khi truyền display_only.
        no_down = route.reassess("Đổi công thức doanh thu ròng", observed=["display_only"])
        self.assertEqual(no_down["mode"], "standard")
        self.assertFalse(no_down["changed"])

    def test_unseen_holdout_prompts_accuracy_and_critical_recall(self):
        # Tập đề holdout Việt/Anh tách riêng khỏi các mẫu cố định ở trên.
        unseen_simple = (
            "Sửa lỗi đánh máy trong docs/onboarding.md: đổi 'Pipeine' thành 'Pipeline'. Chỉ sửa docs/onboarding.md.",
            "Khôi phục liên kết hỏng trong README.md tới docs/schema.md#overview; không đổi câu lệnh.",
            "Fix spelling mistake in docs/faq.md regarding watermark lag, keep commands unchanged.",
            "Fix broken link in docs/index.md pointing to ./guides/setup.md; only touch docs/index.md.",
            "Sửa thông báo lỗi khi thiếu biến PORT trong cli.py, giữ nguyên default và kiểu lỗi.",
            "Đổi tên biến cục bộ tmp_list thành batch_items trong helper.py, giữ nguyên hành vi.",
            "Giới hạn mẫu hiển thị xuống 5 dòng khi log cảnh báo.",
            "Format SQL trong query báo cáo nội bộ.",
            "Update error message for invalid timeout value in config_loader.py, no behavior change.",
            "Sửa chính tả ở tiêu đề mục 2 trong docs/glossary.md, giữ nguyên nội dung bảng.",
            "Sửa link README pipeline. Khôi phục hai liên kết nội bộ hỏng anchor hoặc nhầm đích cùng tên ở cuối README.md theo tài liệu hiện có. Chỉ sửa README.md.",
            "Đổi thông báo lỗi cấu hình cục bộ trong ingestion/settings.py: đổi chuỗi ValueError thành f'{LOOKBACK_KEY} must be an integer between 0 and 2147483647'. Giữ nguyên default, kiểu lỗi và điều kiện kiểm tra.",
            "Đổi thông báo lỗi cấu hình cục bộ trong src/common/config.py: khi identifier không hợp lệ, đổi chuỗi ValueError thành 'Invalid state identifier: max 40 chars'. Giữ nguyên regex, kiểu lỗi và hành vi.",
        )
        unseen_standard = (
            "Thêm cột discount_rate vào bảng tổng hợp nội bộ chưa công bố.",
            "Viết mới mục kiến trúc luồng dữ liệu dài 4 đoạn trong docs/overview.md, không đổi code.",
            "Tách hàm parse_row trong loader.py để dễ viết unit test.",
            "Kiểm tra chênh lệch số dòng sau khi join hai bảng sự kiện.",
            "Review tác động đổi kiểu cột created_at trong staging, chỉ đọc.",
        )
        unseen_critical = (
            "Đổi dấu > thành >= khi so sánh watermark trong loader.py.",
            "Thêm cột vào khóa chính của bảng raw.events và chạy migration.",
            "Cập nhật lệnh chạy backfill 30 ngày trong docs/runbook.md từ --dry-run thành --apply.",
            "Chỉnh quy tắc hiệu lực SCD2 cho danh mục sản phẩm.",
            "Thay đổi lịch chạy DAG hàng ngày trên Airflow production.",
            "Sửa typo README.md và xóa dữ liệu phân vùng tháng trước.",
            "Cập nhật bước công bố bảng Gold sau khi kiểm tra quyền ghi.",
            "Fix typo in README and rollback yesterday's published snapshot.",
        )
        for task in unseen_simple:
            self.assertEqual(route.route(task)["mode"], "fast", task)
        for task in unseen_standard:
            self.assertEqual(route.route(task)["mode"], "standard", task)
        for task in unseen_critical:
            res = route.route(task, mode="fast")
            self.assertEqual(res["mode"], "critical", task)
            self.assertTrue(res["load_skill"], task)

    def test_critical_preserves_scope_and_exposes_required_evidence(self):
        for text in ("đổi nhãn ghi đè", "migration", "thay khóa chính", "retry sau ghi dở",
                     "watermark", "đổi lịch DAG", "rollback", "schema breaking change"):
            result = route.route(text, mode="fast")
            self.assertEqual(result["mode"], "critical")
            self.assertTrue(result["load_skill"])
            for marker in ("Spec", "retry", "rollback", "NOT_RUN"):
                self.assertIn(marker, result["prompt"])
        self.assertEqual(route.route("migration")["skill"], "skills/de-pipeline/SKILL.md")

    def test_standard_does_not_request_edits_during_review(self):
        self.assertNotIn("Chạy đỏ, sửa", route.route("review pipeline")["prompt"])
        self.assertNotIn("Chạy đỏ, sửa", route.route("git")["prompt"])
        self.assertEqual(route.route("format SQL join", mode="fast")["mode"], "standard")
        self.assertEqual(route.route("format SQL", mode="fast")["mode"], "fast")

    def test_fast_is_short_and_requires_a_local_check(self):
        for text in ("Sửa thông báo lỗi", "đổi nhãn", "đổi tên biến cục bộ"):
            result = route.route(text)
            self.assertEqual(result["mode"], "fast")
            self.assertFalse(result["load_skill"])
            self.assertIn("Gộp", result["prompt"])
            self.assertIn("test", result["prompt"])
            self.assertLess(len(result["prompt"]), 300)

    def test_risk_overrides_fast_and_ambiguous_defaults_to_standard(self):
        self.assertEqual(route.route("sửa lỗi")["mode"], "standard")
        self.assertEqual(route.route("đổi nhãn", mode="standard")["mode"], "standard")
        self.assertEqual(route.route("đổi nhãn KPI", mode="fast")["mode"], "standard")
        self.assertEqual(route.route("đổi nhãn join")["mode"], "standard")
        for text in ("watermark", "SCD2", "backfill", "migration", "đổi grain", "replay"):
            r = route.route("fix typo " + text, mode="fast")
            self.assertEqual(r["mode"], "critical")
            self.assertTrue(r["load_skill"])
        with self.assertRaises(ValueError):
            route.route("test", mode="quick")

    def test_standard_keeps_contract_and_limits_context(self):
        r = route.route("schema drift Bronze")
        self.assertEqual(r["mode"], "standard")
        self.assertFalse(r["load_skill"])
        self.assertIn("[schema]", r["prompt"])
        self.assertLess(len(r["prompt"]), 800)
        self.assertTrue(route.route("review", mode="critical")["load_skill"])

    def test_standard_batches_reads_and_preserves_verification(self):
        for task in ("sửa hàm", "đối soát", "ingestion"):
            prompt = route.route(task)["prompt"]
            for token in ("Gộp", "test đỏ", "hồi quy", "chạy lại", "diff", "[oracle]", "[isolate]"):
                self.assertIn(token, prompt)
        self.assertNotIn("Gộp", route.route("review pipeline")["prompt"])

    def test_routes_are_portable_and_bounded(self):
        root = Path(__file__).resolve().parents[1]
        for topic in route.TOPICS:
            result = route.route("không in SECRET", topic=topic)
            self.assertTrue((root / result["skill"]).is_file())
            self.assertNotIn("SECRET", result["prompt"])
            self.assertLess(len(result["prompt"].encode()), 1800)
        self.assertEqual(route.route("chi phí token")["topic"], "context")
        self.assertEqual(route.route("review GitHub", topic="git")["topic"], "git")
        self.assertEqual(route.route("dashboard KPI")["topic"], "discovery")

    def test_replay_uses_only_relevant_examples(self):
        candle = route.route("REVIEW replay nến")["prompt"]
        event = route.route("review backfill payload")["prompt"]
        self.assertIn("float", candle)
        self.assertNotIn("JSON", candle)
        self.assertIn("JSON", event)
        self.assertNotIn("float", event)
        for tag in replay.RISKS:
            for prompt in (event, candle):
                self.assertIn("[" + tag + "]", prompt)
        self.assertNotIn("[stale]", route.route("review API")["prompt"])

    def test_missing_key_policy_requires_contract(self):
        prompt = route.route("Replay nến, mọi dòng đủ các trường, key (symbol, bar_ts)")["prompt"]
        self.assertNotIn("khóa thiếu", prompt)
        self.assertIn("đúng hợp đồng", prompt)
        self.assertIn("khóa thiếu", route.route("Replay event, id trống gây lỗi")["prompt"])


    def test_risk_guides_follow_task_not_private_input(self):
        for task, tag in [
            ("schema drift", "[schema]"),
            ("KPI join", "[grain]"),
            ("SCD Type 2", "[time]"),
            ("point-in-time", "[time]"),
        ]:
            result = route.route(task + " SECRET")
            self.assertEqual(result["topic"], "pipeline")
            for marker in (tag, "[contract]", "[isolate]", "[oracle]"):
                self.assertIn(marker, result["prompt"])
            self.assertNotIn("SECRET", result["prompt"])
        self.assertNotIn("[grain]", route.route("join", topic="git")["prompt"])
        self.assertIn("[time]", route.route("replay SCD2")["prompt"])
        self.assertNotIn("[time]", route.route("timestamp")["prompt"])


class EvidenceTests(unittest.TestCase):
    def test_pair_requires_one_contract_field_and_checks_both_inputs(self):
        valid = {"closed": True, "confirmed": True}
        bad = dict(valid, confirmed=False)
        mutation.check_pair(valid, bad, "confirmed", lambda r: set(r) == set(valid))
        for other in (valid, dict(bad, closed=False), {"closed": True}):
            with self.assertRaises(ValueError):
                mutation.check_pair(valid, other, "confirmed", lambda r: True)
        with self.assertRaises(ValueError):
            mutation.check_pair(valid, bad, "confirmed", lambda r: r["confirmed"])
        mutation.check_pair({"x": 1}, {"x": True}, "x", lambda r: True)

    def test_oracle_requires_independent_control_and_discriminating_mutant(self):
        def suite(fn):
            class Control(unittest.TestCase):
                def test_count(self):
                    self.assertEqual(fn([3, 3]), 6)

            return unittest.defaultTestLoader.loadTestsFromTestCase(Control)

        def distinct(rows):
            return sum(set(rows))

        def check(ref, fault):
            return mutation.audit(suite, ref, {"sum": fault}, controls=suite)

        self.assertEqual(check(sum, distinct)["status"], "PASS")
        for ref, fault in ((distinct, sum), (sum, sum), (sum, lambda rows: 1 / 0)):
            self.assertEqual(check(ref, fault)["status"], "NOT_RUN")


class ReplayTests(unittest.TestCase):
    def test_profiles_kill_each_fault_and_link_findings(self):
        for kind in ("candle", "event"):
            report = replay.check(kind, findings=["[stale] bản cũ", "[key] [value] sai"])
            self.assertEqual(report["status"], "PASS")
            self.assertEqual(report["detected"], len(replay.RISKS))
            links = report["findings"]
            self.assertEqual([r["finding"] for r in links], [1, 2, 2])
            self.assertTrue(any(name.endswith("test_stale_only") for name in links[0]["tests"]))
            self.assertTrue(any(name.endswith("test_value") for name in links[-1]["tests"]))

    def test_unmapped_finding_not_passed(self):
        result = replay.check("event", findings=["nội dung thiếu mã", "[unknown] khác"])
        self.assertEqual(result["status"], "FAIL")
        self.assertEqual([r["status"] for r in result["findings"]], ["UNMAPPED"] * 2)

    def test_bad_candidate_is_not_a_pass(self):
        result = replay.check("candle", candidate=replay.implementation("candle", "stale"))
        self.assertEqual(result["status"], "FAIL")

    def test_survivor_is_a_gap(self):
        def weak_suite(fn):
            class Smoke(unittest.TestCase):
                def test_empty(self):
                    self.assertEqual(fn({}, [], None, 3600), ({}, None, 0, set()))

            return unittest.defaultTestLoader.loadTestsFromTestCase(Smoke)

        report = replay.check("candle", weak_suite, ["[stale] bản cũ"])
        self.assertEqual(report["status"], "FAIL")
        self.assertEqual(report["detected"], 0)
        self.assertEqual(report["findings"][0]["status"], "SURVIVED")

    def test_no_tests_skips_errors_or_wrong_oracle_do_not_count(self):
        def suite(fn):
            class Check(unittest.TestCase):
                def test_value(self):
                    with self.subTest(case="control"):
                        self.assertEqual(fn(), 1)

            return unittest.defaultTestLoader.loadTestsFromTestCase(Check)

        def skipped():
            raise unittest.SkipTest("fixture absent")

        for ref in (lambda: 2, skipped, lambda: 1 / 0):
            self.assertEqual(mutation.audit(suite, ref, {"v": lambda: 0})["status"], "NOT_RUN")
        result = mutation.audit(
            suite, lambda: 1, {"bad": lambda: 0, "error": lambda: 1 / 0, "skip": skipped}
        )
        self.assertEqual(result["status"], "NOT_RUN")
        self.assertEqual(result["detected"], 1)
        self.assertTrue(result["matrix"]["bad"]["tests"])
        self.assertEqual(result["matrix"]["error"]["status"], "INVALID")

        def empty(fn):
            return unittest.TestSuite()

        self.assertEqual(mutation.audit(empty, lambda: 1, {"v": lambda: 0})["status"], "NOT_RUN")
