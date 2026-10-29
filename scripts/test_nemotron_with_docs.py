import sys
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8')

import json
from pathlib import Path

# Add project root to path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.append(str(PROJECT_ROOT))

from openai import OpenAI
from src import config

client = OpenAI(
    base_url="https://integrate.api.nvidia.com/v1",
    api_key=config.NVIDIA_API_KEY
)

test_context = """
[LOCAL CHAT LOGS]:
[Chat 1]: ==== Final Chat Transcript ====
=== MODEL USED: groq/llama3.1-8b ===
[07/05/2025, 17:01:58] ROBOPSY: You find yourself standing in a small telephone booth outside the University of Vienna's main building. The year is 1936. You notice a group of students gathered near the entrance discussing something in hushed tones.
[Chat 2]: You approach the bulletin board and scan the notices. You notice a small notice announcing a lecture by Professor Moritz Schlick, titled 'The Nature of Reality'. Another notice mentions Johann Nelböck—a former student of Schlick's—who publicly denounced him as a 'traitor to Aryan thought.'

[HISTORICAL CORPUS & REFERENCE DOCUMENTS]:
Moritz Schlick, founder of the Vienna Circle, was born on April 14, 1882 in Berlin. He was a Professor of Philosophy at the University of Vienna.
On June 22, 1936, Professor Moritz Schlick was shot and murdered on the steps of the University of Vienna by his former doctoral student Johann Nelböck. Nelböck shot him four times in the chest and leg.
"""

def extract_entity(name: str):
    prompt = f"""
Analyze the entity "{name}" based ONLY on the provided local chat logs and historical reference documents.

[DOCUMENT CONTEXT]
{test_context}

Respond ONLY with a valid JSON object in this exact format:
{{
    "Name": "{name}",
    "Chat_Mention_Context": "[What the local chat logs state about this person]",
    "Historical_Reference_Context": "[What the historical reference documents state about this person]",
    "Present_1936": "[State 'Yes' or 'No' whether the person was present/alive in 1936 based on the context]",
    "Relation_To_Murder": "[Describe their relation to the murder of Moritz Schlick on June 22, 1936]"
}}
"""
    print(f"\n=======================================================", flush=True)
    print(f"📡 Querying Nemotron for: {name}", flush=True)
    print(f"=======================================================", flush=True)
    
    completion = client.chat.completions.create(
        model="nvidia/nemotron-3.5-lightning-30b-a3b",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.1,
        max_tokens=4096,
        extra_body={"chat_template_kwargs": {"enable_thinking": False}}
    )
    
    msg = completion.choices[0].message
    content = msg.content
    print("Nemotron Content Output:", flush=True)
    print(content, flush=True)
    
    # Clean and parse JSON
    cleaned = content.strip()
    if cleaned.startswith("```json"):
        cleaned = cleaned[7:]
    if cleaned.startswith("```"):
        cleaned = cleaned[3:]
    if cleaned.endswith("```"):
        cleaned = cleaned[:-3]
    cleaned = cleaned.strip()
    
    try:
        parsed = json.loads(cleaned)
        print("\n✅ Successfully Parsed JSON:", flush=True)
        print(json.dumps(parsed, indent=2, ensure_ascii=False), flush=True)
        return True, parsed
    except Exception as e:
        print(f"\n❌ JSON parse error: {e}", flush=True)
        return False, content

def main():
    print("Testing Nemotron 3.5 Lightning with Document Context...", flush=True)
    for name in ["Moritz Schlick", "Johann Nelböck"]:
        extract_entity(name)

if __name__ == "__main__":
    main()
