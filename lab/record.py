"""Keeps what a test run found, one row for each task, so that a number in a document can be counted again by anybody (lab/docs_test.py does)."""
import json, time
from desk import SCRATCH


def record(name, results, **about):
    from parts import version
    SCRATCH.mkdir(parents=True, exist_ok=True); out = SCRATCH / f"{name}-{time.strftime('%Y%m%d-%H%M%S')}.json"
    about = dict(dict(tasks=len(results)), **about, version=version(), date=time.strftime("%Y-%m-%d"))
    out.write_text(json.dumps(dict(about=about, results=results), indent=1, ensure_ascii=False), "utf-8"); print(f"The whole record: {out}")
