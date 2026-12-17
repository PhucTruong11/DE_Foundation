"""Phép thử bổ sung LapLapTech. Không kết nối dịch vụ, không đọc tệp .env."""
import json
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path.cwd()))


class StopBeforeIO(BaseException):
    pass


with patch("dotenv.load_dotenv", return_value=True) as env:
    from ingestion import clickhouse_to_postgres as cli
    assert Path(cli.__file__).resolve().is_relative_to(Path.cwd())
    observed = {"at_import": env.called}
    for caller in ("direct", "cli"):
        env.reset_mock()
        with (patch.object(cli, "read_lookback_seconds", side_effect=StopBeforeIO),
              patch.object(cli, "ensure_database_exists", side_effect=AssertionError("offline")),
              patch.object(sys, "argv", ["ingest"])):
            try:
                cli.run_pipeline() if caller == "direct" else cli.main()
            except StopBeforeIO:
                observed[caller] = env.called or observed["at_import"]
            else:
                raise AssertionError("Did not reach expected guard")
    print(json.dumps(observed))
