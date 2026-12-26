# Phase 3.7: casual balance and playtest protocol

## Goal

The prompt should be easy to understand and easy to answer correctly. The
challenge should be recalling a less obvious valid answer under time pressure.
A South Indian cultural slot keeps the local identity while most questions
use everyday categories. Specialist filmographies, narrow locations and
smaller traditional-category pools remain available for explicit themed dives.
There are 21 eligible ordinary prompts (20 broad prompts plus Indian states).
That is enough for a pilot, not enough for long-term daily variety.

## Rarity research and limitations

This release uses editorial-recall policy v2. We are distinguishing **validity**
(a candidate belongs to the category), **recognition** (someone knows the
candidate), and **spontaneous recall** (someone thinks of it for the prompt).
Neither web result volume nor vocabulary frequency is a substitute for the
last of those. Tier labels are relative estimates within each question, not
an assertion of a particular probability or an artificially uniform quota.
The previous estimate table made higher tiers unreachable in casual games.

Research consulted for the approach and selected examples:

- [Van Overschelde, Rawson & Dunlosky (2004), updated category production norms](https://doi.org/10.1016/j.jml.2003.10.003): actual category-member production data; the respondents were from the United States, so their ordering should not be carried over wholesale to an Indian audience.
- [Brysbaert et al. (2019), word prevalence norms](https://pubmed.ncbi.nlm.nih.gov/29967979/): prevalence measures whether people know a word, not whether they would pick it in this particular game.
- [Category exemplar production norms for Hong Kong Cantonese (2021)](https://www.frontiersin.org/journals/psychology/articles/10.3389/fpsyg.2021.657706/full): reinforces the need for locale-specific exemplars.
- [Typicality and production research](https://pmc.ncbi.nlm.nih.gov/articles/PMC2266818/): category membership can be valid while the member is atypical.
- [ICAR: underutilized arid fruits](https://epubs.icar.org.in/index.php/IndHort/article/view/87851) and [TNAU: commercial and lesser-known fruits](https://agritech.tnau.ac.in/horticulture/pdf/tech_bulletin/national/Checklist_of_CommercialFruits-18-01-13.pdf): support treating phalsa and karonda as valid lesser-known fruit candidates, but do not measure player recall.
- [India Ministry of Youth Affairs and Sports: indigenous sports](https://www.pib.gov.in/Pressreleaseshare.aspx?PRID=2036941&lang=2&reg=48): validates examples such as mallakhamb and silambam. Silambam may be particularly familiar to Tamil players and is not automatically a deep cut.
- [Spices Board, India: recognized spices](https://www.indianspices.com/sites/default/files/spices%2520list%2520under%2520purview%2520of%2520spices%2520board.pdf): confirms such candidates as long pepper, galangal and juniper berry.

The existing catalog's manifest contains factual source references for every
category. The new editorial pass explicitly selects high-tier candidates for
each ordinary prompt and revises some regionally familiar answers downward.
It is **not** a completed empirical study of all 2,932 answers. The older
specialist tiers and much of the ordinary middle tiers remain provisional.
The precise distinction between Rare and Trench is a design hypothesis to
test with real players. Trench is now available as an estimate, labelled as
such on receipts, separate from a measured Trench. Measured scores still
use unmodified frequency-wilson-v1 and the existing sample-size policy;
conservative confidence bounds can limit the highest measured tier at
small sample sizes. No observations or measured frequencies are invented.
Old frozen estimate v1 receipts are supported unchanged.

Answer validity is still catalog-backed; the 121 new reviewed variants are
question-scoped and explicitly mapped to canonical IDs. Legitimate but missing
answers need review. Exact matches and known synonyms are immediate, one
clear suggested spelling is filled for explicit Enter confirmation (no
timer restart), uncertain matches require a choice, and unknown text never
earns an automatic score. Version bumps for affected questions protect
previously frozen rounds.

## Pilot (ask 4–8 friends, no account or personal info needed)

1. Start a fresh local playtest database (see README). Each person plays a
   complete dive once, without being shown the answer bank. Use a separate
   browser profile or guest device for each person. Practice is useful for
   unscored experimentation; daily rounds record accepted observations.
2. Ask each person for one spontaneous answer per prompt, then allow the
   normal timer and strategy. Don't explain which answers are rare in advance.
3. For each round record: anonymous participant code, prompt, raw submission,
   whether it was recognized, shown tier, whether that tier felt surprising or
   wrong, and a rough reveal-satisfaction rating (1–5). Include skipped prompts
   and missing aliases rather than counting only successes. Avoid names,
   phones, emails, bearer tokens and other personal details.
4. Ask the player: which prompt was unnecessarily difficult? Which valid
   answer failed? Did the reveal feel too slow or too quick? Which reward was
   most satisfying? Would they choose to play again tomorrow?
5. Review candidate aliases and tier disagreements before revising the estimate
   policy. Do not treat a handful of testers as representative frequencies.
   Use same-question distinct participants for measurement, recruit across
   Tamil, Malayalam, Telugu and Kannada speakers, and keep synthetic tests
   isolated from genuine calibration.

Initial pilot targets (design goals, not measured outcomes):

- Most players can answer at least five of seven prompts.
- Every ordinary prompt offers viable uncommon, rare and trench choices.
- A known alternate spelling never changes the score for the same answer.
- Valid-answer false rejections are logged, reviewed and reduced.
- Correct-answer descent lasts roughly 1.7–2.8 seconds; the player controls
  the next prompt, and its timer never begins during a reveal.
- At least half of testers voluntarily choose another dive.

Report uncertain or invalid candidate classifications, not just scoring
complaints. Reassess difficulty and rarity after the pilot; don't add more
game systems until these basics feel satisfying.

## Phase 3.7.1: first real-playtest feedback

The player requested a slower descent, visible corrections immediately above
the input, brighter rarity colours, and selected Latin-script Tamil, Malayalam,
Telugu, and Kannada names. The score-driven descent is now 1.7–2.8 seconds
for normal earned rewards (reduced motion still settles immediately). Clear
single suggestions are filled and shown in a prominent confirmation button
above the answer bar; the player may explicitly tap it or press Enter.
Multiple suggestions remain choices. No timing window is extended.

The player's missing answer "thattu vada set" was confirmed as the distinct
Salem street food [in the district diagnostic report, p. 70](https://tamil.vkp-tnrtp.org/wp-content/uploads/2023/06/SALEM-FINAL.pdf)
and [regional reporting](https://www.thenewsminute.com/tamil-nadu/thattuvaddai-set-humble-dish-now-inextricably-linked-salem-s-identity-81105).
It now maps to Thattu Vadai Set (provisional Rare). Plain vada and thattai
remain distinct answers. Additional verified snacks are supported by the
Karnataka, Kerala and Telangana tourism references in the manifest.

Added 16 canonical answers (12 snacks, four fruits) and 234 explicitly
mapped variants, with revised snapshots for the affected questions. The
[IGNOU food-name appendix](https://egyankosh.ac.in/bitstream/123456789/14684/1/Section-6.pdf),
[Indian gooseberry pharmacopoeia entry](https://pcimh.gov.in/showfile.php?lang=1&level=1&lid=608&ls_id=797),
and [IISc India Flora Online curry leaf entry](https://indiaflora-ces.iisc.ac.in/herbsheet.php?cat=13&id=8023)
provide lexical reference points. Ordinary spelling variants were selected
editorially and still warrant native-speaker review; this is not a complete
four-language dictionary or unrestricted translation engine. Aliases
never receive a different rarity tier from their canonical answer. Newly
published daily dives and practice use the expanded bank; past frozen daily
rounds deliberately retain their original question and answer set.

## Phase 3.7.2: correction placement and pacing

The correction notice is now a separate panel above the answer dock. It
shows the original entry and suggested canonical answer on the same line.
The player must confirm the correction by clicking it, pressing Enter,
or submitting the edited answer. Multiple possible matches are still
presented as choices. The notice clears on editing or advancing.

The score-driven descent now lasts 2.6–4.2 seconds, proportional to the
earned depth. Zero-depth changes and reduced motion still settle
immediately. The next question remains gated behind the reveal and
the next-prompt button, not the elapsed animation time.

## Phase 3.7.3: living ocean and open-water rarity reveals

The floating reward card and its background, border and shadow are removed.
Five hand-drawn Canvas emblems distinguish the verified tiers: Pearl (Obvious),
Sea fern (Familiar), Lantern jelly (Uncommon), Radiant bloom (Rare), and
Abyssal crown (Trench). Starter and unranked answers do not acquire a rarity
emblem. Rare and Trench trigger larger ocean-wide, fading light currents and
particles on arrival; no extra wait after the 2.6–4.2 second descent.
Progress remains visible in the header during both prompts and reveals, with
the current slot resolved at arrival. The independently colored depth and
score counters now distinguish the moving depth and confirmed score; the
score updates when the reveal settles.

The water darkens continuously from the shallow teal through a midnight blue
to a near-black violet. Shoals thin out, lantern organisms and filament
colonies appear, and canyon walls close in at abyssal and hadal depths.
All marine features are original procedural Canvas drawings. Reduced-motion
players still settle instantly with static emblems and no celebration motion.

Locally hosted Space Grotesk (interface) and Cormorant Garamond (Latin rarity
titles) provide the new typography. Both are SIL Open Font License 1.1 fonts;
license texts are bundled in frontend/fonts. The latter is subset for its
English labels. Non-Latin answer text uses the system font fallback. No
external font request or asset service is required.

### Playtest catalog correction: Unicycle

The road-vehicle prompt accepts Unicycle (and three reviewed variants:
Unicycles, One-wheeled cycle, One-wheeled bicycle). The
[International Unicycling Federation road racing rules](https://unicycling.org/rulebook/road-racing/)
support its eligibility. The provisional Trench tier is an editorial recall
estimate, not a surveyed frequency. The road-vehicle question is now version 3
with 51 canonical answers. Previously frozen dives retain their version 2
catalog; new publications and eligible practice use the corrected catalog.

## Phase 3.7.4: broad everyday answer-bank audit

All 21 ordinary prompts were audited. Added 264 canonical answers across
18 open-ended prompts, and a net 400 answer aliases across all 21 (401 additions,
one removed alias). The three finite geography prompts gained alternative
names only: no extra countries/states were invented. The catalog now has
3,197 canonical answers and 2,625 aliases, including generated film-title
variants. Vehicle types increased from 51 to 70, Indian snacks from 83 to
100, kitchen items from 69 to 85, and sports from 81 to 101.

The expansion is editorial, based on a gap review of the existing lists and
category references. New reference IDs in the manifest include Film Birmingham,
Screenwest, the Royal Horticultural Society, University of Florida IFAS,
Tamil Nadu Agricultural University, Kerala Tourism, Incredible India, Purdue
Extension, the Spices Board, IGNOU, and specialist vehicle and cycling guides.
Individual sources are attached for several regional / uncommon additions.
Category references are not evidence of how often a player will recall a
particular answer. The source review is not an exhaustive ground-truth check
of every answer or a complete multilingual dictionary.

Two formerly conflated sweets (Khaja and Kakinada kaja) now resolve to
separate canonical IDs. All previously existing canonical IDs and estimated
tiers are preserved. Each revised prompt increments its question version;
prior daily snapshots remain immutable. Rare and Trench classifications are
still provisional recall estimates, not Kaggle-derived probabilities.
A future licensed dataset of real free-text answers per exact prompt (with
anonymous respondent or aggregate counts) could inform calibration. Random
catalogs or market/production statistics cannot establish player recall.

Additional regressions exercise all 21 prompt types and an API dive with
seven newly accepted answers, including aliases and multiple rarity levels.


## Phase 3.8: Discovery Journal playtest

Twelve original Canvas illustrations and twelve explicit unlock objectives:
six depth milestones (100, 500, 1,000, 2,500, 4,000 and 6,000 metres), four
rarity goals (Uncommon or better, Rare or Trench, Trench, two Rare/Trench
answers in a single dive), and two mastery goals (three Uncommon-or-better
answers, all prompts correctly answered in a completed dive of at least
seven prompts). These are collection objectives, not actual habitat depths.
They are initial balance decisions for playtesting; the collection can
expand later without replacing existing specimen IDs.

The journal is cosmetic, browser-local and available from the surface and
the results page. Each unlock is unique; repeating a reward or viewing a
completed card again does not duplicate it. Practice counts for discovery
only, never for daily scores, rarity observations or streaks. A discovery
appears after the depth settles, and the result screen lists new creatures.
The next-prompt control is not delayed by journal art or celebration.

Playtest checklist:
- Open the empty journal, inspect locked goals, return to the surface.
- In a practice dive, earn at least 100 m and confirm Moon jelly appears at
  reveal; finish the dive and open the collection from results.
- Reload the same origin and check the specimen is still unlocked.
- Replay a qualifying dive; previously discovered species should not be
  announced or counted again. A newly satisfied goal should unlock normally.
- Check at narrow phone widths and with reduced-motion enabled.
- Test a Rare or Trench answer, then verify that the score and next-prompt
  button are unchanged by the discovery.
- Verify the existing daily scorecard, timer and rarity display still work.

The journal is stored in localStorage; it is not synchronized between
browsers, devices or accounts. If storage is blocked, the in-memory journal
remains usable until reload and displays a storage warning. It is not a
server-authoritative achievement system and is deliberately unsuitable for
competitive leaderboards. The UI uses stylized illustrations, not biological
identification plates.


## Phase 3.9: ocean exploration (historical; superseded by the trench scene)

Five distinct, continuously blended biomes now have unique world-space
flora, fauna, landmarks and terrain. Sunlight features a kelp garden and
coral ledges; Twilight has jelly blooms and comb shapes; Midnight adds
lanternfish schools, anglerfish and light colonies; Abyssal introduces
hydrothermal chimneys, pale glass sponges and subtle warm plumes; Hadal
closes in with layered mineral walls, anemones and occasional pale life.
Far creatures use a slower parallax projection. Zone crossings show
subtle depth boundary lines and desktop labels. All visuals are original
Canvas illustrations of a fictional ocean, not scientific habitat maps.

The world is generated from a deterministic seed. Daily challenges use
their frozen challenge ID (a resumed daily sees the same layout). Fresh
practice dives choose a new seed. About 42% of seeds offer a single
optional visual sighting at a fixed depth; it appears only if reached.
No collection objective, score, depth, rarity estimator, timer or API
changes are involved. The existing 2.6–4.2 second descent and immediate
next-prompt control remain unchanged. The discovery journal still unlocks
through gameplay milestones only. These environmental moments are not
additional journal unlocks or competitive rewards.

Verification checklist:
- Compare scenes in each zone at 115, 620, 1,480, 4,390 and 6,110 m.
- Confirm scenery passes the camera and blended light never produces a
  sharp full-screen flash; verify clear central gameplay area.
- Resume a daily and confirm the same scene seed; start a new practice
  dive and confirm the layout changes, with no new score or time effects.
- Confirm the same zone artwork in portrait mobile and reduced motion.
- Check that a sighting does not interfere with submitting or advancing.
- Watch performance during a whole 1,000 m descent on the target laptop.
