#!/usr/bin/env python3
"""Behaviour that works today and must keep working. Run: python3 test/test_current.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import flowdb as F
from flow_tick import Engine

RES = []


def check(ok, text):
    RES.append(bool(ok))
    print("%s: %s" % ("PASS" if ok else "FAIL", text))


def row(item, kind, stage, since):
    return {"item": item, "kind": kind, "task": "t1", "stage": stage, "round": 1 if kind == "slice" else 0, "iter": 1,
            "step": 1, "model": None, "effort": None, "who": "primary", "since": since, "seen": 0, "wait": None,
            "facts": {}, "owner": "primary", "tries": 0}


c = F.Store()
for r in (row("t1", "task", "coding", 10), row("s-a", "slice", "offered", 20), row("s-b", "slice", "offered", 30)):
    F.put(c, r, 0)

c.news = {"s-a": "claim", "s-b": "claim"}
Engine(c, 100).tick()
check(F.get(c, "s-a")["stage"] == "coding" and F.get(c, "s-b")["stage"] == "coding", "a claim moves a part to coding")
c.news = {"s-b": "result"}
Engine(c, 200).tick()
check(F.get(c, "s-b")["stage"] == "review" and c.asked == ["s-b"], "a result is sent to its check")
c.news = {"s-a": "exhausted"}
Engine(c, 300).tick()
Engine(c, 400).tick()
check(F.get(c, "t1")["iter"] == 2 and F.get(c, "t1")["stage"] == "new" and F.get(c, "s-a")["stage"] == "exhausted",
      "a part that failed for good starts the task again")

print("RESULT: %d pass, %d fail" % (sum(RES), len(RES) - sum(RES)))
sys.exit(0 if all(RES) else 1)
