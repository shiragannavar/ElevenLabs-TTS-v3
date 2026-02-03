# ElevenLabs Text-to-Speech Web App

A modern Flask-based web application for converting text to speech using the ElevenLabs API. Features a beautiful UI, multiple model support, and intelligent text preprocessing.

## Features

- **Multiple Model Support**: Choose from ElevenLabs models:
  - Flash v2.5 (Fastest)
  - Turbo v2.5 (Balanced)
  - Multilingual v2 (High Quality)
  - V3 (Latest) - Default

- **Abbreviation Processing**: Automatically converts abbreviations for better pronunciation
  - `FMCG` → `F-M-C-G`
  - `NASA` → `N-A-S-A`
  - `CEO` → `C-E-O`

- **Audio Speed Control**: 15% speed increase while preserving original pitch quality

- **Modern UI**: Clean, responsive design with dark theme

## Prerequisites

- Python 3.9+
- FFmpeg (required for audio processing)
- ElevenLabs API key

## Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd v3-TTS-API
   ```

2. **Create and activate virtual environment**
   ```bash
   python3 -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables**
   
   Create a `.env` file in the project root:
   ```env
   ELEVENLABS_API_KEY=your_api_key_here
   ELEVENLABS_VOICE_ID=your_voice_id_here
   ELEVENLABS_MODEL=eleven_v3
   ELEVENLABS_TIMEOUT=300
   ELEVENLABS_STABILITY=0.5
   ELEVENLABS_SIMILARITY_BOOST=0.9
   ELEVENLABS_STYLE=0.6
   ELEVENLABS_SPEAKER_BOOST=true
   ELEVENLABS_SPEED=1.2
   ELEVENLABS_USE_TIMESTAMPS=true
   ```

5. **Run the application**
   ```bash
   python app.py
   ```

6. **Open in browser**
   
   Navigate to `http://localhost:10001`

## Configuration

### Voice Settings

| Parameter | Description | Valid Values |
|-----------|-------------|--------------|
| `ELEVENLABS_STABILITY` | Voice stability | `0.0` (Creative), `0.5` (Natural), `1.0` (Robust) |
| `ELEVENLABS_SIMILARITY_BOOST` | Voice similarity | `0.0` - `1.0` |
| `ELEVENLABS_STYLE` | Speaking style | `0.0` - `1.0` |
| `ELEVENLABS_SPEAKER_BOOST` | Enhance speaker clarity | `true` / `false` |

### Models

| Model | ID | Description |
|-------|-----|-------------|
| Flash v2.5 | `eleven_flash_v2_5` | Fastest generation, good for real-time |
| Turbo v2.5 | `eleven_turbo_v2_5` | Balanced speed and quality |
| Multilingual v2 | `eleven_multilingual_v2` | High quality, multi-language support |
| V3 | `eleven_v3` | Latest model with best quality |

## Usage

1. Select your preferred model from the dropdown
2. Enter or paste your text in the text area
3. Click "Generate Audio" or press `Ctrl+Enter`
4. Audio will automatically play when ready

## Project Structure

```
v3-TTS-API/
├── app.py              # Flask application
├── requirements.txt    # Python dependencies
├── .env               # Environment configuration
├── README.md          # This file
└── templates/
    └── index.html     # Web UI template
```

## License

MIT License
