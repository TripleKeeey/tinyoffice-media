# Pacing: why the picture changes every second

check_spec.py enforces the plan before rendering; check_dynamics.py measures the finished video. Fix every error before posting.

## Rules
1. **Frame 0 is the hook.** Title and a character are on screen at 0.0 s (no fade from an empty background); the first visible change comes by 0.5 s.
2. **Short beats, one idea each.** 0.6 to 2.5 s per beat, a cut at least every 2.2 s on average (the pilot: every 0.85 s), never a still picture longer than 1.2 s (hard limit 2.0 s).
3. **Burst, then breathe.** After 3 or 4 rapid beats, give one 1.5 to 2.5 s beat (a card or a talk). Fast is not busy: one focus per frame, one accent colour.
4. **No dead air.** The engine squeezes pauses to about 0.1 s and speeds each voice to about 3.3 to 3.6 words a second. Not faster: past a point fast speech stops helping.
5. **Captions word by word.** 2 or 3 words, white with an ink outline, the active word pink. Hidden on intro and slam beats, where the words are already huge.
6. **The camera never stops.** A push in or out on every beat, a punch on *starred* words, a shake on slams and impacts. Cuts land on the music's eighth-note grid. Transitions: hard cuts inside dialogue and intros, whip and zoom between scenes, a flash into a slam or an intro.
7. **Episodes 20 to 35 seconds; the team pilot up to 45.** Fast, not long: a cut about every second, and every beat earns its place.
8. **Hero entrances.** An intro is a burst in from the side (0.3 s, motion trail, speed lines), a hit on landing (shake, burst ring, sound), then the name slams in under the character. Never cover the face.
9. **Talk, then narrate.** A bubble beat ends the narrator's line, so voices never overlap; the bubble stays up until it can be read.

## Evidence

| Rule | Grade | What the source says | Source |
|---|---|---|---|
| Fast pacing raises attention, up to overload | A | Faster production pacing increased arousal and attention to TV messages; with already arousing content, too fast overloads and memory drops. Reviews find fast-paced, arousing messages linked to attention, recall and comprehension. | Lang, Bolls, Potter & Kawahara 1999, J. Broadcasting & Electronic Media 43(4); Lang 2000 (LC4MP), J. Communication 50; Niederdeppe 2005 review |
| A cut moves attention | A | A cut forces the viewer to reallocate attention to the new shot; Hollywood shot lengths got shorter over decades and their rhythm approached the 1/f pattern of human attention. | Cutting, DeLong & Nothelfer 2010, Psychological Science 21:440; Cutting et al. 2011, i-Perception (160 films) |
| Movement grabs attention | A | The onset of motion captures attention automatically. | Abrams & Christ 2003, Psychological Science 14:427 |
| The first second decides | B | 0.25 s of exposure is enough for significant recall in a mobile feed; people spend about 1.7 s per item on mobile; 47% of a video's value lands in the first 3 s, 74% by 10 s. | Facebook IQ, "Capturing Attention in Feed" (2016, Fors Marsh Group tests); Facebook/Nielsen |
| Fast scene changes on TikTok | B | TikTok's creative guide: fast scene changes draw users in early and raise the chance of an impression. | TikTok Creative Codes (2023) |
| Faster speech, to a point | A | Faster speakers are judged more credible and confident (Miller et al. 1976); across 6 studies (N = 3,958) the gain levels off or reverses at high speeds. | Miller, Maruyama, Beaber & Valone 1976, JPSP 34:615; J. Nonverbal Behavior 2024 |
| Captions 2-3 words, change every 1-3 s, burst then breathe | C | Practice of top short-video editors (Herk Edit Kit, Kevin's montage rules). | tiktok-montage skill |
| These thresholds | C | Our own numbers: the old Day 1 video sat still for 5.9 s with 1 cut in 26 s; the pilot cuts every 0.85 s and moves in 97% of frames. Let the Analyst's numbers tune them. | check_dynamics.py, 2026-12-07 |
