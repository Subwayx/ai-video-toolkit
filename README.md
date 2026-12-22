# AI Video Toolkit

Turn generated stills into moving shots, trim footage and join clips with mismatched dimensions. Optionally run a local Whisper speech recognition model to create SRT captions. Motion is a camera zoom, not a generative video model.

## Quick start

Use Python 3.10 or later. From this folder run:

```sh
python -m pip install -r requirements.txt
python toolkit.py motion sample.png --seconds 4 --size wide -o shot.mp4
python toolkit.py trim shot.mp4 --start 1 --seconds 2 -o excerpt.mp4
python toolkit.py join shot.mp4 excerpt.mp4 --size vertical -o reel.mp4
python -m unittest -v
```

Use a fresh output name for each command. Use `wide`, `square` or `vertical` with motion or join. Motion crops to fill. Join preserves the entire image with padding and intentionally creates a silent sequence for a new voice track. Trim preserves the first audio stream if present. Feed the result into [Shorts Automation](https://github.com/Subwayx/shorts-automation) to narrate it.

## Optional speech recognition

Install `faster-whisper` separately and supply a local CTranslate2 Whisper model directory including its tokenizer. The command runs on CPU and does not request a model download.

```sh
python -m pip install faster-whisper
python toolkit.py captions narrated.mp4 --model ./my-local-model -o subtitles.srt
```

Review transcripts for names and timing. The model is not included. The editing commands work without it. The example still is from [StickCue](https://github.com/Subwayx/stickcue).
