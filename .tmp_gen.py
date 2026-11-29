import sys
sys.path.insert(0, "tests")
import test_rules_deploy_gate as t
found = set()
for p in t.SCANNED:
    for s in t.caught(p.read_text(encoding="utf-8"), p.suffix.lower()):
        found.add((t.rel(p), s))
for path, s in sorted(found - t.ALLOWED):
    print("NEW", path, "|", s)
for path, s in sorted(t.ALLOWED - found):
    print("STALE", path, "|", s[:150])
