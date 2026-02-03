import os
import re
import io
from flask import Flask, render_template, request, send_file, jsonify
from dotenv import load_dotenv
from elevenlabs.client import ElevenLabs
from pydub import AudioSegment

load_dotenv()

app = Flask(__name__)

# ElevenLabs configuration
client = ElevenLabs(api_key=os.getenv("ELEVENLABS_API_KEY"))

VOICE_ID = os.getenv("ELEVENLABS_VOICE_ID")
MODEL = os.getenv("ELEVENLABS_MODEL")
STABILITY = float(os.getenv("ELEVENLABS_STABILITY", 0.0))
SIMILARITY_BOOST = float(os.getenv("ELEVENLABS_SIMILARITY_BOOST", 0.9))
STYLE = float(os.getenv("ELEVENLABS_STYLE", 0.6))
SPEAKER_BOOST = os.getenv("ELEVENLABS_SPEAKER_BOOST", "true").lower() == "true"
SPEED = float(os.getenv("ELEVENLABS_SPEED", 1.2))


def transform_abbreviations(text):
    """
    Transform abbreviations (all caps words) by adding hyphens between letters.
    e.g., FMCG -> F-M-C-G, NASA -> N-A-S-A
    """
    def replace_abbr(match):
        abbr = match.group(0)
        return "-".join(abbr)
    
    # Match words that are all uppercase and at least 2 characters
    # This pattern matches standalone uppercase words
    pattern = r'\b[A-Z]{2,}\b'
    transformed = re.sub(pattern, replace_abbr, text)
    return transformed


def speed_up_audio(audio_bytes, speed_factor=1.15):
    """
    Speed up audio by the given factor (1.15 = 15% faster).
    Uses ffmpeg's atempo filter to preserve pitch while changing speed.
    """
    import subprocess
    import tempfile
    
    # Write input audio to temp file
    with tempfile.NamedTemporaryFile(suffix='.mp3', delete=False) as input_file:
        input_file.write(audio_bytes)
        input_path = input_file.name
    
    # Create output temp file
    with tempfile.NamedTemporaryFile(suffix='.mp3', delete=False) as output_file:
        output_path = output_file.name
    
    try:
        # Use ffmpeg atempo filter (preserves pitch while changing speed)
        cmd = [
            'ffmpeg', '-y', '-i', input_path,
            '-filter:a', f'atempo={speed_factor}',
            '-vn', output_path
        ]
        subprocess.run(cmd, capture_output=True, check=True)
        
        # Read the output file
        with open(output_path, 'rb') as f:
            return f.read()
    finally:
        # Clean up temp files
        import os
        os.unlink(input_path)
        os.unlink(output_path)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/generate", methods=["POST"])
def generate_audio():
    try:
        data = request.get_json()
        text = data.get("text", "").strip()
        model = data.get("model", MODEL)  # Use model from request or fall back to env
        
        if not text:
            return jsonify({"error": "Please enter some text"}), 400
        
        # Transform abbreviations before sending to API
        transformed_text = transform_abbreviations(text)
        print(f"Original: {text}")
        print(f"Transformed: {transformed_text}")
        print(f"Model: {model}")
        
        # Generate audio using ElevenLabs
        from elevenlabs import VoiceSettings
        
        # For v3 models, stability must be exactly 0.0, 0.5, or 1.0
        stability_value = 0.5  # Natural
        print(f"Stability: {stability_value}")
        
        audio_generator = client.text_to_speech.convert(
            voice_id=VOICE_ID,
            model_id=model,
            text=transformed_text,
            voice_settings=VoiceSettings(
                stability=stability_value,
                similarity_boost=SIMILARITY_BOOST,
                style=STYLE,
                use_speaker_boost=SPEAKER_BOOST,
            )
        )
        
        # Collect audio bytes from generator
        audio_bytes = b"".join(audio_generator)
        
        # Speed up audio by 15%
        audio_bytes = speed_up_audio(audio_bytes, speed_factor=1.15)
        print("Audio speed increased by 15%")
        
        # Return audio file
        return send_file(
            io.BytesIO(audio_bytes),
            mimetype="audio/mpeg",
            as_attachment=False,
            download_name="speech.mp3"
        )
        
    except Exception as e:
        print(f"Error generating audio: {e}")
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    app.run(debug=True, port=10001)
