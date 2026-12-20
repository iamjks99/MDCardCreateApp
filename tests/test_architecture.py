import asyncio
from pathlib import Path
import sqlite3
from backend.api.card_service import execute_batch


def test_v3_techstack_batch(tmp_path: Path):
    res = asyncio.run(execute_batch(output_dir=str(tmp_path / "out")))
    db_file = Path(res["output_dir"]) / "md_cards_local.db"
    assert db_file.exists()
    with sqlite3.connect(db_file) as conn:
        count = conn.execute("SELECT COUNT(*) FROM md_cards_json").fetchone()[0]
    assert count == 3
