"""Stand-in for the item store. Every read returns its own COPY of the row, as a database does: a change to a copy is
seen by others only after put()."""
import copy


class Store:
    def __init__(self):
        self.rows, self.logs, self.events = {}, [], []
        self.news = {}              # item -> "claim" | "result" | "exhausted": what arrived for it since the last pass
        self.commands, self.asked = [], []

    def execute(self, sql, args=()):
        class _R:
            def fetchone(_):
                return (len(self.events),)
        return _R()


def get(c, item):
    """The row of one item as it is now (a copy), or None."""
    return copy.deepcopy(c.rows.get(item))


def items(c, kind=None, stages=None, task=None, owner=None):
    """Copies of the rows, oldest stage first (since, item)."""
    rows = [r for r in c.rows.values() if (not kind or r["kind"] == kind) and (not task or r["task"] == task)
            and (not stages or r["stage"] in stages)]
    return copy.deepcopy(sorted(rows, key=lambda r: (r["since"], r["item"])))


def put(c, x, t):
    """Write the item as it is now (insert or replace)."""
    c.rows[x["item"]] = copy.deepcopy(x)


def log(c, item, stage, ev, t, outcome=None, rnd=None, it=None, step=None, model=None, effort=None, who=None, src="engine"):
    c.logs.append((item, stage, ev, outcome))


def counts(c):
    out = {}
    for r in c.rows.values():
        out[r["stage"]] = out.get(r["stage"], 0) + 1
    return out
