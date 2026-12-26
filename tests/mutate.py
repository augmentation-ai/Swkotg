"""Each change must compile and cause a named unit assertion to fail."""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
cases = [
    ("v == rule[\"const\"]", "True", "wire_locks"),
    ("type(v) is int", "isinstance(v, int)", "untrusted_fields"),
    ("canonical(obj) == raw", "True", "bytes"),
    ("int(charter[\"revision\"])", "(1 + int(charter[\"revision\"]))", "policy_not_from_manifest"),
    ("policy[\"hub\"] != charter[\"shard\"]", "True", "policy_not_from_manifest"),
    ("all(charter[k] == policy[k] for k in ANCHOR)", "True", "policy_not_from_manifest"),
    ("digest(raw) == policy[\"manifest_sha256\"]", "True", "policy_not_from_manifest"),
    ("verify(charter, policy[\"operator\"])", "pass", "signatures"),
    ("verify(entry, policy[\"connector\"])", "pass", "signatures"),
    ("all(entry[k] == v for k, v in expected.items())", "True", "directory"),
    ("draw_calls=128", "draw_calls=512", "budgets"),
    ("triangles=1700", "triangles=8192", "budgets"),
    ("entities=24", "entities=50", "budgets"),
    ("not re.search(", "True or not re.search(", "text_safety"),
    ("and next(entries, None) is None", "", "extra_payloads"),
    ("info.st_nlink == 1", "True", "paths"),
    ('".." not in path.parts', "True", "paths"),
    ("os.O_NOFOLLOW", "0", "paths"),
    ("not info.st_mode & 0o7111", "True", "cli"),
    ("consent is True", "True", "quarantine"),
    ("current_pin != self.active", "False", "quarantine"),
    ("self._used = True", "self._used = False", "quarantine"),
]
source = (root / "sdk/realm.py").read_text()
with tempfile.TemporaryDirectory() as tmp:
    lab = Path(tmp) / "repo"
    for folder in ("tests", "sdk", "examples", "tools"):
        shutil.copytree(root / folder, lab / folder, copy_function=shutil.copyfile)
    target = lab / "sdk/realm.py"
    for index, (old, new, name) in enumerate(cases, 1):
        assert source.count(old) == 1, old
        code = source.replace(old, new)
        compile(code, "realm.py", "exec")
        target.write_text(code)
        group = "Intake" if name in ("extra_payloads", "paths", "cli") else "Gate"
        outcome = subprocess.run([sys.executable, "-IB", "tests/test_city.py", group+".test_"+name],
                                 cwd=lab, capture_output=True, timeout=12)
        if (outcome.returncode != 1 or b"AssertionError" not in outcome.stderr or
                b"FAILED (failures=" not in outcome.stderr or b"ERROR:" in outcome.stderr):
            sys.exit("Unexpected result for mutation %d (%s)" % (index, name))
        print("KILLED", index, name)
print("Syntax checked and killed", len(cases))
