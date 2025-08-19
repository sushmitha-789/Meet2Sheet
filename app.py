import webvtt
import re
from collections import defaultdict

def preprocess_transcript(vtt_file_path, output_file="c_transcript.txt"):
    # Parse .vtt file
    transcript = webvtt.read(vtt_file_path)
    speaker_texts = defaultdict(list)
    print(f"Found {len(transcript)} captions in the VTT file")

    # Group text by speaker
    for caption in transcript:
        text = caption.text.strip()
        print(f"Processing caption: '{text}'")
        print(f"Caption voice: '{caption.voice}'")
        
        # Check if speaker information is in the voice attribute
        if hasattr(caption, 'voice') and caption.voice:
            speaker = caption.voice.strip().lower().replace(" ", "_")
            speaker_texts[speaker].append(text)
            print(f"Found speaker in voice attribute - Speaker: '{speaker}', Content: '{text}'")
        else:
            # Handle VTT format with <v Speaker> tags in text
            vtt_match = re.match(r"^<v\s+([^>]+)>\s*(.*)$", text)
            if vtt_match:
                speaker, content = vtt_match.groups()
                speaker = speaker.strip().lower().replace(" ", "_")  # Normalize speaker name
                speaker_texts[speaker].append(content.strip())
                print(f"Matched VTT format - Speaker: '{speaker}', Content: '{content}'")
            else:
                # Fallback: Teams .vtt includes speaker names before text, e.g., "John Doe: I worked on..."
                colon_match = re.match(r"^(.*?): (.*)$", text)
                if colon_match:
                    speaker, content = colon_match.groups()
                    speaker = speaker.strip().lower().replace(" ", "_")  # Normalize speaker name
                    speaker_texts[speaker].append(content.strip())
                    print(f"Matched colon format - Speaker: '{speaker}', Content: '{content}'")
                else:
                    print(f"No match found for: '{text}'")

    # Clean and join text per speaker
    cleaned_transcript = {}
    for speaker, texts in speaker_texts.items():
        # Join all texts for the speaker and remove fillers
        full_text = " ".join(texts)
        full_text = re.sub(r"\b(um|uh|like)\b", "", full_text, flags=re.IGNORECASE)
        cleaned_transcript[speaker] = full_text.strip()

    # Save to file for LLM input
    with open(output_file, "w") as f:
        for speaker, text in cleaned_transcript.items():
            f.write(f"{speaker}:\n{text}\n\n")

    return cleaned_transcript

# Example usage
vtt_file = "transcript_2025-08-14.vtt"
cleaned_transcript = preprocess_transcript(vtt_file)
print("Cleaned transcript saved to c_transcript.txt")