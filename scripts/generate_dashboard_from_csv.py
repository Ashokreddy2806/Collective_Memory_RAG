import sys
from pathlib import Path

# Add project root to path
sys.path.append(str(Path(__file__).resolve().parent.parent))

import pandas as pd
from src import config
from src.evaluation.dashboard_generator import generate_html_dashboard

def main():
    csv_path = config.get_output_path("final_evaluated_results_batch.csv")
    html_path = config.get_output_path("forensic_audit_dashboard.html")
    
    if not csv_path.exists():
        print(f"❌ Error: Could not find evaluation results CSV at: {csv_path}")
        print("Please make sure you have run the pipeline at least once.")
        return
        
    print(f"📖 Reading past evaluation results from: {csv_path}...")
    df = pd.read_csv(csv_path)
    
    # Fill empty values to prevent HTML rendering issues
    df = df.fillna("Not mentioned.")
    
    print("🎨 Compiling HTML Dashboard...")
    generate_html_dashboard(df, html_path)
    print("=" * 80)

if __name__ == "__main__":
    main()
