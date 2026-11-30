# SHIP PLAN — the Reader, rebuilt from the ground up in small phases

Owner direction, 2026-11-30: *"Start simple. Build from the ground up in
small phases."* The design of record is `DESIGN-FINAL.md` (complete,
cold-audited, presence decided as A6). This plan is construction order
only — it changes no design. Each phase names the design sections it
implements, proves them at its gate, and ships before the next begins.
A phase that would contradict the design stops and amends the design
first.

**Build name:** V5.1 is the first shipped phase. Each phase bumps the
minor: V5.1, V5.2, … under the design's build-identity mechanism (§10.1).

**Ship targets:** a phase ships first to the v5 link
(`karamofficial.github.io/gurbani-reader-v5/`) for the owner's phone.
Promotion to the canonical link (`karamofficial.github.io/gurbani-reader/`)
happens at Phase 2, when the build is a strict improvement over the
rolled-back build it replaces, and at every phase after.

**Gate, every phase:** GitHub Actions on the phase's own rows — the
suites in `tests/` that carry them, run on a clean runner. No false
positives (owner's words): green only for what actually ran and passed.
After shipping, the parent live-verifies the served bytes.

---

## Phase 1 — V5.1: Reader + search, with the UI and theme

Owner scope, 2026-11-30: *"Just reader and search with the UI and
theme."* The smallest Reader that is genuinely usable on its own.

- Ang stream 1–1430 + the 8 Banis + the Nitnem chain (§6, §10.4
  surfaces; Bani names exactly as the source names them).
- The WebAudio player (§3): fetch-whole, decode-once, sample-exact
  seeks; follow-along highlight (Off / Sentence / Word); speeds with
  pitch honesty (§3.1/§3.4 as folded by the cold audit — no varispeed
  interim).
- Scroll as designed (§10.10): the platform scrolls the document; the
  app does **no per-frame work** during a manual scroll; derived state
  updates on settle or on section crossing.
- Place = the head, kept locally (§1.1, §5.1): focus line only, never
  scroll position; jump history + Recenter on this device. (Cloud sync
  is Phase 2 — this phase keeps the place on the device.)
- The UI and theme as designed (§10.4 surfaces, §6): bars, Ang pill,
  audio bar, sheets, line/paragraph modes, text sizes, day/night
  appearance. (The night focus-falloff veils are a §6 mechanism of
  their own — Phase 5.)
- Pankti search (CONTEXT §9): SGGS + all Banis, the vendored matcher
  (single source in the voice-search repo), typed + voice entry as
  designed, landings on the pankti.
- Reading settings (§2.1 device-local scope): text size, follow mode,
  appearance.
- Gate rows: the reading/player/search rows + row 71 in BOTH profiles
  (fast fling and slow manual-pace drag, phone viewport, acceptance =
  baseline parity with 60911ac or better).

## Phase 2 — V5.2: Sync (places that cannot be lost)

- The store + sync floor (§§1–2, §4, §5): per-section records on the
  sec_*/rec_* channels, server-anchored activity time, the journal,
  reconcile, account datasets (park/restore per account).
- Boot to the household's latest head, unconditionally (R1); a live
  remote change never moves this device (R2); Recenter archives the
  place left behind into this device's undo history (R3); the
  notification law (§2.6/§10.4).
- Gate rows: test_sync4, test_replays (the seven incident replays),
  test_bootland, test_final sync rows. **Promotion to the canonical
  link happens at this phase's ship.**

## Phase 3 — V5.3: Presence & the playback lease

- Presence per A6: `presence/{uid}/devices/{cid}`, whole-entry writes,
  `exp` + TTL posture; ship-time console steps (rules grant for the
  devices subcollection + TTL policy) land with this phase.
- The lease (§2.7): playing-elsewhere state (R4), the 3-way play-press
  choice (R5), takeover + deterministic self-stop (R6, rows 105/106),
  stop-other-screens, the projected line (§2.3 A4).
- The F9 transition (§5.5 step 5b): read both presence shapes for one
  release; stops written to both shapes.
- Gate rows: the presence/lease row group (stub migration to the A6
  shape lands in this phase, with the suites).

## Phase 4 — V5.4: Library depth

- Undelete (row 96), erase + Delete-my-cloud-record with the cloud cut
  (row 97, §5.3 step 6), per-dataset erase, tombstone honesty (§1.2).
- Gate rows: R-undelete, R-erasedata, catalogue rows.

## Phase 5 — V5.5: The remaining surface

- Night focus falloff (§6), the service worker + build-identity
  machinery (§10.1/§10.2), remaining §10 surfaces.
- Gate rows: the remaining matrix rows. At this phase the full matrix
  (rows 1–106) stands green in CI — the design is fully built.

---

*Deferred, unchanged: the §4.5 escrow (second-host mirror of Bani audio
+ timing corpus) — custody work, scheduled after the build settles.*
