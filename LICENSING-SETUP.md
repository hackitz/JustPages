# JustPages - Licensing setup

**Status: implemented and fully verified on 2026-09-07. Not shipped.** The Worker is live
and every branch has been exercised on a real machine - the trial countdown, the
one-document gate, the unlock prompt, a rejected key, a tampered record, and a **real
purchased key activating correctly**. Nothing about the licensing code is unproven.

**The privacy policy is the only thing standing between this and a build** - see
"Before this can ship" below.

This file used to describe a PHP proxy on a retired `hackitz.ca` URL, with instructions to
edit constants in `main.py` that did not exist. That plan is dead. `verify.php` has been
moved to `_to_delete\` and should be deleted; the Cloudflare Worker replaced it.

---

## The model

JustPages is **free forever to read one document at a time.** For the first **30 days**
everything is unlocked. After that, opening a **second document while one is already open**
needs a **$4.99** licence, valid **2 years from activation**.

**Never write "one-time" without the term beside it.** The licence expires after 730 days;
"one-time" over a expiring licence is a misrepresentation and contradicts the buy-once
promise HackitzLabs makes everywhere else. Every surface now states the term explicitly.

No ads and no repeated nagging: the unlock prompt appears only at the moment a second
document is opened, and nowhere else.

| Setting | Value | Where |
|---|---|---|
| Payhip product code | `FfwEZ` | `PAYHIP_BUY_URL` in `main.py` |
| Price | $4.99 | Payhip dashboard |
| Trial | 30 days, fully unlocked | `TRIAL_DAYS` |
| Licence term | 730 days from activation | `LICENSE_TERM_DAYS` |
| Free tier | 1 document open at a time | `FREE_DOC_LIMIT` |

---

## How verification works

The app **never holds the Payhip product secret.** It POSTs the key to the HackitzLabs
Cloudflare Worker, which holds the secret and exposes **verify only** - never
`enable`/`disable`. Source lives in `..\..\chrome extension\licence-proxy\`.

```
JustPages  --POST {product:"justpages", license_key}-->  hackitzlabs-licence.hackitzlabs.workers.dev
                                                          |  holds PAYHIP_SECRET_JUSTPAGES
                                                          v
                                                        payhip.com/api/v2/license/verify
JustPages  <--------------- { valid, email } -------------
```

**The app touches the network exactly once: when the user clicks Activate.** There is no
launch-time check, no periodic re-verification, no telemetry and no update ping. This was a
deliberate decision on 2026-09-07 - it keeps the privacy policy honest and short, and it
matches the corrected ReTab and qBittorrent policies (only Just Cache re-checks).

The 2-year term is enforced **client-side** from the stored activation date. The Worker
returns only `{ valid, email }` and has no concept of expiry, so it cannot enforce it.

### Where licence state lives

`%AppData%\JustPages\license.json` - deliberately **not** `settings.json`, because each
window keeps its own in-memory copy of settings and two windows saving can clobber it.
The record is HMAC-signed, and first-run date is mirrored into the registry via `QSettings`
with the **earlier** of the two winning, so clearing one does not hand out a fresh trial.

That signing key is **obfuscation, not security**. It ships inside the app where anyone can
read it. It is honest-user friction for a $4.99 app - it stops someone editing a JSON date,
not someone determined. Do not describe it as DRM.

---

## Before this can ship

1. ~~**Set the Worker secret.**~~ **DONE 2026-09-07** - `PAYHIP_SECRET_JUSTPAGES` is set
   and deployed, and `/health` returns
   `{"ok":true,"products":["just-cache","retab","qbittorrent","justpages"]}`. Kept below for
   the record and for whoever rotates it next.

   ```powershell
   cd "D:\Nextcloud\0-Apps i'm working on\chrome extension\licence-proxy"
   wrangler secret put PAYHIP_SECRET_JUSTPAGES
   wrangler deploy
   ```

   Get the value from the Payhip product's settings ("product secret key",
   `prod_sk_...`). **Never put it in this folder, this repo, or Nextcloud.**

2. ~~**Rewrite the published privacy policy.**~~ **DONE 2026-09-07** - corrected live at
   `https://hackitzlabs.net/justpages-windows-privacy/` (page id 279), SpeedyCache purged,
   and the public page confirmed serving the new text.

   It did **not** need the rewrite these docs described. The page never said the app works
   "fully offline"; a licensing-aware policy had existed since 2026-08-14. The four things
   actually wrong were: the gate described as a limit on *tabs*; the key described as going
   to Payhip (it goes to the Worker); no mention that the response returns the buyer's email,
   which the app stores locally; and no statement that verification happens **once**.
   `STORE-CERT-NOTE.txt` was corrected at the same time - its worst fault was a privacy URL
   still pointing at the retired `hackitz.ca` domain, which would have gone to Partner Center.

3. **Declare third-party commerce in Partner Center** (Store policy 10.8.1 allows a non-game
   PC app to use a third-party purchase API; 10.8.2 requires you to declare it). Put this in
   **Submission Options > Notes for certification**:

   > In-app unlock (opening multiple documents at once) is sold via Payhip, a third-party
   > commerce provider, per Store Policy 10.8.1 (non-game PC app). The user completes the
   > purchase on Payhip and the app identifies Payhip as the provider. No Microsoft Store
   > IAP is used.

   Also refresh `STORE-CERT-NOTE.txt`, which still claims the app makes no network calls.

4. **Make the store listing, the Payhip description and the delivery note agree** about what
   is free and what the licence unlocks - see `..\..\CLAUDE.md` §6.

5. The submission currently in certification is the free build with no gate. An in-flight
   submission cannot be changed; this goes out as a new one.

---

## What a customer sees

1. Uses JustPages free. Everything works for 30 days.
2. After that, opening a second document shows a small prompt: *close the open document, or
   unlock.* Reading one document at a time keeps working forever, unprompted.
3. Buys on Payhip, gets a key by email.
4. **Help > Unlock JustPages...**, pastes the key, clicks Activate. One network call.
5. **Help > Licence Status...** shows the remaining term at any time.

---

## Known limits

- **Two processes bypass the gate.** The count is across every window in one process, but
  JustPages has no single-instance guard, so launching the exe twice gives two free
  documents. Accepted: honest-user friction, consistent with the rest of this design.
- **Clock rollback extends the trial.** Dates come from the local clock. Accepted for $4.99.
- A refunded key keeps working, because the app never re-checks. That is the direct cost of
  the once-only design and it was chosen deliberately.
