# Sonny's Story Quest

A bedtime reading app for a three-and-a-half-year-old, played on a phone in bed with a grown-up. It has three places: **Stories**, a wooden shelf of picture books to read together, with his hatched creatures and stickers on the shelf below; **Games**, to learn how sounds and letters work; and **ABC Land**, where every letter hatches.

## Bedtime quest

The three gold stars on the first screen lead through one new letter, one game and one story, then say goodnight. It starts fresh every evening. Everything can still be picked by hand.

## Picture books

One page at a time. Pressing the big gold word makes the page happen, and that brings the second half of the words. Any word can be pressed to hear it, and pressing anything in the picture shows and says its word. Swipe or use the arrows to turn the page; the book remembers the place. At the end, *Lights out, just listen* turns the screen black, the story friend reads the whole book, and a quiet music box plays and fades away.

There are two kinds of page:

- **Tall painted pairs** (*The Dragons Who Burped Colors*, one page so far): two paintings of the same moment, and the gold word turns the first into the second. Tummies breathe, fire flickers, capes sway.
- **Wide pages**: one picture with the words underneath. The gold word moves the whole picture (a stomp, a sway, a zoom, the lights going down) and plays a sound.

To add a painted page, put the two paintings (same size, same view) in `book/` as WebP and add an entry to `BOOKS` in `app.html` with its words and the places to press. A family's own book can sit in `book/street/`; that folder is not in this repository, and the app simply leaves it off the shelf when it isn't there.

## Sound games

They climb in the order children usually learn:

1. **Dragon Blast**: hear a sound, tap its letter, and a dragon burps at it. A wrong letter says its own sound so he can compare.
2. **Flashlight Hunt**: search the dark forest for three things that start with the same sound.
3. **Hero Zoom**: fly a caped baby T. rex over the letters, hear each sound, squash them together and pick the picture of the word.
4. **Word Machine**: build a word, then change one letter at a time (cat, hat, bat).

Single letter sounds are cut from the start or end of real spoken words, so a *t* is never "tuh".

**Help that stays gentle.** After ten quiet seconds the friend asks again. After two misses the right answer glows. A clean round adds a choice next time, a hard one takes it away again.

## ABC Land

All 26 letters, open any time from the home screen. Each egg hatches a creature drawn *inside* its own letter: the snake is the s, the T-rex is the t. Tapping it switches between the plain letter and the creature, so the picture helps him remember the shape and the sound. Then he pulls the creature along the big and little letter, writes it once from memory on a blank page, and feeds Grumble the right letter cookie by sound. **No cheating the tracing.** The creature sits where the pen starts and only moves while his finger follows the real pen path, stroke by stroke in school order. Wander off and it stops and waits, so filling the page with scribble does nothing. Writing from memory is checked by shape: a scribble is wiped with a smile, a near miss brings up a faint letter to copy, and the third real try always counts. A quick tap on Next does not skip a letter page or game; holding it for a second does.

A "next" tag points to the easiest letter he hasn't hatched yet, starting with s a t p i n m d.

## More to play

- **Creature Park**: his hatched creatures wander a moonlit meadow. Tap one to hear its sound, tap three times to tickle it, drag it anywhere, and tap the grass to grow flowers. **Hide and seek**: everyone runs and hides while the friends count to five, then he finds each one by its sound with only the plain letter peeking out. A wrong guess pops up and says its own letter. It grows from three hiding places to five as he improves. **In the dark** is the same game with his finger as the flashlight. In **My turn to hide** he hides a friend and Grumble looks for it. **Dance** gets everyone bouncing to a little tune.
- **Snack time**: a quick review where Grumble asks for letters he has already met. The app keeps track of each letter, brings shaky ones back sooner and known ones back less often (spaced review), moving a letter up at most one step a day. 
- **Write my name**: trace S-o-n-n-y.
- **Stomp it, Rhyme time, Guess my word**: sound games with no letters. Stomp the parts of a word, find the rhyme, and hear a word split in two ("b... ed") then guess it. These listening skills come before reading.

The creatures breathe, blink, follow his finger with their eyes and bounce while they talk.

The grown-ups page shows which letters he knows, is getting, or is just meeting.

## Why it is built this way

- **Letter sounds before letter names**, starting with s a t p i n m d, because those make real words fastest.
- **Hearing first sounds** comes before blending. It is one of the strongest early predictors of reading.
- **Shared reading**: the grown-up reads, with a question to talk about on every page.
- **Bedtime-friendly**: dark, warm colours, no timers, no buzzers.

## Files

- `app.html` is the app (page body, styles and script in one file).
- **The dragon book is a pop-up book.** `book/dragon-scene.webp` is the valley with nobody in it, and each painting has a cut-out guide (`…m.webp`: dragon, people and burp side by side). `tools/popup/pop1.py` to `pop6.py`, run in order inside that folder with `pop/` and `shots/` folders beside them, make both from the paintings.
- Pages fold from wherever he holds them. The fold follows the geometry of [grabfold](https://github.com/javocsoft/grabfold) (MIT, © 2026 JavocSoft).
- Each dragon page has one small thing to do together (`act` in `BOOKS`), always copying somebody in the picture. It can't go wrong and can be skipped.
- `audio/` holds the recorded story-friend voices (Night Hero, Grumble, Spark and Luna), made with ElevenLabs. `tools/acting.json` says how each line is acted, `index.json` says where each line sits. Grown-ups can set the reading speed. If they can't load, the app falls back to the phone's own voice.
- `parts/creatures.js` holds the 26 letter creatures (SVG) and `parts/strokes.js` the pen path of every stroke of all 52 letters. Both are pasted into `app.html`; the `*-sheet.png` files are contact sheets to check them at a glance.
- The dragon pages that show the whole family (every dragon except red), and their cut-outs, are kept out of this repository, so those pages have no pictures here.
- `art/` holds the painted pictures, all in the style of the dragon book: creatures and Grumble (eyes are drawn by the app on top so they blink and follow his finger), a picture for every word, the places behind the games (`bg-*.webp`), and the book's own dragons, cut out alone. Everything he can press has the cream paper edge of the pop-up book. If a creature can't load, the flat drawing is used.
- `tools/paint/` made them: simple shapes went in, paintings came out, then each was sharpened, cut out and given its paper edge.
- `book/` holds the paintings for the picture books, and `audio/sfx/` the sound effects.
- `tools/blender/` made the first 3D versions, which the paintings were painted over. For the opening movie, `rex.py` sculpts the T. rex, `movie.py` films him (45 frames, a few per run so memory stays free) and `jungle.py` renders the forest and front leaves; the app plays the frames from `art/movie-0..2.webp`. `hero.py` is the caped baby T. rex, `icons.py` the small game icons, `book.py` the dragons and family used as color guides for the paintings. Letter creatures are sculpted from the flat drawings. `tools/strokes.py` works out the pen paths. Each file starts with how to run it.
- `tools/` re-records the voices after words change: `manifest.js` lists every line, `record.py` records only lines that are new, listens to each one to check the words came out right, and reuses the rest, and `sounds.py` cuts the single letter sounds.
- `build.sh` wraps it into `index.html`, a standalone page you can open or host anywhere.

Stickers and optional family photos are saved in the phone's browser only. No photos are stored in this repository.

## Thanks to

Word pictures were painted over [Fluent Emoji](https://github.com/microsoft/fluentui-emoji) (MIT, © Microsoft). Painting: [diffusers](https://github.com/huggingface/diffusers) (Apache-2.0) with [DreamShaper 8](https://huggingface.co/Lykon/dreamshaper-8) (CreativeML OpenRAIL-M), [ControlNet](https://github.com/lllyasviel/ControlNet), [IP-Adapter](https://github.com/tencent-ailab/IP-Adapter) (both Apache-2.0) and [LCM-LoRA](https://github.com/luosiallen/latent-consistency-model) (MIT). Sharpening: [Real-ESRGAN](https://github.com/xinntao/Real-ESRGAN) (BSD-3-Clause). Cutting out: [DIS](https://github.com/xuebinqin/DIS) through [rembg](https://github.com/danielgatis/rembg) (MIT). Checking the voices: [faster-whisper](https://github.com/SYSTRAN/faster-whisper) (MIT).

## Next up

A third book, about dinosaurs.
