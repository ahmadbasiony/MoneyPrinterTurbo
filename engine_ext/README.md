# engine_ext: Ahmad's additions to MoneyPrinterTurbo

Our own changes live here, so the upstream code stays easy to update
(`git pull upstream main`).

## Local settings (config.toml, not committed: it is git-ignored)
- `llm_provider = "ollama"`, `ollama_model_name = "qwen3.5:4b"` (local scripts, no paid keys)
- No Pexels key yet, so use `--video-source local` with your own images/videos.

## Test without internet media
```
.venv\Scripts\python.exe engine_ext\make_test_images.py engine_ext\test_images
.venv\Scripts\python.exe cli.py --video-subject "3 surprising facts about camels" --paragraph-number 1 ^
  --video-source local --video-materials <comma-separated image paths> --video-aspect 9:16 --bgm-type none
```
Videos are saved in `storage\tasks\<task id>\final-1.mp4`.

## Better voice: local Kokoro (from Clip Studio, no download)
1. Double-click `engine_ext\start_voice_server.cmd` and keep that window open.
2. In config.toml: `[ui] voice_name = "kokoro:am_michael"` (female: `kokoro:af_heart`).
   CLI: add `--voice-name kokoro:am_michael`.

## Captions: local Whisper (from your HF cache, no download)
- `models\whisper-large-v3-turbo` is a folder shortcut (junction) to the already-downloaded model.
- config.toml: `subtitle_provider = "whisper"`, `[whisper] model_size = "large-v3-turbo"`.
- Tip: write numbers as digits in your script (100, not "one hundred") so captions match.
- TikTok-style: `--subtitle-display-mode word_by_word --subtitle-animation pop_spring`.

## Your Voice Studio voices (best option)
1. Open the Voice Studio app (its backend runs on 127.0.0.1:3900).
2. Double-click `engine_ext\start_voicestudio_bridge.cmd` and keep it open (bridge on 127.0.0.1:8881).
3. In the engine, pick the voice `chatterbox:the_storyteller` (the engine's "Chatterbox" slot is
   pointed at the bridge in config.toml: `[chatterbox] base_url = "http://127.0.0.1:8881/v1"`).
   Voice names are your Voice Studio profile names, lowercase with `_`. Add new ones to
   `[chatterbox] voices` in config.toml.
- Each video adds one take to Voice Studio's history (it keeps 200, starred takes are never removed).

## Recommended [ui] settings in config.toml (Shorts style)
```
font_size = 120
stroke_width = 5
video_script_prompt = "Write exactly ONE paragraph: 3 to 4 short sentences, 50 to 70 words in total. Use only well-known facts that are definitely true; if unsure, leave it out. Use metric units. Write numbers as digits."
```
- The small local model ignores "number of paragraphs", so the prompt above controls length (~20 s video).
- Captions: `--subtitle-display-mode word_by_word --subtitle-animation pop_spring --subtitle-position two_thirds_bottom`
- Stock footage: Pixabay (`video_source = "pixabay"`, key in `pixabay_api_keys`). Pexels stopped issuing new keys.
- Always fact-check AI scripts: qwen3.5:4b still gets numbers wrong.

## Easiest way: make_video.cmd (uses all settings above)
1. Open Voice Studio, double-click `engine_ext\start_voicestudio_bridge.cmd`.
2. In a terminal in the Video Engine folder:
```
engine_ext\make_video.cmd "why the Burj Khalifa is so tall"
engine_ext\make_video.cmd --script-file my_script.txt --images "C:\path\to\photos"
engine_ext\make_video.cmd --script-file my_script.txt --terms "perfume bottle, gift box"
```
It prints where the video is and the script (fact-check it!).
`--terms` picks the Pixabay search words yourself (best for product videos: Pixabay has
no brand names, so search for what the product looks like).

## Script model
`ollama_model_name = "qwen3-coder:30b"`: fewer wrong facts than qwen3.5:4b in our test
(`engine_ext\compare_script_models.py` runs both on the same topics). Still invents some numbers.

## AI product video (100% AI visuals, free, on this PC)
Start `start_comfyui.cmd` and the Voice Studio bridge first, then:

    ..\.venv\Scripts\python.exe ai_product_video.py --script-file my_script.txt --prompts-file my_scenes.txt --seconds 3.3

- `my_scenes.txt`: one picture idea per line, describing the product in words only (no brand names, no packaging text).
  Or use `--product "pink jelly face mask"` to fill in 5 built-in scenes.
- About 2 to 4 minutes per video (about 40 s per picture plus the engine).
- Images that already exist are kept. Delete one (for example `images\04.png`) to remake just that picture.
- The output carries the label "#ad · Amazon affiliate link · AI visuals". When posting, tick the platform's AI-content box.
- Viral options (see `viral_playbook.md`): `--hook "You SLEEP in this mask?"` adds big text for the first 2.5 s, `--loop` ends on the opening frame so the replay is seamless, and each picture now shows for 2.2 s by default.
