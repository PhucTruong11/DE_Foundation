"""Chọn chỉ dẫn ngắn theo nhiệm vụ. Chỉ đọc chuỗi mô tả, không đọc source hay log."""

import argparse
import json
import re

TOPICS = {
    "replay": ("replay", "backfill", "watermark", "upsert", "dedup", "chạy lại", "cdc"),
    "pipeline": ("ingestion", "dbt", "pipeline", "etl", "bronze"),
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


def route(task, topic=None, kind=None):
    task = task.casefold()
    matches = [name for name, words in TOPICS.items() if contains(task, words)]
    topic = topic or next(iter(matches), "code")
    hints = ["Theo hợp đồng và quyền của dự án. Chỉ báo PASS khi có bằng chứng."]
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
    else:
        hints.append(GUIDES[topic])
    if topic in ("pipeline", "replay") and "performance" in matches:
        hints.append(GUIDES["performance"])
    skill = {"replay": "pipeline", "review": "evidence-review"}.get(topic, topic)
    return dict(topic=topic, skill=f"skills/de-{skill}/SKILL.md", prompt="\n".join(hints))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task")
    parser.add_argument("--topic", choices=TOPICS)
    parser.add_argument("--kind", choices=VALUE)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    result = route(args.task, args.topic, args.kind)
    print(json.dumps(result, ensure_ascii=False) if args.json else result["prompt"])
