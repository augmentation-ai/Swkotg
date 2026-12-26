import copy
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "sdk"))
import realm as r

CITY = ROOT / "examples/starter-realm-city"
FIX = ROOT / "tests/fixtures"
P = (FIX / "policy.json").read_bytes()
REG = (FIX / "registration.json").read_bytes()
RAW = (CITY / r.ENTRY).read_bytes()
POLICY = r.decode(P)
DATA = r.decode(RAW)
CHARTER = DATA["charter"]


def lots(n, levels, tone):
    return [dict(x=x,z=z,levels=levels,tone=tone) for x in range(1,6) for z in range(1,6)][:n]


def flip(s):
    return ("1" if s[0] == "0" else "0") + s[1:]


class Gate(unittest.TestCase):
    def refusal(self, reason, raw=RAW, policy=POLICY, reg=REG):
        with self.assertRaisesRegex(r.Rejected, "^" + reason + "$"):
            r.qualify(raw, policy, reg)

    def test_signed_vector(self):
        verdict = r.qualify(RAW, POLICY, REG)
        self.assertIs(verdict["live_admission"], False)
        self.assertEqual(verdict["costs"], dict(draw_calls=119, triangles=1548, entities=18, texture_bytes=0))
        self.assertEqual(verdict["manifest_sha256"], r.digest(RAW))
        self.assertEqual(verdict["city_digest"], r.decode(REG)["city_digest"])

    def test_wire_locks(self):
        for k in ("physics_hash", "rpc_digest"):
            altered = dict(CHARTER, **{k: flip(CHARTER[k])})
            self.refusal("constant", r.canonical(dict(DATA, charter=altered)))
        for k in ("combat", "inventory", "mint_credits", "script", "asset", "texture_bytes"):
            self.refusal("fields", r.canonical(dict(DATA, **{k:1})))

    def test_untrusted_fields(self):
        for k,v in [("city","../district"),("custom_pvp","yes"),("x","01"),("z","-0"),
                    ("revision","2147483648"),("custom_xp","101"),("endless_jetpack",1),
                    ("shard","A"),("planet","."),("x","100001")]:
            with self.subTest(k=k), self.assertRaises(r.Rejected):
                r.validate(dict(DATA, charter=dict(CHARTER, **{k:v})))
        r.validate(dict(DATA, charter=dict(CHARTER,revision="2147483647",x="-100000",custom_xp="100")))
        self.refusal("constant", r.canonical(dict(DATA, version=True)))
        self.refusal("integer", r.canonical(dict(DATA, buildings=lots(1,True,0))))
        self.refusal("array",r.canonical(dict(DATA,buildings=[])))

    def test_policy_not_from_manifest(self):
        self.refusal("pins",policy=dict(POLICY,connector=POLICY["operator"]))
        self.refusal("anchor",policy=dict(POLICY,hub=CHARTER["shard"]))
        self.refusal("anchor",policy=dict(POLICY,z="10"))
        self.refusal("mode",r.canonical(dict(DATA,charter=dict(CHARTER,mode="verified_ruleset"))))
        self.refusal("revision",policy=dict(POLICY,floor=1))
        self.refusal("revision",policy=dict(POLICY,floor=False))
        self.refusal("manifest pin",r.canonical(dict(DATA,buildings=lots(3,3,1))))
        self.refusal("manifest pin",policy=dict(POLICY,manifest_sha256=flip(r.digest(RAW))))

    def test_signatures(self):
        self.refusal("signature", r.canonical(dict(DATA,charter=dict(CHARTER,signature=flip(CHARTER["signature"])))))
        self.refusal("signature", r.canonical(dict(DATA,charter=dict(CHARTER,custom_xp="2"))))
        self.refusal("signature", policy=dict(POLICY,operator=flip(POLICY["operator"])))
        self.refusal("signature", reg=r.canonical(dict(r.decode(REG),signature=flip(r.decode(REG)["signature"]))))
        self.refusal("signature", policy=dict(POLICY,connector=flip(POLICY["connector"])))

    def test_directory(self):
        for k in ("city_digest","physics_hash","rpc_digest","schema","challenge","shard","device"):
            reg=r.decode(REG)
            reg[k]=flip(reg[k])
            self.refusal("registration",reg=r.canonical(reg))
        self.refusal("fields",reg=r.canonical(dict(r.decode(REG),active=True)))

    def test_bytes(self):
        for b in (RAW+b"\n", RAW.replace(b'"version":1',b'"version":1,"version":1'), b'{"a": 1}', b'[]'):
            self.refusal("canonical",b)
        self.refusal("encoding", b'{"a":"'+bytes([200])+b'"}')
        self.refusal("canonical",reg=REG+b" ")

    def test_budgets(self):
        for reason,buildings in [("draw_calls",lots(18,12,1)),("triangles",lots(24,1,2)),
              ("entities",lots(25,1,0)),("lot",[dict(x=0,z=1,levels=1,tone=0)]),
              ("lot",lots(1,1,0)+lots(1,2,0)),("duplicates",lots(1,1,1)*2)]:
            with self.subTest(reason=reason):
                self.refusal(reason,r.canonical(dict(DATA,buildings=buildings)))

    def test_text_safety(self):
        with self.assertRaisesRegex(r.Rejected, "sensitive"):
            r.qualify(r.canonical(dict(DATA,charter=dict(CHARTER,city="pass"+"word demo"))), POLICY, REG)

    def test_quarantine(self):
        args=[RAW,REG,CHARTER["shard"],True,True,True]
        for i,v in [(2,"foreign"),(3,False),(4,False),(5,False),(5,1)]:
            bad=args.copy()
            bad[i]=v
            session=r.Connector(P)
            with self.assertRaises(r.Rejected):
                session.enter(*bad)
            self.assertIsNone(session.active)
        pin=r.digest(RAW)
        for online,routed,manifest in [(False,True,pin),(True,False,pin),(True,True,flip(pin))]:
            s=r.Connector(P)
            s.enter(*args)
            self.assertEqual(s.heartbeat(True,True,pin),"SANDBOX")
            s.local["badge"]=3
            self.assertEqual(s.heartbeat(online,routed,manifest),"RETURN_TO_HUB")
            self.assertEqual(s.local,{})
            with self.assertRaises(r.Rejected):
                s.enter(*args)
            self.assertIsNone(s.active)
            self.assertEqual(s.leave(),"RETURN_TO_HUB")


class Intake(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.d=self.root/"city"
        self.d.mkdir()
        self.f=self.d/r.ENTRY
        self.f.write_bytes(RAW)
        self.cmd=[sys.executable,"-IB",str(ROOT/"tools/shard-qualify.py"),str(self.d),
                  "--policy",str(FIX/"policy.json"),"--registration",str(FIX/"registration.json")]

    def check(self, ok=False):
        result=subprocess.run(self.cmd,capture_output=True,timeout=4)
        self.assertEqual(result.returncode,0 if ok else 65)
        self.assertEqual(json.loads(result.stdout)["result"], "QUALIFIED_OFFLINE" if ok else "QUARANTINE")
        self.assertFalse(result.stderr)

    def test_cli(self):
        self.check(True)
        self.f.chmod(0o755)
        self.check()
        self.f.chmod(0o600)
        for data in [b"{}",b"a"*16385,b"["*1400,b"\x7fELF",b"data",b""]:
            self.f.write_bytes(data)
            self.check()

    def test_extra_payloads(self):
        for name in ("terrain.tre","CODE.TRE","city.gd","payload.so","art.png","hidden.txt","unlisted"):
            f=self.d/name
            f.write_bytes(b"synthetic fixture")
            self.check()
            f.unlink()
        (self.d/"sub").mkdir()
        self.check()

    def test_paths(self):
        outside=self.root/"other"
        outside.write_bytes(RAW)
        self.f.unlink()
        self.f.symlink_to(outside)
        self.check()
        self.f.unlink()
        os.link(outside,self.f)
        self.check()
        self.f.unlink()
        os.mkfifo(self.f)
        self.check()
        self.f.unlink()
        self.f.write_bytes(RAW)
        self.cmd[3]=str(self.d/".."/"city")
        self.check()
        link=self.root/"link"
        link.symlink_to(self.d)
        self.cmd[3]=str(link)
        self.check()
        self.cmd[3]=str(self.d)
        special=self.root/"pipe"
        os.mkfifo(special)
        self.cmd[5]=str(special)
        self.check()


if __name__ == "__main__":
    unittest.main()
