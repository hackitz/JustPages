# SDD ledger — plan: docs/superpowers/plans/2026-12-08-crash-recovery.md

Ruling: native execution, work on `main`, no worktree — same as the takeoff increments, and for
the same reason (a worktree inside a Nextcloud sync root recreates the sync races removed
2026-12-03). Kev runs every test and makes every commit.

Ruling (carried from the takeoff work, 2026-12-08): per-task commits are NOT handed over any
more. Three increments running, they queued up and were squashed at the end anyway. One commit
per increment, or per natural stopping point. The ledger carries the per-task detail.

---

## Task 1 — the pure decisions (done 2026-12-15, shipped inert in 1.0.19.0)

Landed early and out of order: the 1.0.19.0 licence-checkbox fix needed a green test suite, and
these tests were already sitting in `test_logic.py` from 2026-12-08. The functions write
nothing and nothing calls them, so shipping them inert costs nothing and leaves the suite
honest. Recovery's BEHAVIOUR still ships alone, which is what that rule is about.

Three cases beyond what the plan listed, each from asking what a bad day looks like:
- **A future format version is declined, not guessed.** A recovery is read at the exact moment
  someone is counting on it; handing them a half-understood one is worse than admitting we
  cannot read it.
- **A clock that went backwards** clamps to zero rather than reporting a negative age. Machines
  do this - a dead BIOS battery, a timezone change - and "your work is from the future" would
  make the whole dialog look untrustworthy.
- **An unknown time** reads "time unknown", because the JSON may be missing entirely if the
  crash landed between the two writes.

Decision: the metadata is plain readable JSON, not base64. The takeoff payload is base64 because
it lives inside a customer's PDF and must survive every PDF string-escaping rule. This one is our
own file in our own folder, and someone poking at %APPDATA% wondering what JustPages left there
deserves to be able to read the answer.

## Task 2 — a document copies itself (done 2026-12-15, verified)

`self.encrypted` is recorded INSIDE the existing `if self.doc.needs_pass:` branch, before
`authenticate()`. After authentication succeeds `needs_pass` reads False and the fact is gone -
there is no other moment to catch it.

`recoverable()` is the single gate, and `recovery_snapshot()` is the only producer of bytes, so
there is exactly one place a protected document can leak from. `drop_recovery()` deletes only the
two names derived from its own id and never enumerates the folder: another document, in another
window, may still be dirty and relying on its own copy.

`recovery_snapshot(measures=None)` takes the measurement count as an ARGUMENT rather than
calling `takeoff_rows()`. That walk costs ~0.16 s on a 120-page set, and a recovery write must
not do work on behalf of a dialog that may never be shown.

Verified by hand (`check_recovery.py`, untracked - it builds its own AES-256 PDF and cleans up):
a normal document's copy holds the SAME 5 measurements as the original; metadata round-trips;
`drop_recovery` removed its own two files and left a decoy file untouched; and a protected
document reported `encrypted`, `recoverable False`, `snapshot None`, with nothing written. The
folder ended empty.

NOT yet exercised: the atomic `.tmp` + `os.replace` write, the timer, the idle gate and the
worker thread. All Task 3.
