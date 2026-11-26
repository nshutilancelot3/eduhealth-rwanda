# EduHealth Rwanda

Offline-first One Health training for Community Health Workers, built for a
low-end Android phone with no reliable internet.

A CHW downloads four short modules once, then studies, takes the tests and gets
marked **with no connection at all**. Progress, scores, skills checklists and
feedback queue on the phone and sync to e-Ubumenyi whenever a signal appears,
resuming from the last confirmed record rather than starting over.

Built from the EduHealth Rwanda SRS v1.0 (Nshuti Lancelot, ALU), written around
Pact Rwanda's RFP P2029-2026-1 under the U.S. Department of State-funded ACHIEVE
Project, with the Rwanda Biomedical Centre (RBC) PHS&EPR Division as technical
counterpart.

This is the sister project to [EduReach Rwanda](https://github.com/nshutilancelot3/edureach-rwanda),
and uses the same stack and the same offline architecture. The difference is the
device: EduReach assumes a school hub on a local network, EduHealth assumes a
CHW's own phone in a village with no network at all.

## What it does

Four competency-based modules, each 5–15 minute audio-narrated micro-learning
units in Kinyarwanda with English source scripts:

| | Module | Pass mark |
|---|---|---|
| **M1** | One Health community-based surveillance and event-based reporting | 80% |
| **M2** | Viral haemorrhagic fevers and the no-touch rule | 85% |
| **M3** | Infection prevention and control across people and animals | 80% |
| **M4** | One Health risk communication and community engagement | 75% |

Each module carries a pre-test, a post-test at an RBC-set pass mark, a practical
skills checklist, a printable job aid and a completion certificate.

### The four parts (SRS 2.1)

- **Learner app** — the CHW's phone screens: module cards with progress rings,
  the unit player, offline marking, job aids, the signal-reporting simulator.
- **Supervisor and trainer console** — cohort progress, follow-up flags, and the
  practical skills checklist, recorded offline during a village session.
- **Content Studio** — the RBC maintainer's bilingual unit editor, with the One
  Health TWG validation gate in front of publishing.
- **Sync service** — `/api/bootstrap`, `/api/sync` and `/api/package`, the
  resumable exchange between phone and server.

## Requirements covered

| SRS requirement | Status |
|---|---|
| FR 1.1 Sign in once online with the e-Ubumenyi identity | Done |
| FR 1.2 Offline PIN sign-in afterwards | Done |
| FR 1.3 Role-based views (CHW, supervisor, animal health officer, trainer, maintainer, admin) | Done |
| FR 1.4 Kinyarwanda by default, English at any time | Done |
| FR 2.1 Download module packages | Done |
| FR 2.2 Storage check and warning before download | Done |
| FR 2.3 Resumable download, per unit | Done |
| FR 3.1 Play units offline | Done |
| FR 3.2 Resume at the exact screen | Done |
| FR 3.3 Replay narration, toggle on-screen text | Done |
| FR 3.4 In-unit scenario questions with spoken feedback | Done |
| FR 4.1 Pre-test stored as a baseline, taken once | Done |
| FR 4.2 Post-test marked on the phone with no connection | Done |
| FR 4.3 Configurable pass mark, administrator only | Done |
| FR 4.4 Retake rules and review of flagged units | Done |
| FR 4.5 Certificate on pass **and** complete checklist | Done |
| FR 5.1 / 5.2 Skills checklist recorded offline, linked to CHW, observer, module, date | Done |
| FR 6.1 Job aids offline | Done |
| FR 6.2 Print-ready laminatable A4 | Done |
| FR 7.1–7.3 Signal-reporting practice, permanently labelled, never transmitted | Done |
| FR 8.1–8.5 Connectivity detection, batched sync, checkpoint resume, sync status | Done |
| FR 9.1–9.4 Cohort dashboard, follow-up flags, district and pilot reports, CSV/PDF export | Done |
| FR 10.1–10.4 Bilingual editing, TWG validation, versioning, source repository | Done |
| FR 11.1 / 11.2 Unit feedback and the revision log | Done |
| FR 12.1 / 12.2 Users, cohorts, audit log | Done |
| NFR 1 Everything works with no connection after download | Done |
| NFR 5 Kinyarwanda learner content with English scripts | Done (translation needs review) |
| NFR 7 Power-cut safety (SQLite WAL + `synchronous=FULL`, IndexedDB transactions) | Done |
| NFR 13 Audit log of publications, pass-mark changes, grants and syncs | Done |
| FR 2.4 Delta content updates | Partial — whole units re-download |
| NFR 3 Per-unit size budget | Pending RBC's device assessment |
| NFR 6 Tested on two low-end Android phones | Not yet done |
| Recorded Kinyarwanda narration | Not yet done — see *Known gaps* |

## Run it

Nothing beyond Python is needed: no database server, no Node, no build step.

**Before you start** — Python 3.9 or newer, and Git:

```bash
python3 --version
```

**1. Get the code**

```bash
git clone https://github.com/nshutilancelot3/eduhealth-rwanda.git
```

**2. Create a virtual environment**

```bash
python3 -m venv .venv && source .venv/bin/activate
```

On Windows the second part is `.venv\Scripts\activate` instead.

**3. Install the dependencies**

```bash
pip install -r requirements.txt
```

**4. Start it**

```bash
flask --app eduhealth run --host 0.0.0.0 --port 5000
```

The first start creates the database and loads the demo accounts and all four
modules, so there is no separate setup step.

**5. Open http://localhost:5000** and sign in:

| Role | Username | Password | |
|---|---|---|---|
| Community Health Worker | `chw` | `1234` | PIN `1234`, Rubavu |
| Health centre supervisor | `supervisor` | `super123` | Rubavu cohort |
| Animal health officer | `vet` | `vet123` | Nyagatare sector |
| National trainer | `trainer` | `train123` | all cohorts |
| RBC content maintainer | `rbc` | `rbc12345` | Content Studio |
| Administrator | `admin` | `admin123` | accounts, pass marks, TWG approval |

Change these before any real pilot.

To see it as a CHW does, open it on a phone on the same Wi-Fi at
`http://<your-ip>:5000` — find the address with `hostname -I` on Linux or
`ipconfig` on Windows — and add it to the home screen.

`python seed.py` prints what is loaded. To start over, delete `instance/`.

## Working offline

EduHealth is an installable PWA. Once a CHW has signed in with a connection
available, the phone keeps working without one.

**Check it yourself**

1. Open the app and sign in while connected. The app bar shows **Online**.
2. Open one module so the service worker finishes installing.
3. Cut the connection — turn off Wi-Fi and mobile data, or stop the server.
4. Reload. The app still opens, and the badge now reads **Offline**.
5. Open a unit you have **never** opened. It still plays, screen by screen.
6. Take the pre-test. It is marked instantly and the score is on the phone.
7. Close the browser completely, reopen it, still offline. Your result is there,
   tagged as waiting to sync.
8. Reconnect. The badge returns to **Online**, the counter falls to zero, and
   the result appears on the supervisor's console.

**How it works**

A service worker precaches an *application shell*. When a page request cannot
reach the server, the shell is served instead and rebuilds the screen from
IndexedDB using the same markup and the same stylesheet as the server templates.
Because it routes on the URL rather than replaying a cached response, a unit the
phone has never opened still works — caching visited pages alone could not do
that, and a post-test submission is a `POST`, which can never come from a cache.

Work done offline is appended to an outbox. When the server answers again the
outbox is replayed in batches; each item carries a `client_uuid` with a unique
index behind it, so a sync that fails half way is safe to retry without creating
duplicates. An item is removed from the phone only after the server confirms it,
and a failed sync never deletes local data.

Module packages download **one unit at a time** with a checkpoint written only
after each unit is durably stored. A connection that lasts two minutes still
makes permanent progress, and the next attempt resumes from the last confirmed
unit instead of restarting from zero.

Every attempt is **re-marked on the server** rather than trusting the score the
phone reports.

## Two deliberate trade-offs

**The answer key travels to the phone.** FR 4.2 requires a post-test to be
marked within two seconds with no connection, which is only possible if the
device holds the correct answers. A determined CHW could read them out of
browser storage. This is inherent to the offline requirement rather than an
oversight, and the server re-marks every attempt on sync, so the stored score is
always the server's own. If RBC decides the exposure matters more than offline
marking, the fix is to mark post-tests server-side only — which would mean a
CHW could not finish a module without a signal.

**The offline PIN is an app lock, not an authentication boundary.** FR 1.2 asks
for PIN sign-in with no connection, so the phone holds a salted SHA-256 verifier
that the shell checks locally. It stops another person picking up the phone and
reading a CHW's records. The session cookie remains the real authentication, and
the PIN is never accepted by the server without the password hash check.

## Safety

The content teaches life-protecting behaviour, so a wrong instruction is a
hazard, not a typo. Three rules are enforced in code, not left to process:

- **Nothing reaches a CHW without TWG approval.** A maintainer's edit is
  *staged* in `content_versions`; the live unit keeps serving the approved
  version until the One Health TWG approves that exact text. A maintainer cannot
  approve their own edit.
- **The practice simulator never transmits.** Every practice screen carries a
  permanent label, and no code path forwards a practice report to SMS, eIDSR or
  any other channel. Job aids and practice screens end with the instruction to
  report real signals through the official channel immediately.
- **A certificate needs both halves.** A passing post-test alone issues nothing;
  the supervisor's skills checklist must be complete too.

## Tests

```bash
pytest
```

105 tests cover sign-in and PIN, CSRF, role and cohort scoping, the unit player
and resume behaviour, pre-test and post-test marking, retake limits and granted
attempts, the certificate rule, checklists, the practice simulator, job aids,
pass marks, cohorts, the audit log, anonymised exports, the TWG validation gate
and versioning, the revision log, and the whole offline layer — service worker
scope, the shell carrying no user data, bootstrap contents, resumable packages,
sync idempotency, server-side re-marking, role gating on sync, and one bad
outbox item not blocking the rest of the batch.

## Stack

Python 3 + Flask, SQLite, server-rendered HTML, and a hand-written service
worker and IndexedDB layer with no framework and no build step. No web fonts, no
icon font, no animation beyond one progress transition — it has to stay light on
a cheap phone. All illustrations and icons are inline SVG drawn in code, so they
cost nothing to download and render identically offline.

Data lives in `instance/` (database and secret key) and is not committed.

## Known gaps

- **The Kinyarwanda is a first draft.** It needs review by a fluent speaker and
  sign-off from the RBC One Health TWG before any CHW sees it.
- **The technical content is seed content, not approved content.** It must be
  checked against the One Health Strategic Plan, the IDSR guidelines and the
  current disease SOPs. The app enforces the approval step; it cannot supply the
  approval.
- **Narration uses the phone's speech synthesis as a stand-in.** The pilot
  deliverable is recorded Kinyarwanda narration by a native speaker, because no
  low-end Android ships a Kinyarwanda voice. Where no usable voice exists the
  player shows the script rather than failing silently.
- **Skills-demonstration videos (FR 3.5) are not yet in the package.** The unit
  player handles illustrated screens; compressed video is the next increment.
- **Content updates re-download whole units**, not just the changed parts
  (FR 2.4).
- **Not yet tested on two low-end Android phones** in airplane mode with low
  battery and interrupted downloads, which is what NFR 6 and the RFP actually
  require. Until that happens the performance claims are untested on target
  hardware.
- **e-Ubumenyi integration is a documented interface, not a live one.** The
  exact mechanism — SCORM import, xAPI to a learning record store, or the
  platform's web-service API — is fixed in the inception technical review.
  Certificates therefore show "waiting for e-Ubumenyi confirmation" until that
  link exists.

## Licence and ownership

Content, source files and materials belong to Pact, Inc. and are shared with the
Government of Rwanda through RBC in editable formats with the needed licences,
as set out in the RFP. Personal data is handled under Law No. 058/2021 on the
protection of personal data and privacy; pilot exports are anonymised.
