import os
import re
import io
import subprocess
import tempfile
from flask import Flask, render_template, request, send_file, jsonify
from dotenv import load_dotenv
from elevenlabs.client import ElevenLabs
from pydub import AudioSegment

load_dotenv()

app = Flask(__name__)

client = ElevenLabs(api_key=os.getenv("ELEVENLABS_API_KEY"))

VOICE_ID = os.getenv("ELEVENLABS_VOICE_ID")
MODEL = os.getenv("ELEVENLABS_MODEL")
STABILITY = float(os.getenv("ELEVENLABS_STABILITY", 0.0))
SIMILARITY_BOOST = float(os.getenv("ELEVENLABS_SIMILARITY_BOOST", 0.9))
STYLE = float(os.getenv("ELEVENLABS_STYLE", 0.6))
SPEAKER_BOOST = os.getenv("ELEVENLABS_SPEAKER_BOOST", "true").lower() == "true"
SPEED = float(os.getenv("ELEVENLABS_SPEED", 1.2))


def transform_abbreviations(text):
    def replace_abbr(match):
        abbr = match.group(0)
        return "-".join(abbr)
    
    pattern = r'\b[A-Z]{2,}\b'
    transformed = re.sub(pattern, replace_abbr, text)
    return transformed


def speed_up_audio(audio_bytes, speed_factor=1.15):
    with tempfile.NamedTemporaryFile(suffix='.mp3', delete=False) as input_file:
        input_file.write(audio_bytes)
        input_path = input_file.name
    
    with tempfile.NamedTemporaryFile(suffix='.mp3', delete=False) as output_file:
        output_path = output_file.name
    
    try:
        cmd = [
            'ffmpeg', '-y', '-i', input_path,
            '-filter:a', f'atempo={speed_factor}',
            '-vn', output_path
        ]
        subprocess.run(cmd, capture_output=True, check=True)
        
        with open(output_path, 'rb') as f:
            return f.read()
    finally:
        os.unlink(input_path)
        os.unlink(output_path)


def split_into_chunks(text, max_chars=500):
    chunks = []
    lines = text.split('\n')
    
    current_chunk = ""
    for line in lines:
        line = line.strip()
        if not line:
            continue
            
        if current_chunk and len(current_chunk) + len(line) + 1 > max_chars:
            chunks.append(current_chunk.strip())
            current_chunk = line
        else:
            current_chunk = current_chunk + " " + line if current_chunk else line
    
    if current_chunk.strip():
        chunks.append(current_chunk.strip())
    
    return chunks


def generate_audio_for_text(text, model, voice_settings):
    audio_generator = client.text_to_speech.convert(
        voice_id=VOICE_ID,
        model_id=model,
        text=text,
        voice_settings=voice_settings
    )
    return b"".join(audio_generator)


def concatenate_audio_chunks(audio_chunks):
    if not audio_chunks:
        return b""
    
    if len(audio_chunks) == 1:
        return audio_chunks[0]
    
    combined = AudioSegment.from_mp3(io.BytesIO(audio_chunks[0]))
    
    for chunk in audio_chunks[1:]:
        segment = AudioSegment.from_mp3(io.BytesIO(chunk))
        combined += segment
    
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
        model = data.get("model", MODEL)
        
        if not text:
            return jsonify({"error": "Please enter some text"}), 400
        
        transformed_text = transform_abbreviations(text)
        print(f"Original: {text}")
        print(f"Transformed: {transformed_text}")
        print(f"Model: {model}")
        
        from elevenlabs import VoiceSettings
        
        stability_value = 0.5
        print(f"Stability: {stability_value}")
        
        voice_settings = VoiceSettings(
            stability=stability_value,
            similarity_boost=SIMILARITY_BOOST,
            style=STYLE,
            use_speaker_boost=SPEAKER_BOOST,
        )
        
        chunks = split_into_chunks(transformed_text, max_chars=500)
        print(f"Split into {len(chunks)} chunks")
        
        audio_chunks = []
        for i, chunk in enumerate(chunks):
            print(f"Processing chunk {i+1}/{len(chunks)}: {chunk[:50]}...")
            chunk_audio = generate_audio_for_text(chunk, model, voice_settings)
            audio_chunks.append(chunk_audio)
        
        audio_bytes = concatenate_audio_chunks(audio_chunks)
        print(f"Combined {len(audio_chunks)} audio chunks")
        
        audio_bytes = speed_up_audio(audio_bytes, speed_factor=1.15)
        print("Audio speed increased by 15%")
        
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
