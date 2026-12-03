# SplitSafe demo video script

**A recorded version already exists:** `evidence/demo/splitsafe-demo.mp4` (2 min 05 s, 1280×720, with captions). It was
recorded by `app/scripts/record-demo.mjs`, which drives a real Chromium against the local app (fake seed data) and
also saves the screenshots `evidence/demo/NN-*.png` and the server's log `evidence/demo/server-log.jsonl`. To re-record:
```bash
cd app && npm run seed && node src/server.js > ../evidence/demo/server-log.jsonl   # terminal 1
cd app && node scripts/record-demo.mjs && cd ../evidence/demo && \
  ffmpeg -y -i splitsafe-demo.webm -c:v libx264 -pix_fmt yuv420p -movflags +faststart splitsafe-demo.mp4
```
The recording has no voice. If you want narration, record yourself following the scenes below (about 4–5 minutes).

Record the screen yourself (e.g. OBS or the GNOME screen recorder). Everything runs locally with **fake** seed data.

## Setup (before recording)
```bash
cd app
npm run seed            # fresh fake data: alice / bob / carol / dave @example.test
npm start               # http://127.0.0.1:3000  (keep this terminal visible: it shows the security log)
# second terminal, only for step 4:
cd app/scripts/demo-attacker && python3 -m http.server 4000 --bind 127.0.0.1
```
All demo accounts use the password `demo-password-2026`. Use two browser windows (one normal, one private) to be two users at once.

## Scenes
| # | Do this | Say / show |
|---|---------|-----------|
| 1 | Log in as **alice@example.test**. Open *Flat 12B*, Add expense "Groceries", 45.00, all three participants, attach any PNG receipt. In the private window log in as **bob**: open Notifications and Flat 12B. | Normal use: balances update, "[A] owes [B]" lines, Bob is told *Alice* added 45.00 (FR-18). |
| 2 | As **carol**: open Alice's expense, change the URL to `/expenses/<id>/edit` and submit a change. Then as **bob** change a group ID in the address bar to one letter different / to Dave's private group. | 403 "Not allowed" for Carol (only creator or organizer, FR-09); 404 for Bob (non-member = not found, FR-17). Point at `access_denied` in the terminal log. |
| 3 | As **alice**, add an expense with description `<script>alert(document.cookie)</script>`. As **bob**, open Flat 12B. | No alert; the text is shown literally (escaping + CSP, NFR-25). |
| 4 | As **alice**, copy the ID of an expense (from its Edit URL). Open http://127.0.0.1:4000, paste the ID, click *Claim my prize*. | 403 "Request blocked": no CSRF token (NFR-23). Refresh Flat 12B: the expense is still there. Terminal shows `csrf_rejected`. |
| 5 | Rename a text/HTML file to `receipt.png` and attach it to a new expense. | 400 "Upload rejected": type is checked from the file content (FR-28). |
| 6 | Log out. Log in as **dave@example.test** with a wrong password 5 times, then with the right one. Open `app/data/outbox/`. | Same generic error each time; 6th try refused (locked 15 min, NFR-20); lockout email in the outbox. |
| 7 | As **alice**, open Flat 12B → *Audit trail*. Show the terminal log. | Every change recorded with who/when/old/new, cannot be edited (FR-19); log has events but no passwords or tokens (NFR-21). |

Optional extra: `npm test` in `app/` (144 tests pass) and the D6 screenshots in `evidence/d6/`.

Login attempts are limited to 10 per 15 minutes per IP (all users together). If you see "Too many requests" during a retake, restart `npm start`.

Reset afterwards with `npm run seed`.
