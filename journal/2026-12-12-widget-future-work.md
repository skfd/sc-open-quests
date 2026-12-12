# 2026-12-12: widget future work (iPhone dark mode, the smallest size)

The owner, 2026-12-12, early morning, after the widget's review set of 12-12
(`../sc-open-quests-widget/design/review-1212/`):

> wrtie down future work for widget -- dark mode for iphone, 1x1 widget redesign -- every size does not have to be
> consistant with other sizes, it should be efficient and stylish.

Written down only, nothing designed. What the widget repo already says, so whoever picks this up starts from it:

## Dark mode on the iPhone

Not from zero. The Scriptable script (`ios/open-quests.js`) builds its colours with `Color.dynamic(day, night)`, so
the background, text and chips follow the phone. `features.json`'s `night` row has Scriptable as `partial`: "All but
the sparkline, the footer's pills and the large section's bubbles, which keep the pins' day colours." The sparkline is
one drawn image in one mid tone, because a drawn image can't follow day and night. The native iPhone widget is
`planned`.

Open: close that gap (night colours for the sparkline, pills and bubbles), or restyle night as a whole. Also unchecked:
what the owner's phone shows in dark mode, as opposed to the preview's mock (`ios/test/preview.js` draws day and night
itself).

## The "1x1" redesign

No size is called 1x1. Android resizes down to a 2x1 (name, number, chip); Scriptable's smallest is `small`, the
square one cell of an iPhone's home-screen grid in each direction. Reading taken here: the owner means that square,
the first column of the review set's sheets, and the Android 2x1 can follow the same idea. Not confirmed.

What the review set shows of it (sheet 7, iPhone SE): the big number clips ("314,…" for Calgary, "372,…" for
Toronto), the title clips ("Sidewalk · G…"), and the lower half is mostly empty. `buildSmall()` today is the title, the
number at 34 pt, the 4-week chip and "as of".

The owner's direction for the redesign: a size does not have to match the others; it should be efficient and stylish.
That is about how a size looks and what it puts first, not about the Android/iPhone feature parity of
`features.json`.

## Pins without leader lines

The owner, 2026-12-12, same conversation:

> let's try to avoid connecting callout lines in graph, we need to work on algo specifically how we position bubbles
> relative to slopes so that they close to them dont overlap and dont require collouts. this might need a step back
> and a search for algo, not hacking on our own?

Where it stands (`placePins()` in the widget's `ios/open-quests.js`, the rule in its README under the jump pin): greedy,
biggest change first. Each pill tries beside its step's middle, above the line for a rise and below for a drop, then
the other side; then 30, 60 and 90 pt further along, which is where the leader line comes from. A pill may not cover
the line, another pill or the graph's edge, and pills keep their steps' order so leaders never cross. A pin that fits
nowhere is left out. Android carries the same rule.

Proposed (not yet searched or decided): treat it as the known problem it is, label placement for point and line
features, and start from the literature rather than more offsets. Leads to check, from memory, not verified:
- the fixed-position model (a few candidate spots per label) and its survey with simulated annealing: Christensen,
  Marks and Shieber, 1995;
- the slider model, where a label slides continuously along its anchor (van Kreveld, Strijk and Wolff), close to
  "slide the pill along the slope";
- Vega's label transform, an occupancy bitmap of the marks, then the nearest free candidate per label (Kittivorawong,
  Moritz, Wongsuphasawat and Heer, 2020);
- force-based repel (ggrepel, adjustText) for contrast: they fall back on leader lines, which is what is to be avoided.

Our case is small: at most three pills on a graph a few hundred points wide. That allows trying every combination of
a dense candidate set hugging each slope (beside it, along it, above and below), scored by distance from the step,
with no overlap allowed, instead of first-fit. Open for the owner: when no spot near the slope is free, drop the pin,
or shrink it (number only) before dropping.
