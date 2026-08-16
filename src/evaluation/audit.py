import pandas as pd
from pathlib import Path
from typing import Optional

def run_forensic_audit(diagnostic_df: pd.DataFrame, output_file: Optional[Path] = None):
    """
    Identifies and logs cases of evaluation validation, printing status (PASS/FAIL),
    raw contexts, extracted JSONs, and judge's reasoning for all processed entities.
    """
    if diagnostic_df.empty:
        print("⚠️ No evaluation data provided for audit.")
        return

    audit_lines = []
    audit_lines.append("🔬 FORENSIC AUDIT OF EVALUATIONS (PASS & FAIL)")
    audit_lines.append("=" * 80)
    
    for idx, row in diagnostic_df.iterrows():
        status = row.get('Validation_Status', 'UNKNOWN')
        icon = "✅ PASS" if status == 'PASS' else "❌ FAIL"
        
        audit_lines.append(f"\n{icon} TARGET: {row.get('Name', 'Unknown')}")
        audit_lines.append("-" * 40)
        audit_lines.append(f"RAW CONTEXT GIVEN TO MODELS:\n{row.get('Source_Context', 'N/A')}\n")
        audit_lines.append(f"OLLAMA'S EXTRACTED JSON:\n{row.get('Raw_Ollama_JSON', 'N/A')}\n")
        audit_lines.append(f"GROQ'S VERDICT:\n{row.get('Judge_Reasoning', 'N/A')}\n")
        audit_lines.append("=" * 80)

    audit_text = "\n".join(audit_lines)
    print(audit_text)
    
    if output_file:
        try:
            with open(output_file, "w", encoding="utf-8") as f:
                f.write(audit_text)
            print(f"📄 Audit results saved to {output_file}")
        except Exception as e:
            print(f"Error saving audit results: {e}")
            
    return diagnostic_df
