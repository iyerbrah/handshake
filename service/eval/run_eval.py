"""Score the service against the hand-read ground truth in eval/expected.json.

Run from service/:  .venv/bin/python eval/run_eval.py
Exit code 0 only if every expected fact, flag and finding is right AND nothing
unexpected appears (no extra facts, no extra error or warning flags).

It uploads both samples through the real app (in-process, with a fresh temporary
database), so it measures exactly what the desk would see.
"""

import json
import os
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

SERVICE_DIR = Path(__file__).resolve().parents[1]
REPO_DIR = SERVICE_DIR.parent
EXPECTED = Path(__file__).with_name("expected.json")


@dataclass
class Report:
    lines: list[str] = field(default_factory=list)
    failures: int = 0
    passes: int = 0

    def ok(self, text: str) -> None:
        self.passes += 1
        self.lines.append(f"  ok    {text}")

    def fail(self, kind: str, text: str) -> None:
        self.failures += 1
        self.lines.append(f"  {kind:<5} {text}")


def _key(item: dict) -> tuple:
    return (item["metric"], item["basis"], item["entity_level"])


def _source(fact: dict) -> dict:
    c = fact["citation"]
    return {"page": c["page"]} if c["kind"] == "pdf" else {"cell": c["cell"]}


def load_expected() -> dict:
    return json.loads(EXPECTED.read_text())


def evaluate(client, expected: dict | None = None) -> Report:
    expected = expected or load_expected()
    report = Report()

    details = {}
    for name, rel in expected["documents"].items():
        path = REPO_DIR / rel
        resp = client.post("/documents", files={"file": (path.name, path.read_bytes())})
        assert resp.status_code in (200, 201), resp.text
        details[name] = resp.json()["document"]["id"]
    # Read back after both uploads: conflicts only exist once both documents are in.
    details = {name: client.get(f"/documents/{doc_id}").json() for name, doc_id in details.items()}

    report.lines.append("Facts (value, date, period start, source):")
    seen = {name: set() for name in details}
    for exp in expected["facts"]:
        doc = details[exp["document"]]
        label = f"{exp['document']:<4} {exp['entity_level']:<7} {exp['metric']:<19} {exp['basis']:<17}"
        matches = [f for f in doc["facts"] if _key(f) == _key(exp)]
        if not matches:
            report.fail("MISS", f"{label} expected {exp['amount']}, not extracted")
            continue
        f = matches[0]
        seen[exp["document"]].add(f["id"])
        got = (f["extracted_value"]["amount"], f["as_of"], f["period_start"], _source(f))
        want = (exp["amount"], exp["as_of"], exp["period_start"], exp["source"])
        if got == want and len(matches) == 1:
            report.ok(f"{label} {exp['amount']:>10}  {exp['source']}")
        else:
            report.fail("WRONG", f"{label} expected {want}, got {got} ({len(matches)} match(es))")

    for name, doc in details.items():
        for f in doc["facts"]:
            if f["id"] not in seen[name]:
                report.fail("EXTRA", f"{name} {f['entity_level']} {f['metric']} {f['basis']} "
                                     f"{f['extracted_value']['amount']} was extracted but is not in the ground truth")

    report.lines.append("Flags on facts (error and warning):")
    expected_flags = {(e["document"], *_key(e), e["code"]) for e in expected["flags"]}
    actual_flags = {
        (name, *_key(f), fl["code"])
        for name, doc in details.items() for f in doc["facts"] for fl in f["flags"]
        if fl["severity"] in ("error", "warning")
    }
    for flag in sorted(expected_flags):
        if flag in actual_flags:
            report.ok(" ".join(flag))
        else:
            report.fail("MISS", " ".join(flag))
    for flag in sorted(actual_flags - expected_flags):
        report.fail("EXTRA", " ".join(flag) + " was raised but is not expected")

    report.lines.append("Document findings:")
    for exp in expected["findings"]:
        found = [f for f in details[exp["document"]]["findings"]
                 if f["code"] == exp["code"] and any(c.get("page") == exp["page"] for c in f["citations"])]
        text = f"{exp['document']} {exp['code']} citing page {exp['page']}"
        if found:
            report.ok(text)
        else:
            report.fail("MISS", text)
    expected_codes = {(e["document"], e["code"]) for e in expected["findings"]}
    for name, doc in details.items():
        for f in doc["findings"]:
            if (name, f["code"]) not in expected_codes:
                report.fail("EXTRA", f"{name} finding {f['code']}: {f['message'][:80]}")

    report.lines.append("Never extracted:")
    for never in expected["never_extracted"]:
        hits = [f for doc in details.values() for f in doc["facts"]
                if never["amount"] in (f["extracted_value"]["amount"], f["current_value"]["amount"])]
        text = f"{never['amount']} ({never['why']})"
        if hits:
            report.fail("LEAK", text)
        else:
            report.ok(text)
    return report


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["HANDSHAKE_DB_PATH"] = str(Path(tmp) / "eval.sqlite3")  # never the real database
        sys.path.insert(0, str(SERVICE_DIR))
        from fastapi.testclient import TestClient

        from app.main import create_app

        report = evaluate(TestClient(create_app()))
    print("\n".join(report.lines))
    total = report.passes + report.failures
    print(f"\n{report.passes}/{total} checks passed, {report.failures} failed.")
    return 1 if report.failures else 0


if __name__ == "__main__":
    sys.exit(main())
