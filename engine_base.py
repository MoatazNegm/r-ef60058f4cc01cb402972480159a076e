"""Stand-in for the rest of the engine class: the same method names and effects, much simplified."""
import flowdb as F

OPEN = ("offered", "coding", "review")                       # a part with a round that is open
FINISHED = ("merged", "not_needed", "split")
ENDED = FINISHED + ("exhausted", "dropped")                  # a part whose rounds are over: late news is no order
OVERDUE = 6 * 3600
TIMED_OUT = 124


class Base:
    def __init__(self, store, t, do=True):
        self.c, self.t, self.d, self.do = store, t, "", do
        self.seat, self.rest = "primary", set()
        self.done, self.needs, self.moves = [], [], 0

    # steps of the pass that do not matter here
    def appeals(self): pass
    def adopt_tasks(self): pass
    def bug_tasks(self): pass
    def carry_descs(self): pass
    def adopt_jobs(self): pass
    def recover_sends(self): pass
    def close_stale_rounds(self): pass
    def auto_commit(self, x): pass
    def drop_bug_groups(self, task, why, keep=()): pass

    def holds(self, x):
        return True

    def late_offer(self, x):
        return None

    def save(self, x):
        if self.do:
            F.put(self.c, x, self.t)

    def event(self, kind, cd=None, note=None, s=None):
        self.c.events.append((kind, cd, note))

    def cmd(self, x, *args, ok=(0,), unknown=None, later=None):
        self.c.commands.append(tuple(str(a) for a in args))
        return 0, ""

    def need(self, x, code, why):
        x["wait"] = "model:" + code
        self.needs.append({"item": x["item"], "code": code})

    def move(self, x, stage, outcome=None, who=None, **kw):
        if not self.do:
            return
        self.moves += 1
        x.update(kw)
        x["stage"], x["since"], x["wait"], x["tries"] = stage, self.t, None, 0
        x["facts"].pop("ask", None)
        x["facts"].pop("asked_at", None)
        F.log(self.c, x["item"], stage, "start", self.t)
        self.save(x)

    def overdue(self, x):
        """A question that nobody answered for too long: a task is started again another way; a part gets a new round."""
        asked = x["facts"].get("asked_at")
        if not asked or self.t - asked < OVERDUE:
            return
        if x["kind"] == "task":
            return self.again(x, "approach", "nobody answered")
        x["round"] += 1
        self.cmd(x, "task", "send", "--task-id", "%s-r%d" % (x["item"], x["round"]))
        self.move(x, "offered", "again")

    def step_task(self, x, due):
        if x["stage"] == "coding":
            parts = [s for s in F.items(self.c, kind="slice", task=x["item"]) if s["iter"] == x["iter"]]
            if any(s["stage"] == "exhausted" for s in parts):
                return self.again(x, "slicer", "a slice failed on every client")
        return self.save(x)

    def step_slice(self, x, due):
        """Takes what arrived for the part and saves the item it was given."""
        news = self.c.news.pop(x["item"], None)
        if x["stage"] in ENDED:
            return self.save(x)
        if news == "claim":
            return self.move(x, "coding", "claimed")
        if news == "result":
            self.c.asked.append(x["item"])                      # a check of the result is asked for
            return self.move(x, "review", "result")
        if news == "exhausted":
            return self.move(x, "exhausted", "exhausted")
        return self.save(x)
