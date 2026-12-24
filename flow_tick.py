"""The pass over the work items (an extract). Change only the lines between the region markers."""
import re
import subprocess

from engine_base import Base, OPEN, TIMED_OUT
import flowdb as F
import records as R


class Engine(Base):
    # >>> region tick
    def tick(self):
        R.sync_audit(self.c, self.d)
        top = (self.c.execute("SELECT MAX(id) FROM events").fetchone()[0] or 0) if self.do else 0
        if self.do:
            self.appeals()
        self.adopt_tasks()
        self.bug_tasks()                                 # non-critical bug groups become tasks (after the
        self.adopt_tasks()                               # new tasks are known: a small group waits for them)
        self.carry_descs()
        self.adopt_jobs()
        self.recover_sends()
        self.close_stale_rounds()
        for x in F.items(self.c):                        # the commit by script where it can
            if self.do and x["kind"] == "task" and x["stage"] == "committing" and x.get("wait") in ("model:commit", "push") \
                    and self.holds(x):
                try:
                    self.auto_commit(x)
                except (R.Bad, OSError, subprocess.SubprocessError) as b_:
                    if isinstance(b_, subprocess.TimeoutExpired):    # git reached its limit: the model commits it
                        b_ = "git timed out after %d s: the commit by script was given up" % b_.timeout
                        x["tries"], x["facts"]["last_error"] = (x.get("tries") or 0) + 1, b_
                        self.save(x)
                    self.event("auto_commit_failed", cd=x["item"], note=str(b_)[:150])
        for x in F.items(self.c):                        # nothing waits for the model for ever
            x = F.get(self.c, x["item"])                 # as it is now: a restart before it may have dropped it
            if x and (x.get("wait") or "").startswith("model:") and self.holds(x):
                try:
                    self.overdue(x)
                except R.Bad as b:
                    self.need(x, "refused", "%s %s" % (b.code, b.detail))
                    self.save(x)
        due = R.due(self.c, self.t, self.d)["due"]
        for _ in range(8):                               # as far as each item can go in this round
            moved = self.moves
            # finished work first: an offer (a task in new) can take minutes, so they go last, the critical
            # tasks before the others; else the oldest first
            its = F.items(self.c)
            new = {y["item"] for y in its if y["kind"] == "task" and y["stage"] == "new"}
            crit = R.critical_of(self.c, new)
            for x in sorted(its, key=lambda y: (y["item"] in new) + (y["item"] in new - crit)):
                x = F.get(self.c, x["item"])             # as it is now: a step before it may have dropped it
                if not x or x["item"] in self.rest or not self.holds(x):
                    continue
                if (x.get("wait") or "").startswith("model:") and x["stage"] not in OPEN and \
                        x["wait"] not in ("model:helper_unstarted", "model:no_description") and not self.late_offer(x):
                    continue                             # it waits for the model's verdict; not a helper that
                    # may have finished since, nor a description that may have come
                try:
                    getattr(self, "step_" + x["kind"])(x, due)
                except R.Bad as b:
                    self.need(x, "refused", "%s %s" % (b.code, b.detail))
                    self.save(x)
            if self.moves == moved or not self.do:
                break
            due = R.due(self.c, R.now(), self.d)["due"]
        if self.do and top:                              # the news it read is no reason to wake the model
            R.meta_set(self.c, "flow_news_seen", str(top))
        return {"ok": True, "did": self.done, "needs_model": self.needs, "stages": F.counts(self.c)}
    # <<< region tick

    # >>> region again
    def again(self, x, cause, why):
        """The task starts again from slicing: a new iteration; the step that caused it is one ladder step up."""
        F.log(self.c, x["item"], cause if cause != "slicer" else "slicer", "finish", self.t, outcome="fail_" + re.sub(
            r"[^a-z0-9]+", "_", why.lower())[:40], it=x["iter"], who=self.seat)
        for s in F.items(self.c, kind="slice", task=x["item"]):
            if s["iter"] == x["iter"] and s["stage"] not in ("merged", "not_needed", "exhausted", "dropped", "split"):
                if (s["stage"] in OPEN or s["stage"] == "splitting") and s["round"]:
                    self.cmd(s, "task", "withdraw", "--task-id", "%s-r%d" % (s["item"], s["round"]), ok=(0, 1, 2))
                self.cmd(s, "records", "state", "--slice", s["item"], "--state", "dropped", "--why", "task_again")
                self.move(s, "dropped", "task_again")
        # every group that waits is of code that is dropped now: the faults left, and the groups of a full validation that
        # passed before main moved. The new iteration's rounds and full validation make their own.
        self.drop_bug_groups(x["item"], "its slices are done again")
        x["iter"] += 1
        for k in ("job", "package", "put_known"):
            x["facts"].pop(k, None)
        self.event("task_again", cd=x["item"], note=why[:200])
        self.move(x, "new", "again_" + cause)
    # <<< region again
