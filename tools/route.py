"""Chọn chỉ dẫn ngắn theo ý định và rủi ro. Chỉ đọc chuỗi mô tả, không đọc source hay log."""

import argparse
from functools import lru_cache
import json
import re

RISKS = {
    "artifact": (
        ("dbt build", "artifact dbt", "dbt artifact", "dbt exposure", "require_build"),
        "So ID và trạng thái với manifest theo phạm vi chạy. Thử thiếu test nhưng đủ số dòng, "
        "ID trùng và exposure no-op. Xác minh run/attempt trước khi retry (R11).",
    ),
    "dag": (
        ("airflow", "cosmos", "dag"),
        "So ID và cạnh của graph đã nạp với release, kiểm pool, writer và lịch đang chờ. "
        "Retry cha phải loại kết quả con cũ. Giữ nhánh độc lập (R12–R13).",
    ),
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
TOPICS = {
    "replay": ("replay", "backfill", "watermark", "upsert", "dedup", "chạy lại", "cdc"),
    "pipeline": ("ingestion", "dbt", "pipeline", "etl", "bronze", "đối soát")
    + tuple(word for words, _ in RISKS.values() for word in words),
    "performance": ("benchmark", "tối ưu", "latency", "hiệu năng"),
    "review": ("review", "kiểm chứng", "duyệt", "rà soát", "rà diff", "soát code"),
    "discovery": ("kpi", "nghiệp vụ", "insight", "dashboard"),
    "git": ("git", "github", "merge", "commit", "pull request"),
    "plan": ("spec", "plan", "kế hoạch", "đề xuất phương án", "lên phương án"),
    "case-study": ("case study", "case-study"),
    "context": ("token", "context", "bàn giao"),
    "code": (),
}
GUIDES = {
    "pipeline": "Chốt grain, khóa, kỳ, mốc ghi và publish. So hai chiều.",
    "performance": "Giữ cùng input, đo gốc/mới xen kẽ. Tách cache, đối soát output và state trước khi kết luận.",
    "review": "Ưu tiên lỗi có tác động ở file/dòng. Kiểm phản ví dụ, cách sửa nhỏ nhất và phần chưa kiểm.",
    "discovery": "Xác định ai quyết định, mẫu số và hai ví dụ cho ra hành động khác nhau trước khi chốt KPI.",
    "git": "Kiểm repo, nhánh, diff và SHA đã test. Chỉ stage, push, merge khi được giao.",
    "plan": "Chốt mục tiêu và bất biến. Chia bước nhỏ theo AC → file → ví dụ → test dự kiến. Nêu điểm dừng.",
    "case-study": "Nối quyết định nghiệp vụ với nguồn, mô hình, phản ví dụ và giới hạn bằng chứng.",
    "context": "Đọc chỉ dẫn áp dụng, diff và caller cần thiết. Bàn giao SHA, bằng chứng và câu hỏi mở.",
    "code": "Ưu tiên dùng lại, giữ validation và xử lý lỗi.",
}

# Từ khóa chỉ chọn mục đọc. Không suy ra KPI hoặc quyền truy cập từ tên ngành.
DOMAINS = {
    "healthcare": ("healthcare", "health care", "y tế", "bệnh viện", "phòng khám", "no-show"),
    "ecommerce": ("ecommerce", "e-commerce", "ecommere", "tmđt", "thương mại điện tử", "đơn hàng online", "marketplace"),
    "shopping": ("shopping", "giỏ hàng", "cart abandonment", "mua sắm", "bỏ giỏ"),
    "social": ("social", "mạng xã hội", "social media", "newsfeed"),
    "education": ("education", "giáo dục", "e-learning", "khóa học", "lms"),
    "logistics": ("logistics", "vận chuyển", "giao hàng", "shipment", "last mile"),
    "hospitality": ("hospitality", "khách sạn", "hotel", "room-night"),
    "saas": ("saas", "subscription", "thuê bao", "mrr"),
    "payments": ("payments", "payment", "thanh toán", "chargeback"),
    "manufacturing": ("manufacturing", "sản xuất", "nhà máy", "dây chuyền"),
    "product": ("funnel", "session-day", "user_event_tracking", "pageview"),
    "market": ("ohlcv", "binance", "crypto", "nến giá"),
    "defi": ("defi", "defillama", "tvl"),
    "retail": ("retail", "bán lẻ"),
}


def domain_ref(name):
    if name == "retail":
        return "examples/retail/README.md"
    if name in ("product", "market", "defi"):
        return f"domains/{name}.md"
    return f"domains/cases.md#{name}"


def domains(text):
    return [name for name, words in DOMAINS.items() if contains(text, words)]


# Tên rủi ro được dùng xuyên suốt review, test và báo cáo mutation.
REPLAY = {
    "stale": "Chỉ gửi bản cũ khác giá trị trong cửa sổ. Giữ đích, mốc, 0 ghi.",
    "metadata": "Cùng giá trị, version tăng. Theo hợp đồng.",
    "conflict": "Đảo lô trùng, xung đột và khóa tốt. Kiểm cách ly.",
    "regress": "Backfill dưới watermark không lùi mốc.",
    "count": "Đếm ghi thật theo khóa và tầng. Replay y hệt ghi 0 nơi có cam kết.",
    "mutate": "So input sau ghi với bản sao độc lập.",
    "key": "Kiểm đủ thành phần khóa, nhiều kỳ cùng đối tượng. Chỉ thử input đúng hợp đồng.",
    "window": "Thử hai phía sát biên.",
}
VALUE = {
    "decimal": "Thử hai giá khác nhau ở chữ số thập phân thứ 18 nhưng bằng nhau khi ép float. Kiểm xung đột.",
    "json": "Thử payload JSON lồng nhau chỉ đổi thứ tự khóa và ca đổi nội dung.",
    "generic": "Thử dữ liệu bằng nhau về nghĩa nhưng khác biểu diễn và ngược lại.",
}

MODES = ("auto", "fast", "standard", "critical")
LEVELS = {"fast": 0, "standard": 1, "critical": 2}
OBSERVED_HIGH = frozenset({
    "state", "watermark", "publish", "permission", "history",
    "schema_breaking", "schedule", "pii", "recovery", "sql_contract", "data_loss",
})
OBSERVED_MEDIUM = frozenset({
    "behavior", "consumer", "contract", "multi_file", "test_mismatch", "ops_command",
})
OBSERVED_LOW = frozenset({"display_only", "doc_prose_only", "local_only"})
OBSERVED_ALL = OBSERVED_HIGH | OBSERVED_MEDIUM | OBSERVED_LOW
# Ma trận (độ phức tạp, rủi ro) -> mức kiểm chứng tối thiểu.
MATRIX = {
    ("low", "low"): "fast",
    ("medium", "low"): "standard",
    ("high", "low"): "standard",
    ("low", "medium"): "standard",
    ("medium", "medium"): "standard",
    ("high", "medium"): "standard",
    ("low", "high"): "critical",
    ("medium", "high"): "critical",
    ("high", "high"): "critical",
}

# Tác động lên khóa định danh, kể cả chỉ thay một cột trong khóa ghép.
KEY_CHANGES = tuple(
    f"{verb} {article}{key}"
    for verb in ("change", "replace", "drop", "modify", "alter", "remove")
    for article in ("", "the ")
    for key in ("primary key", "partition key", "unique key", "merge key")
)
HIGH = (
    "protected health information", "patient identifiers", "patient id", "mã bệnh nhân", "hồ sơ bệnh án",
    "dữ liệu định danh", "medical record", "patient data", "dữ liệu bệnh nhân",
    "migration", "migrate", "đổi grain", "thay đổi grain", "đổi khóa", "checkpoint",
    "publish", "công bố", "production", "pii", "ghi đè", "xóa dữ liệu", "phân quyền",
    "drop table", "truncate", "phân vùng ghi", "đổi lịch", "thanh toán", "thay khóa chính",
    "ghi dở", "rollback", "breaking change", "delete from", "overwrite", "phục hồi dữ liệu",
    "khôi phục dữ liệu", "alter table",
) + KEY_CHANGES
HIGH_NON_REPLAY = HIGH + RISKS["time"][0] + ("watermark", "upsert", "dedup", "cdc")
HIGH_ALL = HIGH + TOPICS["replay"] + RISKS["time"][0]
PREVIEW_FLAG_RE = re.compile(r"--(?:preview(?:-[\w-]+)?|dry-run)\b")
PREVIEW_CUES = (
    "preview", "dry-run", "dry run", "xem trước", "tính thử", "chỉ tính kế hoạch",
    "chỉ xem kế hoạch",
)
DISABLED_PREVIEW = re.compile(
    r"\b(?:tắt|bỏ|không dùng|không bật|không|disable|remove|without|turn off)\s+"
    r"(?:(?:cờ|chế độ|the)\s+)?(?:--)?(?:preview|dry[ -]run|xem trước)\b"
)
REPLAY_ACTION = re.compile(
    r"^(?:(?:hãy|please|then)\s+)?(?:backfill|replay)\b|\bchạy lại\b|"
    r"\b(?:chạy|thực hiện|thực thi|run|execute|perform|trigger|sửa|đổi|fix|modify)\s+"
    r"(?:(?:the|actual|a|full|job)\s+)*(?:backfill|replay)\b"
)
REAL_WRITE_CUES = (
    "ghi thật", "chạy thật", "ghi dữ liệu", "ghi vào đích", "lưu state", "cập nhật watermark",
    "đổi watermark", "sửa watermark", "đổi điều kiện", "sửa điều kiện",
    "sửa logic backfill", "sửa logic replay", "đổi logic backfill", "đổi logic replay",
    "đổi cách ghi", "tối ưu backfill", "tối ưu replay", "chạy job thật",
)
NEGATED_WRITE_RE = re.compile(
    r"(?<!\w)(?:không|chưa|chỉ preview|not|no|without)\s+(?:được\s+)?(?:"
    r"ghi dữ liệu|chạy thật|ghi thật|lưu state|ghi vào đích|ghi report|chạy job|chạy ingestion|chạy pipeline|nạp cấu hình"
    r")(?!\w)"
)
DESTRUCTIVE_QUOTED = (
    "drop table", "truncate", "delete from", "alter table", "overwrite", "--apply", "--force",
    "rm -rf", "grant", "revoke",
)
LOCAL = (
    "đổi nhãn", "sửa nhãn", "rename label", "thông báo lỗi", "error message",
    "đổi tên biến cục bộ", "rename local variable", "rename local var",
    "giới hạn mẫu hiển thị", "limit display sample", "format sql", "định dạng sql",
)
EDITORIAL_RE = re.compile(
    r"(?<!\w)(?:"
    r"typo|chính tả|spelling|misspelling|lỗi đánh máy"
    r"|(?:sửa|khôi phục|cập nhật|fix|restore|update)\s+(?:\w+\s+){0,3}(?:link|liên kết)"
    r"|broken\s+(?:internal\s+)?links?"
    r")(?!\w)"
)
DOC_TARGET = (
    "readme", "docs", "tài liệu", "documentation", "guide", "đoạn mô tả", "mô tả",
    "tiêu đề", "heading", "title", "markdown", "changelog", "__docpath__",
)
OPS_OR_CODE_EDIT = (
    "sửa lệnh", "đổi lệnh", "sửa câu lệnh", "đổi câu lệnh", "lệnh chạy",
    "sửa code", "sửa sql", "đổi logic", "sửa logic", "đổi điều kiện", "sửa điều kiện",
    "đổi công thức", "sửa công thức", "đổi schema", "đổi lịch", "cập nhật runbook",
    "sửa hướng dẫn quyền", "đổi quyền", "thay đổi hành vi", "change behavior", "change logic",
)
NEGATED_PUBLISH = (
    "chưa công bố", "không công bố", "chưa publish", "không publish",
    "unpublished", "not published",
)
PRESERVE_SEGMENT_RE = re.compile(
    r"(?<!\w)(?:giữ nguyên|không đổi|không thay đổi|không chạm|"
    r"without changing|do not change|don't change|keep\b[^.;:\n]*?\bunchanged|"
    r"no (?:behavior|code) changes?|display only|chỉ (?:cần )?đổi hiển thị)"
    r"[^.;:\n]*?(?=[.;:\n]|$|(?:,\s*|\s+(?:và|and|đồng thời|rồi|sau đó|then)\s+)"
    r"(?:sửa|đổi|thêm|xóa|chạy|cập nhật|fix|update|add|delete|change|modify|rollback|migrate|"
    r"thực hiện|run|execute|backfill|replay)\b)"
)
LOCAL_DETAIL_RE = re.compile(
    r"\b(?:sửa|đổi|change|replace)\b.+\b(?:thành|to|->)\b"
    r"|^khi\s+[\w\s]{1,40}(?:không hợp lệ|sai|thiếu|trống)$"
)
READ_ONLY = (
    "chỉ đọc", "read-only", "read only", "không tạo diff", "không sửa file", "không sửa code",
    "chỉ review", "chỉ lập kế hoạch", "chỉ lập plan", "chỉ lên kế hoạch", "chưa code", "chưa sửa",
    "chưa triển khai", "không triển khai", "đợi xác nhận", "chờ xác nhận", "sau khi tôi duyệt", "xác nhận mới",
    "xác nhận ms", "chỉ đề xuất", "đề xuất trước", "sau khi tui xác nhận", "sau khi tôi xác nhận",
    "chưa thực hiện", "chưa làm", "wait for approval", "before coding", "do not implement",
    "if approved", "after approval", "sau khi tui đồng ý", "sau khi tôi đồng ý", "chờ duyệt",
    "plan only", "review only", "do not edit", "no edits", "after my approval",
)
SCOPED_REVIEW = re.compile(r"\b(?:chỉ review|review only) (?:the )?(?:diff|patch|bản vá)\b")
COMPLEX_CUES = (
    "toàn bộ", "nhiều lớp", "cross-layer", "refactor lớn", "kiến trúc",
    "nhiều bảng", "nhiều file", "end-to-end", "toàn repo",
)
DOC_EXT = (".md", ".mdd", ".txt", ".rst")
PATH_RE = re.compile(
    r"(?<!\w)(?:(?:[\w.-]+[/\\])+[\w.-]*[\w-]|"
    r"[\w.-]+\.(?:md|mdd|txt|rst|py|sql|yml|yaml|json|csv|toml|ini|sh|ps1|ts|js|tsx|jsx))(?!\w)"
)
QUOTE_RE = re.compile(r"'[^']*'|\"[^\"]*\"|`[^`]*`")
SCOPE_TAIL_RE = re.compile(
    r"\b(?:chỉ sửa|chỉ chỉnh|only edit|only touch|only modify)\s+(?:__docpath__|__codepath__|readme)\b"
)
EDITORIAL_DETAIL_RE = re.compile(
    r"\b(?:sửa|đổi|change|replace)\b.+\b(?:thành|to|->)\b"
)
VERIFY_ONLY_RE = re.compile(
    r"^(?:chỉ\s+)?(?:chạy test đích|kiểm tra diff|kiểm diff|run targeted test|check diff)$"
)

TEXT_CHECK = (
    "Fast · Gộp đọc đúng dòng và kiểm link tồn tại, anchor theo heading. Trước sửa, nếu đổi lệnh hay "
    "hành vi thì nâng mức. Kiểm diff rồi dừng."
)
CRITICAL = (
    "Critical · Đọc skill. Đối chiếu Spec, quyền, khóa, thời gian và publish. Kiểm bằng chứng cô lập "
    "trước/sau, lỗi giữa chừng, state, retry, replay và rollback. PASS/FAIL/NOT_RUN. Không tự phát hành."
)
FAST = (
    "Fast · Gộp đọc hàm và test. Trước sửa, báo Fast → Standard/Critical nếu đổi hành vi/state/SQL. "
    "Giữ nhánh rủi ro, không comment/alias giả. Kiểm test đích và diff."
)
STANDARD = (
    "Standard · Gộp đọc hàm, caller trực tiếp và test. [contract] Giữ AC. [oracle] Tính tay. "
    "[isolate] Một lỗi mỗi ca. Xác nhận test đỏ, sửa gọn tại gốc, giữ tương thích caller, chạy lại, hồi quy, xem diff rồi dừng."
)
PREVIEW_NOTE = (
    "Preview/dry-run · Không nạp cấu hình, kết nối hay ghi ở nhánh preview; giữ luồng thường và "
    "caller trực tiếp (cả gọi Python lẫn CLI) khi tắt cờ; nếu đọc source thấy chạm state/ghi thật thì nâng Critical."
)
READ_ONLY_NOTE = "Chỉ đọc. Không sửa code, chạy job hay ghi dữ liệu."


# Chuẩn hóa văn bản trước khi nhận diện từng hành động.
@lru_cache(maxsize=128)
def _keywords(words):
    return re.compile(r"(?<!\w)(?:" + "|".join(map(re.escape, words)) + r")(?!\w)")


def contains(task, words):
    return bool(words and _keywords(tuple(words)).search(task))


def _is_doc_path(path):
    low = path.replace("\\", "/").lower()
    if any(low.endswith(ext) for ext in DOC_EXT):
        return True
    return low.startswith(("docs/", "doc/")) and "." not in low.rsplit("/", 1)[-1]


def _preprocess(task):
    """Tách đường dẫn, chuỗi trích dẫn an toàn và mệnh đề phủ định khỏi hành động thật."""
    doc_paths, code_paths = [], []

    def is_build_result(path):
        return path.replace("\\", "/").rsplit("/", 1)[-1] == "run_results.json"

    def sub_path(match):
        token = match.group(0)
        if _is_doc_path(token):
            doc_paths.append(token)
            return "__docpath__"
        code_paths.append(token)
        if is_build_result(token):
            return "__codepath__ dbt artifact"
        return "__codepath__"

    def sub_quote(match):
        span = match.group(0)
        inner = span[1:-1]
        if PREVIEW_FLAG_RE.fullmatch(inner) or inner in ("backfill", "replay"):
            return inner
        if contains(inner, DESTRUCTIVE_QUOTED) or (
            contains(inner, HIGH_ALL) and re.search(r"(?:>=|<=|!=|<>|=|>|<)", inner)
        ):
            return inner
        if span.startswith("`") and (inner in RISKS["artifact"][0] or is_build_result(inner)):
            return "dbt artifact"
        return "__quoted__"

    text = QUOTE_RE.sub(sub_quote, task)
    text = PATH_RE.sub(sub_path, text)
    for phrase in NEGATED_PUBLISH:
        text = re.sub(r"(?<!\w)" + re.escape(phrase) + r"(?!\w)", "__internal__", text)
    text = NEGATED_WRITE_RE.sub("__no_write__", text)
    # Giới hạn đối tượng review được xử lý theo thứ tự bước. Lệnh cấm sửa vẫn áp dụng toàn cục.
    read_only = contains(SCOPED_REVIEW.sub("review", text), READ_ONLY)
    text = PRESERVE_SEGMENT_RE.sub("__preserve__", text)
    return text, doc_paths, code_paths, read_only


def _split_clauses(text):
    text = SCOPE_TAIL_RE.sub(lambda m: " . " + m.group(0), text)
    parts = re.split(r"[.;:\n,]+|\s+(?:và|and|đồng thời|kèm theo|kèm|cũng như|\+|&)\s+", text)
    return [part.strip() for part in parts if part.strip()]


PRESERVE_START_RE = re.compile(
    r"^(?:giữ nguyên|không đổi|không thay đổi|không chạm|keep|without changing|do not change|don't change)\b"
)
ACTION_VERBS = (
    "sửa", "đổi", "thêm", "xóa", "chạy", "cập nhật", "thay", "tách", "gộp",
    "fix", "update", "add", "delete", "remove", "change", "modify", "migrate", "rollback", "drop", "truncate",
)


def _is_constraint(clause):
    stripped = re.sub(r"\b(?:__preserve__|__internal__)\b", "", clause).strip()
    if not stripped:
        return True
    if SCOPE_TAIL_RE.fullmatch(stripped) or VERIFY_ONLY_RE.fullmatch(stripped):
        return True
    if stripped in READ_ONLY or stripped in ("readme only", "chỉ sửa readme", "chỉ giữ nguyên"):
        return True
    match = PRESERVE_START_RE.match(stripped)
    if match:
        tail = stripped[match.end():].strip()
        if tail and not contains(tail, ACTION_VERBS) and not contains(tail, OPS_OR_CODE_EDIT):
            return True
    return False


# Phân loại từng mệnh đề trước khi tổng hợp mức rủi ro của cả yêu cầu.
TOPIC_WORDS = tuple(w for words in TOPICS.values() for w in words)
NON_PIPELINE_WORDS = tuple(w for name, words in TOPICS.items() if name != "pipeline" for w in words)

# Tách hành động khỏi tên tài liệu và đối tượng được review.
STAGE_BREAK = re.compile(r"([,.;:\n]+|\b(?:rồi|sau đó|tiếp theo|then|và|and|xong)\b|→|->)")
PLAN_ACTION = re.compile(
    r"^(?:(?:please|chỉ|hãy|xin|cho tôi|cho tui) )?(?:plan|spec|kế hoạch|đề xuất|propose)\b|"
    r"\b(?:lập|lên|tạo|viết|soạn|thiết kế|draft|create|write|propose) (?:a |the )?"
    r"(?:plan|kế hoạch|spec|phương án)\b"
)
ASSIGN_ACTION = re.compile(
    r"^(?:(?:chỉ|hãy|please) )?(?:chia việc|chia task|phân công|phân chia công việc|split tasks)\b"
)
CODE_ACTION = re.compile(
    r"^(?:(?:hãy|giúp tôi|please|then) )?(?:code|viết code|viết test|triển khai|thực hiện|cài đặt|"
    r"sửa|fix|implement|apply|refactor|add|thêm|update|change|đổi|tối ưu|build|create|write)\b"
)


def _workflow(text, topic, read_only):
    if topic in ("plan", "review"):
        return [topic]
    stages = []
    parts = STAGE_BREAK.split(text)
    for i in range(0, len(parts), 2):
        part = parts[i].strip()
        if "code" not in stages and SCOPED_REVIEW.search(part):
            read_only = True
        if not part or re.match(r"^(?:không|chưa|do not|don't|no|without|sau khi|after approval)\b", part):
            continue
        if re.match(r"^(?:chỉ |please |hãy )?(?:review|code review|rà soát|xem xét|giải thích|explain)\b", part):
            stage = "review"
        elif PLAN_ACTION.search(part):
            if (stages == ["review"] and part.startswith(("đề xuất", "propose"))
                    and not contains(part, ("plan", "kế hoạch", "spec"))):
                continue
            stage = "plan"
        elif CODE_ACTION.search(part):
            # Trong plan, mô tả thay đổi dự kiến chưa phải yêu cầu bắt tay làm.
            if "plan" in stages:
                link = parts[i - 1]
                explicit = re.match(r"^(?:triển khai|thực hiện|implement|apply|code(?! changes))\b", part)
                if link == ":" or (link in ("và", "and", ",") and not explicit):
                    continue
            stage = "code"
        elif contains(re.sub(r"đã (?:được |phê )?duyệt", "", part), TOPICS["review"]):
            stage = "review"
        else:
            continue
        if stage not in stages and not (stage == "code" and read_only):
            stages.append(stage)
    if not stages:
        if read_only:
            return ["review"]
        if topic in (None, "code", "pipeline", "replay", "performance"):
            return ["code"]
    return stages


def _has_separate_replay(text):
    """Cờ xem trước chỉ giới hạn lệnh đi cùng nó, không che một bước chạy độc lập."""
    if not contains(text, TOPICS["replay"]):
        return False
    if DISABLED_PREVIEW.search(text):
        return True
    for part in STAGE_BREAK.split(text)[::2]:
        for action in re.split(r"\b(?:after|before|sau(?: khi)?|trước khi|đồng thời)\b", part):
            action = action.strip()
            if not REPLAY_ACTION.search(action) or contains(action, PREVIEW_CUES):
                continue
            if not re.match(r"^(?:không|chưa|do not|don't|without|never)\b", action):
                return True
    return False


def _analyze(task, topic_arg):
    text, doc_paths, code_paths, read_only = _preprocess(task)
    clauses = _split_clauses(text)
    active = [c for c in clauses if not _is_constraint(c)]
    has_doc_target = bool(doc_paths) or contains(text, DOC_TARGET)
    has_code_path = bool(code_paths)
    has_editorial_action = any(
        EDITORIAL_RE.search(c) and not contains(c, OPS_OR_CODE_EDIT) for c in active
    )
    has_local_action = any(
        contains(c, LOCAL) and not contains(c, OPS_OR_CODE_EDIT) and not contains(c, HIGH_ALL) for c in active
    )
    workflow = _workflow(text, topic_arg, read_only)
    assignment = (workflow == ["code"] and topic_arg is None and TEAM_RE.search(text) is not None
                  and ASSIGN_ACTION.search(text) is not None
                  and not any(CODE_ACTION.search(p.strip())
                              for p in STAGE_BREAK.split(text)[::2]))
    if assignment:
        workflow = ["plan"]
    read_only = read_only or bool(workflow and "code" not in workflow)
    has_review = "review" in workflow or "plan" in workflow

    has_preview_cue = contains(text, PREVIEW_CUES)
    has_non_replay_high = contains(text, DESTRUCTIVE_QUOTED + HIGH_NON_REPLAY)
    preview_conflict = has_preview_cue and (
        any(contains(c, REAL_WRITE_CUES) for c in active) or _has_separate_replay(text)
    )
    # Chỉ coi là preview/dry-run thuần khi có tín hiệu preview rõ ràng và không sửa ghi thật, state hay quyền.
    preview_only = (
        has_preview_cue
        and not has_non_replay_high
        and not preview_conflict
        and topic_arg != "replay"
    )

    kinds, high_risk, medium_risk = _classify_clauses(
        active, has_doc_target, has_code_path, has_editorial_action, has_local_action, preview_only=preview_only
    )
    pure_editorial = bool(kinds) and all(k == "editorial" for k in kinds) and not has_review and not read_only
    pure_local = bool(kinds) and all(k == "local_code" for k in kinds) and not has_review and not read_only
    doc_only_prose = (
        has_doc_target and not has_code_path and not high_risk and not medium_risk and not has_review
    )

    if high_risk or preview_conflict or topic_arg == "replay":
        risk = "high"
    elif pure_editorial or pure_local or doc_only_prose:
        risk = "low"
    else:
        risk = "medium"

    if pure_editorial or pure_local:
        complexity = "low"
    elif contains(text, COMPLEX_CUES) or len(active) >= 3:
        complexity = "high"
    else:
        complexity = "medium"

    return dict(
        text=text,
        assignment=assignment,
        workflow=workflow,
        active=active,
        read_only=read_only,
        pure_editorial=pure_editorial,
        pure_local=pure_local,
        preview_only=preview_only,
        risk=risk,
        complexity=complexity,
    )


def _classify_clauses(active, has_doc_target, has_code_path, has_editorial_action, has_local_action, preview_only=False):
    kinds = []
    high_risk = False
    medium_risk = False
    high_terms = HIGH_NON_REPLAY if preview_only else HIGH_ALL
    for clause in active:
        # Từ khóa tài liệu không được che thao tác phá hủy trong cùng mệnh đề.
        if contains(clause, DESTRUCTIVE_QUOTED + KEY_CHANGES):
            high_risk = True
            kinds.append("high_risk")
            continue
        if contains(clause, OPS_OR_CODE_EDIT):
            kinds.append("behavior")
            if contains(clause, high_terms):
                high_risk = True
            else:
                medium_risk = True
            continue
        if contains(clause, TOPICS["review"]):
            kinds.append("review")
            if contains(clause, high_terms):
                high_risk = True
            else:
                medium_risk = True
            continue
        if EDITORIAL_RE.search(clause):
            if has_code_path and not has_doc_target:
                if contains(clause, high_terms):
                    high_risk = True
                    kinds.append("high_risk")
                elif contains(clause, LOCAL):
                    kinds.append("local_code")
                else:
                    medium_risk = True
                    kinds.append("behavior")
                continue
            if has_doc_target:
                # Thuần chính tả/link trên tài liệu không tự thành Critical dù nhắc chủ đề như watermark/replay.
                kinds.append("editorial")
                continue
            if contains(clause, high_terms):
                high_risk = True
                kinds.append("high_risk")
            elif contains(clause, NON_PIPELINE_WORDS):
                medium_risk = True
                kinds.append("behavior")
            else:
                kinds.append("editorial")
            continue
        if has_editorial_action and has_doc_target and not has_code_path and EDITORIAL_DETAIL_RE.search(clause):
            if not contains(clause, OPS_OR_CODE_EDIT) and not contains(clause, DESTRUCTIVE_QUOTED):
                kinds.append("editorial")
                continue
        if contains(clause, LOCAL):
            if contains(clause, high_terms):
                high_risk = True
                kinds.append("high_risk")
            elif contains(clause, TOPIC_WORDS):
                medium_risk = True
                kinds.append("behavior")
            else:
                kinds.append("local_code")
            continue
        if has_local_action and LOCAL_DETAIL_RE.search(clause):
            if not contains(clause, high_terms) and not contains(clause, OPS_OR_CODE_EDIT) and not contains(clause, TOPIC_WORDS):
                kinds.append("local_code")
                continue
        if contains(clause, high_terms):
            high_risk = True
            kinds.append("high_risk")
        else:
            kinds.append("other")
            if has_doc_target and not has_code_path and not contains(clause, NON_PIPELINE_WORDS):
                # Cập nhật nội dung tài liệu dài ít rủi ro: complexity medium, risk low -> Standard.
                continue
            medium_risk = True

    return kinds, high_risk, medium_risk


# Ma trận quyết định và mức do người dùng yêu cầu.
def choose_mode(task, matches, topic, mode, analysis=None):
    if mode not in MODES:
        raise ValueError("Mức kiểm chứng không hợp lệ")
    if analysis is None:
        analysis = _analyze(task, topic)
    risk, complexity = analysis["risk"], analysis["complexity"]
    if (mode == "critical" or topic == "replay"
            or (not analysis["pure_editorial"] and not analysis.get("preview_only") and "replay" in matches)):
        return "critical", "high", complexity
    if risk == "high":
        return "critical", risk, complexity
    matrix_mode = MATRIX[(complexity, risk)]
    if mode == "standard":
        return "standard", risk, complexity
    if mode == "fast":
        if risk == "low" and complexity == "low" and topic in ("code", "pipeline"):
            return "fast", risk, complexity
        return "standard", risk, complexity
    if topic not in ("code", "pipeline") and not analysis["pure_editorial"]:
        return "standard", risk, complexity
    return matrix_mode, risk, complexity


def _reason_code(mode, analysis, requested_mode):
    if mode == "critical":
        return "requested_critical" if requested_mode == "critical" and analysis["risk"] != "high" else "high_risk"
    if mode == "fast":
        return "editorial_only" if analysis["pure_editorial"] else "local_change"
    if analysis.get("preview_only"):
        return "preview_dry_run"
    if analysis["read_only"]:
        return "plan_only" if analysis["workflow"] == ["plan"] else "read_only_review"
    if analysis["risk"] == "low":
        return "doc_non_trivial"
    if len(analysis["active"]) > 1:
        return "mixed_or_multi_intent"
    return "default_standard"


def _normalize_observed(observed):
    if not observed:
        return ()
    cleaned = tuple(sorted({str(item).strip().casefold() for item in observed if str(item).strip()}))
    unknown = [item for item in cleaned if item not in OBSERVED_ALL]
    if unknown:
        raise ValueError(f"Tín hiệu quan sát không hợp lệ: {', '.join(unknown)}")
    return cleaned


# Chỉ dựng prompt từ mẫu cố định và tín hiệu đã kiểm tra.
def _skill_path(topic):
    name = {"replay": "pipeline", "review": "evidence-review"}.get(topic, topic)
    return f"skills/de-{name}/SKILL.md"


def _build_prompt(chosen_mode, chosen_topic, clean, matches, analysis, kind):
    if chosen_mode == "fast":
        return TEXT_CHECK if analysis["pure_editorial"] else FAST
    workflow = analysis["workflow"]
    hints = [CRITICAL] if chosen_mode == "critical" else []
    if analysis["read_only"]:
        hints.append(READ_ONLY_NOTE)
    if len(workflow) > 1:
        stage_note = (
            "Nạp skill đúng bước khi cần; "
            if chosen_mode == "critical"
            else "Theo prompt ngắn, không nạp cả bộ skill; "
        )
        hints.append(
            " → ".join(workflow)
            + f" · Giữ cùng AC, dùng chung bằng chứng. {stage_note}không đọc lại file chưa đổi hay chạy lặp test đã xanh."
        )
    for stage in workflow:
        if stage == "code":
            hints.append(
                STANDARD
                if chosen_mode == "standard"
                else "Tái hiện lỗi, sửa tối thiểu tại gốc, kiểm caller trực tiếp. Chạy hồi quy, kiểm diff."
            )
        elif stage == "review" and chosen_mode == "standard" and "code" in workflow:
            hints.append(
                "Rà diff, caller trực tiếp và ca biên còn thiếu; không tự cài lỗi thừa ở Standard, đủ bằng chứng thì dừng."
            )
        else:
            hints.append(GUIDES[stage])
    preview_standard = analysis.get("preview_only") and chosen_mode == "standard"
    if preview_standard:
        hints.append(PREVIEW_NOTE)
    replay = ("replay" in matches or chosen_topic == "replay") and not preview_standard
    if replay and not analysis["pure_editorial"]:
        decimal = contains(clean, ("decimal", "precision", "nến", "candle", "ohlcv", "thập phân"))
        payload = contains(clean, ("json", "payload"))
        kinds = [kind] if kind else [k for k, on in (("decimal", decimal), ("json", payload)) if on]
        hints.append("Gắn [mã] với hậu quả và ca chỉ đỏ khi đảo đúng logic đó.")
        risks = dict(REPLAY)
        if contains(clean, ("id", "khóa", "key")) and contains(
            clean, ("trống", "rỗng", "blank", "missing id", "thiếu khóa")
        ):
            risks["key"] = "Kiểm định danh, khóa thiếu và nhiều kỳ cùng đối tượng."
        hints += [f"[{k}] {v}" for k, v in risks.items()]
        hints += ["[value] " + " ".join(VALUE[k] for k in kinds or ["generic"])]
    elif chosen_topic not in workflow and chosen_topic != "replay" and not preview_standard:
        hints.append(GUIDES[chosen_topic])
    if chosen_topic in ("pipeline", "review", "discovery", "replay", "plan") and not analysis["pure_editorial"]:
        risks = [f"[{key}] {hint}" for key, (words, hint) in RISKS.items() if contains(clean, words)]
        if risks and (chosen_mode == "critical" or analysis["read_only"]):
            hints.append("[contract] Theo AC. [oracle] Tính tay. [isolate] Một lỗi mỗi ca.")
        hints.extend(risks)
    if chosen_topic in ("pipeline", "replay") and "performance" in matches and not analysis["pure_editorial"]:
        hints.append(GUIDES["performance"])
    if analysis["domains"]:
        hints.append("Tra " + ", ".join(map(domain_ref, analysis["domains"])))
    return "\n".join(hints)


def _primary(topic, workflow):
    if workflow and workflow[0] in ("plan", "review"):
        return workflow[0]
    return topic


def stage_skills(workflow, topic):
    """Ánh xạ từng bước workflow sang skill tương ứng để chỉ nạp đúng lúc vào bước đó."""
    return {stage: _skill_path(topic if stage == "code" and topic in ("pipeline", "replay", "performance") else stage)
            for stage in workflow}


def _initial(task, topic, kind, mode):
    raw = " ".join(task.casefold().split())
    analysis = _analyze(raw, topic)
    clean = analysis["text"]
    matches = [name for name, words in TOPICS.items() if contains(clean, words)]
    if (analysis["pure_editorial"] or analysis["preview_only"]) and topic is None:
        matches = [m for m in matches if m != "replay"]
    workflow = analysis["workflow"]
    # "query plan" hay "theo spec" là đối tượng, không tự thêm bước lập kế hoạch.
    subject = next((m for m in matches if m not in ("plan", "review")), None)
    chosen_topic = topic or subject or (workflow[0] if workflow else "code")
    if workflow == ["code"] and chosen_topic in ("git", "discovery", "context", "case-study"):
        analysis["workflow"] = workflow = []
    chosen_mode, risk, complexity = choose_mode(raw, matches, chosen_topic, mode, analysis)
    if chosen_mode == "critical" and chosen_topic == "code" and contains(clean, HIGH):
        chosen_topic = "pipeline"

    analysis["domains"] = [] if analysis["pure_editorial"] else domains(clean)
    result = dict(
        topic=chosen_topic,
        workflow=workflow,
        read_only=analysis["read_only"],
        domains=analysis["domains"] if chosen_mode != "fast" else [],
        skill=_skill_path(_primary(chosen_topic, workflow)),
        prompt=_build_prompt(chosen_mode, chosen_topic, clean, matches, analysis, kind),
        mode=chosen_mode,
        load_skill=chosen_mode == "critical",
        risk=risk,
        complexity=complexity,
        reason=_reason_code(chosen_mode, analysis, mode),
    )
    if len(workflow) > 1 and chosen_mode == "critical":
        result["stage_skills"] = stage_skills(workflow, chosen_topic)
    return result, raw, analysis, clean, matches


TEAM_RE = re.compile(
    r"\b(?:multi[- ]?agents?|nhiều agent|các agent|nhóm agent|agent team|(?:[2-9]|[1-9]\d+) agents?|"
    r"hai agent|ba agent|spec[- ]?kit|agent song song|multiple agents|parallel agents)\b"
)


def _with_specialists(result, analysis):
    """Giữ nguyên thứ tự và quyền của workflow, kể cả khi đánh giá lại."""
    if result["mode"] == "fast":
        return result
    clauses = [part for part in analysis["active"]
               if not re.match(r"^(?:không|chưa|no|without|do not|don't)\b", part)]
    team = any(TEAM_RE.search(c) for c in clauses)
    if not team:
        return result
    extra = []
    if team:
        extra.append(_skill_path("team"))

    actions = [part.strip() for c in clauses for part in STAGE_BREAK.split(c)[::2]]
    implementation = any(CODE_ACTION.search(part)
                         or contains(part, OPS_OR_CODE_EDIT) for part in actions)
    assign = result["topic"] == "code"
    if team and analysis["assignment"]:
        result.update(skill=_skill_path("team"), load_skill=True)
        extra.remove(_skill_path("team"))
        if result["mode"] == "critical":
            extra.append(_skill_path("plan"))
    if (not implementation and not result["read_only"] and result["mode"] == "standard"
            and not result.get("observed")
            and result["workflow"] == ["code"] and assign):
        result["skill"] = extra.pop()
        result["load_skill"] = True
        result["prompt"] = "Chốt AC, phụ thuộc và phạm vi ghi trước khi chia việc."
    if extra:
        result["support_skills"] = extra
        result["prompt"] += "\nĐọc thêm khi đến phần liên quan: " + ", ".join(extra)
    if team:
        result["prompt"] += "\nChỉ phân công thực tế khi được phép. Một người ghi mỗi phạm vi."
    return result


def route(task, topic=None, kind=None, mode="auto", observed=None):
    context = _initial(task, topic, kind, mode)
    if observed is None:
        return _with_specialists(context[0], context[2])
    return reassess(task, observed=observed, mode=mode, kind=kind, _base=context)


def reassess(task, observed=(), initial_mode=None, topic=None, kind=None, mode="auto", _base=None):
    """Đánh giá lại mức sau khi đọc source bằng tín hiệu quan sát được (không tự đọc repo)."""
    signals = _normalize_observed(observed)
    base, _, analysis, clean, matches = _base or _initial(task, topic, kind, mode)

    start_mode = initial_mode or base["mode"]
    if start_mode not in LEVELS:
        raise ValueError("Mức ban đầu không hợp lệ")
    final_mode = base["mode"]
    risk = base["risk"]
    complexity = base["complexity"]
    reason = base["reason"]
    chosen_topic = base["topic"]
    eff_analysis = dict(analysis)

    has_high = any(s in OBSERVED_HIGH for s in signals)
    has_med = any(s in OBSERVED_MEDIUM for s in signals)
    has_low = any(s in OBSERVED_LOW for s in signals)

    if has_high:
        final_mode = "critical"
        risk = "high"
        reason = "reassessed_high_risk"
        if chosen_topic == "code":
            chosen_topic = "pipeline"
    elif has_med:
        if LEVELS[final_mode] < LEVELS["standard"]:
            final_mode = "standard"
        if risk == "low":
            risk = "medium"
        reason = "reassessed_behavior"
    elif (has_low and start_mode == "standard" and mode == "auto" and base["risk"] != "high"
          and base["workflow"] == ["code"]
          and not analysis["read_only"] and not contains(clean, OPS_OR_CODE_EDIT)):
        # Chỉ hạ Standard tạm chọn -> Fast khi xác nhận chỉ sửa hiển thị/văn bản và không còn tín hiệu rủi ro.
        final_mode = "fast"
        risk = "low"
        complexity = "low"
        reason = "reassessed_downgrade_fast"
        if "doc_prose_only" in signals:
            eff_analysis["pure_editorial"] = True
        else:
            eff_analysis["pure_editorial"] = False
            eff_analysis["pure_local"] = True

    changed = final_mode != start_mode
    transition = f"{start_mode}->{final_mode}" if changed else None
    prompt = _build_prompt(final_mode, chosen_topic, clean, matches, eff_analysis, kind)
    if changed and LEVELS[final_mode] > LEVELS[start_mode]:
        notice = f'Nâng mức {start_mode.title()} → {final_mode.title()} ({", ".join(signals)}).'
        if not analysis["read_only"] and start_mode == "fast":
            notice += " Giữ nhánh rủi ro, không thêm comment/alias giả. Chỉ sửa lớp được phép."
        prompt = notice + "\n" + prompt
    out = dict(
        base,
        topic=chosen_topic,
        domains=analysis["domains"] if final_mode != "fast" else [],
        skill=_skill_path(_primary(chosen_topic, base["workflow"])),
        prompt=prompt,
        mode=final_mode,
        load_skill=final_mode == "critical",
        risk=risk,
        complexity=complexity,
        reason=reason,
        initial_mode=start_mode,
        changed=changed,
        transition=transition,
        observed=list(signals),
    )
    if len(base["workflow"]) > 1 and final_mode == "critical":
        out["stage_skills"] = stage_skills(base["workflow"], chosen_topic)
    else:
        out.pop("stage_skills", None)
    return _with_specialists(out, eff_analysis)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task")
    parser.add_argument("--topic", choices=TOPICS)
    parser.add_argument("--kind", choices=VALUE)
    parser.add_argument("--mode", choices=MODES, default="auto")
    parser.add_argument("--observed", action="append", choices=sorted(OBSERVED_ALL),
                        help="Tín hiệu tác động quan sát sau khi đọc source")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    result = route(args.task, args.topic, args.kind, args.mode, observed=args.observed)
    print(json.dumps(result, ensure_ascii=False) if args.json else result["prompt"])
