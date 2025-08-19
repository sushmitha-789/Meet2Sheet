import ollama
import json

def read_transcript_from_file(file_path="c_transcript.txt"):
    """Read the cleaned transcript from a text file and convert it to a dictionary."""
    transcript_dict = {}
    current_speaker = None
    current_text = []
    
    with open(file_path, "r") as f:
        for line in f:
            line = line.strip()
            if not line:  # Empty line
                continue
            
            # Check if this line is a speaker name (ends with :)
            if line.endswith(":"):
                # Save previous speaker's text if any
                if current_speaker and current_text:
                    transcript_dict[current_speaker] = " ".join(current_text).strip()
                
                # Start new speaker
                current_speaker = line[:-1]  # Remove the :
                current_text = []
            else:
                # This is text content
                if current_speaker:
                    current_text.append(line)
        
        # Don't forget the last speaker
        if current_speaker and current_text:
            transcript_dict[current_speaker] = " ".join(current_text).strip()
    
    return transcript_dict

def generate_summaries(c_transcript, output_file="summaries.json"):
    summaries = {}
    for speaker, text in c_transcript.items():
        print(f"\nProcessing speaker: {speaker}")
        print(f"Text: {text[:100]}...")  # Show first 100 chars
        
        # More explicit prompt for JSON formatting
        prompt = (
            f"Analyze this scrum meeting update from {speaker}: '{text}'\n\n"
            "Extract the following information and respond ONLY with valid JSON in this exact format:\n"
            "{\n"
            '  "tasks": [\n'
            '    {"description": "task description", "status": "completed/in progress/planned", "blockers": "any blockers or none"}\n'
            "  ]\n"
            "}\n\n"
            "Do not include any text before or after the JSON."
        )
        
        try:
            response = ollama.chat(model="llama3", messages=[{"role": "user", "content": prompt}])
            raw_response = response["message"]["content"].strip()
            print(f"Raw LLM response: {raw_response}")
            
            # Try to extract JSON from response (in case there's extra text)
            json_start = raw_response.find('{')
            json_end = raw_response.rfind('}') + 1
            
            if json_start != -1 and json_end > json_start:
                json_str = raw_response[json_start:json_end]
                summary = json.loads(json_str)
                summaries[speaker] = summary
                print(f"Successfully parsed JSON for {speaker}")
            else:
                raise ValueError("No JSON found in response")
                
        except (json.JSONDecodeError, ValueError, KeyError) as e:
            print(f"Error parsing response for {speaker}: {e}")
            # Fallback: create a basic summary from the text
            summary = parse_text_manually(text, speaker)
            summaries[speaker] = summary

    # Save summaries
    with open(output_file, "w") as f:
        json.dump(summaries, f, indent=2)
    return summaries

def parse_text_manually(text, speaker):
    """Fallback method to extract basic information from text."""
    tasks = []
    
    # Simple keyword-based extraction
    sentences = text.split('.')
    for sentence in sentences:
        sentence = sentence.strip().lower()
        if any(word in sentence for word in ['completed', 'finished', 'done']):
            tasks.append({
                "description": sentence.capitalize(),
                "status": "completed",
                "blockers": "none"
            })
        elif any(word in sentence for word in ['working on', 'will work', 'today', 'plan to']):
            tasks.append({
                "description": sentence.capitalize(),
                "status": "in progress",
                "blockers": "none"
            })
        elif any(word in sentence for word in ['blocked', 'waiting', 'need']):
            tasks.append({
                "description": sentence.capitalize(),
                "status": "blocked",
                "blockers": sentence.capitalize()
            })
    
    if not tasks:
        tasks.append({
            "description": f"General update from {speaker}",
            "status": "discussed",
            "blockers": "none"
        })
    
    return {"tasks": tasks}

# Example usage (after preprocessing)
c_transcript = read_transcript_from_file("c_transcript.txt")
summaries = generate_summaries(c_transcript)
print("Summaries saved to summaries.json")
