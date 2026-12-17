# Consistent 3D character in ComfyUI without a LoRA

One ComfyUI workflow, open models and no LoRA training: one reference picture of a made-up character, six new scenes and three video clips,
each checked against the reference by a face rule written before the first run.
Brand: Grawwww. Video: https://youtu.be/sAA-vPLvIQU

The video was sponsored by RunningHub, which also provided the credits used. The workflow runs there and, with the same seeds, on one RTX 4090.
Everything here is AI-generated: the character, "Ilka", is made up for this test and resembles no real person. No real face or photo is in any file.
No model weights are in this repository.

## What is here
| Path | What it is |
|---|---|
| `workflows/ui/consistent_character_v4b_ui.json` | The final workflow (v4b) in ComfyUI's UI format: load it by drag and drop. 85 nodes, core nodes only. |
| `workflows/api/consistent_character_v4b_api.json` | The same graph in API format, for ComfyUI's `/prompt` endpoint. |
| `workflows/ui/ep13_one_shot_clip3_ui.json` | The one-shot graph shown in the video: Scene 1 and Clip 3 (the head turn) only. It starts from a LoadImage named `ep13_reference_seed1001.png`: put your own reference picture in ComfyUI's input folder under that name (or pick it in the node). |
| `build_workflow.py` | Builds the API graphs. `python3 build_workflow.py out.json --v4b` writes the final one. Seeds, sizes and prompts live in its config block. |
| `PROMPTS.md` | Every prompt, word for word. |
| `RESULTS-4090-v4b.md`, `results/` | The 4090 run: gate, per-shot face scores, timings, and the RunningHub run (`results-rh-run1.json`, `face-rh-run1.json`). |
| `LICENSE`, `NOTICE.md` | MIT for our files; model licences. |

## The workflow
- **Step 1, Qwen-Image-Edit 2511, text only:** her reference picture, 1328x1328, 40 steps, CFG 3, euler / simple, seed 1001. Picked by rule, not by eye: the first of seeds 1001-1004 whose face YuNet reads at 0.75 or more with a face box of at least 4 % of the picture.
- **Step 2, Qwen-Image-Edit 2511 with that reference:** six scenes in the same clothes, 1280x720, 40 steps, CFG 3, seeds 2001-2006.
- **Step 3, Wan 2.2 14B image-to-video, fp8:** high-noise and low-noise experts, LightX2V 4-step LoRAs (2 + 2 steps), CFG 1, 1280x720, 81 frames at 16 fps, seeds 3001-3003. At CFG 1 the negative prompt does nothing, so everything wanted is in the positive prompt.

Models (download them yourself, about 68 GB): `qwen_image_edit_2511_fp8mixed`, `qwen_2.5_vl_7b_fp8_scaled`, `qwen_image_vae`, `wan2.2_i2v_high_noise_14B_fp8_scaled`, `wan2.2_i2v_low_noise_14B_fp8_scaled`, the two `wan2.2_i2v_lightx2v_4steps_lora_v1` files (high and low noise), `umt5_xxl_fp8_e4m3fn_scaled` and `wan_2.1_vae`. Licences: `NOTICE.md`.

## Run it
- **ComfyUI:** drag `workflows/ui/consistent_character_v4b_ui.json` into the canvas, install the models above, press Run. On our RTX 4090 the Wan step used 23,952 of 24,564 MiB (whole card, other programs included; not the minimum the step needs).
- **RunningHub:** import the UI JSON as a workflow and run it. New accounts: https://www.runninghub.ai?inviteCode=7pvogvlo (sign up through the invite link to get free credits).

## The face rule
An open face-recognition score (AuraFace with the YuNet detector) against each machine's own reference picture, run on CPU. Written before the first run and never moved:
- A picture passes if a face is found and its score is 0.45 or more.
- A clip passes if a face is found in at least 15 of 30 evenly sampled frames, their mean is 0.45 or more and no frame is below 0.37.
- No face found: no pass. 5 or fewer passes out of 9 is a low result.
The scorer files are not in this repository; the weights are AuraFace `glintr100.onnx` and YuNet.

## Results (9 shots: six scenes and three clips)
| | RunningHub, 2 Dec 2026 | RTX 4090, 1 Dec 2026 |
|---|---|---|
| Reference + six scenes + three clips | 19:56 (RunningHub's run time) | not timed as one run |
| Scenes + clips only (batch job) | not split | 22:27 (1,347 s) |
| Cost | 203.32 credits | not measured |
| Face rule | 6 of 9 | 6 of 9 |
Sources: `results/results-rh-run1.json` (RunningHub run 1: 6 of 9, 19:56, 203.32 credits) and `RESULTS-4090-v4b.md`, `results/results-v4b.json` (4090). 4090 steps: reference 1:44 (cold), scene about 1:54 each, clip about 3:04 each (3:03-3:05). The reference, scenes and clips together, with the gate job, took 27:27 (1,647 s) on the 4090 (`RESULTS-4090-v4b.md`).
Two control characters in the same style, scored against her reference: 0.080 and 0.218, both under 0.37.

## The clip 3 head-turn miss
Clip 3 is the head turn on the mountain path: her face leaves the camera and has to come back as her. It missed on both machines.
- **RTX 4090:** lowest frame 0.366, 0.004 under the 0.37 floor. One frame fails the clip.
- **RunningHub:** mean 0.4424 (under the 0.45 line) and lowest frame 0.2248. The face was found in 30 of 30 frames and the box is on her face, so this is a real drop on the turn: the score falls to 0.2248 on the lowest frame.

Other misses, both machines: the forest profile scene (0.342). On the 4090 the cliff clip scored a lowest frame of 0.016 because the detector boxed the sun on the sea as a face in 3 of 30 frames (`results/diag-v4b-clips.json`); on RunningHub the tavern-smile clip missed because the detector boxed the wall behind her. The rule counts a fooled detector as a miss.

## What we did not measure
MiniMax H3 on this character, smaller GPUs, other times of day on RunningHub, the electricity bill, more than one seed per shot, a rescore with the false face boxes removed. The face score is one rule; your eye is the other.

## Licence
Our JSON, Python and text files: MIT (`LICENSE`). Models are not included and keep their own licences (`NOTICE.md`): Qwen-Image-Edit 2511, Qwen2.5-VL, Wan 2.2 and the LightX2V LoRAs are listed there as Apache-2.0, to be confirmed on each model page. The generated character and images are AI-generated.

Not affiliated with Alibaba/Qwen, Wan, LightX2V or ComfyUI. RunningHub sponsored the video.
