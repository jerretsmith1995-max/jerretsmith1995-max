# Sonny's Story Quest

A 12-night bedtime reading adventure for a three-and-a-half-year-old, played on a phone in bed with a grown-up.

Each night takes about five minutes: meet one letter sound, trace it, hunt for it, pick the picture that starts with it, then read a short story starring Sonny, Meadow, Dada and Momma with dragons, dinosaurs and monsters. Every few nights the sounds get pushed together into real words.

## ABC Land

All 26 letters, open any time from the home screen. Each egg hatches a creature drawn *inside* its own letter: the snake is the s, the T-rex is the t. Tapping it switches between the plain letter and the creature, so the picture helps him remember the shape and the sound. Then he traces the big and little letter (numbered start dots and arrows show where to begin), writes it once from memory on a blank page, and feeds Grumble the right letter cookie by sound. A "next" tag points to the easiest letter he hasn't hatched yet, starting with s a t p i n m d.

## More to play

- **Creature Park**: his hatched creatures wander a moonlit meadow. Tap one to hear its sound, tap three times to tickle it, drag it anywhere, and tap the grass to grow flowers. **Hide and seek** hides them behind bushes with only the plain letter peeking out, then asks "Where is sss-snake?". **Dance** gets everyone bouncing to a little tune.
- **Snack time**: a quick review where Grumble asks for letters he has already met. The app keeps track of each letter, brings shaky ones back sooner and known ones back less often (spaced review). Story nights start with three of these.
- **Write my name**: trace S-o-n-n-y.
- **Stomp it, Rhyme time, Guess my word**: sound games with no letters. Stomp the parts of a word, find the rhyme, and hear a word split in two ("b... ed") then guess it. These listening skills come before reading.

## Story extras

- The creatures are alive everywhere: they breathe, blink, follow his finger with their eyes and bounce while they talk. Grumble is a cartoon monster whose mouth opens when a cookie comes near; cookies can be tapped or dragged into his mouth.
- Story scenes have a moonlit backdrop and each animal has its own moves: dragons flap and breathe fire, dinosaurs stomp and shake the screen, the snake slithers and hisses little s letters, z's float out of 💤.
- Tapping a picture in the story lights up its word in the text.
- A "Can you find" box asks him to match a family name to the same word in the story.
- After the story he puts three pictures in order, then the grown-up asks two questions: one about the story, one about him.
- **Listen in the dark**: at the end of the night the screen goes black and the story friend reads the whole story aloud while he lies down. Tap to stop. Playing the games before pyjamas and only listening at lights-out keeps the bright screen away from sleep.

The grown-ups page shows which letters he knows, is getting, or is just meeting.

## The plan

| Night | Focus | Story |
|---|---|---|
| 1 | s | Super Sonny and the Sleepy Snake |
| 2 | a | The Alligator and the Apple |
| 3 | t | Tiny T-rex Cannot Sleep |
| 4 | blend: at, sat | The Dragon Who Would Not Sit |
| 5 | p | The Purple Monster's Pizza |
| 6 | i | Iggy the Itchy Iguana |
| 7 | n | The Noisy Nest |
| 8 | blend: sit, tap, pan, nap | Nap, Dragon, Nap |
| 9 | m | Meadow and the Mini Monster |
| 10 | d | Dada and the Dinosaur Dance |
| 11 | blend: dad, sad, mad, mat | Sad Dragon, Mad Dragon |
| 12 | read whole sentences | Sonny Reads to Meadow |

Why it is built this way:

- **Letter sounds before letter names**, in the s-a-t-p-i-n order used by systematic phonics programmes, because those six letters make real words fastest. m and d follow so he can read "dad".
- **Hearing first sounds** (the picture-picking game) comes before blending. It is the strongest early predictor of reading.
- **Multi-sensory**: see the letter, trace it, say it, hear it in a story.
- **Shared reading**: the grown-up reads, with a question to talk about on most pages. On blending nights the words he can sound out are gold and he reads those.
- **Bedtime-friendly**: dark, warm colours, no timers, no wrong-answer buzzers, and each night ends with three slow dragon breaths.

## Files

- `app.html` is the app (page body, styles and script in one file).
- `audio/` holds the recorded story-friend voices (Night Hero, Grumble and Spark), made with ElevenLabs. If they can't load, the app falls back to the phone's own voice.
- `parts/creatures.js` holds the 26 letter creatures (SVG) and `parts/strokes.js` the stroke start points. Both are pasted into `app.html`; the `*-sheet.png` files are contact sheets to check them at a glance.
- `tools/` re-records the voices after a story changes: `manifest.js` lists every line, `record.py` records only lines that are new and reuses the rest.
- `build.sh` wraps it into `index.html`, a standalone page you can open or host anywhere.

Stickers and optional family photos are saved in the phone's browser only. No photos are stored in this repository.

## Next up

Story nights for o, g, c, k, e, u, r, h, b, f, l (ABC Land already covers their sounds), then the first tricky words (the, I, to), in the same pattern of three sound nights followed by a blending night. Each night is one entry in the `NIGHTS` list in `app.html`.
