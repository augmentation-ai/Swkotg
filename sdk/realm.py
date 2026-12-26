"""Offline Realm City v1. Trust the evaluator's copy of this module and policy only."""
import hashlib
import json
import os
import re
import stat
import subprocess
import tempfile
from pathlib import Path

SCHEMA = json.loads(Path(__file__).with_name("realm-city.schema.json").read_bytes())
LOCK = SCHEMA["properties"]["charter"]["properties"]
ANCHOR = {"shard", "city", "planet", "x", "z"}
PUBLIC = {"operator", "connector", "challenge", "manifest_sha256"}
CAPS = dict(draw_calls=128, triangles=1700, texture_bytes=4194304, entities=24)
ENTRY = "realm-city.json"
READ = os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW
DIRECTORY = READ | os.O_DIRECTORY


class Rejected(ValueError):
    pass


def require(ok, code):
    if not ok:
        raise Rejected(code)


def canonical(data):
    return json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def decode(raw):
    # Round-trip equality also rejects duplicate keys, escapes and trailing data.
    require(raw.isascii(), "encoding")
    obj = json.loads(raw)
    require(type(obj) is dict and canonical(obj) == raw, "canonical")
    return obj


def exact(obj, expected):
    require(type(obj) is dict and set(obj) == set(expected), "fields")


def validate(v, rule=SCHEMA):
    """The closed subset of JSON Schema used by realm-city.schema.json."""
    if "const" in rule:
        require(type(v) is type(rule["const"]) and v == rule["const"], "constant")
        return
    kind = rule["type"]
    if kind == "object":
        exact(v, rule["properties"])
        for k, item in v.items():
            validate(item, rule["properties"][k])
    elif kind == "array":
        require(type(v) is list and rule["minItems"] <= len(v) <= rule["maxItems"], "array")
        for item in v:
            validate(item, rule["items"])
        require(len(set(map(canonical, v))) == len(v), "duplicates")
    elif kind == "integer":
        require(type(v) is int and rule["minimum"] <= v <= rule["maximum"], "integer")
    elif kind == "string":
        require(type(v) is str and v.isascii(), "string")
        if "pattern" in rule:
            require(re.fullmatch(rule["pattern"], v), "pattern")
        if "enum" in rule:
            require(v in rule["enum"], "enum")
    else:
        raise Rejected("schema")


def read_file(path, bundle=False):
    """One bounded descriptor snapshot. Never follow ancestors or inspect extra files."""
    path = Path(path)
    require(".." not in path.parts and path.name, "path")
    parts = path.parts[1:] if path.is_absolute() else path.parts
    parent = os.open("/" if path.is_absolute() else ".", DIRECTORY)
    try:
        for part in (parts if bundle else parts[:-1]):
            child = os.open(part, DIRECTORY, dir_fd=parent)
            os.close(parent)
            parent = child
        before = os.fstat(parent)
        name = ENTRY if bundle else parts[-1]
        if bundle:
            with os.scandir(parent) as entries:
                require(next(entries, None) is not None and next(entries, None) is None, "file count")
        limit = 16384 if bundle else 4096
        info = os.stat(name, dir_fd=parent, follow_symlinks=False)
        require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1, "file type")
        require(0 < info.st_size <= limit and not info.st_mode & 0o7111, "file mode or size")
        with os.fdopen(os.open(name, READ, dir_fd=parent), "rb") as f:
            def stable():
                s = os.fstat(f.fileno())
                require(s[:7] == info[:7] and s.st_ctime_ns == info.st_ctime_ns and
                        s.st_mtime_ns == info.st_mtime_ns, "changed")
            stable()
            raw = f.read(limit + 1)
            stable()
            require(len(raw) == info.st_size and os.fstat(parent).st_ctime_ns == before.st_ctime_ns,
                    "changed")
            return raw
    finally:
        os.close(parent)


def hex32(v):
    return type(v) is str and bool(re.fullmatch("[0-9a-f]{64}", v)) and v != "0"*64


def verify(record, key):
    sig = record.get("signature")
    require(hex32(key) and type(sig) is str and re.fullmatch("[0-9a-f]{128}", sig), "signature format")
    require(len(canonical(record)) <= 4096, "wire size")
    body = {k: v for k, v in record.items() if k != "signature"}
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / "public").write_bytes(bytes.fromhex("302a300506032b6570032100" + key))
        (root / "sig").write_bytes(bytes.fromhex(sig))
        (root / "body").write_bytes(canonical(body))
        proc = subprocess.run(["/usr/bin/openssl", "pkeyutl", "-verify", "-rawin", "-pubin",
                               "-keyform", "DER", "-inkey", "public", "-sigfile", "sig", "-in", "body"],
                              cwd=root, env={"LC_ALL": "C"}, stdin=subprocess.DEVNULL,
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5)
        require(proc.returncode == 0, "signature")


def budget(blocks):
    # Each tower has three boxes and one lit band per two levels. A round cap adds 20 triangles over a box.
    sites = {(b["x"], b["z"]) for b in blocks}
    require(len(sites) == len(blocks) and all(x and z for x, z in sites), "lot")
    calls = 16 + sum(3 + (b["levels"]+1)//2 for b in blocks)
    costs = dict(draw_calls=calls, triangles=12*calls + 20*sum(b["tone"] == 2 for b in blocks), texture_bytes=0, entities=len(blocks))
    for k in CAPS:
        require(costs[k] <= CAPS[k], k)
    return costs


def qualify(raw, policy, registration):
    city = decode(raw)
    validate(city)
    charter = city["charter"]
    for field in ("city", "shard", "planet"):
        label = charter[field].lower().replace("-", "").replace("_", "").replace(" ", "")
        require(not re.search(r"password|secret|privatekey|apikey|bearer|credential|accesstoken", label),
                "sensitive")
    costs = budget(city["buildings"])
    exact(policy, ANCHOR | PUBLIC | {"verified", "device", "floor", "hub"})
    require(all(hex32(policy[k]) for k in PUBLIC) and policy["operator"] != policy["connector"], "pins")
    require(type(policy["verified"]) is bool and type(policy["floor"]) is int and
            0 <= policy["floor"] < int(charter["revision"]), "revision")
    validate(policy["hub"], LOCK["shard"])
    require(policy["hub"] != charter["shard"] and all(charter[k] == policy[k] for k in ANCHOR), "anchor")
    require(charter["mode"] == "custom_sandbox" or policy["verified"], "mode")
    verify(charter, policy["operator"])
    require(digest(raw) == policy["manifest_sha256"], "manifest pin")
    require(type(policy["device"]) is str and re.fullmatch("[a-z0-9_-]{1,64}", policy["device"]), "device")
    entry = decode(registration)
    expected = dict(schema="SWKOTG/federation/1/registration", physics_hash=charter["physics_hash"],
                    rpc_digest=charter["rpc_digest"], city_digest=digest(canonical(charter)),
                    shard=charter["shard"], device=policy["device"], challenge=policy["challenge"])
    exact(entry, expected.keys() | {"signature"})
    require(all(entry[k] == v for k, v in expected.items()), "registration")
    verify(entry, policy["connector"])
    return dict(result="QUALIFIED_OFFLINE", manifest_sha256=digest(raw), city_digest=entry["city_digest"],
                revision=charter["revision"], costs=costs, live_admission=False)


class Connector:
    """One trusted directory session per object. No transport or canonical state import."""
    def __init__(self, policy_raw):
        self._policy = decode(policy_raw)
        self._used = False
        self.quarantine()

    def quarantine(self):
        self.active = None
        self.local = {}
        return "RETURN_TO_HUB"

    def enter(self, raw, registration, source, online, routed, consent):
        self.quarantine()
        require(not self._used, "consumed")
        p = self._policy
        proof = qualify(raw, p, registration)
        require(online is True and routed is True and consent is True and source == p["shard"], "route")
        self._used = True
        self.active = proof["manifest_sha256"]
        self.local = {"badge": 0}
        return proof

    def heartbeat(self, online, routed, current_pin):
        if not self.active or online is not True or routed is not True or current_pin != self.active:
            return self.quarantine()
        return "SANDBOX"

    def leave(self):
        return self.quarantine()
