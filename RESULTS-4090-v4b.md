# RESULTS-4090-v4b: workflow v4b (adult "Ilka", stylized 3D animated feature) on the RTX 4090

Amendment A6 (written down BEFORE the first v4b generation; the earlier v4 gate failed and is reported in the README). ComfyUI 0.42.1 on one RTX 4090, core nodes only, `consistent_character_v4b_api.json` (85 nodes, `build_workflow.py --v4b`, prefix `cc4b/`), 1 try per shot, 13 of 13 runs ok, 0 retries. Same models as v1-v4, no download. Machine-readable: `results-v4b.json`, `gate-v4b.json`, `face-4090-v4b.json`.

## Result in one line
**Gate PASSED (G1 and G2). v4b N = 6 of 9 under the unchanged rule: not LOW (cutoff N <= 5).** Failures: scene 3 (profile, 0.342), clip 2 (a false "face" box on the sun and sea in 3 of 30 frames, 0.016) and clip 3 (lowest frame 0.366, 0.004 under the 0.37 floor).
Same N as v3 (6/9), but a different face and shots, so it is not a like-for-like comparison.

## Gate (A6)
Gate job: 300 s, peak 23,792 MiB whole card, 25.9 Wh, rc 0.
- **G1 (YuNet >= 0.75 AND box >= 4 % of the image): PASSED on the first candidate, seed 1001.** YuNet score **0.886**, box 450 x 525 px at (429,264) in the 1328 x 1328 image, 13.4 % of the image area (`gate-v4b.json`; the box is the face, checked by eye). Kept reference = `out-4090-v4b/kept_ref.png`. Under the old A5 bar (0.9) it would have failed again; 0.886 is above the new 0.75 bar only.
- **G2 (both controls below 0.37 against the kept reference): PASSED.** C1 (seed 1201, a different adult woman, ash-blonde pixie, green eyes, rust-red coat): **0.080**. C2 (seed 1202, man of about fifty, grey beard): **0.218**. Both well under the floor 0.37 and the line 0.45: AuraFace does separate different stylized characters here (n = 2 controls, one seed each; a wider test is not measured).
  Note: at the 0.75 detection threshold YuNet found no box on C2; the scorer's own detector (threshold 0.5) found and embedded it, which is how the similarity was computed. C1 YuNet 0.820 (box 13.9 %). Not a gate input (controls are only scored by the scorer).
- Review: `review/v4b_gate.jpg` (reference | C1 | C2 with similarities).

## Face result, v4b (reference = seed 1001, `out-4090-v4b/kept_ref.png`; scenes seeds 2001-2006, clips 3001-3003)
| shot | mean | lowest | verdict | frame lock by eye (subjective) |
|---|---|---|---|---|
| scene1 misty path, 3/4 | 0.588 | 0.588 | PASS | one person; faces left, three-quarter; waist-up, head about a quarter of the height (asked a fifth), left of centre; open valley and sun on the right; really a new place. Scored box on her face (3.1 % of the image, 0.919) |
| scene2 tavern | 0.655 | 0.655 | PASS | one person; looks down at the sketchbook, near three-quarter (not front-on); chest-up, right third, head about a third; lantern at left, below her chin line, moonlit window behind. New place. Box on face (4.2 %, 0.911) |
| scene3 forest rain, profile | 0.342 | 0.342 | FAIL (0.108 under the line) | one person; clean profile facing left, leaf umbrella, rain and moss; but she is small (head about 1/5, face box 1.1 % of the image), skin and hair read darker than the reference. The box is on her face (0.898). Identity weakest in profile |
| scene4 golden close-up | 0.579 | 0.579 | PASS | one person (two tiny silhouettes far away on the cliff top at right: background, not people in frame, but a purist could count them); face about 47 % of the height, centred, sun left, scarf at the bottom. Matches the lock. Box on face (9.5 %, 0.925) |
| scene5 ruins, moonlit | 0.774 | 0.774 | PASS | one person; thighs-up (asked knees-up), front-on, head about 1/7, left of centre; lantern in her hand at hip height, moon behind a column at left (visible, "out of frame" not obeyed) but far from her face. Box on face (2.0 %, 0.937). The torch trap of v3 did not recur |
| scene6 snowy pass, wide | 0.505 | 0.505 | PASS | real wide shot; one person; full figure about 38 % of the height (asked one third), lower right third, fortress at left, scarf blowing. Face tiny (box 0.58 % of the image, 0.929) yet scored. Box on face |
| clip1 tavern smile (from scene 2) | 0.625 | 0.497 | PASS (30/30) | she looks up and smiles, finishes with a closed-eye beam; the lantern at left slides and changes shape between frames (prop drift) |
| clip2 cliff, eyes widen (from scene 4) | 0.579 | 0.016 | FAIL (30/30 detected) | by eye the identity holds and the eyes widen with a gasp in frames 0-16, then she relaxes into a worried/sad look instead of holding the amazed one. The lowest 0.016 (and 0.03, 0.02, 0.05 in 3 frames): YuNet also finds a false face box on the sun and sea (-9,217, 358x434, score 0.569) that is larger than her face box (526,115, 260x322, 0.928); the scorer takes the largest box (same class of trap as v3's torch). Counted FAIL under the rule, not rescored. Not measured: the result with her face as the scored box (all other frames 0.56-0.71 from `diag-v4b-clips.json`; do not quote as a result) |
| clip3 head turn (from scene 1) | 0.565 | 0.366 | FAIL (0.004 under the floor; 30/30 detected) | the turn works: three-quarter looking out, then front-on with a small smile by about frame 48; she moves from medium to chest-up. The lowest frame is early in the turn (frame 8, three-quarter). One person throughout |
| **N of 9** | | | **6** | |

Mean of the nine shot means: 0.579 (not a rule quantity). Person count: no duplicate or twin in any scene or clip. Frames with the scored box not on her face: only the 3 sampled clip2 frames above (diagnosis: `diag_clips_v4b.py`, `diag_scenes_v4b.py`, `review/diag_v4b_*.jpg`); in all six scenes there is exactly one box and it is her face.
Not measured: another seed per shot, other characters, a rescore with the false box excluded, whether the 0.75 G1 bar matters (the kept candidate was the first one tried).

## Look read (subjective)
**Premium animated feature, not cheap AI 3D, with caveats.** Light has named sources and colour scripts (peach and lavender dawn, amber lantern vs blue moon, emerald rain, orange sunset, indigo ruins, ice-blue snow), the teal coat and mustard scarf pop in every shot, wool and knit texture is real, skin glows at the ears, eyes are wet with one catchlight, no scar, no spot, no uncanny mark. Weak points: the face template is a little generic and smooth, the lantern and the leaf are slightly soft, hair length varies shot to shot (bob in the reference, shorter in scene 1), the face is small in scenes 3 and 6, clip 2 loses the amazed look.
**Adult: yes.** In the gate sheet and in all six scenes she reads as a woman of about 25-30 (defined jaw and cheekbones, oval face, eyes enlarged but not child-sized), not the 10-12-year-old of v4; the cliff close-up (scene 4) is the youngest-looking frame, still adult.

## Times and VRAM (4090)
| step | runs | wall s per run (server) | peak VRAM MiB (whole card) | energy Wh per run |
|---|---|---|---|---|
| Reference candidate + 2 controls, Edit 2511 text-only 1328x1328, 40 steps | cand1001, C1, C2 | 103.9 (cold), 95.2, 95.0 | 23,792 / 23,792 / 23,568 | 8.67, 8.58, 8.57 |
| Scenes, Edit 2511 40 steps 1280x720, 1 reference image | s1..s6 | 217.9 (includes the switch from 1328 reference to the scene sampler and the first encode), 113.6, 113.2, 114.0, 113.2, 113.9 | 23,568-23,856 | 10.06-10.13 (s1 18.90) |
| Clips, Wan 2.2 14B I2V fp8 4 steps, 1280x720, 81 f | v1, v2, v3 | 184.8, 183.4, 183.4 | 23,952, 22,512, 21,936 | 15.29-15.51 |
- Batch job: 1,347 s, peak 23,952 MiB, peak 368 W, 115.5 Wh, rc 0. Gate job 300 s, 25.9 Wh. Total GPU task: 300 + 1,347 = 1,647 s (27.5 min), 141.4 Wh.
- Cost: no sourced rented-GPU hourly price chosen: not measured in money.

## Deviations and incidents, stated up front
1. The reference-prompt Tone clause "a young explorer" was left as in A5 on purpose (brief: keep everything else); in the output she is an adult.
2. Joined prompt text as in v4: only the first letter after each label capitalised versus the look notes.
