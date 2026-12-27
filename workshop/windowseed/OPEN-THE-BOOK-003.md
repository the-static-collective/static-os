# WINDOWSEED 003 — Open the Book, Not the Machine

Open **WINDOWSEED.html** in Chrome or Edge. All the ordinary features work offline.

## The quiet surface
Name a book and open it. The two pages are already there; blank space is allowed.

- **Let's play a little**: trade words, let a picture become a word and a drawing, invent a simple two-person game, receive someone else's game, or just sit with the book.
- **Keep a moment**: choose a few words, a photograph, or a little drawing. It's your encountered page.
- **Write tomorrow**: the same materials, but prospective. A plan is not a record of something that happened.
- **More book tools**: reveals the original invitation shelf and all of Grammar Garden. Toggle it away again. Nothing is removed or forgotten.

## Passing the book
Choose a game and two participants, using their names or nicknames if they wish. Each person independently accepts, passes or declines when their invitation comes. The other person's previous contribution remains visible (including a chosen photo/drawing when relevant). No machine invents a human response.

A photo or drawing can be chosen from existing scraps, or added directly through the original scrapbook editor. When you close that editor, the same invitation returns. It doesn't count as a contribution until you explicitly choose it.

Use **Put those words on a page** to preserve a contribution on the encountered side. You can rearrange it freely or cancel. There is no requirement to record your life; game history is local and distinct from materials placed on visible pages.

**Leave it for later** simply closes the game. **Return to our game** resumes the exact outstanding invitation after a restart. **More choices** permits a rest, switching roles, stopping a particular play, choosing another game, and sharing the game's rules. A stopped or completed game remains in history.

## Make and give a little game
Choose two actions in ordinary language and write what each invitation says. Optionally choose repeat or both at once. The existing 002 typed sequence/parallel compiler checks the result; nothing here interprets arbitrary natural-language requests or inserts a new operation automatically.

**Share just the game** previews the invitations and downloads the clean game definition. The originating book and voices, actual contributions, private photos and dispositions are not copied automatically. Review the rule wording for anything you intentionally included yourself.

**Someone gave us a game** accepts a clean game file. Review the invitations, keep the definition or leave it, then play with your own two voices. Malformed/unknown game data can be held as an unopened note, not executed.

## Backup and continuity
- 003 adds a user interface only. It uses the exact same 001 book schema and 002 garden/event/game definitions. The 002 grammar compiler source, native metaCARP and Playtable sources are byte-identical.
- Save a portable book before switching editions, closing or clearing browser data. Browser storage is best-effort and depends on the browser profile/file origin. Open a 001 or 002 portable book in 003 without conversion; the 002 private wrapper remains the same. A 003 book with game content also opens in 002.
- The old book and game tools remain available in More book tools. The original 002 UI source, build and standalone application are retained in prior-002. The previous 60 ZIP members are byte-verified in baseline-002-preservation.json.
- No server, network, account, tracking, machine inference, or multiplayer synchronization. No private source photography or real scrapbook material accessed. Synthetic fixtures only. Tested at a small browser viewport; physical Android use remains to be tried.

## Development proofs
- `node build.mjs` (Node 24) rebuilds the standalone HTML.
- Original 14 native/core checks rerun with unmodified core.
- `porch-browser.cjs`: quiet surface, reciprocal Word Garden, optional placement, cold return with previous context, rest/pass, human-authored small game, photo/drawing handoff, shared advanced state, independent pages, clean receive and different history, portable restore and mobile width.
- Original 001 and 002 browser acceptance scripts retained intact. The 003 advanced regression wrappers open **More book tools** before using their original controls, and save distinct screenshots/receipts.
- `cross-medium-003-advanced.cjs` verifies original advanced Image Echo.
- Browser tests use Playwright and Chromium with offline mode. Test receipts are synthetic, not actual field use.
