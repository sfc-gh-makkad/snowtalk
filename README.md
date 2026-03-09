# Snowtalk 🎙️❄️

Voice interface for Cortex Code CLI. Say "hey jarvis" to activate, then speak your Snowflake requests.

## Quick Start

```bash
cd /Users/makkad/code/snowtalk
pip install -r requirements.txt
python snowtalk.py
```

## Features

- **Wake word detection**: Says "hey jarvis" to activate (closest available to "hey snowflake")
- **Local speech-to-text**: Uses OpenAI Whisper locally (no cloud API needed)
- **Cortex Code integration**: Pipes your voice commands directly to `cortex` CLI
- **Fallback mode**: Push-to-talk if wake word model unavailable

## Requirements

- Python 3.10+
- `cortex` CLI installed and configured
- Microphone access
- PortAudio (for pyaudio): `brew install portaudio`

## Usage

1. Run `python snowtalk.py`
2. Say "hey jarvis" (or press Enter in fallback mode)
3. Speak your request (e.g., "show me all tables in my database")
4. Wait for silence detection
5. See Cortex Code response

## Custom Wake Word

OpenWakeWord supports training custom wake words. To train "hey snowflake":
- See: https://github.com/dscripka/openWakeWord/blob/main/notebooks/automatic_model_training.ipynb
