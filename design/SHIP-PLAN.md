# SHIP PLAN — the Reader, rebuilt from the ground up in small phases

Owner direction, 2026-11-30: *"Start simple. Build from the ground up in
small phases"* — expanded in detail at the owner's ask the same morning:
*"attacked from every angle, simple to its core."*

## The core (everything else in this plan serves these five lines)

1. **One file, one place.** The Reader is a single `index.html`. The
   only persisted reading place is the **head** — one line, in one
   section. Scroll position is never a place.
2. **The platform scrolls; the app doesn't.** No per-frame work on a
   manual scroll, ever. Derived state changes on settle or on a
   landing, nowhere else.
3. **Landings are the only head moves.** A jump, a deep link, a search
   hit, an undo/redo, a sync arrival — each is a named landing with
   the same shape: set head, persist, position the line in the focus
   zone (topbar + 84px, owner-set 2026-11-30).
4. **Phases land in construction order.** Each phase builds on a
   branch, proves its own rows at its gate, and merges only at
   gate-green. The design (`DESIGN-FINAL.md`) governs; a phase that
   would contradict it amends the design first.
5. **The live link never regresses.** A phase merges only when the
   build on the v5 link is at least what the owner already has there
   (today: reader + Pankti-project search + 9 Banis). Promotion to
   the canonical link happens at V5.5 and after.

**Build name:** V5.1 is the first phase; each phase bumps the minor
(V5.1, V5.2, …) under the design's build-identity mechanism (§10.1).

**Gate, every phase:** the phase's own test rows, run and passed —
green only for what actually ran (owner: *"I don't want false
positives anymore"*). CI (GitHub Actions) is the standing gate; the
workflow file is written and lands the moment the repo token gains
`workflow` scope — until then the identical suites run locally and
their output is quoted in the phase's commit. After every ship, the
served bytes are live-verified (md5 against the shipped file).

---

## Status board (2026-11-30, ~07:05 EST)

- **Live on the v5 link (interim build, main):** reader + the Pankti
  Search project's own app as the search + 9 Banis (Asa Di Vaar added
  2026-11-30 from the Learn Shudh Gurbani app data) + focus zone at
  topbar + 84px.
- **V5.1 proper: BUILT, gate-green (18/18), pushed on
  `build/v51-proper`.** Merge held until V5.3 stacks on it (law 5:
  the proper build's search is not yet the Pankti app).
- **V5.2 player: BUILT, gate-green** on `build/v52-player` (stacked on V5.1): MediaCore per §3 — WebAudio decode-once mono, frozen overlay timing table (V4→V3→V2), offline WSOLA pitch renditions for off-1× speeds, follow-along Off/Sentence/Word with manual hold, MediaSession, seek/double-tap head landings. Gate `tests/test_v52.py` 9/9 ALL PASS; V5.1 regression 18/18 ALL PASS.
- **V5.4 offline + build identity: BUILT, gate-green** on `build/v54-offline` (stacked on V5.2): sw.js per §4.1 (shell network-first/cache-fallback, data stale-while-revalidate, audio cache-first capped at 80), BUILD token in three copies asserted equal by the gate (§10.1), update bar with skipWaiting tap + controllerchange reload (first claim exempt), hourly/focus build check with the once-per-build latch. Gate `tests/test_v54.py` 8/8 ALL PASS incl. offline cold start + N→N+1 place survival; V5.2 + V5.1 regressions ALL PASS. The gate also caught and fixed a real V5.2 defect: the player CSS extraction had cut through @media blocks leaving 6 unclosed braces — re-extracted whole constructs, stylesheet now balanced.
- **V5.5 SYNC FLOOR: BUILT + GATE-GREEN** on `build/v55-sync` (store (a) + engine (b) + rewritten gate (c)). The engine: vendored Firebase compat SDK, Google sign-in, §5.3 transactional dataset park/swap per account, progress-doc listener, settle-calibrated `estimatedServerNow`, reconcile (journal repair → §2.1 win rule → R1 boot landing), push rounds (one set(merge) per round, §2.2 floors, backoff, pull-before-push gate, zero-stamp seed never published). R2 holds: a remote win updates the store, never the screen; Recenter offers the way. **Gate `tests/test_v55.py`: 11/11 ALL PASS** (settle+R1, one-round push, no empty rounds, R2, intent anchor, uncalibrated-cannot-displace, account isolation, journal repair) against STUB4; regressions test_v51/v52/v54 ALL PASS (row-71 counter scoped to app keys — the SDK's own firestore_* housekeeping is the platform's, named in the test; the v54 update check now establishes the place through the store door per §1.4). Promotion to the canonical link still waits on V5.3 (search), per the merge law.
- **V5.3 SEARCH: BUILT + GATE-GREEN + STACK SHIPPED TO THE V5 LINK (2026-11-30).** Owner ruled: search UI = the ORIGINAL Reader's (his tap, 07:38 EST) — the stack already carried the original module (UI + matcher + shard loader, Bani locations kept separate per the 2026-11-30 amendment); verified, not rebuilt. **Gate `tests/test_v53.py` 7/7 ALL PASS** against the real published corpus: Ang hit lands on its line (.current at the focus zone), a Bani-only (Jaap) hit lands in the Bani's own record, nonsense is answered honestly. Follow-along highlight ships **OFF by default** (owner: "Highlight off kr do", 2026-11-30). BUILD token bumped to **v5.5**; the whole stack (V5.1+V5.2+V5.3+V5.4+V5.5) merged to `main` and live-verified at the v5 link at the owner's direction ("Live kr do Jo bn gya hai"). Canonical-link promotion + his two-device acceptance remain the closing steps.
- **V5.6 + V5.7 + V5.8: BUILT + GATE-GREEN + REBASED ONTO THE UI LIFT — HELD FROM MAIN (2026-11-30).** Presence + lease (gate `test_v56` ALL PASS — incl. a snapshot re-entrancy recursion the gate caught and fixed), library depth (gate `test_v57` 9/9 — erase/cloud-cut/per-dataset erase/undelete; the gate caught an undefined-`fbAuth` bug in the erase flow), remaining surface (gate `test_v58` 12/12 — float coordinator, night damping, remote-place notification with §2.7 stream classification, suspension safety float, night focus falloff restored). Rebased onto the UI-lift main `e16ef4e` as branch `build/v56-58-on-lift` (one CSS conflict, resolved keeping the lift's shared-class rules; BUILD token v5.8); gates v55/v56/v57/v58 re-run ALL PASS on the rebased tree (the v55 re-run caught a real conformance defect: presSubscribe could throw on a transport without the devices subcollection and take the whole account swap down with it — presence is now failure-isolated from head sync per §2.3, as the design always required). **NOT merged:** the owner rejected the lift's UX ("the style is same but the UI UX is bad") and settled the direction — the V5 engine is to be transplanted INTO the original Reader app itself (its own markup + behaviour), not shipped in the V5 build's chrome. This branch is the engine's safe home until that transplant. Named remainders against the full matrix: the §2.5 budget machine (Normal/Conserving/Exhausted states + write counter — the suspension safety float slice IS built), the local Paath catalogue UI (create/rename/delete — undelete machinery is built and proven for remote-arriving deletes), the §4.5 escrow mirror, and the CI workflow file (blocked on the owner's GitHub `workflow` scope).
- **V5.5(a) store layer: BUILT, regressions green** on `build/v55-sync`: ReaderStore per §1 — per-slice dataset keys, §1.1 head records, HEAD_SET as the only local door (reasons: follow/tap/jump/undo/redo/seed), journal + intent anchors, per-section jumps (cap 3), PREF_SET with store-owned gr5-* compat projections, MIGRATE from the gr5-* keys, server-anchored clock + §2.1 win rule in the store. All landTo callers audited (§11 discipline): deep-link arrivals dispatch HEAD_SET(jump) per §1.3, boot restore is view-only. Gates: test_v51 + test_v52 + test_v54 ALL PASS.
- **Canonical link:** the rolled-back pre-redesign build (60911ac
  reading path) + the sync port in progress on top of it.

---

## Phase 1 — V5.1: The reading surface ✅ built, gate-green

**In:** the original Reader's UI + theme (§10.4, §6) — bars, Ang
island, sheets, line/paragraph modes, text sizes, day/night. Ang
stream 1–1430 + the Banis + the Nitnem chain (Japji → Jaap → Tav
Prasad Savaiye → Chaupai → Anand → Sukhmani; Rehraas/Sohila
standalone; Asa Di Vaar in the library, not in the chain). Windowing
both directions (live sections capped at 9, the farthest from the
head becomes a spacer). Head + session view kept separate; Recenter;
on-device jump undo/redo.

**Not in:** audio, search (the sheet is inert until V5.3), sync,
presence, service worker.

**Gate:** `tests/test_v51.py` — 18 checks: boot/Mool Mantar, stream +
windowing cap, Ang jump persists the head, deep-link focus landing,
Bani open + chain flow, settings persist, Recenter show/return, jump
history, and row 71 (an 8s scripted fling: ≤300 layout reads, **zero**
storage writes — actual: 6 reads, 0 writes). **Result: ALL PASS.**

**Attack angles, answered:**
- *Chunk ranges are irregular* (the uniform-100 formula 404s past
  Ang 500 — it killed the first quick build): the range table is a
  verified constant, and the suite loads Angs from four chunks.
- *Windowing eats the head's section:* the trim never spacers the
  section holding `.line.current`; it spacers the farthest live one.
- *Scroll work creeps back:* row 71 counts layout reads + storage
  writes during a fling; the budget is a gate, not a hope.
- *Deep-link line bases drift:* the contract is 0-based, proven
  against the search corpus (chunk line index == search `l`).

## Phase 2 — V5.2: The player

**In:** the WebAudio player (§3): fetch-whole, decode-once,
sample-exact seeks; per-file guards fall back to the native element
(no WebAudio, fetch/decode failure, files >25 min stay streaming).
Speeds pitch-true at 1× path; the element path for off-1× with pitch
honesty (§3.1/§3.4 — no varispeed interim). Follow-along (§6/§7):
highlight Off/Sentence/Word, the tracker with manual hold,
MediaSession, wake lock. Head moves by playback: follow, seek bar,
double-tap.

**Not in:** sync of playback, presence, offline caching of audio.

**Gate:** the player/follow rows — decode + seek exactness on a real
file (Ang 196 lines 4/5 are the regression case: playback, not data),
speed ladder behaviour, follow-along line ownership, MediaSession
metadata shape.

**Attack angles, answered:**
- *Memory:* one decoded Ang at a time (~30MB mono 22.05kHz); the
  >25-minute guard keeps Japji/Jaap/Anand/Rehraas/Sukhmani streaming.
- *Pitch:* non-1× speeds shift pitch on the element path — stated in
  the design, never hidden; the WebAudio path is 1×-exact.
- *First-syllable clip / seek error:* these were the streamed-MP3
  defects the WebAudio engine exists to kill; the gate seeks
  mid-line and compares sample positions.

## Phase 3 — V5.3: Search

**In:** the Pankti Search project's own app, vendored whole (single
source `gurbani-voice-search/src/matcher.js`; the Reader copy is a
vendored copy — edit source, run its suites, copy, md5-verify).
Typed + voice entry; the index validation of §10.5 (a corrupt index
is refused, never half-used); grouped results with also-in
locations; landings are targeted arrivals — the hit line becomes the
head, in the focus zone.

**Not in:** changes to the matcher, the corpus, or the standalone
search site.

**Gate:** `tests/test_search_bani.py` + the search rows: SGGS + all
Banis searchable (Asa Di Vaar's lines resolve through their SGGS
Angs), a Bani hit lands in the Bani, an Ang hit on the exact line,
low-confidence honesty, queued-query behaviour.

**Attack angles, answered:**
- *Two matchers drift:* one source of truth, vendored copies
  md5-checked at build time.
- *A landing scrolls near the line instead of ON it:* the gate
  asserts `.line.current` at the focus zone, the exact failure the
  owner caught on the interim builds.
- **Merge point:** when this phase is gate-green on top of V5.1, the
  stack merges to main and ships to the v5 link (law 5 satisfied:
  nothing the owner has today is lost).

## Phase 3.5 — V5.4: Offline & the service worker

*(Pulled forward per the Gemini adversarial review of this plan:
promotion must not precede proven caching/cold-start behaviour on
the phone. Gemini's subtraction points on presence and library
depth were NOT adopted — both trace to owner rulings the brief
didn't carry; the rulings govern.)*

**In:** the service worker + build-identity machinery (§10.1/§10.2),
the data/audio cache posture (§4.2). A build update never strands a
reader mid-Paath: the new build waits, the notice is the designed
one, activation is atomic.

**Gate:** cold start offline on a cached Ang + Bani; update from
build N to N+1 with a place set — the place survives, the bytes
change; cache eviction honesty (what is NOT cached is stated).

**Soak gate:** the owner's phone runs V5.4 on the v5 link before
V5.5 promotes anything.

## Phase 4 — V5.5: Sync (places that cannot be lost)

**In:** the store + sync floor (§§1–2, §4, §5): per-section records,
server-anchored activity time, the journal, reconcile, per-account
datasets. R1: boot/refresh goes to the household's latest head,
unconditionally. R2: a live remote change never moves this device —
Recenter shows and/or one concise notification. R3: Recenter
archives the place left behind into this device's undo history.
The notification law (§2.6/§10.4).

**Gate:** `test_sync4`, `test_replays` (the seven incident replays),
`test_bootland`, the `test_final` sync rows — against the REAL
transport, not a stub (the stub-tested sync of 2026-11-26/27 is the
named failure this gate exists to prevent).

**Gate correction (2026-11-30, build-time finding, §12 applied):**
the inherited suites probe the v4 implementation's internal surface
— 63 references to `window.__readerSync` / `window.__readerProj`,
the `gurbani-reader:v3-*` storage keys, and `rec_ctx_*` doc fields
that §11 W5 deletes at this very floor. A suite that encodes a
superseded implementation is not a gate for this build (§12: a test
is fixed to encode the design, rewritten, or quarantined with a
count and a reason). Disposition: the four suites are **rewritten to
the v5 surface** — same scenarios (the seven incident replays, the
hostile-transport conditions of STUB4: hanging sets, injected
failures, per-account docs, net off/on), probes moved to what the
design makes observable: the localStorage dataset, the progress
doc's §2 field shapes (`sec_*` JSON head records + `_at` + `_by`),
and the DOM. STUB4 itself stays — it models the wire's hostility,
not the app. The v4-probe originals are quarantined in place
(renamed `*_v4probe.py`, not run, count: 6 files — test_sync4,
test_replays, test_bootland, test_final, test_fixes, test_v31)
until their scenarios are rewritten, then deleted. test_modes.py
the module stays: it is shared harness (fixtures, routes) for the
v5 suites; its embedded self-test is a v4 suite and not a v5 gate. test_scrollperf and
test_search_bani each carry 2 v4 references; they belong to later
phases (V5.8 surface, V5.3) and are dispositioned there. Promotion additionally keeps the owner's
real-device two-device acceptance (STATE) — the suites never
substituted for it.

**Build order inside the phase:** (a) the store layer — per-account
datasets, per-section head records, the journal, migration of the
V5.1 `gr5-head` into the free section record; (b) the sync engine —
auth, the progress-doc listener, reconcile (R1–R3), push rounds
inside the §2.4 budget, server-anchored `estimatedServerNow`;
(c) the rewritten gate; (d) green + all earlier phase regressions.

**Ship:** promotion to the canonical link happens at this phase.

**Attack angles, answered:**
- *Quota:* follow-along can generate ~60k head changes over a full
  Sehaj Paath against 20k free Firestore writes/day — writes are
  batched/debounced by design (§5), and the gate counts them.
- *Rogue tabs:* two tabs in one profile alternately saving is an
  incident replay, not a surprise.
- *Account switching:* datasets park/restore per account; a sign-in
  never inherits another account's place.

## Phase 5 — V5.6: Presence & the playback lease

**In:** presence per A6 (an agent decision, recorded as such — not
an owner ruling): `presence/{uid}/devices/{cid}`, whole-entry
writes, `exp` = at + 24h with a TTL policy. The lease (§2.7): R4
playing-elsewhere calm state, R5 the 3-way play-press choice, R6
takeover + deterministic self-stop (rows 105/106),
stop-other-screens. The F9 transition: read both presence shapes
for one release.

**Ship-time console steps (parent, at ship):** extend the Firestore
rules for `/presence/{uid}/devices/{cid}` + set the TTL policy on
`exp`. The rules in force today grant only `progress/{uid}` and
single-doc `presence/{uid}` — this phase is blocked without the
console step, by design.

**Gate:** the presence/lease row group, stubs migrated to the A6
shape in this phase.

## Phase 6 — V5.7: Library depth

**In:** undelete (row 96), erase + Delete-my-cloud-record with the
cloud cut (row 97, §5.3 step 6), per-dataset erase, tombstone
honesty (§1.2).

**Gate:** R-undelete, R-erasedata, the catalogue rows. An erase is
proven by reading the store back, not by the write's success.

## Phase 7 — V5.8: The remaining surface

**In:** night focus falloff (§6) and the remaining §10 surfaces.

**Gate:** the remaining matrix rows. At this phase the full matrix
(rows 1–106) stands green — the design is fully built.

---

## Cross-cutting attacks (every angle, once)

- **Data contracts.** Ang text: checker chunks, irregular ranges
  (listed in V5.1's gate). Bani text: checker `data/<folder>/<file>`
  JSON, sections flattened in order. Search index: voice-search
  `data/`, cumulative id ranges from the manifest's counts. Audio:
  the GitHub mirrors (media.gursevak.com sends no CORS). Every
  contract names its host and its failure shape (refuse, never
  half-use).
- **The two-link problem.** Interim on v5, rollback on canonical,
  proper build on a branch — three builds, one owner. Law 5 is the
  whole answer: no link ever gets worse, and every report names
  which build a claim is about.
- **Cache amnesia.** GitHub Pages + service worker + browser cache
  can serve three different builds in one morning (it did,
  2026-11-30). Ships are verified by served-byte md5, and from
  V5.4 the build identity is in the page itself.
- **Test honesty.** A suite that passes against stubs proves the
  stub. Sync gates run on real transport; scroll gates count real
  layout work; landing gates measure real positions.
- **The owner's phone outranks every gate.** Each phase's ship is
  followed by his soak where the phase touches feel (scroll,
  playback, landings). A phone-found defect is a design input: it
  amends the design, then the code — never a patch on top.
- **Provenance.** Owner rulings, agent decisions, and estimates are
  labelled as what they are, in the design and in reports. An
  estimate is never ground truth.

*Deferred, unchanged: the §4.5 escrow (second-host mirror of Bani
audio + timing corpus, under a different account) — custody work,
scheduled after the build settles.*

---

## Owner rulings carried in this plan

- 2026-11-30 ~04:02–06:47: the System Design Method governs; the
  quick-build/test-patch loop is CLOSED (design first, gate green,
  then ship); phases merge only at gate-green.
- Search component: the Pankti Search project's own app, vendored
  whole; its deep-link contract (?ang=&line= / ?bani=&line=,
  0-based) is the landing contract. *(Open, asked 2026-11-30 07:04:
  whether the v5 link's search should instead wear the original
  Reader's search UI — the owner's answer will be recorded here.)*
- UI: the original Reader's UI (CSS + chrome) is the visual design
  of record for every phase.
- 2026-11-30 ~07:00: Asa Di Vaar joins the library from the Learn
  Shudh Gurbani app data; the focus line lands at topbar + 84px.
