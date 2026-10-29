import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent.parent))

from src.evaluation.llm_client import query_llm

print("Testing query_llm with NVIDIA Nemotron...")
res = query_llm('Respond ONLY with JSON: {"status": "nemotron_working"}', role="extractor", format_json=True)
print("Result:", res)
