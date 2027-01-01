# Notes for the next chat

Read this first, then `README.md`, which explains every screen, game and folder. This page holds what README doesn't: what has been decided, what must stay private, and how to change things safely.

**This repository is public.** Write nothing here that belongs to the family: no names other than the app's title, no photos, no email address, and never the link to the live app.

## Who it is for

A preschooler who is learning to read at bedtime, on a phone, next to a parent. The parent is not a programmer: write in plain words, say what changed for the child, and show pictures of screens when it helps.

He loves superheroes, monsters, dragons and dinosaurs, most of all T. rex. He is good at guessing dinosaurs. His favorite small game is hide and seek. He likes pressing things that move and make noise.

## Decisions already made

Please don't undo these without being asked.

- **Letter tracing:** he pulls the creature along the letter. Free doodling and filling in the outline were both tried and dropped. Scribbling must not count as writing a letter.
- **Opening:** the T. rex in the jungle. No picture of the child pops up there or in Hero Zoom.
- **Home:** books standing on a wooden shelf, with his creatures and stickers on a shelf below.
- **Stories are painted pages he can press**, not 3D scenes.
- **The third book is a stop-motion puppet film:** handmade felt puppets cut out of the paintings, moved twelve poses a second on purpose. Don't smooth it out.
- **One art style everywhere else:** painted like the dragon book, with a cream paper edge on anything he can press. New pictures must match.
- **Voices:** human, with feeling, and slow, around 90 to 100 words a minute.
- **Quality bar:** it should feel like a paid, top-tier app.
- **ABC Land and the older small games stay**, even when new ones are added.
- **Old progress must keep loading.** It is saved on the phone under `ssq_progress`. Never rename that key or drop a field without converting it.

## What stays private

- `book/street/` and `book/tower/` (the family's own books) and the dragon pages in `.gitignore` (every dragon but red). They exist only in the live app, so a fresh copy of this repository does not have them.
- Before every commit run `git diff --cached --name-only | grep "book/"` and check that nothing private is listed.
- Don't make realistic or altered pictures of real people.

## Where things are

- **Code:** branch `claude/sonny-bedtime-reading-app-drb7yo`, folder `sonny-reads/`. The default branch may be behind it.
- **Live app:** a claude.ai artifact titled "Sonny's Story Quest". Ask the parent for the link, or find it in their list of artifacts.
- **ElevenLabs key:** saved in the cloud environment `sonny-story-quest` and added to requests automatically. Never ask for it in chat. Another environment won't have it.

## The stop-motion book

- The code sits between `/* STAGE */` and `/* END-STAGE */` in `app.html`. `renderStage` is the engine; `SCENES` says what the puppets do on each page.
- `book/tower/` holds one sheet of cut-out puppets per picture (`5a.webp`), empty sets (`6b-p.webp`), `pics.json` (where each puppet sits) and `book.json` (the words). Each page is a few short beats: words, something to touch, a big golden word.
- Without voices the book hides "Read it to me" and a grown-up reads. `tools/cast.py` records it: each storyteller reads the narration, characters are recorded once and shared. Run it with `--dry` first and ask the parent before spending credits.

## Changing the app

1. Edit `app.html`, never `index.html`. Then run `sh build.sh`, which writes `index.html`.
2. Serve the folder and play it in a phone-sized browser (390×844, also 375×553 and a tablet). Check that:
   - each changed game can be finished, and nothing is cut off
   - an honest trace passes and a scribble fails
   - an old save still opens
   - there are no missing files and no errors
3. Look at the live app's current version first, in case it was changed elsewhere.
4. Update the same artifact so the link and his progress stay the same. Send only the files that changed and keep the rest. Never send a full replacement from a fresh copy of this repository: that would delete the private books from the live app.
5. Commit and push. Open a pull request only if asked.

## Recording voices

`tools/record.py` explains how to run it. Its `voices.json` should be:

```json
{"hero":"nPczCjzI2devNBz1zQrb","monster":"DvmyzHMjYUxAlBAJ8D4M","dragon":"ZsVaO9NVhczwhPKrEAZt","luna":"hpp4J3VqNfWAUOO0d1Us"}
```

- The finished takes were kept in a cache folder too big for this repository. **With an empty cache the tool records everything again**, roughly 16,000 characters. Run it with `--dry` first to see the cost, and tell the parent before a big run.
- For a few new lines, record just those and add them, instead of rebuilding every file.
- Software can check the words and the speed, but not whether a voice feels right. Ask the parent to listen.

## Painting pictures

`tools/paint/README.md` has the steps. Paint one picture at a time (each run needs about 10 GB of memory) and look at every result: extra animals and odd details do sneak in.

## Ideas not started

- A dinosaur book where he guesses each one (the planned third book).
- "Feed the T. rex", a small 3D game.
