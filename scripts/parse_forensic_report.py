import sys
import re
import json
from pathlib import Path

# Add project root to path
sys.path.append(str(Path(__file__).resolve().parent.parent))

import pandas as pd
from src import config
from src.evaluation.dashboard_generator import generate_html_dashboard

def parse_report(report_path: Path):
    with open(report_path, "r", encoding="utf-8") as f:
        content = f.read()
        
    # Split by horizontal separators
    blocks = content.split("================================================================================")
    
    parsed_items = []
    
    for block in blocks:
        if not block.strip():
            continue
            
        # Match Target Name and Status
        match_header = re.search(r"(✅ PASS|❌ FAIL) TARGET:\s*(.+)", block)
        if not match_header:
            continue
            
        status = "PASS" if "PASS" in match_header.group(1) else "FAIL"
        name = match_header.group(2).strip()
        
        # Match JSON block
        match_json = re.search(r"OLLAMA'S EXTRACTED JSON:\s*(\{.*?\})", block, re.DOTALL)
        # Match Groq's Verdict reasoning
        match_verdict = re.search(r"GROQ'S VERDICT:\s*(.*)", block, re.DOTALL)
        
        parsed_json = {}
        if match_json:
            try:
                parsed_json = json.loads(match_json.group(1).strip())
            except Exception:
                pass
                
        reasoning = "No explanation provided."
        if match_verdict:
            reasoning = match_verdict.group(1).strip()
            # Truncate at horizontal lines if matched too much
            reasoning = reasoning.split("====")[0].strip()
            reasoning = reasoning.split("----")[0].strip()
            
        # Check if bypassed
        if parsed_json.get("Present_1936") == "Not mentioned.":
            status = "BYPASS"
            reasoning = "No context found in databases."
            
        parsed_items.append({
            "Name": name,
            "Validation_Status": status,
            "Judge_Reasoning": reasoning,
            "Chat_Mention_Context": parsed_json.get("Chat_Mention_Context", "Not mentioned."),
            "Historical_Reference_Context": parsed_json.get("Historical_Reference_Context", "Not mentioned."),
            "Present_1936": parsed_json.get("Present_1936", "Unknown"),
            "Relation_To_Murder": parsed_json.get("Relation_To_Murder", "Not related"),
            "Raw_Ollama_JSON": json.dumps(parsed_json)
        })
        
    return pd.DataFrame(parsed_items)

def main():
    report_path = config.get_output_path("forensic_audit_report.txt")
    html_path = config.get_output_path("forensic_audit_dashboard.html")
    
    if not report_path.exists():
        print(f"❌ Error: Could not find forensic audit text report at: {report_path}")
        return
        
    print(f"📖 Parsing raw text report from: {report_path}...")
    df = parse_report(report_path)
    
    print(f"✅ Successfully parsed {len(df)} entities.")
    
    print("🎨 Compiling HTML Dashboard...")
    generate_html_dashboard(df, html_path)
    print("=" * 80)

if __name__ == "__main__":
    main()
