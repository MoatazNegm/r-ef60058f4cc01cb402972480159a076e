#!/usr/bin/env python3
"""A part dropped during a pass stays dropped. Run: python3 test/test_dropped.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import flowdb as F
from engine_base import OVERDUE
from flow_tick import Engine

RES = []
NOW = OVERDUE + 1000
PARTS = (("s-off", "offered"), ("s-cod", "coding"), ("s-rev", "review"))


def check(ok, text):
    RES.append(bool(ok))
    print("%s: %s" % ("PASS" if ok else "FAIL", text))


def row(item, kind, stage, since, wait=None, facts=None):
    return {"item": item, "kind": kind, "task": "t1", "stage": stage, "round": 1 if kind == "slice" else 0, "iter": 1,
            "step": 1, "model": None, "effort": None, "who": "primary", "since": since, "seen": 0, "wait": wait,
            "facts": dict(facts or {}), "owner": "primary", "tries": 0}


def after(c, name, news):
    """What must hold for every dropped part: after the pass of the restart and after late news in a later pass."""
    for item, stage in PARTS:
        x = F.get(c, item)
        check(x["stage"] == "dropped" and x["round"] == 1, "%s: part in %s stays dropped" % (name, stage))
    check(not [k for k in c.commands if k[:2] == ("task", "send")], "%s: nothing is sent for a dropped part" % name)
    c.news = dict(news)
    Engine(c, NOW + 100).tick()
    check(all(F.get(c, i)["stage"] == "dropped" for i, _ in PARTS) and not c.asked,
          "%s: a later result of a dropped part is not checked" % name)


# the restart comes from the main step loop: one part failed for good
c = F.Store()
F.put(c, row("t1", "task", "coding", 10), 0)
F.put(c, row("s-bad", "slice", "exhausted", 15), 0)
for n, (item, stage) in enumerate(PARTS):
    F.put(c, row(item, "slice", stage, 20 + n), 0)
c.news = {"s-off": "claim", "s-cod": "result"}
Engine(c, NOW).tick()
check(F.get(c, "t1")["iter"] == 2 and F.get(c, "t1")["stage"] == "new", "step loop: the task started again")
check(not c.asked, "step loop: a result that came with the restart is not checked")
after(c, "step loop", {"s-off": "result", "s-cod": "result", "s-rev": "result"})

# the restart comes from the overdue loop: the task and its parts all wait too long for an answer
c = F.Store()
old = {"asked_at": NOW - OVERDUE - 1}
F.put(c, row("t1", "task", "coding", 10, "model:x", old), 0)
for n, (item, stage) in enumerate(PARTS):
    F.put(c, row(item, "slice", stage, 20 + n, "model:x", old), 0)
Engine(c, NOW).tick()
check(F.get(c, "t1")["iter"] == 2 and F.get(c, "t1")["stage"] == "new", "overdue loop: the task started again")
after(c, "overdue loop", {"s-off": "result", "s-cod": "result", "s-rev": "result"})

# a part that waits too long while its task is not restarted still gets its new round
c = F.Store()
F.put(c, row("t1", "task", "coding", 10), 0)
F.put(c, row("s-off", "slice", "offered", 20, "model:x", {"asked_at": NOW - OVERDUE - 1}), 0)
Engine(c, NOW).tick()
x = F.get(c, "s-off")
check(x["stage"] == "offered" and x["round"] == 2 and ("task", "send", "--task-id", "s-off-r2") in c.commands,
      "an overdue part of a running task still gets a new round")

print("RESULT: %d pass, %d fail" % (sum(RES), len(RES) - sum(RES)))
sys.exit(0 if all(RES) else 1)
