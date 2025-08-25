from groq import Groq
import json
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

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

def generate_summaries(c_transcript, output_file="summariess.json"):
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
    
    # Check for half-day mentions
    text_lower = text.lower()
    hours = "4.00" if any(phrase in text_lower for phrase in ['first half', 'second half', '1st half', '2nd half']) else "8.00"
    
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
    
    # If no completed tasks found, return empty array instead of general update
    return {"tasks": tasks}

# Example usage (after preprocessing)
c_transcript = read_transcript_from_file("c_transcript.txt")
summaries = generate_summaries(c_transcript)
print("Summaries saved to summaries.json")
