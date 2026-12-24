# How the pictures are painted

Set `PAINT_WORK` to a big empty work folder, `PAINT_ART` to `sonny-reads/art` and `FLUENT` to a copy of [fluentui-emoji](https://github.com/microsoft/fluentui-emoji).

1. `words.py`, `words2.py`, `letters.py` and `mkjobs.py` write the lists of pictures to paint (simple shapes in, a sentence each).
2. `run.py jobs.json` paints them. `pipe.py` sets up the painter; a painted dragon page is shown to it so everything comes out in the same style. `bg.py` does the same for the places behind the games.
3. `upall.py 'pattern'` sharpens them to twice the size.
4. `cut.py` (creatures, kept exactly in place so the app's eyes still fit), `cutplain.py` (plain letters), `finish.py` (words and things) and `drag.py` (the book's dragons) cut them out and add the cream paper edge.

About 15 seconds a picture on four processor cores, no graphics card needed.

`rexpaint.py keys` paints key frames of the T. rex film and `rexpaint.py sheet` carries that paint across all 45 frames and writes `art/movie-0..2.webp`. `jungle.py` paints the forest behind him. `fixjobs.py` lists the pictures that needed a second try. These three also need the first 3D versions of the art in `PAINT_WORK/art_orig`.
