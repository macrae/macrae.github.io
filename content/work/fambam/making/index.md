---
title: Making it, and getting it printed by Christmas
slug: making
date: 2026-12-09
status: published
order: 2
summary: "How 100 cards went from reference photos to a print order in ten days: an image model painted, code set the type, and I approved every picture."
disclosure: [summary, prose, images]
mark: ai-assisted
trail: Making it
---

Paint the grown-ups young. The first brief said "at their real age" and every wrinkle came through. These are fantasy cards. It now says about thirty.

The art for all 100 cards was painted by an image model from my own photos, between 30 November and 9 December 2026, when the files went to the printer. I picked every picture. Code set every letter. It came to about $95 in image generation and $271.14 in printing.

## The numbers

- **100 cards and a card back**, each a different painting.
- **About 225 rounds of generation**, usually four candidates a round, on OpenAI's `gpt-image-2.6-sunburst`. That is roughly 900 paintings for 101 keepers, or about one kept in nine.
- **About $95 in image calls:** $76 for art, $14.56 for polish, $4.06 for touch-ups, $0.55 for the back. A round of four ran $0.25 to $0.45. Under a dollar per finished card.
- **$271.14 for printing and shipping:** three decks plus extras for the grandparents, 310 cards in all. About 87 cents a card.

## Nine stages, two sign-offs

Every card went through the same nine stages. Two of them are mine alone.

1. **Photos.** Reference photos of who or what is on the card, cropped to faces, with location and camera data stripped.
2. **Base images.** Photos of the real place or object, to steer the picture.
3. **A style card.** A written brief for the painting, drafted by a language model from the deck's story and from the closest real Magic art. I found that art with [Mana Map](/projects/mana-map/). The real art is studied, never sent to the image model, and no real artist or card is named in the prompt.
4. **A dry run.** The exact prompt and attachments, and the price, before anything is paid for.
5. **Generate.** Four candidates.
6. **I pick one.** Sign-off one.
7. **Frame.** Code renders the card: name, cost, rules, flavor, the frame itself.
8. **Polish.** An image model goes over the frame only.
9. **QA and print files.** Then I check the print. Sign-off two.

## What made the art good

Each of these, like the wrinkles, cost at least one paid round to learn.

**No base image, no round.** I ran twelve lands from text alone: 48 candidates, $2.48, all rejected. Without one of my photos the model paints a generic postcard. After that, nothing was generated without a real photo attached.

**Let the photo lead.** Three lands changed completely once photos were attached. Three others came back nearly identical to the rejected round, because a long, specific brief written before the photos overpowered them. With a photo, the brief shrinks to a sentence about the scene.

**Not every card in oil.** A warm oil-and-gouache look suits 60 to 70% of the set. The rest break from it on purpose: carved prints, ink line, hyperrealism, graphic posters. Every brief opens by saying which kind it is.

**No hands unless asked.** Hands with no reference come out old and weathered. An object card is a hero shot of the object.

**Never invent props.** Props come from the card, the story or me.

**Check every reference photo for extras.** One photo showed two knives, and the art painted two.

**A small face in a big picture won't survive a touch-up.** The fix that worked on the commander: paint a close-up portrait in the card's technique, blend it in, then repaint the whole image once with the patched version as the only reference.

## One brief

This is part of the brief for The Golden Gate, a land. Three of my photos of the bridge went with it.

<div class="sm-gallery sm-cards"><figure><a href="../cards/074.webp"><img alt="The Golden Gate" height="504" loading="lazy" src="../cards/t/074.webp" width="360"/></a></figure></div>

> **Treatment (core).** An epic atmospheric oil painting of a landscape: luminous and vast; visible, confident brushwork, matte; soft, glowing edges where the fog meets the light, crisper detail on the nearest tower; deep aerial perspective. Calm, grand and full of air. Not a photograph, no 3D render, no glossy finish.
>
> **Moment.** A clear early morning over the Golden Gate. A thick sea of fog fills the strait from shore to shore and hides the water, the roadway and both ends of the bridge; only the two great towers rise out of it into the sunlight.
>
> **Never.** People, cars, boats or ships; the city skyline in detail; words, letters, numbers or signs; a frame or border; glitter, sparkle, lens flares or sunbursts; neon or a glow effect; a storm or dark sky; a photographic look.

## The type is not AI

An image model will happily misspell a card. So the model never touches the words.

Code renders the whole card first: every letter, mana symbol and line of rules text. The polish pass then goes over the frame and the legendary crown only. Everything else is pasted back from the render, black border included, and QA fails the card if a single kept pixel changed.

## Print

- **Size:** 63 x 88 mm, the exact Magic card.
- **Files:** 1500 x 2100 pixels at 600 dpi for the trimmed card, plus versions with bleed at 300 and 600 dpi for printers that want it.
- **Bleed:** solid black, to match the black border, so a slightly off cut never shows white.
- **Check:** a true-size home print with crop marks, at 100%, before approving.

The 100 fronts and the back were uploaded on 9 December 2026.
