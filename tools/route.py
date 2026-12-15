"""Chọn chỉ dẫn ngắn theo ý định và rủi ro. Chỉ đọc chuỗi mô tả, không đọc source hay log."""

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
    "migration", "migrate", "đổi grain", "thay đổi grain", "đổi khóa", "checkpoint",
    "publish", "công bố", "production", "pii", "ghi đè", "xóa dữ liệu", "phân quyền",
    "drop table", "truncate", "phân vùng ghi", "đổi lịch", "thanh toán", "thay khóa chính",
    "ghi dở", "rollback", "breaking change", "delete from", "overwrite", "phục hồi dữ liệu",
    "khôi phục dữ liệu", "alter table",
) + KEY_CHANGES
HIGH_ALL = HIGH + TOPICS["replay"] + RISKS["time"][0]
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
    r"[^.;:\n]*?(?=[.;:\n]|,\s*(?:sửa|đổi|thêm|xóa|chạy|cập nhật|fix|update|add|delete|change|modify|rollback|migrate)\b|"
    r"\s+(?:và|and|đồng thời)\s+(?:sửa|đổi|thêm|xóa|chạy|cập nhật|fix|update|add|delete|change|modify|rollback|migrate)\b|$)"
)
LOCAL_DETAIL_RE = re.compile(
    r"\b(?:sửa|đổi|change|replace)\b.+\b(?:thành|to|->)\b"
    r"|^khi\s+[\w\s]{1,40}(?:không hợp lệ|sai|thiếu|trống)$"
)
READ_ONLY = ("chỉ đọc", "read-only", "read only", "không tạo diff", "không sửa file")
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
    "Fast · Gộp đọc đúng dòng với kiểm link tương đối tồn tại, anchor xem heading, trùng tên xem tiêu đề. "
    "Không đọc cả file. Trước sửa nếu đổi lệnh/hành vi, báo Fast → Standard/Critical vì sao. "
    "An toàn thì sửa và kiểm diff cùng lượt, không đọc lại khi đủ, báo gọn."
)
CRITICAL = (
    "Critical · Đọc skill. Chốt Spec, phạm vi được phép, khóa, mốc thời gian, người đọc và điểm công bố. "
    "Trên fixture cô lập, đối soát trước/sau theo khóa. Thử lỗi giữa chừng, kiểm state và dữ liệu "
    "đã công bố, retry rồi replay. Nêu điều kiện dừng, rollback và cách xác minh phục hồi. "
    "Báo PASS/FAIL/NOT_RUN từng bước. Không tự phát hành."
)
FAST = (
    "Fast · Gộp đọc hàm đích và test liên quan. Trước sửa, nếu ảnh hưởng hành vi/state/SQL/công bố, "
    "báo Fast → Standard/Critical vì sao. State/SQL vật lý là Critical, giữ nguyên, không comment/alias giả, "
    "tìm lớp hiển thị hoặc báo chặn. An toàn thì sửa, gộp test đích và diff, dừng."
)
STANDARD = (
    "Standard · Gộp đọc đoạn hàm, caller, test và chạy test đỏ trong một lượt khi độc lập. "
    "[contract] Đúng phạm vi. [oracle] Kỳ vọng tính tay. [isolate] Một lỗi mỗi ca, dùng bảng. "
    "Gộp patch code và test. Gom chạy lại, hồi quy đích và rà diff, giữ kết quả từng lệnh. "
    "Nếu lỗi, chỉ đọc phần sai, sửa và chạy lại. Tránh đọc lặp, báo gọn."
)
READ_ONLY_NOTE = "Chỉ đọc, không sửa file hoặc tạo diff."


# Chuẩn hóa văn bản trước khi nhận diện từng hành động.
def contains(task, words):
    return any(re.search(r"(?<!\w)" + re.escape(word) + r"(?!\w)", task) for word in words)


def _is_doc_path(path):
    low = path.replace("\\", "/").lower()
    if any(low.endswith(ext) for ext in DOC_EXT):
        return True
    return low.startswith(("docs/", "doc/")) and "." not in low.rsplit("/", 1)[-1]


def _preprocess(task):
    """Tách đường dẫn, chuỗi trích dẫn an toàn và mệnh đề phủ định khỏi hành động thật."""
    doc_paths, code_paths = [], []

    def sub_path(match):
        token = match.group(0)
        if _is_doc_path(token):
            doc_paths.append(token)
            return "__docpath__"
        code_paths.append(token)
        return "__codepath__"

    def sub_quote(match):
        span = match.group(0)
        inner = span[1:-1]
        if contains(inner, DESTRUCTIVE_QUOTED) or (
            contains(inner, HIGH_ALL) and re.search(r"(?:>=|<=|!=|<>|=|>|<)", inner)
        ):
            return inner
        return "__quoted__"

    text = QUOTE_RE.sub(sub_quote, task)
    text = PATH_RE.sub(sub_path, text)
    for phrase in NEGATED_PUBLISH:
        text = re.sub(r"(?<!\w)" + re.escape(phrase) + r"(?!\w)", "__internal__", text)
    read_only = contains(text, READ_ONLY)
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
    has_review = any(contains(c, TOPICS["review"]) for c in active) or (topic_arg == "review")

    kinds, high_risk, medium_risk = _classify_clauses(
        active, has_doc_target, has_code_path, has_editorial_action, has_local_action
    )
    pure_editorial = bool(kinds) and all(k == "editorial" for k in kinds) and not has_review and not read_only
    pure_local = bool(kinds) and all(k == "local_code" for k in kinds) and not has_review and not read_only
    doc_only_prose = (
        has_doc_target and not has_code_path and not high_risk and not medium_risk and not has_review
    )

    if high_risk or topic_arg == "replay":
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
        active=active,
        read_only=read_only,
        pure_editorial=pure_editorial,
        pure_local=pure_local,
        risk=risk,
        complexity=complexity,
    )


def _classify_clauses(active, has_doc_target, has_code_path, has_editorial_action, has_local_action):
    kinds = []
    high_risk = False
    medium_risk = False
    for clause in active:
        # Từ khóa tài liệu không được che thao tác phá hủy trong cùng mệnh đề.
        if contains(clause, DESTRUCTIVE_QUOTED + KEY_CHANGES):
            high_risk = True
            kinds.append("high_risk")
            continue
        if contains(clause, OPS_OR_CODE_EDIT):
            kinds.append("behavior")
            if contains(clause, HIGH_ALL):
                high_risk = True
            else:
                medium_risk = True
            continue
        if contains(clause, TOPICS["review"]):
            kinds.append("review")
            if contains(clause, HIGH_ALL):
                high_risk = True
            else:
                medium_risk = True
            continue
        if EDITORIAL_RE.search(clause):
            if has_code_path and not has_doc_target:
                if contains(clause, HIGH_ALL):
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
            if contains(clause, HIGH_ALL):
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
            if contains(clause, HIGH_ALL):
                high_risk = True
                kinds.append("high_risk")
            elif contains(clause, TOPIC_WORDS):
                medium_risk = True
                kinds.append("behavior")
            else:
                kinds.append("local_code")
            continue
        if has_local_action and LOCAL_DETAIL_RE.search(clause):
            if not contains(clause, HIGH_ALL) and not contains(clause, OPS_OR_CODE_EDIT) and not contains(clause, TOPIC_WORDS):
                kinds.append("local_code")
                continue
        if contains(clause, HIGH_ALL):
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
    if mode == "critical" or topic == "replay" or (not analysis["pure_editorial"] and "replay" in matches):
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
    if analysis["read_only"]:
        return "read_only_review"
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
    hints = []
    if chosen_mode == "standard":
        if chosen_topic in ("pipeline", "code", "performance") and "review" not in matches and not analysis["read_only"]:
            hints.append(STANDARD)
        else:
            hints.append("Standard · Giữ phạm vi đề. Báo bằng chứng và giới hạn ngắn gọn.")
    if chosen_topic == "replay" and not analysis["pure_editorial"]:
        decimal = contains(clean, ("decimal", "precision", "nến", "candle", "ohlcv", "thập phân"))
        payload = contains(clean, ("json", "payload"))
        kinds = [kind] if kind else [k for k, on in (("decimal", decimal), ("json", payload)) if on]
        hints += [
            "Review replay. Với từng lỗi thực có, ghi [mã] và hậu quả trong findings."
            " Viết test để nếu chỉ đảo logic đó thì test đỏ. Có thể gộp ca, kiểm từng kết quả."
        ]
        risks = dict(REPLAY)
        if contains(clean, ("id", "khóa", "key")) and contains(
            clean, ("trống", "rỗng", "blank", "missing id", "thiếu khóa")
        ):
            risks["key"] = "Kiểm định danh, khóa thiếu và nhiều kỳ cùng đối tượng."
        hints += [f"[{k}] {v}" for k, v in risks.items()]
        hints += ["[value] " + " ".join(VALUE[k] for k in kinds or ["generic"])]
    elif chosen_mode == "fast":
        hints.append(TEXT_CHECK if analysis["pure_editorial"] else FAST)
    else:
        hints.append(GUIDES[chosen_topic])
    if chosen_mode == "critical":
        hints.insert(0, CRITICAL)
    if analysis["read_only"]:
        hints.append(READ_ONLY_NOTE)
    if chosen_topic in ("pipeline", "review", "discovery", "replay") and not analysis["pure_editorial"]:
        risks = [f"[{key}] {hint}" for key, (words, hint) in RISKS.items() if contains(clean, words)]
        if chosen_topic != "replay" or risks:
            if chosen_mode == "critical":
                hints.extend(CHECKS)
            hints.extend(risks)
    if chosen_topic in ("pipeline", "replay") and "performance" in matches and not analysis["pure_editorial"]:
        hints.append(GUIDES["performance"])
    return "\n".join(hints)


def _initial(task, topic, kind, mode):
    raw = " ".join(task.casefold().split())
    analysis = _analyze(raw, topic)
    clean = analysis["text"]
    matches = [name for name, words in TOPICS.items() if contains(clean, words)]
    if analysis["pure_editorial"] and topic is None:
        matches = [m for m in matches if m != "replay"]
    chosen_topic = topic or next(iter(matches), "code")
    chosen_mode, risk, complexity = choose_mode(raw, matches, chosen_topic, mode, analysis)
    if chosen_mode == "critical" and chosen_topic == "code" and contains(clean, HIGH):
        chosen_topic = "pipeline"

    result = dict(
        topic=chosen_topic,
        skill=_skill_path(chosen_topic),
        prompt=_build_prompt(chosen_mode, chosen_topic, clean, matches, analysis, kind),
        mode=chosen_mode,
        load_skill=chosen_mode == "critical",
        risk=risk,
        complexity=complexity,
        reason=_reason_code(chosen_mode, analysis, mode),
    )
    return result, raw, analysis, clean, matches


def route(task, topic=None, kind=None, mode="auto", observed=None):
    context = _initial(task, topic, kind, mode)
    if observed is None:
        return context[0]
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
        notice = (
            f'Nâng mức {start_mode.title()} → {final_mode.title()} ({", ".join(signals)}). '
            "Giữ nguyên nhánh rủi ro, không thêm comment/alias giả; chỉ đổi lớp hiển thị được phép hoặc dừng và nêu phần cần chốt."
        )
        prompt = notice + "\n" + prompt
    return dict(
        topic=chosen_topic,
        skill=_skill_path(chosen_topic),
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
