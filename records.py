"""Stand-in for the records module."""


class Bad(Exception):
    def __init__(self, code, detail=""):
        Exception.__init__(self, code, detail)
        self.code, self.detail = code, detail


def now():
    return 1000000


def sync_audit(c, d):
    pass


def due(c, t, d):
    return {"due": []}


def critical_of(c, tasks):
    return set()


def meta_set(c, key, value):
    pass
