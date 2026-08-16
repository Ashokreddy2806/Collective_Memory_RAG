import os
import json
import pandas as pd
from pathlib import Path
from src import config

def generate_html_dashboard(df: pd.DataFrame, output_path: Path):
    """
    Generates a premium, interactive, self-contained HTML dashboard of the evaluation results.
    """
    # 1. Calculate stats
    total = len(df)
    passed = len(df[df["Validation_Status"] == "PASS"])
    failed = len(df[df["Validation_Status"] == "FAIL"])
    bypassed = len(df[df["Validation_Status"] == "BYPASS"])
    
    pass_rate = round((passed / total) * 100) if total > 0 else 0
    
    # 2. Compile entity rows
    entity_rows = []
    for idx, row in df.iterrows():
        status = row["Validation_Status"]
        badge_class = f"badge-{status.lower()}"
        reasoning = row.get("Judge_Reasoning", "No explanation provided.")
        
        # Determine border color based on status
        card_class = f"card-{status.lower()}"
        
        # Safe JSON loading for contexts if they exist
        raw_json_str = row.get("Raw_Ollama_JSON", "{}")
        try:
            parsed_json = json.loads(raw_json_str)
        except Exception:
            parsed_json = {}
            
        chat_context = parsed_json.get("Chat_Mention_Context", row.get("Chat_Mention_Context", "N/A"))
        hist_context = parsed_json.get("Historical_Reference_Context", row.get("Historical_Reference_Context", "N/A"))
        present_1936 = parsed_json.get("Present_1936", row.get("Present_1936", "N/A"))
        relation_murder = parsed_json.get("Relation_To_Murder", row.get("Relation_To_Murder", "N/A"))
        
        row_html = f"""
        <div class="entity-card {card_class}" data-name="{row['Name'].lower()}" data-status="{status.lower()}">
            <div class="card-header" onclick="toggleCard(this)">
                <div class="header-left">
                    <span class="entity-name">{row['Name']}</span>
                </div>
                <div class="header-right">
                    <span class="badge {badge_class}">{status}</span>
                    <span class="arrow">▼</span>
                </div>
            </div>
            <div class="card-body">
                <div class="audit-grid">
                    <div class="audit-section">
                        <h4>Chat logs context</h4>
                        <p>{chat_context}</p>
                    </div>
                    <div class="audit-section">
                        <h4>Web/PDF reference context</h4>
                        <p>{hist_context}</p>
                    </div>
                </div>
                
                <div class="extracted-details">
                    <div class="detail-item">
                        <strong>Present in 1936:</strong> {present_1936}
                    </div>
                    <div class="detail-item">
                        <strong>Relation to Murder:</strong> {relation_murder}
                    </div>
                </div>
                
                <div class="judge-box">
                    <strong>Groq Judge Verdict Reason:</strong>
                    <p class="judge-reasoning">{reasoning}</p>
                </div>
            </div>
        </div>
        """
        entity_rows.append(row_html)
        
    compiled_rows = "\n".join(entity_rows)
    
    # 3. Generate complete HTML
    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Vienna Circle RAG - Forensic Audit Dashboard</title>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet">
    <style>
        :root {{
            --bg-color: #0f172a;
            --card-bg: #1e293b;
            --text-main: #f8fafc;
            --text-muted: #94a3b8;
            --border-color: #334155;
            
            --pass-color: #22c55e;
            --pass-bg: rgba(34, 197, 94, 0.15);
            --fail-color: #ef4444;
            --fail-bg: rgba(239, 68, 68, 0.15);
            --bypass-color: #64748b;
            --bypass-bg: rgba(100, 116, 139, 0.15);
        }}
        
        * {{
            box-sizing: border-box;
            margin: 0;
            padding: 0;
        }}
        
        body {{
            font-family: 'Inter', sans-serif;
            background-color: var(--bg-color);
            color: var(--text-main);
            padding: 2rem;
            line-height: 1.5;
        }}
        
        .container {{
            max-width: 1100px;
            margin: 0 auto;
        }}
        
        header {{
            margin-bottom: 2rem;
            border-bottom: 1px solid var(--border-color);
            padding-bottom: 1.5rem;
        }}
        
        h1 {{
            font-size: 1.75rem;
            font-weight: 700;
            margin-bottom: 0.5rem;
            letter-spacing: -0.025em;
        }}
        
        .subtitle {{
            color: var(--text-muted);
            font-size: 0.95rem;
        }}
        
        /* Stats Dashboard Section */
        .stats-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 1.5rem;
            margin-bottom: 2rem;
        }}
        
        .stat-card {{
            background-color: var(--card-bg);
            border: 1px solid var(--border-color);
            border-radius: 12px;
            padding: 1.5rem;
            display: flex;
            flex-direction: column;
            justify-content: center;
            position: relative;
            overflow: hidden;
        }}
        
        .stat-label {{
            font-size: 0.85rem;
            font-weight: 600;
            text-transform: uppercase;
            color: var(--text-muted);
            margin-bottom: 0.5rem;
            letter-spacing: 0.05em;
        }}
        
        .stat-value {{
            font-size: 2rem;
            font-weight: 700;
        }}
        
        .progress-circle-container {{
            display: flex;
            align-items: center;
            justify-content: space-between;
        }}
        
        .progress-ring {{
            width: 70px;
            height: 70px;
            border-radius: 50%;
            background: conic-gradient(var(--pass-color) {pass_rate}%, var(--border-color) 0);
            display: flex;
            align-items: center;
            justify-content: center;
            position: relative;
        }}
        
        .progress-ring::after {{
            content: '{pass_rate}%';
            position: absolute;
            width: 56px;
            height: 56px;
            background-color: var(--card-bg);
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            font-weight: 700;
            font-size: 0.95rem;
        }}
        
        /* Filter Controls */
        .filter-controls {{
            display: flex;
            flex-wrap: wrap;
            gap: 1rem;
            margin-bottom: 1.5rem;
            align-items: center;
            justify-content: space-between;
        }}
        
        .search-box {{
            flex-grow: 1;
            min-width: 250px;
            position: relative;
        }}
        
        .search-box input {{
            width: 100%;
            background-color: var(--card-bg);
            border: 1px solid var(--border-color);
            color: var(--text-main);
            padding: 0.75rem 1rem;
            border-radius: 8px;
            font-family: inherit;
            outline: none;
            transition: border-color 0.2s;
        }}
        
        .search-box input:focus {{
            border-color: var(--pass-color);
        }}
        
        .filter-buttons {{
            display: flex;
            gap: 0.5rem;
        }}
        
        .filter-btn {{
            background-color: var(--card-bg);
            border: 1px solid var(--border-color);
            color: var(--text-main);
            padding: 0.6rem 1.2rem;
            border-radius: 8px;
            font-size: 0.9rem;
            font-weight: 500;
            cursor: pointer;
            transition: all 0.2s;
        }}
        
        .filter-btn.active {{
            background-color: var(--pass-color);
            border-color: var(--pass-color);
            color: #ffffff;
        }}
        
        .filter-btn:hover:not(.active) {{
            border-color: var(--text-muted);
        }}
        
        /* Entity Cards Section */
        .entity-list {{
            display: flex;
            flex-direction: column;
            gap: 1rem;
        }}
        
        .entity-card {{
            background-color: var(--card-bg);
            border: 1px solid var(--border-color);
            border-radius: 12px;
            overflow: hidden;
            transition: transform 0.2s, box-shadow 0.2s;
        }}
        
        .entity-card:hover {{
            box-shadow: 0 4px 12px rgba(0,0,0,0.25);
        }}
        
        .card-header {{
            padding: 1.25rem 1.5rem;
            display: flex;
            justify-content: space-between;
            align-items: center;
            cursor: pointer;
            user-select: none;
        }}
        
        .entity-name {{
            font-size: 1.1rem;
            font-weight: 600;
        }}
        
        .badge {{
            font-size: 0.75rem;
            font-weight: 700;
            padding: 0.35rem 0.75rem;
            border-radius: 9999px;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            margin-right: 1rem;
        }}
        
        .badge-pass {{
            background-color: var(--pass-bg);
            color: var(--pass-color);
        }}
        
        .badge-fail {{
            background-color: var(--fail-bg);
            color: var(--fail-color);
        }}
        
        .badge-bypass {{
            background-color: var(--bypass-bg);
            color: var(--bypass-color);
        }}
        
        .arrow {{
            font-size: 0.8rem;
            color: var(--text-muted);
            transition: transform 0.3s;
            display: inline-block;
        }}
        
        .entity-card.expanded .arrow {{
            transform: rotate(180deg);
        }}
        
        .card-body {{
            display: none;
            padding: 1.5rem;
            border-top: 1px solid var(--border-color);
            background-color: rgba(15, 23, 42, 0.4);
        }}
        
        .entity-card.expanded .card-body {{
            display: block;
        }}
        
        /* Grid inside Body */
        .audit-grid {{
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 1.5rem;
            margin-bottom: 1.5rem;
        }}
        
        @media (max-width: 768px) {{
            .audit-grid {{
                grid-template-columns: 1fr;
            }}
        }}
        
        .audit-section h4 {{
            font-size: 0.85rem;
            font-weight: 600;
            text-transform: uppercase;
            color: var(--text-muted);
            margin-bottom: 0.5rem;
            letter-spacing: 0.05em;
        }}
        
        .audit-section p {{
            font-size: 0.95rem;
            color: #e2e8f0;
            background-color: rgba(30, 41, 59, 0.5);
            padding: 1rem;
            border-radius: 8px;
            border: 1px solid rgba(255,255,255,0.03);
            white-space: pre-wrap;
        }}
        
        .extracted-details {{
            display: flex;
            flex-wrap: wrap;
            gap: 2rem;
            margin-bottom: 1.5rem;
            background-color: rgba(30, 41, 59, 0.3);
            padding: 0.75rem 1rem;
            border-radius: 8px;
        }}
        
        .detail-item {{
            font-size: 0.9rem;
        }}
        
        .detail-item strong {{
            color: var(--text-muted);
            margin-right: 0.5rem;
        }}
        
        .judge-box {{
            padding: 1.25rem;
            border-radius: 8px;
        }}
        
        .card-pass .judge-box {{
            background-color: rgba(34, 197, 94, 0.08);
            border-left: 4px solid var(--pass-color);
        }}
        
        .card-fail .judge-box {{
            background-color: rgba(239, 68, 68, 0.08);
            border-left: 4px solid var(--fail-color);
        }}
        
        .card-bypass .judge-box {{
            background-color: rgba(100, 116, 139, 0.08);
            border-left: 4px solid var(--bypass-color);
        }}
        
        .judge-box strong {{
            display: block;
            font-size: 0.85rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            margin-bottom: 0.25rem;
        }}
        
        .judge-reasoning {{
            font-size: 0.95rem;
        }}
        
        .card-pass .judge-box strong {{ color: var(--pass-color); }}
        .card-fail .judge-box strong {{ color: var(--fail-color); }}
        .card-bypass .judge-box strong {{ color: var(--bypass-color); }}
        
    </style>
</head>
<body>

<div class="container">
    <header>
        <h1>Vienna Circle RAG — Forensic Audit Dashboard</h1>
        <div class="subtitle">Dynamic verification status report for the extracted historical figures.</div>
    </header>
    
    <div class="stats-grid">
        <div class="stat-card">
            <span class="stat-label">Total Audited</span>
            <span class="stat-value">{total}</span>
        </div>
        <div class="stat-card">
            <span class="stat-label">Passed</span>
            <span class="stat-value" style="color: var(--pass-color);">{passed}</span>
        </div>
        <div class="stat-card">
            <span class="stat-label">Failed</span>
            <span class="stat-value" style="color: var(--fail-color);">{failed}</span>
        </div>
        <div class="stat-card progress-circle-container">
            <div>
                <span class="stat-label">Accuracy Rate</span>
                <span class="stat-value">{pass_rate}%</span>
            </div>
            <div class="progress-ring"></div>
        </div>
    </div>
    
    <div class="filter-controls">
        <div class="search-box">
            <input type="text" id="searchInput" placeholder="Search entity name..." oninput="filterEntities()">
        </div>
        <div class="filter-buttons">
            <button class="filter-btn active" onclick="setFilter('all', this)">All ({total})</button>
            <button class="filter-btn" onclick="setFilter('pass', this)" style="color: var(--pass-color);">Pass ({passed})</button>
            <button class="filter-btn" onclick="setFilter('fail', this)" style="color: var(--fail-color);">Fail ({failed})</button>
            <button class="filter-btn" onclick="setFilter('bypass', this)" style="color: var(--bypass-color);">Bypass ({bypassed})</button>
        </div>
    </div>
    
    <div class="entity-list" id="entityList">
        {compiled_rows}
    </div>
</div>

<script>
    let currentFilter = 'all';
    
    function toggleCard(header) {{
        const card = header.parentElement;
        card.classList.toggle('expanded');
    }}
    
    function setFilter(filter, button) {{
        currentFilter = filter;
        
        // Update active class on buttons
        const buttons = document.querySelectorAll('.filter-btn');
        buttons.forEach(btn => btn.classList.remove('active'));
        button.classList.add('active');
        
        filterEntities();
    }}
    
    function filterEntities() {{
        const searchQuery = document.getElementById('searchInput').value.toLowerCase().trim();
        const cards = document.querySelectorAll('.entity-card');
        
        cards.forEach(card => {{
            const name = card.getAttribute('data-name');
            const status = card.getAttribute('data-status');
            
            const matchesSearch = name.includes(searchQuery);
            const matchesFilter = (currentFilter === 'all') || (status === currentFilter);
            
            if (matchesSearch && matchesFilter) {{
                card.style.display = 'block';
            }} else {{
                card.style.display = 'none';
            }}
        }});
    }}
</script>

</body>
</html>
"""
    # Write to file
    try:
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(html_content)
        print(f"📊 Interactive HTML Dashboard generated successfully at: {output_path}")
    except Exception as e:
        print(f"⚠️ Failed to write HTML dashboard: {e}")
