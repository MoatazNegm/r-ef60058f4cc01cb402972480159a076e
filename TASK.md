# Task: a dropped part must stay dropped

`flow_tick.py` holds two methods of an engine class: `tick` (one pass over all work items) and `again` (a task starts
again from the beginning: its open parts are dropped). The other files are stand-ins for the rest of the program.

## Fault
When a task starts again during a pass, another open part of that task whose stage began after the task's is dropped by
`again`, and then, later in the SAME pass, it is handled from the copy that was read before the drop and saved again.
The item is back in its old stage (`offered`, `coding` or `review`) while the records say it was dropped; its later
result is then checked and used as if the part were still wanted.

The same can happen in both loops of `tick` that handle items one by one and in which `again` can run: the loop over
items that wait for an answer too long (`overdue`) and the main step loop.

## Required
- A part dropped during a pass stays dropped: its item stays in stage `dropped`, nothing more is sent for it, and its
  later result is not checked. Every item must be handled as it is NOW (read it again before its step), not as it was
  when the pass began.
- Everything else behaves as today (`test/test_current.py` keeps passing; the order of the items in a pass stays).

## Rules
- Change only lines between the `# >>> region` and `# <<< region` markers of `flow_tick.py`; keep the markers.
- The store may be used only through `F.get`, `F.items`, `F.put`, `F.log`, `F.counts` as given in `flowdb.py`.
- Add a test of your own under `test/` that shows the fault on the unchanged code and passes after your change.

## Success
`python3 test/test_current.py` passes, your new test passes, and a dropped part stays dropped in all three stages
(`offered`, `coding`, `review`) and also when the restart comes from the `overdue` loop.
