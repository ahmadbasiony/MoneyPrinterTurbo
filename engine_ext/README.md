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
