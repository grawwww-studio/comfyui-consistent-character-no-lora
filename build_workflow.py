#!/usr/bin/env python3
"""Builds consistent_character_api.json (ComfyUI API format, core nodes only, no custom node packs).

Graph (mirrors ComfyUI's own templates image_qwen_image, image_qwen_image_edit_2511, video_wan2_2_14B_i2v, ComfyUI 0.42.1):
  Step 1  Qwen-Image fp8 (step1='qwen': 1328x1328, 20 steps, cfg 4) or Qwen-Image-Edit 2511 with no input image (step1='edit': 40 steps, cfg 3)
  Step 2  Qwen-Image-Edit 2511 fp8mixed -> 6 scenes 1280x720 (40 steps, cfg 3), the reference is image 1
  Step 3  Wan 2.2 14B I2V fp8 high+low noise + LightX2V 4-step LoRAs -> 3 clips 1280x720, 81 frames, 16 fps
Every seed, prompt and size lives in the CONFIG block below and nowhere else. The same JSON goes to RunningHub.
usage: build_workflow.py OUT.json [--ref-seed N] [--v2 | --v3 | --v4 | --v4b]
  --v4b builds consistent_character_v4b_api.json (amendment A6): v4 with an adult Ilka (identity sentence "an adult woman of about twenty-six ..."), extra child words in the shared negative, prefix cc4b/.
  --v4 builds consistent_character_v4_api.json (amendment A5): the v3 graph shape, character "Ilka" (stylized 3D animated feature), prompts from v4-look.md word for word, clips from scenes 2, 4, 1, prefix cc4/.
  --v3 builds consistent_character_v3_api.json (amendment A4): the v1 graph shape (Step 1 Edit 2511 text-only, ONE reference image for every scene, Wan clips),
  new character "Saule", prompts from v3-look.md word for word, shared negative on Step 1 and every scene, output prefix cc3/.
  --v2 builds consistent_character_v2_api.json (amendment A3): the v1 reference is LOADED (not regenerated), two extra
  view pictures of her are made from it, every scene gets all three as images 1-3, and the identity sentence is added to the scene and clip prompts.
"""
import json, sys

CONFIG = dict(
    step1="edit",                       # "edit": Step 1 made by Qwen-Image-Edit 2511 with no input image (option B, disk); "qwen": Qwen-Image fp8 (original plan)
    ref_seed=1001,                      # candidates 1001-1004 are tried; the kept one is written into RESULTS-4090.md
    scene_seeds=[2001, 2002, 2003, 2004, 2005, 2006],
    clip_seeds=[3001, 3002, 3003],
    clip_scene=[2, 5, 4],               # clips animate scene 2 (cafe window, head turn), 5 (wide on the bike, riding off), 4 (close laugh)
    models=dict(qwen="qwen_image_fp8_e4m3fn.safetensors", qwen_te="qwen_2.5_vl_7b_fp8_scaled.safetensors", qwen_vae="qwen_image_vae.safetensors",
                edit="qwen_image_edit_2511_fp8mixed.safetensors",
                wan_high="wan2.2_i2v_high_noise_14B_fp8_scaled.safetensors", wan_low="wan2.2_i2v_low_noise_14B_fp8_scaled.safetensors",
                lora_high="wan2.2_i2v_lightx2v_4steps_lora_v1_high_noise.safetensors", lora_low="wan2.2_i2v_lightx2v_4steps_lora_v1_low_noise.safetensors",
                umt5="umt5_xxl_fp8_e4m3fn_scaled.safetensors", wan_vae="wan_2.1_vae.safetensors"),
)

# Prompts: camera first, then tone, light, texture. A made-up woman, resembling no real person.
CHAR = ("a made-up woman, a bike courier of about 30, hair shaved short on the left side and longer on the right, freckles across her nose and cheeks, "
        "a worn yellow rain jacket over a grey hoodie")
REF_PROMPT = ("Shot on a 50mm lens at eye level, front-on medium close-up, centred, a neutral grey wall behind her. "
              f"{CHAR}, looking straight into the camera with a calm, slightly tired expression. "
              "Even soft window light from the front with a gentle falloff on the wall. "
              "Visible skin pores and freckles, fine film grain, rain beads on the jacket shoulders, natural skin sheen.")
NEG = ""
SCENES = [
    "Camera: 35mm lens at head height, side profile, slightly crooked framing. Tone: the same woman, in profile, waiting at a night street corner in heavy rain. "
    "Lighting: a single shop sign lighting one side of her face, wet pavement reflections. Texture: rain streaks, wet yellow jacket, fine grain, slight motion blur.",
    "Camera: 50mm lens at table height, through a steamed café window from outside, medium shot. Tone: the same woman sitting inside with a paper cup, looking down. "
    "Lighting: warm tungsten from inside, cold blue dusk outside. Texture: condensation on the glass, steam from the cup, fine grain.",
    "Camera: 35mm lens at eye level, three-quarter view from her left front, medium-wide, her face clearly visible. Tone: the same woman standing at the edge of a rooftop at dawn, glancing toward the camera over her shoulder with the city behind her. "
    "Lighting: low pink-orange sun on the horizon, rim light on her jacket and cheek. Texture: wind in the longer hair, damp concrete, haze, fine grain.",
    "Camera: 85mm lens at eye level, tight close-up, handheld framing. Tone: the same woman laughing out loud, eyes crinkled, mid-conversation. "
    "Lighting: soft overcast daylight from a window on the left. Texture: visible pores, freckles, a small gap of light between laugh lines, natural sheen, fine grain.",
    "Camera: 24mm lens low and wide, the whole bike visible. Tone: the same woman straddling her courier bike on an empty city street, one foot on the pedal, ready to go. "
    "Lighting: flat grey morning light with wet-asphalt reflections. Texture: mud on the bike frame, worn yellow jacket, fine grain.",
    "Camera: 35mm lens at chest height, medium shot, slightly tilted. Tone: the same woman walking through a narrow neon-lit alley at night. "
    "Lighting: magenta and cyan neon signs from both sides, wet ground reflections. Texture: glow on the jacket, rain mist, fine grain.",
]
SCENE_SUFFIX = " Keep her face, hair, freckles, and yellow rain jacket exactly as in image 1; change only the place, light and camera."
CLIP_PROMPTS = {
    2: "Camera: static shot through the café window. Tone: the woman looks down at her cup, then slowly turns her head toward the glass and looks out. Lighting: warm tungsten, steady. Texture: steam rising, natural motion.",
    5: "Camera: static low wide shot. Tone: the woman pushes off on the bike and rides away down the empty street, getting smaller. Lighting: flat grey morning. Texture: wheels splashing, natural motion.",
    4: "Camera: handheld close-up, slight shake. Tone: the woman bursts out laughing, shoulders shaking, eyes crinkling. Lighting: soft overcast window light. Texture: natural skin motion, fine grain.",
}
WAN_NEG = "色调艳丽，过曝，静态，细节模糊不清，字幕，风格，作品，画作，画面，静止，整体发灰，最差质量，低质量，JPEG压缩残留，丑陋的，残缺的，多余的手指，画得不好的手部，画得不好的脸部，畸形的，毁容的，形态畸形的肢体，手指融合，静止不动的画面，杂乱的背景，三条腿，背景人很多，倒着走"


# ---- v2 (amendment A3): changes 1 and 2 only; scenes, framing, seeds, sizes, steps unchanged ----
V2 = dict(
    ref_file="ep13_v1_ref_seed1003.png",   # the v1 kept reference (seed 1003), uploaded as-is to the rig input; the same picture anchors v2
    view_seeds=[1101, 1102],
    view_prompts=[
        "Same woman, same clothes, same grey wall and even soft light as in image 1. Camera: 50mm lens at eye level, three-quarter view, her head turned a little toward the right of the picture "
        "so the shaved side of her head and cheek is the near side, looking slightly past the camera. Keep her face, her hair shaved short on one side and longer on top, her freckles and her yellow rain jacket exactly as in image 1.",
        "Same woman, same clothes, same grey wall and even soft light as in image 1. Camera: 50mm lens at eye level, side profile, facing the right of the picture, "
        "the shaved side of her head and her ear nearest to the camera. Keep her face, her hair shaved short on one side and longer on top, her freckles and her yellow rain jacket exactly as in image 1.",
    ],
    id_sentence="She has hair shaved short on one side and longer on top, and freckles across her nose and cheeks.",
    scene_suffix=" Only one woman appears in the picture. Images 1, 2 and 3 are reference photos of her (front, three-quarter, profile): copy her face, her hair (shaved short on one side, longer on top), "
                 "her freckles and her yellow rain jacket exactly from them; change only the place, light and camera.",
    neg="a second person, two women, twins, a duplicated or mirrored face",
)


# ---- v3 (amendment A4): new character and art direction; prompts word for word from workflow/v3-look.md ----
V3_ID = ("She is a Kazakh woman of about forty with a pale healed scar splitting her left eyebrow, a small bump on the bridge of her nose from an old break, "
         "wind-chapped cheeks, and black hair drawn back into one thick braid.")
V3_REF = ("Camera: 85mm lens at eye level, front-on, centred head-and-shoulders portrait, her face about 40 percent of the frame height, both ears and the whole hairline visible. "
          "Tone: a mountain courier looking straight into the lens with a calm, steady expression, mouth closed, wearing a hooded cloak of undyed grey wool with the hood down, a "
          "scuffed dark brown oiled-leather jerkin and a faded madder-red wool scarf wound loosely at her neck. Lighting: soft overcast daylight from a large open doorway at "
          "front-left, gentle falloff to the right. Background: a rough limewashed stone wall in grey-ochre, slightly out of focus. Texture: 35mm motion picture film, Kodak "
          "Vision3 250D, fine organic grain, visible pores, fine lines at the eyes, bare unpainted skin, wool fibres and leather creases in focus. " + V3_ID)
V3_LOCK0 = "Exactly one person is in the frame: her, once. "
V3_TEX = " 35mm film, fine organic grain, soft halation on highlights, natural skin."
V3_SCENES = [  # (camera, frame lock, tone, lighting, texture)
    ("50mm lens slightly below eye level.", "medium shot from the waist up, three-quarter view of her left side, she faces the left of the picture, head about one fifth of the frame height, on the left third.",
     "she stands on a stony path on a mountainside, looking past the camera into the valley.", "flat overcast daylight, mist hiding the far ridges.", "Kodak Vision3 250D, damp wool, mist droplets on the cloak."),
    ("40mm lens at eye level across a rough table.", "medium close-up from the chest up, near front-on, head about one third of the frame height, on the right third.",
     "she sits alone with a clay cup, eyes lowered to it.", "two tallow candles on the table as the key from low left, dark timber room falling off to black behind her.", "Kodak Vision3 500T, candle smoke, worn wood grain."),
    ("75mm lens at eye level.", "medium close-up in clean side profile, she faces the left of the picture, head about one quarter of the frame height, on the right third with space in front of her.",
     "she stands still under dark pines in steady rain, listening.", "grey overcast light through the canopy, soft and even on her profile.", "Kodak Vision3 250D, rain streaks, wet hair, water beading on oiled leather."),
    ("100mm lens at eye level, slightly off-axis to her left.", "tight close-up, her face filling about half of the frame height, centred, the braid over one shoulder.",
     "she looks into the distance just past the camera, wind on her face.", "low golden sun from the left of the picture, warm side light, the other cheek in soft shadow.", "Kodak Vision3 250D, fine grain, sun-catching dust, loose hairs at her temple."),
    ("32mm lens at chest height.", "medium-wide from the knees up, front-on, head about one seventh of the frame height, centred.",
     "she stands between broken stone arches at dusk, holding a burning torch out at shoulder height to her right side, away from her face.", "the torch is the key light on her face, deep blue dusk sky behind.", "Kodak Vision3 500T, smoke drifting, moss on the stones, sparks."),
    ("28mm lens at eye level, locked wide.", "wide shot, her full figure about two fifths of the frame height, on the lower right third, facing the camera in a slight three-quarter, a stone fortress small on the ridge behind her at left.",
     "she stands on a snow-covered mountain pass, cloak moving in the wind.", "flat overcast light, light snow falling.", "Kodak Vision3 250D, snow on her shoulders, breath vapour."),
]
V3_REFWORD = " Image 1 is a reference photo of her; copy her face, braid and costume from it, and change only the place, light and camera."
V3_NEG = ("a second person, two people, twins, a duplicated face, a mirrored face, a reflection of her, a crowd, a hood over her head, helmet, plastic skin, airbrushed waxy skin, oversharpened, "
          "HDR glow, bloom, neon light, saturated teal and orange, CGI, 3D render, video game, digital painting, glossy armour, pointed ears, platinum blonde hair, crown, text, watermark")
V3_CLIPS = {  # keyed by source scene: 2 tavern, 4 golden close-up, 5 ruins
    2: "Camera: slow push in across the table at eye level. Tone: she lifts her eyes from the cup and looks up just past the camera. Lighting: candle flames moving gently, warm light steady on her face. Texture: candle smoke rising, 35mm film grain.",
    4: "Camera: handheld close-up with a very slight drift. Tone: she breathes out slowly and narrows her eyes against the wind, loose hairs moving at her temple. Lighting: low golden sun, steady. Texture: natural skin motion, 35mm film grain.",
    5: "Camera: static at chest height. Tone: she walks steadily toward the camera between the arches, the torch held out to her side, until she is in a medium shot. Lighting: torch light on her face, blue dusk behind. Texture: flame and smoke trailing, 35mm film grain.",
}
V3_CLIP_SCENE = [2, 4, 5]


def v3_scene_prompt(i):
    cam, lock, tone, light, tex = V3_SCENES[i - 1]
    return f"Camera: {cam} Frame lock: {V3_LOCK0}{lock[0].upper() + lock[1:]} Tone: {tone[0].upper() + tone[1:]} Lighting: {light[0].upper() + light[1:]} Texture: {tex}{V3_TEX} {V3_ID}{V3_REFWORD}"


def build_v3(cfg, v4=False, v4b=False):
    m = cfg["models"]; g = {}
    P = (V4B_REF, V4B_NEG, lambda i: v4_scene_prompt(i, V4B_ID), "cc4b") if v4b else (V4_REF, V4_NEG, v4_scene_prompt, "cc4") if v4 else (V3_REF, V3_NEG, v3_scene_prompt, "cc3")

    def add(nid, cls, **inp):
        g[nid] = {"class_type": cls, "inputs": inp}; return nid
    add("q_clip", "CLIPLoader", clip_name=m["qwen_te"], type="qwen_image", device="default")
    add("q_vae", "VAELoader", vae_name=m["qwen_vae"])
    add("q_pos", "TextEncodeQwenImageEditPlus", clip=["q_clip", 0], vae=["q_vae", 0], prompt=P[0])
    add("q_neg", "TextEncodeQwenImageEditPlus", clip=["q_clip", 0], vae=["q_vae", 0], prompt=P[1])
    add("q_lat", "EmptySD3LatentImage", width=1328, height=1328, batch_size=1)
    add("q_ks", "KSampler", model=["e_cfgn", 0], positive=["q_pos", 0], negative=["q_neg", 0], latent_image=["q_lat", 0], seed=cfg["ref_seed"],
        steps=40, cfg=3.0, sampler_name="euler", scheduler="simple", denoise=1.0)
    add("q_dec", "VAEDecode", samples=["q_ks", 0], vae=["q_vae", 0])
    add("save_ref", "SaveImage", images=["q_dec", 0], filename_prefix=P[3] + "/ref")
    add("e_unet", "UNETLoader", unet_name=m["edit"], weight_dtype="default")
    add("e_ms", "ModelSamplingAuraFlow", model=["e_unet", 0], shift=3.1)
    add("e_cfgn", "CFGNorm", model=["e_ms", 0], strength=1.0)
    add("e_scale", "FluxKontextImageScale", image=["q_dec", 0])
    add("e_lat", "EmptySD3LatentImage", width=1280, height=720, batch_size=1)
    for i in range(1, 7):
        add(f"e{i}_pos", "TextEncodeQwenImageEditPlus", clip=["q_clip", 0], vae=["q_vae", 0], image1=["e_scale", 0], prompt=P[2](i))
        add(f"e{i}_neg", "TextEncodeQwenImageEditPlus", clip=["q_clip", 0], vae=["q_vae", 0], image1=["e_scale", 0], prompt=P[1])
        add(f"e{i}_posm", "FluxKontextMultiReferenceLatentMethod", conditioning=[f"e{i}_pos", 0], reference_latents_method="index_timestep_zero")
        add(f"e{i}_negm", "FluxKontextMultiReferenceLatentMethod", conditioning=[f"e{i}_neg", 0], reference_latents_method="index_timestep_zero")
        add(f"e{i}_ks", "KSampler", model=["e_cfgn", 0], positive=[f"e{i}_posm", 0], negative=[f"e{i}_negm", 0], latent_image=["e_lat", 0],
            seed=cfg["scene_seeds"][i - 1], steps=40, cfg=3.0, sampler_name="euler", scheduler="simple", denoise=1.0)
        add(f"e{i}_dec", "VAEDecode", samples=[f"e{i}_ks", 0], vae=["q_vae", 0])
        add(f"save_s{i}", "SaveImage", images=[f"e{i}_dec", 0], filename_prefix=f"{P[3]}/scene{i}")
    cfg3 = dict(cfg, clip_scene=V4_CLIP_SCENE if v4 else V3_CLIP_SCENE)
    add_step3(cfg3, g, add, m, v3=not v4, v4=v4, v4b=v4b)
    return g


# ---- v4 (amendment A5): "Ilka", stylized 3D animated feature film; prompts word for word from the look notes ----
V4_ID = ("She is a young woman of about twenty with warm light-brown skin, big amber eyes, thick straight dark-brown eyebrows, a small rounded nose, and glossy chestnut-brown hair in a "
         "chin-length bob with a side parting, tucked behind her left ear where a small orange feather is clipped, and she wears a deep teal wool coat with brass buttons and a chunky "
         "mustard-yellow knitted scarf below her chin; her face is clear and smooth.")
V4_REF_HEAD = ("Camera: 85mm lens at eye level, front-on, centred head-and-shoulders portrait, her face about 40 percent of the frame height, both ears and the whole hairline visible. "
               "Tone: a young explorer looking straight into the lens with a soft, friendly closed-mouth smile, relaxed and curious, wearing {WEAR}. "
               "Lighting: soft large studio key light from front-left, a gentle fill from the right, a thin warm rim light on her hair and shoulders, even light on the whole face. "
               "Background: a plain seamless studio backdrop in soft warm grey, evenly lit, nothing on it. "
               "Texture: stylized 3D animated feature film character still, soft rounded shapes, subsurface-scattered skin with a warm glow at the ears, expressive large eyes with clear "
               "round catchlights, sculpted hair with fine strands at the edges, hand-crafted wool weave and knit texture. ")
V4_REF = V4_REF_HEAD.replace("{WEAR}", "her deep teal wool coat buttoned to the collar, the mustard-yellow scarf below her chin and the satchel strap across her chest") + V4_ID
# gate controls (A5, G2): same structure, style words, framing and backdrop; a different person; never scored as shots
V4_CONTROLS = {
    "c1": dict(seed=1201, prompt=(V4_REF_HEAD.replace("{WEAR}", "her rust-red wool coat buttoned to the collar") +
        "She is a young woman of about twenty with pale skin, short ash-blonde pixie hair, round green eyes, and a rust-red wool coat; her face is clear and smooth.")),
    "c2": dict(seed=1202, prompt=(V4_REF_HEAD.replace("{WEAR}", "his brown leather coat buttoned to the collar")
        .replace("a young explorer", "an explorer").replace("her face", "his face").replace("on her hair", "on his hair").replace("her face about", "his face about")
        .replace("on her hair and shoulders", "on his hair and shoulders") +
        "He is a man of about fifty with a short grey beard, a broad nose, deep-set blue eyes, and a brown leather coat; his face is clear.")),
}
V4_LOCK0 = "Exactly one person is in the frame: her, once. "
V4_TEX = " Stylized 3D animated feature film still, soft rounded shapes, subsurface-scattered skin, expressive large eyes, hand-crafted textures, rich cinematic lighting, shallow depth of field, atmospheric depth."
V4_SCENES = [  # (camera, frame lock, tone, lighting, texture)
    ("50mm lens slightly below eye level.",
     "medium shot from the waist up, three-quarter view of her left side, she faces the left of the picture, her face fully visible, head about one fifth of the frame height, on the left third, open valley on the right.",
     "she stands on a narrow stone path cut into a mountainside, a rolled map in one hand, gazing out over a sea of mist in the valley below.",
     "dawn sun just under the peaks behind her, a bright peach-gold rim on her hair and shoulders, soft lavender skylight filling her face, god rays slanting through the mist.",
     "dew on the stones, wisps of mist, a palette of lavender, peach and pale gold."),
    ("40mm lens at eye level across a wooden table.",
     "medium close-up from the chest up, near front-on, head about one third of the frame height, on the right third.",
     "she sits alone at a corner table with a mug of cocoa, an open sketchbook of maps in front of her, looking down at it with a small private smile.",
     "a small brass lantern on the table at the left edge of the frame, below her chin line, as a warm amber key from low left; a cool blue moonlit window far behind her as a rim on her hair; the room behind falls into warm shadow with small out-of-focus lantern dots.",
     "polished old wood, steam curling from the mug, a palette of amber, honey and deep brown with one cool blue accent."),
    ("75mm lens at eye level.",
     "medium shot from the chest up in clean side profile, she faces the left of the picture, her eye, nose, lips and chin outline crisp, head about one fifth of the frame height, on the right third with open space in front of her.",
     "she stands under giant mossy trees in a steady rain, coat collar up, holding a big broad leaf over her head like an umbrella, listening.",
     "a shaft of pale silver light breaking through the canopy behind her, a bright rim along her profile, soft green bounce light on her cheek, rain streaks catching the light.",
     "rain drops beading on the wool, glistening moss, ferns, a palette of emerald, deep teal-green and silver."),
    ("100mm lens at eye level, slightly off-axis to her left.",
     "tight close-up, her face filling about half of the frame height, centred, the scarf at the bottom of the frame.",
     "she sits on the edge of a high sea cliff looking into the distance just past the camera, wind lifting her hair and the feather, lips slightly parted.",
     "a low sunset sun from the left of the picture, warm orange-gold key across her face with glowing subsurface at the ear and nose edge, the other cheek in soft rose shadow, a bright sky glowing behind her out of focus.",
     "sea haze, floating dust motes in the sun, a palette of orange, gold and rose with her teal coat as the cool accent."),
    ("32mm lens at chest height.",
     "medium-wide from the knees up, front-on, her face clearly lit, head about one seventh of the frame height, just left of centre.",
     "she stands among towering moonlit stone ruins overgrown with vines, between two broken columns, holding a small brass lantern low at her hip in her right hand, looking up at the columns.",
     "cool silver-blue moonlight from high front-left as the key on her face, the moon itself out of frame; the small lantern gives a warm amber pool on her coat and the ground at hip height, well below her face; deep indigo sky full of stars, faint mist between the columns.",
     "weathered carved stone, vines, glowing fireflies, a palette of indigo, silver-blue and one warm amber pool."),
    ("24mm lens at eye level, far back, locked wide.",
     "wide establishing shot, she is small in a huge landscape: her whole figure from boots to hair only about one third of the frame height, on the lower right third, front-on to the camera in a slight three-quarter, her face lit and visible; snow fills the bottom fifth of the frame, jagged peaks and sky fill the top half, and a stone fortress with tall towers stands on a ridge at the left.",
     "she stands on a snow-covered mountain pass with her satchel, looking toward the fortress, the scarf ends blowing in the wind.",
     "a low late-afternoon sun from the left raking across the snow, warm gold on her face and on the fortress towers, long cool blue shadows, light snow drifting through sunbeams.",
     "crisp sparkling snow, wind-blown powder, a palette of white, ice blue and warm gold."),
]
V4_REFWORD = (" Image 1 is a character reference of her on a plain studio backdrop; copy her face, hair, feather and costume from it, and build a completely new place, light and camera as described, "
              "with the whole background replaced by the new place.")
V4_NEG = ("a second person, two people, twins, a duplicated face, a mirrored face, a reflection of her, a crowd, scar, scars, stitches, wound, blood, bandage, mark on the face, spot on the nose, mole, "
          "birthmark, blemish, freckles, tattoo, face paint, realistic photo, photorealistic, live action, visible pores, uncanny, creepy, horror, dead eyes, plastic toy, vinyl figure, doll, clay, "
          "low-poly, video game render, anime, 2D cartoon, cel shading, flat lighting, dull desaturated colours, hood over her head, hat, goggles, glasses, crown, pointed ears, extra fingers, text, watermark")
V4_CLIPS = {  # keyed by source scene: 2 tavern, 4 cliff close-up, 1 misty path
    2: ("Camera: slow, gentle push in across the table at eye level. Tone: she looks up from her map sketchbook toward the camera and a wide, warm smile slowly breaks across her face, her eyes crinkling, "
        "and she holds the smile; the smile happens once and does not repeat. Lighting: warm lantern light steady on her face; the light does not change. "
        "Texture: steam curling from the mug, she is the only person in the frame, stylized 3D animated feature film motion, smooth and expressive."),
    4: ("Camera: very slow drift to the right, close-up held. Tone: something enormous appears in the distance past the camera; her eyes widen in wonder, her eyebrows lift, her lips part in a soft gasp, "
        "then she holds the amazed look; this happens once and does not repeat. Lighting: low golden sun steady on her face; the light does not change. "
        "Texture: wind moving her hair, the feather and the scarf, dust motes drifting, her face clear and fully visible, stylized 3D animated feature film motion."),
    1: ("Camera: slow push in at eye level. Tone: she is looking out over the misty valley in three-quarter view, then turns her head smoothly toward the camera until she faces it front-on and gives a small "
        "confident smile; the turn happens once and does not repeat. Lighting: peach-gold dawn rim on her hair, soft lavender light on her face; the light does not change. "
        "Texture: mist drifting in the valley, hair swinging with the turn and settling, she is the only person in the frame, stylized 3D animated feature film motion."),
}
V4_CLIP_SCENE = [2, 4, 1]


def v4_scene_prompt(i, ident=None):
    ident = ident or V4_ID
    cam, lock, tone, light, tex = V4_SCENES[i - 1]
    return f"Camera: {cam} Frame lock: {V4_LOCK0}{lock[0].upper() + lock[1:]} Tone: {tone[0].upper() + tone[1:]} Lighting: {light[0].upper() + light[1:]} Texture: {tex[0].upper() + tex[1:]}{V4_TEX} {ident}{V4_REFWORD}"


# ---- v4b (amendment A6): the same look as v4, Ilka as an ADULT (about twenty-six); only the identity sentence, the C1 control and the shared negative change ----
V4B_YOUNG = "a young woman of about twenty"
V4B_ADULT = "an adult woman of about twenty-six with adult facial proportions: a defined jawline and cheekbones, a slimmer oval face, eyes only slightly enlarged"
assert V4_ID.count(V4B_YOUNG) == 1
V4B_ID = V4_ID.replace(V4B_YOUNG, V4B_ADULT)
V4B_REF = V4_REF.replace(V4_ID, V4B_ID); assert V4B_REF != V4_REF
V4B_NEG = V4_NEG.replace("a second person,", "child, childlike, kid, little girl, teenager, chibi, baby face, oversized head, a second person,", 1)
_C1_OLD = "She is a young woman of about twenty with pale skin, short ash-blonde pixie hair, round green eyes, and a rust-red wool coat; her face is clear and smooth."
assert V4_CONTROLS["c1"]["prompt"].endswith(_C1_OLD)
V4B_CONTROLS = {
    "c1": dict(seed=1201, prompt=V4_CONTROLS["c1"]["prompt"][:-len(_C1_OLD)] +
        "She is a different adult woman of about twenty-six with pale skin, short ash-blonde pixie hair, round green eyes, and a rust-red wool coat; her face is clear and smooth."),
    "c2": V4_CONTROLS["c2"],
}



def build(cfg=CONFIG, v2=False, v3=False, v4=False, v4b=False):
    m = cfg["models"]; g = {}
    if v4 or v4b:
        return build_v3(cfg, v4=True, v4b=v4b)
    if v3:
        return build_v3(cfg)

    def add(nid, cls, **inp):
        g[nid] = {"class_type": cls, "inputs": inp}; return nid
    # ---- Step 1 ----
    if v2:
        return build_v2(cfg, g, add, m)
    add("q_clip", "CLIPLoader", clip_name=m["qwen_te"], type="qwen_image", device="default")
    add("q_vae", "VAELoader", vae_name=m["qwen_vae"])
    if cfg["step1"] == "qwen":
        add("q_unet", "UNETLoader", unet_name=m["qwen"], weight_dtype="default")
        add("q_ms", "ModelSamplingAuraFlow", model=["q_unet", 0], shift=3.1)
        add("q_pos", "CLIPTextEncode", clip=["q_clip", 0], text=REF_PROMPT)
        add("q_neg", "CLIPTextEncode", clip=["q_clip", 0], text=NEG)
        q_model, q_steps, q_cfg = "q_ms", 20, 4.0
    else:
        add("q_pos", "TextEncodeQwenImageEditPlus", clip=["q_clip", 0], vae=["q_vae", 0], prompt=REF_PROMPT)
        add("q_neg", "TextEncodeQwenImageEditPlus", clip=["q_clip", 0], vae=["q_vae", 0], prompt=NEG)
        q_model, q_steps, q_cfg = "e_cfgn", 40, 3.0
    add("q_lat", "EmptySD3LatentImage", width=1328, height=1328, batch_size=1)
    add("q_ks", "KSampler", model=[q_model, 0], positive=["q_pos", 0], negative=["q_neg", 0], latent_image=["q_lat", 0], seed=cfg["ref_seed"],
        steps=q_steps, cfg=q_cfg, sampler_name="euler", scheduler="simple", denoise=1.0)
    add("q_dec", "VAEDecode", samples=["q_ks", 0], vae=["q_vae", 0])
    add("save_ref", "SaveImage", images=["q_dec", 0], filename_prefix="cc/ref")
    # ---- Step 2 ----
    add("e_unet", "UNETLoader", unet_name=m["edit"], weight_dtype="default")
    add("e_ms", "ModelSamplingAuraFlow", model=["e_unet", 0], shift=3.1)
    add("e_cfgn", "CFGNorm", model=["e_ms", 0], strength=1.0)
    add("e_scale", "FluxKontextImageScale", image=["q_dec", 0])
    add("e_lat", "EmptySD3LatentImage", width=1280, height=720, batch_size=1)
    for i, p in enumerate(SCENES, 1):
        add(f"e{i}_pos", "TextEncodeQwenImageEditPlus", clip=["q_clip", 0], vae=["q_vae", 0], image1=["e_scale", 0], prompt=p + SCENE_SUFFIX)
        add(f"e{i}_neg", "TextEncodeQwenImageEditPlus", clip=["q_clip", 0], vae=["q_vae", 0], image1=["e_scale", 0], prompt="")
        add(f"e{i}_posm", "FluxKontextMultiReferenceLatentMethod", conditioning=[f"e{i}_pos", 0], reference_latents_method="index_timestep_zero")
        add(f"e{i}_negm", "FluxKontextMultiReferenceLatentMethod", conditioning=[f"e{i}_neg", 0], reference_latents_method="index_timestep_zero")
        add(f"e{i}_ks", "KSampler", model=["e_cfgn", 0], positive=[f"e{i}_posm", 0], negative=[f"e{i}_negm", 0], latent_image=["e_lat", 0],
            seed=cfg["scene_seeds"][i - 1], steps=40, cfg=3.0, sampler_name="euler", scheduler="simple", denoise=1.0)
        add(f"e{i}_dec", "VAEDecode", samples=[f"e{i}_ks", 0], vae=["q_vae", 0])
        add(f"save_s{i}", "SaveImage", images=[f"e{i}_dec", 0], filename_prefix=f"cc/scene{i}")
    # ---- Step 3 ----
    add("w_clip", "CLIPLoader", clip_name=m["umt5"], type="wan", device="default")
    add("w_vae", "VAELoader", vae_name=m["wan_vae"])
    add("w_hi", "UNETLoader", unet_name=m["wan_high"], weight_dtype="default")
    add("w_lo", "UNETLoader", unet_name=m["wan_low"], weight_dtype="default")
    add("w_hi_l", "LoraLoaderModelOnly", model=["w_hi", 0], lora_name=m["lora_high"], strength_model=1.0)
    add("w_lo_l", "LoraLoaderModelOnly", model=["w_lo", 0], lora_name=m["lora_low"], strength_model=1.0)
    add("w_hi_s", "ModelSamplingSD3", model=["w_hi_l", 0], shift=5.0)
    add("w_lo_s", "ModelSamplingSD3", model=["w_lo_l", 0], shift=5.0)
    add("w_neg", "CLIPTextEncode", clip=["w_clip", 0], text=WAN_NEG)
    for k, (sc, seed) in enumerate(zip(cfg["clip_scene"], cfg["clip_seeds"]), 1):
        add(f"v{k}_pos", "CLIPTextEncode", clip=["w_clip", 0], text=CLIP_PROMPTS[sc])
        add(f"v{k}_i2v", "WanImageToVideo", positive=[f"v{k}_pos", 0], negative=["w_neg", 0], vae=["w_vae", 0], width=1280, height=720, length=81,
            batch_size=1, start_image=[f"e{sc}_dec", 0])
        add(f"v{k}_hi", "KSamplerAdvanced", model=["w_hi_s", 0], add_noise="enable", noise_seed=seed, steps=4, cfg=1.0, sampler_name="euler", scheduler="simple",
            positive=[f"v{k}_i2v", 0], negative=[f"v{k}_i2v", 1], latent_image=[f"v{k}_i2v", 2], start_at_step=0, end_at_step=2, return_with_leftover_noise="enable")
        add(f"v{k}_lo", "KSamplerAdvanced", model=["w_lo_s", 0], add_noise="disable", noise_seed=0, steps=4, cfg=1.0, sampler_name="euler", scheduler="simple",
            positive=[f"v{k}_i2v", 0], negative=[f"v{k}_i2v", 1], latent_image=[f"v{k}_hi", 0], start_at_step=2, end_at_step=4, return_with_leftover_noise="disable")
        add(f"v{k}_dec", "VAEDecode", samples=[f"v{k}_lo", 0], vae=["w_vae", 0])
        add(f"v{k}_vid", "CreateVideo", images=[f"v{k}_dec", 0], fps=16.0)
        add(f"save_v{k}", "SaveVideo", video=[f"v{k}_vid", 0], filename_prefix=f"cc/clip{k}", format="auto", codec="auto")
    return g



def build_v2(cfg, g, add, m):
    add("q_clip", "CLIPLoader", clip_name=m["qwen_te"], type="qwen_image", device="default")
    add("q_vae", "VAELoader", vae_name=m["qwen_vae"])
    add("ref_img", "LoadImage", image=V2["ref_file"])
    add("e_unet", "UNETLoader", unet_name=m["edit"], weight_dtype="default")
    add("e_ms", "ModelSamplingAuraFlow", model=["e_unet", 0], shift=3.1)
    add("e_cfgn", "CFGNorm", model=["e_ms", 0], strength=1.0)
    add("e_scale", "FluxKontextImageScale", image=["ref_img", 0])
    add("e_lat", "EmptySD3LatentImage", width=1280, height=720, batch_size=1)
    add("v_lat", "EmptySD3LatentImage", width=1328, height=1328, batch_size=1)
    # change 1: two more views of her, made from the reference by Edit 2511
    for j, (p, sd, nm) in enumerate(zip(V2["view_prompts"], V2["view_seeds"], ("3q", "profile"))):
        add(f"w{j}_pos", "TextEncodeQwenImageEditPlus", clip=["q_clip", 0], vae=["q_vae", 0], image1=["e_scale", 0], prompt=p)
        add(f"w{j}_neg", "TextEncodeQwenImageEditPlus", clip=["q_clip", 0], vae=["q_vae", 0], image1=["e_scale", 0], prompt="")
        add(f"w{j}_posm", "FluxKontextMultiReferenceLatentMethod", conditioning=[f"w{j}_pos", 0], reference_latents_method="index_timestep_zero")
        add(f"w{j}_negm", "FluxKontextMultiReferenceLatentMethod", conditioning=[f"w{j}_neg", 0], reference_latents_method="index_timestep_zero")
        add(f"w{j}_ks", "KSampler", model=["e_cfgn", 0], positive=[f"w{j}_posm", 0], negative=[f"w{j}_negm", 0], latent_image=["v_lat", 0],
            seed=sd, steps=40, cfg=3.0, sampler_name="euler", scheduler="simple", denoise=1.0)
        add(f"w{j}_dec", "VAEDecode", samples=[f"w{j}_ks", 0], vae=["q_vae", 0])
        add(f"w{j}_scale", "FluxKontextImageScale", image=[f"w{j}_dec", 0])
        add(f"save_view{j + 1}", "SaveImage", images=[f"w{j}_dec", 0], filename_prefix=f"cc2/view_{nm}")
    imgs = dict(image1=["e_scale", 0], image2=["w0_scale", 0], image3=["w1_scale", 0])
    # change 2: the identity sentence in every scene prompt; scenes take all three pictures
    for i, p in enumerate(SCENES, 1):
        full = p + " " + V2["id_sentence"] + V2["scene_suffix"]
        add(f"e{i}_pos", "TextEncodeQwenImageEditPlus", clip=["q_clip", 0], vae=["q_vae", 0], prompt=full, **imgs)
        add(f"e{i}_neg", "TextEncodeQwenImageEditPlus", clip=["q_clip", 0], vae=["q_vae", 0], prompt=V2["neg"], **imgs)
        add(f"e{i}_posm", "FluxKontextMultiReferenceLatentMethod", conditioning=[f"e{i}_pos", 0], reference_latents_method="index_timestep_zero")
        add(f"e{i}_negm", "FluxKontextMultiReferenceLatentMethod", conditioning=[f"e{i}_neg", 0], reference_latents_method="index_timestep_zero")
        add(f"e{i}_ks", "KSampler", model=["e_cfgn", 0], positive=[f"e{i}_posm", 0], negative=[f"e{i}_negm", 0], latent_image=["e_lat", 0],
            seed=cfg["scene_seeds"][i - 1], steps=40, cfg=3.0, sampler_name="euler", scheduler="simple", denoise=1.0)
        add(f"e{i}_dec", "VAEDecode", samples=[f"e{i}_ks", 0], vae=["q_vae", 0])
        add(f"save_s{i}", "SaveImage", images=[f"e{i}_dec", 0], filename_prefix=f"cc2/scene{i}")
    add_step3(cfg, g, add, m, v2=True)
    return g


def add_step3(cfg, g, add, m, v2=False, v3=False, v4=False, v4b=False):
    # Step 3, identical to v1 except (v2) the identity sentence at the end of each clip prompt (change 2)
    add("w_clip", "CLIPLoader", clip_name=m["umt5"], type="wan", device="default")
    add("w_vae", "VAELoader", vae_name=m["wan_vae"])
    add("w_hi", "UNETLoader", unet_name=m["wan_high"], weight_dtype="default")
    add("w_lo", "UNETLoader", unet_name=m["wan_low"], weight_dtype="default")
    add("w_hi_l", "LoraLoaderModelOnly", model=["w_hi", 0], lora_name=m["lora_high"], strength_model=1.0)
    add("w_lo_l", "LoraLoaderModelOnly", model=["w_lo", 0], lora_name=m["lora_low"], strength_model=1.0)
    add("w_hi_s", "ModelSamplingSD3", model=["w_hi_l", 0], shift=5.0)
    add("w_lo_s", "ModelSamplingSD3", model=["w_lo_l", 0], shift=5.0)
    add("w_neg", "CLIPTextEncode", clip=["w_clip", 0], text=WAN_NEG)
    for k, (sc, seed) in enumerate(zip(cfg["clip_scene"], cfg["clip_seeds"]), 1):
        add(f"v{k}_pos", "CLIPTextEncode", clip=["w_clip", 0], text=(V4_CLIPS[sc] + " " + (V4B_ID if v4b else V4_ID)) if v4 else (V3_CLIPS[sc] + " " + V3_ID) if v3 else CLIP_PROMPTS[sc] + ((" " + V2["id_sentence"]) if v2 else ""))
        add(f"v{k}_i2v", "WanImageToVideo", positive=[f"v{k}_pos", 0], negative=["w_neg", 0], vae=["w_vae", 0], width=1280, height=720, length=81,
            batch_size=1, start_image=[f"e{sc}_dec", 0])
        add(f"v{k}_hi", "KSamplerAdvanced", model=["w_hi_s", 0], add_noise="enable", noise_seed=seed, steps=4, cfg=1.0, sampler_name="euler", scheduler="simple",
            positive=[f"v{k}_i2v", 0], negative=[f"v{k}_i2v", 1], latent_image=[f"v{k}_i2v", 2], start_at_step=0, end_at_step=2, return_with_leftover_noise="enable")
        add(f"v{k}_lo", "KSamplerAdvanced", model=["w_lo_s", 0], add_noise="disable", noise_seed=0, steps=4, cfg=1.0, sampler_name="euler", scheduler="simple",
            positive=[f"v{k}_i2v", 0], negative=[f"v{k}_i2v", 1], latent_image=[f"v{k}_hi", 0], start_at_step=2, end_at_step=4, return_with_leftover_noise="disable")
        add(f"v{k}_dec", "VAEDecode", samples=[f"v{k}_lo", 0], vae=["w_vae", 0])
        add(f"v{k}_vid", "CreateVideo", images=[f"v{k}_dec", 0], fps=16.0)
        add(f"save_v{k}", "SaveVideo", video=[f"v{k}_vid", 0], filename_prefix=f"cc4b/clip{k}" if v4b else f"cc4/clip{k}" if v4 else f"cc3/clip{k}" if v3 else (f"cc2/clip{k}" if v2 else f"cc/clip{k}"), format="auto", codec="auto")


if __name__ == "__main__":
    cfg = json.loads(json.dumps(CONFIG))
    if "--ref-seed" in sys.argv: cfg["ref_seed"] = int(sys.argv[sys.argv.index("--ref-seed") + 1])
    v2 = "--v2" in sys.argv; v3 = "--v3" in sys.argv; v4 = "--v4" in sys.argv; v4b = "--v4b" in sys.argv
    json.dump(build(cfg, v2=v2, v3=v3, v4=v4, v4b=v4b), open(sys.argv[1], "w"), indent=1, ensure_ascii=False)
    print("wrote", sys.argv[1], len(build(cfg, v2=v2, v3=v3, v4=v4, v4b=v4b)), "nodes", "(v4b)" if v4b else "(v4)" if v4 else "(v3)" if v3 else "(v2)" if v2 else "(v1)")
