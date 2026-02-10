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


def split_into_chunks(text, max_chars=500):
    """
    Split text into chunks, preferring to break at line boundaries.
    Falls back to sentence boundaries if lines are too long.
    """
    chunks = []
    
    # First split by lines
    lines = text.split('\n')
    
    current_chunk = ""
    for line in lines:
        line = line.strip()
        if not line:
            continue
            
        # If adding this line exceeds max_chars, save current chunk and start new one
        if current_chunk and len(current_chunk) + len(line) + 1 > max_chars:
            chunks.append(current_chunk.strip())
            current_chunk = line
        else:
            current_chunk = current_chunk + " " + line if current_chunk else line
    
    # Don't forget the last chunk
    if current_chunk.strip():
        chunks.append(current_chunk.strip())
    
    return chunks


def generate_audio_for_text(text, model, voice_settings):
    """
    Generate audio for a single text chunk using ElevenLabs API.
    """
    audio_generator = client.text_to_speech.convert(
        voice_id=VOICE_ID,
        model_id=model,
        text=text,
        voice_settings=voice_settings
    )
    return b"".join(audio_generator)


def concatenate_audio_chunks(audio_chunks):
    """
    Concatenate multiple audio byte chunks into a single audio file.
    """
    if not audio_chunks:
        return b""
    
    if len(audio_chunks) == 1:
        return audio_chunks[0]
    
    # Load first audio segment
    combined = AudioSegment.from_mp3(io.BytesIO(audio_chunks[0]))
    
    # Add remaining segments
    for chunk in audio_chunks[1:]:
        segment = AudioSegment.from_mp3(io.BytesIO(chunk))
        combined += segment
    
    # Export combined audio
    output_buffer = io.BytesIO()
    combined.export(output_buffer, format="mp3")
    output_buffer.seek(0)
    return output_buffer.read()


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
        
        voice_settings = VoiceSettings(
            stability=stability_value,
            similarity_boost=SIMILARITY_BOOST,
            style=STYLE,
            use_speaker_boost=SPEAKER_BOOST,
        )
        
        # Split long text into chunks and process line by line
        chunks = split_into_chunks(transformed_text, max_chars=500)
        print(f"Split into {len(chunks)} chunks")
        
        audio_chunks = []
        for i, chunk in enumerate(chunks):
            print(f"Processing chunk {i+1}/{len(chunks)}: {chunk[:50]}...")
            chunk_audio = generate_audio_for_text(chunk, model, voice_settings)
            audio_chunks.append(chunk_audio)
        
        # Concatenate all audio chunks
        audio_bytes = concatenate_audio_chunks(audio_chunks)
        print(f"Combined {len(audio_chunks)} audio chunks")
        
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
