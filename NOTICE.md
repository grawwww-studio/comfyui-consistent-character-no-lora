# Third-party notices

This repository ships graphs, prompts, a build script and result tables. It ships no model weights.
The MIT licence in `LICENSE` covers the JSON, Python and text files here, not the models below.

Licence identifiers were read on each model's official page on 8 Dec 2026. Read the licence yourself before you rely on it.

| File the graphs load | Used for | Licence | Page checked |
|---|---|---|---|
| `qwen_image_edit_2511_fp8mixed.safetensors` | Step 1 reference and Step 2 scenes | Apache-2.0 | huggingface.co/Qwen/Qwen-Image-Edit-2511 |
| `qwen_2.5_vl_7b_fp8_scaled.safetensors` | Qwen text encoder | Apache-2.0 | huggingface.co/Qwen/Qwen2.5-VL-7B-Instruct |
| `qwen_image_vae.safetensors` | Qwen image VAE | Apache-2.0 (stated for Qwen-Image on the Edit-2511 page) | huggingface.co/Qwen/Qwen-Image-Edit-2511 |
| `wan2.2_i2v_high_noise_14B_fp8_scaled.safetensors`, `wan2.2_i2v_low_noise_14B_fp8_scaled.safetensors` | Step 3 clips | Apache-2.0 | huggingface.co/Wan-AI/Wan2.2-I2V-A14B |
| `wan2.2_i2v_lightx2v_4steps_lora_v1_high_noise.safetensors`, `..._low_noise.safetensors` | 4-step clips | Apache-2.0 | huggingface.co/lightx2v/Wan2.2-Lightning |
| `umt5_xxl_fp8_e4m3fn_scaled.safetensors` | Wan text encoder | Apache-2.0 | huggingface.co/google/umt5-xxl |
| `wan_2.1_vae.safetensors` | Wan VAE | not checked: see the Wan-AI Wan 2.1 page | - |
| ComfyUI | runs the graphs | GPL-3.0 | github.com/comfyanonymous/ComfyUI |
| AuraFace `glintr100.onnx` (fal/AuraFace-v1) | face score in our results | Apache-2.0 | huggingface.co/fal/AuraFace-v1 |
| YuNet (OpenCV Zoo) | face detector in our results | MIT | github.com/opencv/opencv_zoo (face_detection_yunet) |

The fp8 files are the ComfyUI repackaged versions of the models above. Download the weights yourself.
Not affiliated with Alibaba/Qwen, Wan, LightX2V, ComfyUI, fal or OpenCV.

This project was sponsored by RunningHub (paid promotion).
