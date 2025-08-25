from flask import Flask, request, jsonify, send_file
import webvtt
import re
from collections import defaultdict
from groq import Groq
import json
import os
import requests
from dotenv import load_dotenv
import tempfile
import uuid
from werkzeug.utils import secure_filename
import subprocess
from pathlib import Path

# Load environment variables from .env file
load_dotenv()

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Enable CORS for frontend integration
@app.after_request
def after_request(response):
    response.headers.add('Access-Control-Allow-Origin', '*')
    response.headers.add('Access-Control-Allow-Headers', 'Content-Type,Authorization')
    response.headers.add('Access-Control-Allow-Methods', 'GET,PUT,POST,DELETE,OPTIONS')
    return response

# Allowed file extensions
ALLOWED_EXTENSIONS = {'vtt'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def preprocess_transcript(vtt_file_path):
    """Process VTT file and return cleaned transcript dictionary."""
    transcript = webvtt.read(vtt_file_path)
    speaker_texts = defaultdict(list)
    
    # Group text by speaker
    for caption in transcript:
        text = caption.text.strip()
        
        # Check if speaker information is in the voice attribute
        if hasattr(caption, 'voice') and caption.voice:
            speaker = caption.voice.strip().lower().replace(" ", "_")
            speaker_texts[speaker].append(text)
        else:
            # Handle VTT format with <v Speaker> tags in text
            vtt_match = re.match(r"^<v\s+([^>]+)>\s*(.*)$", text)
            if vtt_match:
                speaker, content = vtt_match.groups()
                speaker = speaker.strip().lower().replace(" ", "_")
                speaker_texts[speaker].append(content.strip())
            else:
                # Fallback: Teams .vtt includes speaker names before text
                colon_match = re.match(r"^(.*?): (.*)$", text)
                if colon_match:
                    speaker, content = colon_match.groups()
                    speaker = speaker.strip().lower().replace(" ", "_")
                    speaker_texts[speaker].append(content.strip())

    # Clean and join text per speaker
    cleaned_transcript = {}
    for speaker, texts in speaker_texts.items():
        full_text = " ".join(texts)
        full_text = re.sub(r"\b(um|uh|like)\b", "", full_text, flags=re.IGNORECASE)
        cleaned_transcript[speaker] = full_text.strip()

    return cleaned_transcript

def generate_summaries(cleaned_transcript):
    """Generate summaries for each speaker using Groq API."""
    summaries = {}

    for speaker, text in cleaned_transcript.items():
        # More explicit prompt for JSON formatting
        prompt = (
            f"Analyze this scrum meeting update from {speaker}: '{text}'\n\n"
            "Extract the following information and respond ONLY with valid JSON in this exact format:\n"
            "{\n"
            '  "tasks": [\n'
            '    {"description": "completed task description", "hours": "4:00 or 8:00"}\n'
            "  ]\n"
            "}\n\n"
            "Rules:\n"
            "- ONLY include tasks that were actually completed/finished/done by the employee\n"
            "- Do NOT include tasks that are in progress, planned, or to be done\n"
            "- Write descriptions as natural sentences for completed work only\n"
            "- Example: 'Completed the API integration' or 'Finished database migration'\n"
            "- Set hours to '4:00' if the employee mentions completing task in 'first half' or 'second half'\n"
            "- Set hours to '8:00' by default for all other cases\n"
            "- If no completed tasks are mentioned, return empty tasks array: []\n"
            "- Do not include any text before or after the JSON."
        )
        
        try:
            client = Groq(api_key=os.getenv("GROQ_API_KEY"))
            response = client.chat.completions.create(
                model="openai/gpt-oss-20b",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.1,
                max_tokens=1024
            )
            raw_response = response.choices[0].message.content.strip()
            
            # Try to extract JSON from response
            json_start = raw_response.find('{')
            json_end = raw_response.rfind('}') + 1
            
            if json_start != -1 and json_end > json_start:
                json_str = raw_response[json_start:json_end]
                summary = json.loads(json_str)
                summaries[speaker] = summary
            else:
                raise ValueError("No JSON found in response")
                
        except (json.JSONDecodeError, ValueError, KeyError) as e:
            # Fallback: create a basic summary from the text
            summary = parse_text_manually(text, speaker)
            summaries[speaker] = summary

    return summaries

def parse_text_manually(text, speaker):
    """Fallback method to extract basic information from text."""
    tasks = []
    
    # Check for half-day mentions
    text_lower = text.lower()
    hours = "4:00" if any(phrase in text_lower for phrase in ['first half', 'second half', '1st half', '2nd half']) else "8:00"
    
    # Simple keyword-based extraction - ONLY for completed tasks
    sentences = text.split('.')
    for sentence in sentences:
        sentence = sentence.strip()
        if not sentence:
            continue
            
        sentence_lower = sentence.lower()
        
        # Only include completed tasks
        if any(word in sentence_lower for word in ['completed', 'finished', 'done']):
            # Clean up the sentence to remove redundant words
            cleaned_sentence = sentence
            for word in ['completed', 'finished', 'done']:
                cleaned_sentence = cleaned_sentence.replace(word, '').strip()
            
            if cleaned_sentence:
                description = f"Completed {cleaned_sentence.lower()}"
            else:
                description = sentence.capitalize()
                
            tasks.append({
                "description": description.capitalize(),
                "hours": hours
            })
    
    return {"tasks": tasks}

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint."""
    return jsonify({"status": "healthy", "message": "Meet2Sheet API is running"})

@app.route('/process-transcript', methods=['POST'])
def process_transcript():
    """
    Process VTT transcript file and return cleaned transcript text.
    Expects a file upload with key 'vtt_file'.
    Returns only cleaned transcript - use /generate-summaries for summaries.
    """
    try:
        # Check if file is in request
        if 'vtt_file' not in request.files:
            return jsonify({"error": "No VTT file provided"}), 400
        
        file = request.files['vtt_file']
        
        # Check if file is selected
        if file.filename == '':
            return jsonify({"error": "No file selected"}), 400
        
        # Check file extension
        if not allowed_file(file.filename):
            return jsonify({"error": "Only VTT files are allowed"}), 400
        
        # Save uploaded file temporarily
        filename = secure_filename(file.filename)
        temp_dir = tempfile.gettempdir()
        temp_file_path = os.path.join(temp_dir, f"{uuid.uuid4()}_{filename}")
        file.save(temp_file_path)
        
        try:
            # Process the transcript (only cleaning, no summaries)
            cleaned_transcript = preprocess_transcript(temp_file_path)
            
            # Clean up temporary file
            os.remove(temp_file_path)
            
            return jsonify({
                "success": True,
                "message": "Transcript cleaned successfully",
                "transcript": cleaned_transcript
            })
            
        except Exception as e:
            # Clean up temporary file in case of error
            if os.path.exists(temp_file_path):
                os.remove(temp_file_path)
            raise e
            
    except Exception as e:
        return jsonify({"error": f"Processing failed: {str(e)}"}), 500

@app.route('/generate-summaries', methods=['POST'])
def generate_summaries_endpoint():
    """
    Generate summaries from cleaned transcript text.
    Expects JSON payload with transcript data from /process-transcript.
    """
    try:
        data = request.get_json()
        
        if not data or 'transcript' not in data:
            return jsonify({"error": "No transcript data provided"}), 400
        
        transcript = data['transcript']
        
        # Validate transcript format
        if not isinstance(transcript, dict):
            return jsonify({"error": "Transcript must be a dictionary with speaker names as keys"}), 400
        
        # Generate summaries
        summaries = generate_summaries(transcript)
        
        return jsonify({
            "success": True,
            "message": "Summaries generated successfully",
            "summaries": summaries
        })
        
    except Exception as e:
        return jsonify({"error": f"Summary generation failed: {str(e)}"}), 500

@app.route('/process-and-summarize', methods=['POST'])
def process_and_summarize():
    """
    Combined endpoint: Process VTT file and generate summaries in one call.
    Expects a file upload with key 'vtt_file'.
    Returns summaries directly.
    """
    try:
        # Check if file is in request
        if 'vtt_file' not in request.files:
            return jsonify({"error": "No VTT file provided"}), 400
        
        file = request.files['vtt_file']
        
        # Check if file is selected
        if file.filename == '':
            return jsonify({"error": "No file selected"}), 400
        
        # Check file extension
        if not allowed_file(file.filename):
            return jsonify({"error": "Only VTT files are allowed"}), 400
        
        # Save uploaded file temporarily
        filename = secure_filename(file.filename)
        temp_dir = tempfile.gettempdir()
        temp_file_path = os.path.join(temp_dir, f"{uuid.uuid4()}_{filename}")
        file.save(temp_file_path)
        
        try:
            # Step 1: Process the transcript
            cleaned_transcript = preprocess_transcript(temp_file_path)
            
            # Step 2: Generate summaries
            summaries = generate_summaries(cleaned_transcript)
            
            # Clean up temporary file
            os.remove(temp_file_path)
            
            return jsonify({
                "success": True,
                "message": "Transcript processed and summaries generated successfully",
                "summaries": summaries
            })
            
        except Exception as e:
            # Clean up temporary file in case of error
            if os.path.exists(temp_file_path):
                os.remove(temp_file_path)
            raise e
            
    except Exception as e:
        return jsonify({"error": f"Processing failed: {str(e)}"}), 500


@app.route('/api/view-transcript', methods=['POST'])
def view_transcript():
    """
    API to view/display transcript content from a VTT file with timestamps and speakers
    """
    try:
        data = request.get_json()
        
        if not data or 'file_path' not in data:
            return jsonify({"error": "file_path is required"}), 400
        
        file_path = data['file_path']
        
        # Validate file exists
        if not os.path.exists(file_path):
            return jsonify({"error": f"File not found: {file_path}"}), 404
        
        # Validate file extension
        if not file_path.lower().endswith('.vtt'):
            return jsonify({"error": "File must be a VTT transcript file"}), 400
        
        # Read VTT file
        vtt = webvtt.read(file_path)
        
        def format_time_to_hhmmss(timestamp_str):
            """Convert timestamp from HH:MM:SS.mmm to HH:MM:SS format"""
            # Remove milliseconds if present
            if '.' in timestamp_str:
                return timestamp_str.split('.')[0]
            return timestamp_str
        
        # Build transcript entries in chronological order
        transcript_entries = []
        
        for caption in vtt:
            text = caption.text.strip()
            if not text:
                continue
            
            # Extract speaker from text
            speaker = "Unknown Speaker"
            
            # Check if speaker information is in the voice attribute
            if hasattr(caption, 'voice') and caption.voice:
                speaker = caption.voice.strip()
            else:
                # Handle VTT format with <v Speaker> tags in text
                vtt_match = re.match(r"^<v\s+([^>]+)>\s*(.*)$", text)
                if vtt_match:
                    speaker = vtt_match.groups()[0].strip()
                else:
                    # Fallback: Teams .vtt includes speaker names before text
                    colon_match = re.match(r"^(.*?): (.*)$", text)
                    if colon_match:
                        speaker = colon_match.groups()[0].strip()
            
            # Format timestamps to HH:MM:SS
            start_time = format_time_to_hhmmss(str(caption.start))
            end_time = format_time_to_hhmmss(str(caption.end))
            
            transcript_entries.append({
                "timestamp": f"{start_time} --> {end_time}",
                "speaker": speaker,
                "text": text
            })
        
        # Get file metadata
        file_stats = os.stat(file_path)
        
        return jsonify({
            "success": True,
            "file_path": file_path,
            "file_name": os.path.basename(file_path),
            "file_size": file_stats.st_size,
            "duration": format_time_to_hhmmss(str(vtt.captions[-1].end)) if vtt.captions else "00:00:00",
            "total_entries": len(transcript_entries),
            "transcript": transcript_entries
        })
        
    except Exception as e:
        return jsonify({"error": f"Failed to read transcript: {str(e)}"}), 500

@app.route('/api/process-transcript', methods=['POST'])
def process_transcript_full():
    """
    API to execute the full Meet2Sheet orchestrator workflow
    """
    try:
        data = request.get_json()
        
        if not data or 'file_path' not in data:
            return jsonify({"error": "file_path is required"}), 400
        
        file_path = data['file_path']
        
        # Validate file exists
        if not os.path.exists(file_path):
            return jsonify({"error": f"File not found: {file_path}"}), 404
        
        # Validate file extension
        if not file_path.lower().endswith('.vtt'):
            return jsonify({"error": "File must be a VTT transcript file"}), 400
        
        # Path to orchestrator script (relative to project structure)
        current_dir = os.path.dirname(os.path.abspath(__file__))
        project_root = os.path.dirname(current_dir)
        orchestrator_path = os.path.join(project_root, "orchestrator", "orchestrator.js")
        
        if not os.path.exists(orchestrator_path):
            return jsonify({"error": "Orchestrator script not found"}), 500
        
        # Execute orchestrator command
        try:
            # Change to the orchestrator directory
            orchestrator_dir = os.path.dirname(orchestrator_path)
            
            # Run the orchestrator with the file path
            result = subprocess.run(
                ['node', 'orchestrator.js', file_path],
                cwd=orchestrator_dir,
                capture_output=True,
                text=True,
                timeout=300  # 5 minute timeout
            )
            
            # Check if command was successful
            if result.returncode == 0:
                return jsonify({
                    "success": True,
                    "message": "Transcript processed successfully",
                    "file_path": file_path,
                    "output": result.stdout,
                    "execution_time": "completed",
                    "status": "success"
                })
            else:
                return jsonify({
                    "success": False,
                    "message": "Processing failed",
                    "file_path": file_path,
                    "error": result.stderr,
                    "output": result.stdout,
                    "status": "failed",
                    "exit_code": result.returncode
                }), 500
                
        except subprocess.TimeoutExpired:
            return jsonify({
                "success": False,
                "message": "Processing timed out (exceeded 5 minutes)",
                "file_path": file_path,
                "status": "timeout"
            }), 500
            
        except Exception as subprocess_error:
            return jsonify({
                "success": False,
                "message": f"Failed to execute orchestrator: {str(subprocess_error)}",
                "file_path": file_path,
                "status": "execution_error"
            }), 500
        
    except Exception as e:
        return jsonify({"error": f"Processing request failed: {str(e)}"}), 500

@app.route('/api/transcript-info', methods=['POST'])
def get_transcript_info():
    """
    API to get basic information about a transcript file without full content
    """
    try:
        data = request.get_json()
        
        if not data or 'file_path' not in data:
            return jsonify({"error": "file_path is required"}), 400
        
        file_path = data['file_path']
        
        # Validate file exists
        if not os.path.exists(file_path):
            return jsonify({"error": f"File not found: {file_path}"}), 404
        
        # Validate file extension
        if not file_path.lower().endswith('.vtt'):
            return jsonify({"error": "File must be a VTT transcript file"}), 400
        
        # Get file metadata
        file_stats = os.stat(file_path)
        
        # Quick VTT parse for basic info
        vtt = webvtt.read(file_path)
        
        # Count words in transcript
        word_count = 0
        for caption in vtt:
            words = len(caption.text.split())
            word_count += words
        
        return jsonify({
            "success": True,
            "file_path": file_path,
            "file_name": os.path.basename(file_path),
            "file_size": file_stats.st_size,
            "file_size_mb": round(file_stats.st_size / (1024 * 1024), 2),
            "total_captions": len(vtt.captions),
            "estimated_words": word_count,
            "duration": str(vtt.captions[-1].end) if vtt.captions else "00:00:00.000",
            "created_date": file_stats.st_ctime,
            "modified_date": file_stats.st_mtime
        })
        
    except Exception as e:
        return jsonify({"error": f"Failed to get transcript info: {str(e)}"}), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)