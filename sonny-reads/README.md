# Sonny's Story Quest

A 12-night bedtime reading adventure for a three-and-a-half-year-old, played on a phone in bed with a grown-up.

Each night takes about five minutes: meet one letter sound, trace it, hunt for it, pick the picture that starts with it, then read a short story starring Sonny, Meadow, Dada and Momma with dragons, dinosaurs and monsters. Every few nights the sounds get pushed together into real words.

## Picture books

Books to read together, one painted page at a time. Each page is two paintings of the same moment: pressing the gold word (**FIRE!**) turns the first into the second. Any word can be pressed to hear it, and pressing anything in the picture shows and says its word. The painting moves gently: tummies breathe, fire flickers and capes sway. *The Dragons Who Burped Colors* has its first page.

To add a page: put the two paintings (same size, same view) in `book/` as WebP, then add an entry to `BOOKS` in `app.html` with its words and the places to press.

## ABC Land

All 26 letters, open any time from the home screen. Each egg hatches a creature drawn *inside* its own letter: the snake is the s, the T-rex is the t. Tapping it switches between the plain letter and the creature, so the picture helps him remember the shape and the sound. Then he pulls the creature along the big and little letter, writes it once from memory on a blank page, and feeds Grumble the right letter cookie by sound. **No cheating the tracing.** The creature sits where the pen starts and only moves while his finger follows the real pen path, stroke by stroke in school order. Wander off and it stops and waits, so filling the page with scribble does nothing. Writing from memory is checked by shape: a scribble is wiped with a smile, a near miss brings up a faint letter to copy, and the third real try always counts. A quick tap on Next does not skip a letter page or game; holding it for a second does.

A "next" tag points to the easiest letter he hasn't hatched yet, starting with s a t p i n m d.

## More to play

- **Creature Park**: his hatched creatures wander a moonlit meadow. Tap one to hear its sound, tap three times to tickle it, drag it anywhere, and tap the grass to grow flowers. **Hide and seek**: everyone runs and hides while the friends count to five, then he finds each one by its sound with only the plain letter peeking out. A wrong guess pops up and says its own letter. It grows from three hiding places to five as he improves. **In the dark** is the same game with his finger as the flashlight. In **My turn to hide** he hides a friend and Grumble looks for it. **Dance** gets everyone bouncing to a little tune.
- **Snack time**: a quick review where Grumble asks for letters he has already met. The app keeps track of each letter, brings shaky ones back sooner and known ones back less often (spaced review), moving a letter up at most one step a day. Story nights start with three of these.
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
- `parts/creatures.js` holds the 26 letter creatures (SVG) and `parts/strokes.js` the pen path of every stroke of all 52 letters. Both are pasted into `app.html`; the `*-sheet.png` files are contact sheets to check them at a glance.
- `art/` holds the 3D pictures (creatures, Grumble, hiding places, the park), rendered in Blender. Eyes are drawn by the app on top so they blink and follow his finger. If a picture can't load, the flat drawing is used.
- `book/` holds the paintings for the picture books, and `audio/sfx/` the burp, fire and tummy sounds.
- `tools/blender/` makes the art from the flat drawings, (`book.py` sculpts the dragons and family used as color guides for the paintings), and `tools/strokes.py` works out the pen paths. Each file starts with how to run it.
- `tools/` re-records the voices after a story changes: `manifest.js` lists every line, `record.py` records only lines that are new and reuses the rest.
- `build.sh` wraps it into `index.html`, a standalone page you can open or host anywhere.

Stickers and optional family photos are saved in the phone's browser only. No photos are stored in this repository.

## Next up

Story nights for o, g, c, k, e, u, r, h, b, f, l (ABC Land already covers their sounds), then the first tricky words (the, I, to), in the same pattern of three sound nights followed by a blending night. Each night is one entry in the `NIGHTS` list in `app.html`.
