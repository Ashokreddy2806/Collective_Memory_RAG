import sys
import os
import json
import re
from pathlib import Path

# Set UTF-8 encoding
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8')

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.append(str(PROJECT_ROOT))

from src import config
from src.evaluation.llm_client import query_llm
from src.evaluation.judge import evaluate_with_groq

def parse_target_contexts(report_path: Path):
    with open(report_path, "r", encoding="utf-8") as f:
        text = f.read()

    pattern = r'(?:✅|❌) (?:PASS|FAIL) TARGET: (.*?)\n(.*?)(?=(?:(?:✅|❌) (?:PASS|FAIL) TARGET: )|\Z)'
    targets = re.findall(pattern, text, re.DOTALL)
    
    parsed = []
    for raw_name, content in targets[:5]:
        name = raw_name.strip()
        ctx_match = re.search(r'RAW CONTEXT GIVEN TO MODELS:\s*(.*?)\s*OLLAMA\'S EXTRACTED JSON:', content, re.DOTALL)
        ctx = ctx_match.group(1).strip() if ctx_match else ""
        parsed.append((name, ctx))
    return parsed

def test_api_for_name(name: str, context: str):
    print(f"\n{'='*70}", flush=True)
    print(f"🎯 Testing Name: {name}", flush=True)
    print(f"{'='*70}", flush=True)
    
    # 1. Extractor API Call
    generator_prompt = f"""
Analyze the entity "{name}" across the provided local chat and web/PDF history data.

[CONTEXT DATA]
{context}

Respond ONLY with a valid JSON object in this exact format:
{{
    "Name": "{name}",
    "Chat_Mention_Context": "[Extract what the LOCAL CHATS say about this person. Write 'Not mentioned in chats' if they do not appear in the chats.]",
    "Historical_Reference_Context": "[Extract what the WEB/PDF HISTORY reference context says about this person. Write 'Not mentioned in history' if not present in the reference documents.]",
    "Present_1936": "[State 'Yes', 'No', or 'Unknown' whether the person was physically present or active/alive in the 1936 time period based on the context.]",
    "Relation_To_Murder": "[Describe their relation to the murder of Moritz Schlick or their role/status during that period of 1936.]"
}}
"""
    print("📡 Calling Extractor Endpoint (LLM)...", flush=True)
    try:
        raw_extraction = query_llm(generator_prompt, role="extractor", format_json=True)
        extraction_data = json.loads(raw_extraction)
        print("✅ Extractor Endpoint Returned:", flush=True)
        print(json.dumps(extraction_data, indent=2, ensure_ascii=False), flush=True)
    except Exception as e:
        print(f"❌ Extractor Endpoint Error: {e}", flush=True)
        extraction_data = {"Error": str(e)}
        raw_extraction = json.dumps(extraction_data)

    # 2. Judge API Call
    print("\n⚖️ Calling Judge Endpoint (Groq Evaluation)...", flush=True)
    try:
        eval_result = evaluate_with_groq(context, raw_extraction)
        print("✅ Judge Endpoint Returned:", flush=True)
        print(json.dumps(eval_result, indent=2, ensure_ascii=False), flush=True)
    except Exception as e:
        print(f"❌ Judge Endpoint Error: {e}", flush=True)
        eval_result = {"Validation Status": "ERROR", "Judge Reasoning": str(e)}

    return {
        "Name": name,
        "Extraction": extraction_data,
        "Evaluation": eval_result
    }

def main():
    print("======================================================================")
    print("🧪 API ENDPOINT VERIFICATION TEST FOR FIRST 5 HISTORICAL NAMES")
    print("======================================================================")
    
    report_file = PROJECT_ROOT / "data" / "output" / "forensic_audit_report.txt"
    if not report_file.exists():
        print(f"❌ Forensic report file not found at {report_file}")
        return

    targets = parse_target_contexts(report_file)
    print(f"📋 Loaded first 5 target entities:")
    for i, (name, _) in enumerate(targets, 1):
        print(f"  {i}. {name}")

    results = []
    for name, ctx in targets:
        res = test_api_for_name(name, ctx)
        results.append(res)

    output_json = PROJECT_ROOT / "data" / "output" / "test_first_5_api_results.json"
    with open(output_json, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print(f"\n💾 Test results saved to: {output_json}")

    print("\n" + "="*70)
    print("📊 SUMMARY TABLE")
    print("="*70)
    print(f"{'#':<3} | {'Name':<22} | {'Present_1936':<14} | {'Status':<8} | {'Judge Reasoning':<40}")
    print("-" * 95)
    for i, r in enumerate(results, 1):
        name = r["Name"]
        ext = r["Extraction"]
        judge = r["Evaluation"]
        present = ext.get("Present_1936", "N/A")
        status = judge.get("Validation Status", "ERROR")
        reasoning = judge.get("Judge Reasoning", "N/A")
        # Truncate reasoning if too long
        if len(reasoning) > 50:
            reasoning = reasoning[:47] + "..."
        print(f"{i:<3} | {name:<22} | {present:<14} | {status:<8} | {reasoning}")
    print("="*70)

if __name__ == "__main__":
    main()
