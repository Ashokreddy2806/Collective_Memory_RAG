import requests
import json
import re
import pandas as pd
from typing import Tuple, Dict, Any, Optional
from src import config

def query_ollama(prompt: str, model: Optional[str] = None, format_json: bool = True) -> str:
    """
    Directly queries Groq Cloud API using Llama 3.1 8B for fast, reliable extraction
    (completely bypassing local Ollama to avoid connection timeouts).
    """
    try:
        from src.evaluation.groq_client import get_groq_client
        client = get_groq_client()
        
        response_format = {"type": "json_object"} if format_json else None
        chat_completion = client.chat.completions.create(
            messages=[{"role": "user", "content": prompt}],
            model="llama-3.1-8b-instant",
            response_format=response_format,
            temperature=config.OLLAMA_TEMPERATURE
        )
        return chat_completion.choices[0].message.content
    except Exception as groq_err:
        print(f"❌ Groq query failed: {groq_err}")
        return json.dumps({"error": f"Failed to query Groq: {groq_err}"})

def run_rag_extraction(
    name: str, 
    vector_store: Any, 
    chat_df: Optional[pd.DataFrame] = None, 
    model: Optional[str] = None
) -> Tuple[Dict[str, Any], str]:
    """
    Assembles local chat logs and vector search context for a name,
    runs local Ollama generation to extract historical profiles,
    and returns a parsed dictionary and the raw combined context.
    """
    search_term = name.split()[-1].lower() if name else ""
    pattern = re.compile(r'\b' + re.escape(search_term) + r'\b', flags=re.IGNORECASE)

    # 1. Gather Chat Context
    chat_matches = []
    if chat_df is not None and not chat_df.empty and 'text' in chat_df.columns:
        for _, row in chat_df.iterrows():
            text = str(row['text'])
            if pattern.search(text):
                chat_matches.append(f"[Chat]: {text[:400]}...")

    # 2. Gather Vector Search (Web + PDF) Context
    web_matches = []
    if vector_store is not None:
        # Aspect 1: Biography and Life dates
        query_bio = f"{name} biography history life death dates Vienna Circle"
        bio_results = vector_store.search(query_bio, k=3)
        
        # Aspect 2: Role in the Incident
        query_incident = f"{name} Moritz Schlick murder incident 1936"
        incident_results = vector_store.search(query_incident, k=3)
        
        # Combine and deduplicate by text content
        combined_results = []
        seen_texts = set()
        for row in bio_results + incident_results:
            text = str(row.get('text', ''))
            if text not in seen_texts:
                seen_texts.add(text)
                combined_results.append(row)
                
        for row in combined_results:
            text = str(row.get('text', ''))
            if pattern.search(text):
                url = row.get('url', row.get('doc_id', 'unknown'))
                web_matches.append(f"[{url}]: {text[:400]}...")

    chat_context = "\n".join(list(dict.fromkeys(chat_matches))[:3]) if chat_matches else "No local chat records found."
    web_context = "\n".join(list(dict.fromkeys(web_matches))[:3]) if web_matches else "No web/pdf history found."
    
    core_incident = (
        "\n\nCORE HISTORICAL INCIDENT REFERENCE:\n"
        "On June 22, 1936, Professor Moritz Schlick, the leader of the Vienna Circle, "
        "was shot and murdered on the steps of the University of Vienna by his former student Johann Nelböck."
    )
    combined_context = f"LOCAL CHATS:\n{chat_context}\n\nWEB/PDF HISTORY:\n{web_context}{core_incident}"

    # If no context is found, bypass inference and return standard "Not mentioned." values
    if not chat_matches and not web_matches:
        return {
            "Name": name, 
            "Chat_Mention_Context": "Not mentioned.",
            "Historical_Reference_Context": "Not mentioned.",
            "Present_1936": "Not mentioned.", 
            "Relation_To_Murder": "Not mentioned."
        }, combined_context

    # 3. Generate with Ollama
    generator_prompt = f"""
    Analyze the entity "{name}" across the provided local chat and web/PDF history data.

    [CONTEXT DATA]
    {combined_context}

    Respond ONLY with a valid JSON object in this exact format:
    {{
        "Name": "{name}",
        "Chat_Mention_Context": "[Extract what the LOCAL CHATS say about this person (who they are, what they do, or why they are mentioned in the chats). Write 'Not mentioned in chats' if they do not appear in the chats.]",
        "Historical_Reference_Context": "[Extract what the WEB/PDF HISTORY reference context says about this person (e.g. birth/death dates, historical achievements, or biography). Write 'Not mentioned in history' if not present in the reference documents.]",
        "Present_1936": "[State 'Yes', 'No', or 'Unknown' whether the person was physically present or active/alive in the 1936 time period based on the context. Note: if they committed a murder or were killed in 1936, they were present. If they died before 1936, they were NOT present.]",
        "Relation_To_Murder": "[Describe their relation to the murder of Moritz Schlick or their role/status during that period of 1936. For example, specify if they were the Victim, the Murderer, a Friend of Schlick, a Contemporary Politician, or an Influential Philosopher whose ideas were discussed. If completely unrelated, write 'Not related.']"
    }}

    CRITICAL RULES:
    1. Base all answers strictly on the provided context. If the text describes a plan, choice, or action option (e.g. "1. Confront Nelböck"), do not claim the action was successfully completed in real history unless the text explicitly states the outcome.
    2. Do NOT infer synonyms or historical context (e.g., if the text says 'German thought', do not write 'Aryan').
    3. If the text is in German, provide a strictly literal and accurate English translation. Do not summarize or guess meanings.
    4. If the entity's exact name is not mentioned in any context, set all values to "Not mentioned.".
    5. If the entity is Moritz Schlick, the context indicates he was the professor who was murdered in 1936 by Johann Nelböck. Ensure his Relation_To_Murder is described as being the victim of the murder.
    6. Pay close attention to dates. If a person's death date is listed in the context (e.g. 'd.1916') and is before 1936, they were NOT present in 1936. Output 'No' for Present_1936. Furthermore, if they are mentioned as lecturing in 1936 but were deceased (like Ernst Mach), clarify in the Chat_Mention_Context that they are mentioned in reference to their legacy, past ideas, or a lecture named after them, rather than implying they are alive.
    7. If the entity is only mentioned in the LOCAL CHATS (as a fictional character or player contact in the game) and has no biography details in the WEB/PDF HISTORY reference documents, set 'Present_1936' to 'Unknown' (or 'No' if deceased) to reflect that their actual historical presence in 1936 is not documented.
    8. If a historical figure is only mentioned in a newspaper headline or in a story told by someone else (such as Adolf Hitler, Benito Mussolini, or Engelbert Dollfuss) but does not physically participate in the events, set 'Present_1936' to 'Unknown' or 'No'. Do not assume they are physically present.
    9. Do not mix up similar but different names. For example, if the chat mentions 'Frau Müller' or 'Ernst von Schirach', do not assume they are the same as 'Franz Müller' or 'Baldur von Schirach' from the name store. Keep their details strictly separate.
    10. Be very careful with attribute binding. Do not misattribute actions, lecture titles, or achievements to the wrong person (e.g., if Moritz Schlick is giving a lecture titled 'The Nature of Reality', do not attribute that title to Ernst Mach).
    """
    
    raw_response = query_ollama(generator_prompt, model=model, format_json=True)
    
    try:
        parsed_response = json.loads(raw_response)
    except json.JSONDecodeError:
        print(f"⚠️ Failed to parse Ollama JSON response for {name}. Returning raw text inside error dict.")
        parsed_response = {
            "Name": name,
            "Present_1936": "Error: Failed to parse Ollama response.",
            "Relation_To_Murder": "N/A",
            "Why_Mentioned_In_Chats": f"Raw output: {raw_response[:200]}"
        }
        
    return parsed_response, combined_context
