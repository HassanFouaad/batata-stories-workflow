# Twelve looks, one family

A look is how a film is painted. Choose one at the board stage and keep it from the first shot to the last. The owner chose twelve. They live in `library/looks.json`, so the painter and the camera stand read the same words.

| Key | Use it for |
|---|---|
| `dark-novel` | **The main look.** Crime stories, ancient Egypt, anything told at night |
| `science-page` | **"Did you know" and "what happens if you don't wash for 30 days"**: the body, food, sleep, dirt |
| `ink-comic` | clever plans, thefts, escapes, tricks |
| `engraving` | true events of the last three centuries: trials, shipwrecks, epidemics, frauds |
| `noir` | interrogations, betrayals, a liar about to be caught |
| `woodcut` | folk tales that turned out true, legends, curses |
| `pencil` | quiet, tender or funny stories, childhood, a letter |
| `oil` | kings, religion, war, love, grief |
| `flat-poster` | big simple ideas, money, travel, quick lists |
| `paper-shadow` | disappearances, a person nobody can describe, a child in danger |
| `tomb-wall` | a myth or a dream inside an Egyptian story, short films about ancient Egypt |
| `manuscript` | the medieval Arab and Islamic world |

Choose the look that makes the decisive event easiest to read. Test a short action or reveal before ordering a batch. A painted reference can teach staging across all themes without dictating their color or lighting.

## Motion by theme

Read the selected `motion` entry in `library/looks.json` before planning assets. Record the action and the reason for each lighting change. The renderer uses the depth coefficient on separate layers with `deep`. It cannot create layers, performance or lighting from this text. New stands start without automatic dust or handheld drift. Set effects on individual shots where motivated. Existing stands without `preserve_shapes` keep their prior defaults.

| Look | Depth | Action | Light and effects |
| --- | ---: | --- | --- |
| `dark-novel` | 0.78 | Pass a foreground guard, settle on the workers, cut to the raised fist. | Keep the moon rim stable. Firelight falls off with distance. Release embers on the cut. |
| `science-page` | 0 | Lock the diagram. Reveal the cross section, then advance one measured change at a time. | Keep the paper white. Use a single amber highlight to follow the cause. No sparks or haze. |
| `ink-comic` | 0.24 | Hold a suspicious glance. Snap to a drawn hand pose, then cut to the reaction. | Use a dark ink wedge and one brief impact mark. Keep speech and faces clear. |
| `engraving` | 0.12 | Track along a ruled line and cut to a larger, separately drawn detail. Keep hatching registered. | Use paper value and pooled ink. Avoid glows, flicker and fine line shimmer. |
| `noir` | 0.65 | A door opens and its moving shadow reveals the eyes. Hold the face as the witness looks away. | One hard source, crisp cast shadow and deep negative space. End inside the shadow. |
| `woodcut` | 0 | Use strong profile poses in measured cuts. Repeat a shape at a different scale to change its meaning. | Keep ink edges sharp. Swap a light and dark block at the turn. Avoid smooth gradients. |
| `pencil` | 0.08 | Keep the paper still. Draw the glance, a hesitant pause, then the hand letting go. | One soft contact shadow under the hand. Preserve graphite texture and avoid camera shake. |
| `oil` | 0.32 | Hold a composed group. Move slowly past a sleeve toward one face, then let the gaze change. | Use broad reflected light and soft shadow edges. Retain brush texture in the highlights. |
| `flat-poster` | 0 | Move discrete symbols on a grid. Align them, pause, then cut to the comparison. | Keep fills flat and borders crisp. Use a single color change to identify the exception. |
| `paper-shadow` | 0.95 | Slide a near cutout past the middle plane. Reveal the same road without the figure. Hold the empty space. | Backlight the paper edges. Attach cast shadows to their cutouts and keep the distant glow steady. |
| `tomb-wall` | 0 | Keep all figures in profile. Move along a register, then switch to the next drawn gesture. | A grazing strip of light may reveal the wall texture. Keep the painted wall flat. |
| `manuscript` | 0 | Reveal the border, then the court and finally the messenger. Cut between drawn poses within the page. | Let gold catch one passing highlight. Preserve the tilted architecture and avoid perspective travel. |

## How to use one

1. Choose by what the story needs to show, not by what you haven't used yet. Write the key in `treatment`, and in `treatment_why` one thing that only this look can show. For example: "his face is lit from one side only while he lies, and the other half stays black".
2. Put the same key in `look`, in `stand.json` and in `pictures.json`.
3. Copy `paint` and `frame` from the library, whole, into the first message to the painter ([painter](../skills/painter.md)). Don't shorten them. "No white corners", "five fingers" and "no lettering" each stop a fault that painters really make.
4. The stand reads the rest by itself: the colour of the page, the brush edges, the grain, the dust, the band under the captions.

## What stays the same in all of them

A viewer should know our film before the name appears. So the look may change, and these never do:

- **A clear focal point.** In a painted room, light can direct the eye. On a diagram, let contrast do the same work.
- **One red thing.** Every look's words ask for one small red accent. Decide which thing it is, for example the thread on the mother's headscarf, name it in every request, and let nothing else be red. The eye goes to it, so it's your pointer.
- **Real people.** True proportions, faces that think, five fingers. Also in the poster and in the woodcut.
- The same captions, the same voice, the same rules for movement ([motion](motion.md)), and the paper cone at the end ([identity](identity.md)).

The film doesn't have to look like paper. Never mix two looks to be interesting. One exception: a story inside the story, such as a dream or an old book somebody opens, may have its own look for as long as it lasts.

## The looks one by one

### Dark graphic novel, `dark-novel`

**Ask for:** hard cold moonlight on heads and shoulders, hot amber on faces and chests, black brushwork in the shadows, edges that fall into black ink.
**The stand adds:** black brush edges, dark corners, warm dust, a glow round flames. Fire, smoke, embers and mist all look at home here.
**Watch out:** the words paper, watercolour, sketch and splash bring white corners. "Moonlight from the upper left" paints a moon in the upper left, so say "cold rim light, the moon out of the picture" when you don't want one.

### Science page, `science-page`

**Ask for:** one real person, large, with a face that shows how it feels, and round close-ups with a double outline: skin, a hair, a germ. Ask for all of them in the upper half, beside and above the head. Carry painted detail below the captions.
**The stand adds:** a clean cream page and a strip of dark ink under the captions. No dust, because light can't shine on a pale page.
**Watch out:** bright particles disappear on pale paper. Bring one detail into view when the voice names it. Keep the page edges outside the crop.

### Inked comic, `ink-comic`

**Ask for:** black outlines that swell and taper, flat colour with halftone dots, a clear action you understand in half a second.
**The stand adds:** black brush edges, a little dust, less glow, so the flat colours stay flat.
**Watch out:** painters add speech balloons and panel borders by themselves. The words in the library forbid both. If a thin white margin appears, ask again. Pose changes can be quick here, because the style already exaggerates.

### Old engraving, `engraving`

**Ask for:** every tone built from fine curved lines, sepia ink on tan paper, colour only in the fire and in the red thing.
**The stand adds:** a brown page, dark edges, very little glow.
**Watch out:** fine lines shimmer during a move. Keep the camera slow and the zoom under 1.1. Label the drawing as an illustration if its date might be mistaken for evidence.

### Black and white noir, `noir`

**Ask for:** pure black and white, half of every figure swallowed by shadow, a thin white rim on heads and shoulders, colour only in the lamp and the red thing.
**The stand adds:** black edges, more grain, a strong glow on the lamp.
**Watch out:** when everything is dark, hands disappear. Say where the hands are and that light falls on them. It suits a film whose hidden half matters. For a warm story it's cold.

### Woodcut, `woodcut`

**Ask for:** bold carved lines, big black areas, three inks only: indigo, amber, red.
**The stand adds:** black edges and grain.
**Watch out:** small feelings get lost, because a face is only a few cuts. Tell the story with bodies and shapes, and go close when a face has to matter.

### Pencil on paper, `pencil`

**Ask for:** soft hatching that follows the form, hair in strands, a thin blue-grey wash, amber watercolour only where the lamp reaches.
**The stand adds:** a pale page, no brush edges, a strip of dark ink under the captions, no dust.
**Watch out:** the same as on the science page: light effects don't show. Its strength is a face and a hand, so stay close. [Faces and paper](pencil.md) has more.

### Dark oil painting, `oil`

**Ask for:** one warm light out of deep brown darkness, thick brushstrokes, cloth with weight, lines and pores in the skin.
**The stand adds:** near-black edges, a warm glow, slow dust.
**Watch out:** it wants slow shots. A quick pose change looks wrong in oil, so hold longer and let light and breath do more of the work.

### Flat poster, `flat-poster`

**Ask for:** large simple shapes without outlines, a few flat colours, a long hard shadow.
**The stand adds:** very little: no brush edges, a light glow.
**Watch out:** flat people turn into icons. The words ask for eyes, brows, a mouth and five fingers, and you still have to check. This look is the easiest to read on a small phone.

### Paper shadow theatre, `paper-shadow`

**Ask for:** black cut-out shapes in profile, thin lit lines cut through them, layers of torn coloured paper, light from behind.
**The stand adds:** more depth between near and far layers, a strong glow.
**Watch out:** there's no face to act with. Fill the pose with black in your head: is the action still clear? Keep daylight between arm and body. This is the look for a child in danger or a real victim, because nobody's face has to be shown.

### Egyptian tomb wall, `tomb-wall`

**Ask for:** flat mineral colours on cracked ochre plaster, figures in strict profile, lamplight from one side.
**The stand adds:** a brown page, soft dark corners, warm dust.
**Watch out:** figures in profile can't act with their faces, so a whole story about real people belongs in `dark-novel`. Painters like to add rows of picture signs. We can't check what they say, so they stay out.

### Illuminated manuscript, `manuscript`

**Ask for:** flat opaque colours, fine dark outlines, a deep blue night with small gold stars, gold leaf for the fire.
**The stand adds:** a dark page, light edges, a small glow.
**Watch out:** the tilted perspective makes depth hard to match. Use a deliberate hold or two separately drawn poses. Never ask for a holy person or verses.

## A page that thinks

These small tricks made earlier films feel clever. The owner likes them. Use one or two in a film, each because it says something. They come on top of living shots, never in place of them. A row of still pictures with a slow zoom is a slideshow, and YouTube's rules name slideshows among the things it won't pay for.

**A photo that slides in, tilted.** The painting behind goes darker and soft, and the photo lands with a small jolt. Ask the painter for "a small old photograph with a cream border, seen from straight above, alone on one flat, even, pure magenta colour (#FF00FF)", bring it in as `photo`, and cut it out:

```powershell
.\Batata.ps1 cut $film key photo
```

It's laid twice. The first one is black and blurred, a little lower: that's its shadow.

```json
{"shots": {"photo": {
  "knock": [{"when": 27, "power": 5}],
  "plates": [
   {"file": "art/plates/desk-a.jpg", "past": {"sides": "b"}, "gain": 0.55, "blur": 4},
   {"file": "art/layers/photo.png", "about": [0.5, 0.3], "when": 18, "gain": 0, "blur": 14,
    "go": [{"when": 18, "shift": [0.72, -0.035], "turn": 14}, {"when": 27, "shift": [0.02, 0.015], "turn": -5, "ease": "over"}]},
   {"file": "art/layers/photo.png", "about": [0.5, 0.3], "when": 18,
    "go": [{"when": 18, "shift": [0.7, -0.05], "turn": 14}, {"when": 27, "shift": [0, 0], "turn": -5, "ease": "over"}]}
  ]}}}
```

**A stamp that comes down.** It starts large and lands small, and the picture jolts on the same frame. Put the kit's `stamp-thump` on that frame too. The red ring goes on magenta like the photo, and it carries no words: words are `texts`.

```json
{"shots": {"photo": {
  "knock": [{"when": 44, "power": 9}],
  "plates": [
   {"file": "art/plates/desk-a.jpg", "past": {"sides": "b"}},
   {"file": "art/layers/ring.png", "about": [0.59, 0.29], "when": 40,
    "go": [{"when": 40, "size": 1.8, "turn": -4}, {"when": 44, "size": 1.0, "turn": -12, "ease": "slow_out"}]}
  ]}}}
```

**A round close-up that pops up** when the voice names it. Ask for the page with the circle, then for "exactly the same page again, without the circle at the upper left: only the empty cream page is there". Bring them in as `page` and `page-empty`, cut the circle out, and let it grow about its own middle:

```powershell
.\Batata.ps1 cut $film lift page page-empty --as skin --only "0.02,0.13,0.4,0.25"
```

```json
{"shots": {"skin": {
  "plates": [
   {"file": "art/plates/page-empty.jpg", "part": "man"},
   {"file": "art/layers/skin.png", "part": "circle", "about": [0.22, 0.26], "when": "w14",
    "go": [{"when": "w14", "size": 0.1}, {"when": "w14+8", "size": 1.0, "ease": "over"}]}
  ]}}}
```

**A counter.** Three rows of `texts` in one box, one after the other: «يوم ١», «يوم ٧», «يوم ٣٠». Each needs a `claim`, or a `device` that says why it's there, such as "counts the days of the story". A text stands on the screen and doesn't move with the painting.

**A map.** Ask for "an old hand-painted map seen from above, a river, a road and four small villages, no words and no letters". Let the camera travel along the road with `move`, and let a red ring land on the place. Names are `texts`, and while a name stands there the camera rests. Check the geography against a source: a map is a claim.

**A running motif.** One small thing comes back three times and means more each time: the same pencil, the same knot, the same empty hook on the wall. Decide it at the board stage and write it into three requests.

**Two panels** for two versions of one event. Ask the painter for one picture split by a rough black line, both halves in the upper half of the frame. The first one is on the right, because Arabic eyes start there. Never put two things side by side if that says one caused the other and nobody has proved it.

## Go deeper

- [Places people can walk through](museum.md): when the viewer has to see where everybody is.
- [Faces and paper](pencil.md): when the turn happens on a face, in a hand or on a document.

## Add a look

Paint one test picture. Show the owner, and add it only when they say yes. Then write its entry in `library/looks.json` with the same six keys as its neighbours: `name`, `use`, `paint`, `frame`, `example`, `stand`. Keep the one amber light and the one red accent in the words. Run `tools/tests.py stand`: it puts every look on a test film once.
