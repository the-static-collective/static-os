# WINDOWSEED 003

Open WINDOWSEED.html. Read OPEN-THE-BOOK-003.md for the new quiet surface. **More book tools** reveals the original 002 Grammar Garden and 001 invitation shelf.

# WINDOWSEED 002 — start here

Open WINDOWSEED.html and choose **Grammar Garden** inside the book. Read GRAMMAR-GARDEN-002-START.md for the new game-making workshop. Below are the unchanged 001 operating instructions for the scrapbook itself.

# WINDOWSEED 001 — The Book That Hasn't Happened Yet

**Open `WINDOWSEED.html` in Chrome, Edge or a desktop browser.** It is a self-contained HTML file, not a website you have to install. No account, database, API key or network connection is required.

1. Choose **Try a fictional sample** to see the shape of a book. Or name your own blank volume and select a seed.
2. **Offer three invitations** brings a small, reproducible hand of possibilities. Ignore, alter, accept or decline. No scores, deadlines or compulsory activity.
3. On the left, **Place a material** (a thought, a photo, a drawing). On the right, **Preserve a moment** when you actually want to.
4. Choose whose words or expression it is. You can add more voices. To link a response, select another scrap from the same page. A moment can be independent of any invitation.
5. Drag material around. The pencil opens magnitude, rotation, color, position and text controls. On the phone-width layout the two pages stack. Keyboard: focus a scrap, arrows move it, Enter edits.
6. Turn to the next spread. Blank pages are fine.
7. **Save portable book** downloads a private JSON containing the entire current volume, including reduced photo copies, drawings and author labels. Save it somewhere safe. **Open book** restores that file.
8. **Invent a seed** lets you write new rules and two to twelve prompts. **Share clean seed** shows exactly what will travel, then downloads only the rule, title and invitations. Read your own wording for private references before sharing.
9. The recipient opens WINDOWSEED and selects **Receive a seed**. They can leave it, add the seed to their own book or create a blank descendant book. No memories or acceptances cross.
10. **Print spread** opens the browser print dialog; choose PDF if desired. This is a print view of the current spread, not an automatic complete-book edition.

## Privacy and storage

- Everything is local. No tracking, third-party embeds or remote requests. The book has **one active local volume**; export it before replacing it. Opening the HTML from a different folder/browser profile may use a different storage location.
- Browser local storage is best-effort, not a permanent backup. The visible status tells you if the local save failed. Keep portable backups, especially before closing, moving the HTML, clearing browser data or creating another volume. A 3.5 million character limit keeps the current volume small; use several volumes if needed.
- Images are deliberately selected by the person, reduced to a maximum 950 pixels on the longest edge, re-encoded to JPEG to strip metadata, and stored as display copies. Original files aren't overwritten or sent anywhere. A portable book includes its private photo copies; a clean seed excludes them. There is no encryption.
- The drawing tool stores a small PNG. No external fonts or scripts are loaded.
- The application records what a participant elects to preserve; it cannot prove an event occurred or authenticate authorship. Acceptance does not create an occurrence. The fictional sample is explicitly labeled. There is no real human use or culture claim from tests.
- This first version is designed for one device or explicit export/import. It is not a simultaneous multiplayer service. A touch-size Chromium viewport was checked, not a physical Android device.

## Source and development

`sources/manifest.json` pins five exact Git blobs, including the original Idea Grove Playtable and its tests, Memento Tradition Formation, and lemonPRESS Bookmaker's Seed. The original Playtable seeded shuffle actually runs in the browser; TypeScript types and module exports are stripped during the build. Memento and lemonPRESS were examined to inform the boundaries and portable carrier; their entire runtimes are not loaded.

Read **GRAMMAR-QUARRY.md** for the reusable research inventory, including what remains a prospective donor.
For developers: `node build.mjs` (Node 24), `node --test native-test.mjs`, and `CHROMIUM=/path/to/chromium NODE_PATH=/path/to/node_modules node acceptance.cjs` (Playwright). The HTML itself needs no build. Acceptance receipt is from synthetic material; no personal photographs, scrapbooks or records were read.
