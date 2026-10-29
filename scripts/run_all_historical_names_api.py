import sys
import os
import json
import re
import time
from pathlib import Path

# Set UTF-8 encoding for stdout/stderr
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8')

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.append(str(PROJECT_ROOT))

from src import config
from src.evaluation.llm_client import query_llm
from src.evaluation.judge import evaluate_with_groq

SLEEP_PER_ENTITY = 3.0  # Safe pacing sleep between entities

def parse_all_target_contexts(report_path: Path):
    """
    Parses all target names and their raw contexts from forensic_audit_report.txt.
    """
    with open(report_path, "r", encoding="utf-8") as f:
        text = f.read()

    pattern = r'(?:✅|❌) (?:PASS|FAIL) TARGET: (.*?)\n(.*?)(?=(?:(?:✅|❌) (?:PASS|FAIL) TARGET: )|\Z)'
    targets = re.findall(pattern, text, re.DOTALL)
    
    parsed = []
    seen = set()
    for raw_name, content in targets:
        name = raw_name.strip()
        if name in seen:
            continue
        seen.add(name)
        ctx_match = re.search(r'RAW CONTEXT GIVEN TO MODELS:\s*(.*?)\s*OLLAMA\'S EXTRACTED JSON:', content, re.DOTALL)
        ctx = ctx_match.group(1).strip() if ctx_match else ""
        parsed.append((name, ctx))
    return parsed

def test_api_for_name(name: str, context: str, max_retries: int = 3):
    """
    Runs extraction and validation for a single historical figure with retry backoff.
    """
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
    extraction_data = {}
    raw_extraction = ""

    # 1. Extractor API Call with Retries
    for attempt in range(max_retries):
        try:
            raw_extraction = query_llm(generator_prompt, role="extractor", format_json=True)
            extraction_data = json.loads(raw_extraction)
            break
        except Exception as e:
            if attempt < max_retries - 1:
                wait_sec = 5 * (attempt + 1)
                print(f"    ⚠️ Extractor retry {attempt+1}/{max_retries} for {name}: {e}. Waiting {wait_sec}s...", flush=True)
                time.sleep(wait_sec)
            else:
                print(f"    ❌ Extractor failed after {max_retries} attempts: {e}", flush=True)
                extraction_data = {"Error": str(e)}
                raw_extraction = json.dumps(extraction_data)

    # 2. Judge API Call with Retries
    eval_result = {}
    for attempt in range(max_retries):
        try:
            eval_result = evaluate_with_groq(context, raw_extraction)
            break
        except Exception as e:
            if attempt < max_retries - 1:
                wait_sec = 5 * (attempt + 1)
                print(f"    ⚠️ Judge retry {attempt+1}/{max_retries} for {name}: {e}. Waiting {wait_sec}s...", flush=True)
                time.sleep(wait_sec)
            else:
                print(f"    ❌ Judge failed after {max_retries} attempts: {e}", flush=True)
                eval_result = {"Validation Status": "ERROR", "Judge Reasoning": str(e)}

    return {
        "Name": name,
        "Extraction": extraction_data,
        "Evaluation": eval_result
    }

def main():
    print("=" * 80)
    print("🚀 BATCH EXTRACTION & EVALUATION PIPELINE FOR ALL HISTORICAL NAMES")
    print(f"⏱️ Configured pacing delay: {SLEEP_PER_ENTITY}s per entity to prevent 429 rate limits")
    print("=" * 80)
    
    report_file = PROJECT_ROOT / "data" / "output" / "forensic_audit_report.txt"
    if not report_file.exists():
        print(f"❌ Forensic report file not found at {report_file}")
        return

    targets = parse_all_target_contexts(report_file)
    total_entities = len(targets)
    print(f"📋 Loaded {total_entities} unique target entities to evaluate.")

    checkpoint_file = PROJECT_ROOT / "data" / "output" / "all_names_api_checkpoint.jsonl"
    checkpoint_data = {}
    if checkpoint_file.exists():
        try:
            with open(checkpoint_file, "r", encoding="utf-8") as f:
                for line in f:
                    if line.strip():
                        item = json.loads(line)
                        checkpoint_data[item["Name"]] = item
            print(f"📦 Resumed checkpoint: {len(checkpoint_data)}/{total_entities} entities already completed.")
        except Exception as e:
            print(f"⚠️ Failed reading checkpoint: {e}. Starting fresh.")

    results = []
    start_time = time.time()
    pass_count = 0
    fail_count = 0
    error_count = 0

    for idx, (name, ctx) in enumerate(targets, 1):
        if name in checkpoint_data:
            item = checkpoint_data[name]
            results.append(item)
            status = item["Evaluation"].get("Validation Status", "ERROR")
            if status == "PASS":
                pass_count += 1
            elif status == "FAIL":
                fail_count += 1
            else:
                error_count += 1
            continue

        elapsed = time.time() - start_time
        completed_new = len(results) - len(checkpoint_data)
        if completed_new > 0:
            avg_per_item = elapsed / completed_new
            remaining_items = total_entities - idx + 1
            eta_sec = int(avg_per_item * remaining_items)
            eta_str = f"{eta_sec // 60}m {eta_sec % 60:02d}s"
        else:
            eta_str = "calculating..."

        print(f"\n[{idx}/{total_entities}] ({(idx/total_entities)*100:.1f}%) 🎯 {name} (ETA: {eta_str})", flush=True)
        res = test_api_for_name(name, ctx)
        results.append(res)

        status = res["Evaluation"].get("Validation Status", "ERROR")
        reasoning = res["Evaluation"].get("Judge Reasoning", "N/A")
        if status == "PASS":
            pass_count += 1
            print(f"    ✅ PASS: {reasoning[:80]}...", flush=True)
        elif status == "FAIL":
            fail_count += 1
            print(f"    ❌ FAIL: {reasoning[:80]}...", flush=True)
        else:
            error_count += 1
            print(f"    ⚠️ ERROR: {reasoning[:80]}...", flush=True)

        # Write to checkpoint file
        try:
            with open(checkpoint_file, "a", encoding="utf-8") as f:
                f.write(json.dumps(res, ensure_ascii=False) + "\n")
        except Exception as e:
            print(f"    ⚠️ Checkpoint write error: {e}", flush=True)

        # Rate-limiting delay
        if idx < total_entities:
            time.sleep(SLEEP_PER_ENTITY)

    total_time = time.time() - start_time
    print("\n" + "=" * 80)
    print(f"🎉 COMPLETED ALL {len(results)} ENTITIES in {total_time/60:.2f} minutes!")
    print(f"📊 Summary: ✅ PASS: {pass_count} | ❌ FAIL: {fail_count} | ⚠️ ERROR: {error_count}")
    print("=" * 80)

    # Save final complete JSON
    output_json = PROJECT_ROOT / "data" / "output" / "all_62_names_api_results.json"
    with open(output_json, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print(f"💾 Full JSON saved to: {output_json}")

    # Save clean summary CSV
    output_csv = PROJECT_ROOT / "data" / "output" / "all_62_names_api_results.csv"
    try:
        import csv
        with open(output_csv, "w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["Index", "Name", "Present_1936", "Relation_To_Murder", "Validation_Status", "Judge_Reasoning"])
            for i, r in enumerate(results, 1):
                n = r["Name"]
                ext = r.get("Extraction", {})
                ev = r.get("Evaluation", {})
                writer.writerow([
                    i,
                    n,
                    ext.get("Present_1936", "N/A"),
                    ext.get("Relation_To_Murder", "N/A"),
                    ev.get("Validation Status", "N/A"),
                    ev.get("Judge Reasoning", "N/A")
                ])
        print(f"💾 Summary CSV saved to: {output_csv}")
    except Exception as e:
        print(f"⚠️ Failed to write CSV: {e}")

if __name__ == "__main__":
    main()
