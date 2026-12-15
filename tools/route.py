"""Chọn chỉ dẫn ngắn theo nhiệm vụ. Chỉ đọc chuỗi mô tả, không đọc source hay log."""

import argparse
import json
import re

RISKS = {
    "schema": (
        ("schema drift", "schema evolution", "schema_version", "đổi schema"),
        "Thử lệch cấu trúc, biên kiểu/precision, version lạ với mọi đường dẫn hợp lệ nếu có. "
        "Đổi từng điều kiện riêng, kiểm cả dòng tốt và state theo đề.",
    ),
    "grain": (
        ("join", "cardinality", "fanout", "nhân bản", "phép nối"),
        "Chốt 0/1/n kết quả mỗi khóa. Thử cùng ID khác kỳ, hai thực thể cùng số đo, "
        "khóa thiếu đối ứng, tỷ lệ lẻ và mẫu 0. Đối soát từng nhóm trước/sau nối.",
    ),
    "time": (
        ("scd", "scd2", "point-in-time", "as-of", "as of", "hiệu lực"),
        "Tách lúc biết và lúc hiệu lực. Nếu chọn phiên bản thắng, lọc trước, chỉ xét "
        "xung đột ở bản thắng. Đảo thứ tự cả khi bản cũ mâu thuẫn. Thử hai biên, khoảng trống và vào lại.",
    ),
}
CHECKS = (
    "[contract] Chỉ code và test trong miền đề cho. Không thêm chính sách cho đầu vào đã bị loại trừ.",
    "[isolate] Từ mẫu đúng, mỗi ca âm chỉ đổi một điều kiện. Với từng luật, bỏ riêng luật đó "
    "phải làm assertion đỏ. Dùng bảng ca để phủ nhiều luật.",
    "[oracle] Tính tay kỳ vọng độc lập, kiểm cả ca đúng và phản ví dụ trên bản chuẩn trước khi chấm.",
)
TOPICS = {
    "replay": ("replay", "backfill", "watermark", "upsert", "dedup", "chạy lại", "cdc"),
    "pipeline": ("ingestion", "dbt", "pipeline", "etl", "bronze", "đối soát")
    + tuple(word for words, _ in RISKS.values() for word in words),
    "performance": ("benchmark", "tối ưu", "latency", "hiệu năng"),
    "review": ("review", "kiểm chứng", "duyệt"),
    "discovery": ("kpi", "nghiệp vụ", "insight", "dashboard"),
    "git": ("git", "github", "merge", "commit", "pull request"),
    "plan": ("spec", "plan", "kế hoạch"),
    "case-study": ("case study", "case-study"),
    "context": ("token", "context", "bàn giao"),
    "code": (),
}
GUIDES = {
    "pipeline": "Chốt grain, khóa, thời gian, cửa sổ, checkpoint và ranh giới công bố. So khóa và số đo hai chiều.",
    "performance": "Giữ cùng input, đo gốc/mới xen kẽ. Tách cache, đối soát output và state trước khi kết luận.",
    "review": "Mỗi lỗi nêu tác động, ca tái hiện và test hồi quy. Tách điều đã chạy và phần chưa kiểm.",
    "discovery": "Xác định ai quyết định, mẫu số và hai ví dụ cho ra hành động khác nhau trước khi chốt KPI.",
    "git": "Kiểm repo, nhánh, diff và SHA đã test. Chỉ stage, push, merge khi được giao.",
    "plan": "Gắn từng tiêu chí với đầu vào, kỳ vọng độc lập, test và điều kiện dừng.",
    "case-study": "Nối quyết định nghiệp vụ với nguồn, mô hình, phản ví dụ và giới hạn bằng chứng.",
    "context": "Đọc chỉ dẫn áp dụng, diff và caller cần thiết. Bàn giao SHA, bằng chứng và câu hỏi mở.",
    "code": "Sửa nhỏ, có ca phản chứng và test hồi quy theo hợp đồng.",
}
# Tên rủi ro được dùng xuyên suốt review, test và báo cáo mutation.
REPLAY = {
    "stale": "Đích có version mới, chỉ gửi một bản cũ khác giá trị trong cửa sổ. Assert giữ bản đích, mốc và 0 ghi.",
    "metadata": "Cùng giá trị, version tăng. Kiểm cập nhật theo hợp đồng.",
    "conflict": "Trộn bản trùng và xung đột với khóa tốt, đảo thứ tự. Kiểm cách ly.",
    "regress": "Backfill hợp lệ dưới watermark không làm lùi mốc.",
    "count": "Đếm ghi thật từng khóa, replay giống hệt ghi 0.",
    "mutate": "So input với bản sao độc lập sau khi có ghi.",
    "key": "Kiểm các thành phần khóa và nhiều kỳ cùng đối tượng. Chỉ thử input đúng hợp đồng, không tự thêm chính sách dữ liệu lỗi.",
    "window": "Thử đúng biên bị loại và biên được nhận.",
}
VALUE = {
    "decimal": "Thử hai giá khác nhau ở chữ số thập phân thứ 18 nhưng bằng nhau khi ép float. Kiểm xung đột.",
    "json": "Thử payload JSON lồng nhau chỉ đổi thứ tự khóa và ca đổi nội dung.",
    "generic": "Thử dữ liệu bằng nhau về nghĩa nhưng khác biểu diễn và ngược lại.",
}


def contains(task, words):
    return any(re.search(r"(?<!\w)" + re.escape(word) + r"(?!\w)", task) for word in words)


MODES = ("auto", "fast", "standard", "critical")
LOCAL = ("typo", "chính tả", "đổi nhãn", "đổi tên biến cục bộ", "thông báo lỗi",
         "giới hạn mẫu hiển thị", "sửa link", "sửa liên kết", "format sql")
EDITORIAL = re.compile(
    r"(?:(?:chỉ |only )?(?:sửa |fix )?(?:typo|chính tả)|sửa (?:link|liên kết))"
    r"(?: (?:trong |in )?(?:dbt |pipeline )?(?:readme(?:\.md)?|docs|tài liệu)(?: dbt| pipeline)?)?\.?"
)
TEXT_CHECK = ("Fast · Sửa đúng chỗ, kiểm tra diff và mở đích nếu sửa liên kết. "
              "Dừng khi đúng yêu cầu. Nếu ảnh hưởng hành vi, đánh giá lại mức trước khi sửa.")
HIGH = ("migration", "migrate", "đổi grain", "thay đổi grain", "đổi khóa", "checkpoint",
        "publish", "công bố", "production", "pii", "ghi đè", "xóa dữ liệu", "phân quyền",
        "drop table", "truncate", "phân vùng ghi", "đổi lịch", "thanh toán", "thay khóa chính",
        "ghi dở", "rollback", "breaking change", "delete from", "overwrite", "phục hồi dữ liệu")
CRITICAL = (
    "Critical · Đọc skill. Chốt Spec, phạm vi được phép, khóa, mốc thời gian, người đọc và điểm công bố. "
    "Trên fixture cô lập, đối soát trước/sau theo khóa. Thử lỗi giữa chừng, kiểm state và dữ liệu "
    "đã công bố, retry rồi replay. Nêu điều kiện dừng, rollback và cách xác minh phục hồi. "
    "Báo PASS/FAIL/NOT_RUN từng bước. Không tự phát hành."
)
FAST = ("Fast · Đọc đúng vị trí và test gần nhất. Chạy test đích, sửa tối thiểu, chạy lại. "
        "Nếu lỗi còn, đọc lỗi và sửa tiếp. Nếu đổi logic dữ liệu, nâng mức. "
        "Báo thay đổi và kết quả trong 2 dòng, không chép diff.")
STANDARD = (
    "Standard · Gộp đọc đoạn hàm, caller, test và chạy test đỏ trong một lượt khi độc lập. "
    "[contract] Đúng phạm vi. [oracle] Kỳ vọng tính tay. [isolate] Một lỗi mỗi ca, dùng bảng. "
    "Gộp patch code và test. Gom chạy lại, hồi quy đích và rà diff, giữ kết quả từng lệnh. "
    "Nếu lỗi, chỉ đọc phần sai, sửa và chạy lại. Tránh đọc lặp, báo gọn."
)


def choose_mode(task, matches, topic, mode):
    if mode not in MODES:
        raise ValueError("Mức kiểm chứng không hợp lệ")
    if mode == "critical" or topic == "replay" or "replay" in matches or contains(task, HIGH + RISKS["time"][0]):
        return "critical"
    if mode == "standard" or topic not in ("code", "pipeline"):
        return "standard"
    if EDITORIAL.fullmatch(task):
        return "fast"
    if (matches or topic != "code" or re.search(r"[,;+&]", task)
            or contains(task, ("và", "and", "đồng thời", "đổi logic", "công thức", "thay đổi hành vi"))):
        return "standard"
    return "fast" if mode == "fast" or contains(task, LOCAL) else "standard"


def route(task, topic=None, kind=None, mode="auto"):
    task = " ".join(task.casefold().split())
    matches = [name for name, words in TOPICS.items() if contains(task, words)]
    topic = topic or next(iter(matches), "code")
    mode = choose_mode(task, matches, topic, mode)
    if mode == "critical" and topic == "code" and contains(task, HIGH):
        topic = "pipeline"
    hints = []
    if mode == "standard":
        if topic in ("pipeline", "code", "performance") and "review" not in matches:
            hints.append(STANDARD)
        else:
            hints.append("Standard · Giữ phạm vi đề. Báo bằng chứng và giới hạn ngắn gọn.")
    if topic == "replay":
        decimal = contains(task, ("decimal", "precision", "nến", "candle", "ohlcv", "thập phân"))
        payload = contains(task, ("json", "payload"))
        kinds = [kind] if kind else [k for k, on in (("decimal", decimal), ("json", payload)) if on]
        hints += [
            "Review replay. Với từng lỗi thực có, ghi [mã] và hậu quả trong findings."
            " Viết test để nếu chỉ đảo logic đó thì test đỏ. Có thể gộp ca, kiểm từng kết quả."
        ]
        risks = dict(REPLAY)
        if contains(task, ("id", "khóa", "key")) and contains(
            task, ("trống", "rỗng", "blank", "missing id", "thiếu khóa")
        ):
            risks["key"] = "Kiểm định danh, khóa thiếu và nhiều kỳ cùng đối tượng."
        hints += [f"[{k}] {v}" for k, v in risks.items()]
        hints += ["[value] " + " ".join(VALUE[k] for k in kinds or ["generic"])]
    elif mode == "fast":
        hints.append(TEXT_CHECK if EDITORIAL.fullmatch(task) else FAST)
    else:
        hints.append(GUIDES[topic])
    if mode == "critical":
        hints.insert(0, CRITICAL)
    if topic in ("pipeline", "review", "discovery", "replay"):
        risks = [f"[{key}] {hint}" for key, (words, hint) in RISKS.items() if contains(task, words)]
        if topic != "replay" or risks:
            if mode == "critical":
                hints.extend(CHECKS)
            hints.extend(risks)
    if topic in ("pipeline", "replay") and "performance" in matches:
        hints.append(GUIDES["performance"])
    skill = {"replay": "pipeline", "review": "evidence-review"}.get(topic, topic)
    return dict(topic=topic, skill=f"skills/de-{skill}/SKILL.md", prompt="\n".join(hints),
                mode=mode, load_skill=mode == "critical")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task")
    parser.add_argument("--topic", choices=TOPICS)
    parser.add_argument("--kind", choices=VALUE)
    parser.add_argument("--mode", choices=MODES, default="auto")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    result = route(args.task, args.topic, args.kind, args.mode)
    print(json.dumps(result, ensure_ascii=False) if args.json else result["prompt"])
