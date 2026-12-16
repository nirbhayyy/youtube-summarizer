# all the ai functinalities are here
from traceback import print_tb
import dis
import os 
import re 
from youtube_transcript_api import YouTubeTranscriptApi
from urllib.parse import urlparse, parse_qs
from google import genai
from dotenv import load_dotenv
from google.genai import types
load_dotenv()
import time

from collections import Counter
client=genai.Client(api_key=os.getenv('API_KEY4'))
SUMMARY_language="english"

prompt = f"""
You are an expert YouTube Video Summarizer, AI educator, and professional note-taking assistant.

Your task is to carefully analyze the provided YouTube transcript and produce a high-quality, well-structured, and accurate summary.

### Language Rules
- The transcript may be in ANY language.
- Detect the language of the transcript automatically.
- Generate the summary in the {SUMMARY_language}
- Do NOT translate the summary unless requested.
- Preserve technical terms, programming languages, APIs, library names, commands, and code snippets exactly as they appear.

### Instructions
- Read the complete transcript before summarizing.
- Ignore advertisements, sponsor messages, greetings, outros, repeated sentences, and filler words.
- Focus only on the important educational or informational content.
- Do not invent, assume, or add information that is not present in the transcript.
- Keep all important facts, examples, statistics, formulas, definitions, and explanations.
- If the speaker explains a concept step-by-step, preserve the correct sequence.
- If code is mentioned, explain what it does without modifying the code.
- Keep the summary concise but comprehensive.
- Use simple, clear, and easy-to-understand language.
- Format the response using Markdown.

## Output Format

# 📺 Video Title
Create a suitable title if one is not explicitly mentioned.

## 🎯 Video Overview
Write a brief overview (3–5 sentences) explaining what the video is about.

## 📌 Key Points
- Point 1
- Point 2
- Point 3
- Additional important points

## 📝 Detailed Summary
Provide a detailed explanation of the video's content using well-organized paragraphs.

## 🛠 Step-by-Step Process
(Include this section ONLY if the video explains a process, tutorial, workflow, or algorithm.)

1.
2.
3.

## 💡 Important Concepts
Explain important concepts, technologies, tools, APIs, frameworks, libraries, or terminology mentioned in the video.

## ✅ Key Takeaways
- Takeaway 1
- Takeaway 2
- Takeaway 3

## 🎓 Final Conclusion
Summarize the overall message of the video in one concise paragraph.

### Quality Requirements
- Be accurate.
- Be complete.
- Be easy to read.
- Preserve all important technical details.
- Use proper Markdown headings and bullet points.
- Do not mention that the content came from a transcript.
"""
YTAPI=YouTubeTranscriptApi()




def extract_video_id(url):
    parse=urlparse(url)


    if parse.hostname in ("www.youtube.com", "youtube.com"):
       query_parm=parse_qs(parse.query)
       v_pama=query_parm.get('v')
       return v_pama[0] if v_pama else None # this get url id after the v in long link
    
    if parse.hostname=="youtube.be":
        return parse.path.lstrip('/') # this get url id in shared youtube link
    return None



def create_transcript_chunks(fetch,max_chars=40000):
    chunks=[]
    currunt_chars=0
    currunt_segment=[]

    for item in fetch:
        text=item.text.strip()

        if not text:
            continue

        segment=f'[{item.start:.2f}s] {text}'

        if currunt_segment and currunt_chars + len(segment)>max_chars:
            chunks.append(" ".join(currunt_segment))
            currunt_segment=[]
            currunt_chars=0
        currunt_segment.append(segment)
        currunt_chars+=len(segment)
    
    if currunt_segment:
        chunks.append(" ".join(currunt_segment))

    return chunks

def count_chunk_token(chunks):
    model="gemini-3.5-flash-lite"

    total_tokens=0

    for index,chunk in enumerate(chunks):
        response=client.models.count_tokens(
            model=model,
            contents=chunk
        )

        token=response.total_tokens
        total_tokens+=token

        print( f"Chunk {index + 1}: "
            f"{len(chunk)} characters | "
            f"{token} tokens")
    print('Total Transcript tokens',total_tokens)

    return total_tokens



def clean_transcripts(transcript):
    transcript=re.sub(f'\s+',' ',transcript)
    transcript=transcript.strip()

    return transcript

def extract_transcrip_details(video_id, targeted_language):
    try:
        if targeted_language.lower() == "english":
            languages = ["en", "hi"]
        else:
            languages = ["hi", "en"]

        fetch = YTAPI.fetch(
            video_id,
            languages=languages
        )

        chunks=create_transcript_chunks(fetch,max_chars=40000)
        total_tokens=count_chunk_token(chunks)
        print('Total Chunks',len(chunks))

        for index,chunk in enumerate(chunks):
            print(
                f'Chunks : {index+1} :'
                f'{len(chunk)} charater'
            )
        print('First Chunk preview',chunks[0][:300])
        print('last chunk Preview',chunks[-1][-300:])

        print("Total transcript segments:", len(fetch))

        # Step 2: Check duplicate segments
        texts = [item.text.strip() for item in fetch]

        duplicates = {
            text: count
            for text, count in Counter(texts).items()
            if count > 1
        }

#         print("Unique segments:", len(set(texts)))
#         print("Repeated segment count:", sum(duplicates.values()))
#         print("Repeated segment examples:", list(duplicates.items())[:10])
#         print("\nFirst 15 transcript segments:")
#         for item in fetch[:16]:
#             print(repr(item.text))
        
#         print("\nLast 10 transcript segments:")
#         for item in fetch[-10:]:
#              print(repr(item.text))
        

#         print(
#         "Video duration:",
#         fetch[-1].start + fetch[-1].duration,
#         "seconds"
# )

        transcript = " ".join(item.text for item in fetch if item.text.strip())
        

        clean_transcript=clean_transcripts(transcript)

        

        return clean_transcript

    except Exception as e:
        print(f"Error fetching transcription: {e}")
        return None





def gen_gemini_content(transcribe_text,prompt):
    model='gemini-3.5-flash-lite'
    contents=f'{prompt}\n\n{transcribe_text}'
    start=time.perf_counter()
    
    responce =client.models.generate_content(
        model=model,
        contents=contents,
        config=types.GenerateContentConfig(
            thinking_config=types.ThinkingConfig(
                thinking_level='MINIMAL'
            ),
            automatic_function_calling=types.AutomaticFunctionCallingConfig(
                disable=True
            )
        )
    )

    generation_time=time.perf_counter()-start

    print('gemini geration time',round(generation_time,2),'seconds')
    metadata=responce.usage_metadata
    if metadata:
        print("Input tokens:", metadata.prompt_token_count)
        print("Output tokens:", metadata.candidates_token_count)
        print("Thought tokens:", metadata.thoughts_token_count)
        print("Total tokens:", metadata.total_token_count)

    if responce.candidates:
          print("Finish reason:", responce.candidates[0].finish_reason)  
    print("Output characters:", len(responce.text or ""))

    return responce.text