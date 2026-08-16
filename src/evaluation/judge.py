import json
from typing import Dict, Any, Optional
from src.evaluation.groq_client import get_groq_client
from src import config

def evaluate_with_groq(context: str, ollama_output: str, model: Optional[str] = None) -> Dict[str, Any]:
    """
    Submits source context and Ollama profile extraction to Groq (Llama-3.3-70b)
    to judge if the output is factually grounded in the source text.
    """
    model_name = model or config.EVALUATOR_LLM
    
    judge_prompt = f"""
    You are a data validation judge. Verify if the generated JSON output is grounded in the provided source text.

    [SOURCE CONTEXT]
    {context}

    [GENERATED JSON OUTPUT]
    {ollama_output}

    Task: Evaluate the fields. Are there any facts in the JSON values that do NOT exist in the source context?

    CRITICAL RULES:
    1. The JSON contains the keys "Present_1936", "Relation_To_Murder", "Chat_Mention_Context", and "Historical_Reference_Context". DO NOT penalize the output for containing these keys or concepts, as they are required.
    2. Only evaluate if the *values* assigned to those keys are factually accurate to the source text.
    3. Accurate translations from German to English are acceptable and should PASS.
    4. Allow reasonable, direct logical deductions. E.g., if the context states "The murder of Schlick in 1936 by former student Johann Nelböck", it is a deduction (not a hallucination) to state that Nelböck was present/active in 1936 and was the murderer. Do not be overly pedantic about physical presence if their actions in 1936 are described.
    5. Grounding Source: The provided context contains both LOCAL CHATS and WEB/PDF HISTORY. A fact is validly grounded if it exists in EITHER of these sections. Do not fail a fact just because it is mentioned in the WEB/PDF HISTORY but not in the LOCAL CHATS (or vice versa). Both sections constitute the source context.

    Respond ONLY with a valid JSON object in this exact format:
    {{
        "Validation Status": "PASS or FAIL",
        "Judge Reasoning": "[1 sentence explaining why it passed, or identifying the exact hallucinated fact]"
    }}
    """
    
    try:
        client = get_groq_client()
        response = client.chat.completions.create(
            model=model_name,
            messages=[{"role": "user", "content": judge_prompt}],
            response_format={"type": "json_object"},
            temperature=0.0
        )
        raw_result = response.choices[0].message.content
        return json.loads(raw_result)
    except Exception as e:
        print(f"Error calling Groq validation judge: {e}")
        return {
            "Validation Status": "ERROR", 
            "Judge Reasoning": f"Groq validation failed: {str(e)}"
        }
