import json
from pathlib import Path

PROJECT_ROOT = Path(r"c:\Users\kvenk\Collective_Memory_RAG_HIWI")
ARTIFACT_DIR = Path(r"C:\Users\kvenk\.gemini\antigravity\brain\ae62c76d-cecc-49d3-97d1-72dd39b3c897")

json_path = PROJECT_ROOT / "data" / "output" / "all_62_names_api_results.json"
with open(json_path, "r", encoding="utf-8") as f:
    data = json.load(f)

# Compute statistics
total = len(data)
passed = sum(1 for d in data if d.get("Evaluation", {}).get("Validation Status") == "PASS")
failed = sum(1 for d in data if d.get("Evaluation", {}).get("Validation Status") == "FAIL")
pass_rate = round((passed / total) * 100, 1) if total else 0

# Count 1936 categories
present_yes = sum(1 for d in data if str(d.get("Extraction", {}).get("Present_1936", "")).strip().lower() == "yes")
present_no = sum(1 for d in data if str(d.get("Extraction", {}).get("Present_1936", "")).strip().lower() == "no")
present_unk = total - present_yes - present_no

# Serialize data for JavaScript injection
json_str = json.dumps(data, ensure_ascii=False)

html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Vienna Circle Collective Memory RAG - 62 Historical Figures Forensic Audit & Mention Locations</title>
  <script src="https://www.gstatic.com/antigravity/web/dev/tailwindcss.min.js"></script>
  <style>
    :root {{
      --bg: #090d16;
      --card-bg: #111827;
      --card-border: #1f2937;
      --accent: #3b82f6;
      --success: #10b981;
      --danger: #ef4444;
      --warning: #f59e0b;
      --text-main: #f3f4f6;
      --text-muted: #9ca3af;
    }}
    body {{
      background: radial-gradient(circle at top right, #131d33 0%, #090d16 100%);
      color: var(--text-main);
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
    }}
    .glow-card {{
      box-shadow: 0 4px 20px -2px rgba(0, 0, 0, 0.5), 0 0 1px 1px rgba(255, 255, 255, 0.05);
      transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
    }}
    .glow-card:hover {{
      border-color: rgba(59, 130, 246, 0.4);
      transform: translateY(-2px);
    }}
    .custom-scrollbar::-webkit-scrollbar {{
      width: 6px;
      height: 6px;
    }}
    .custom-scrollbar::-webkit-scrollbar-thumb {{
      background: #374151;
      border-radius: 9999px;
    }}
    .custom-scrollbar::-webkit-scrollbar-track {{
      background: transparent;
    }}
  </style>
</head>
<body class="min-h-screen p-4 sm:p-8">
  <div class="max-w-7xl mx-auto space-y-8">
    
    <!-- Top Header -->
    <header class="border-b border-gray-800 pb-6 flex flex-col md:flex-row md:items-center md:justify-between gap-4">
      <div>
        <div class="flex items-center gap-2 mb-2 flex-wrap">
          <span class="px-2.5 py-1 text-xs font-semibold rounded-full bg-blue-900/60 text-blue-300 border border-blue-700/50">
            HIWI Research Project
          </span>
          <span class="px-2.5 py-1 text-xs font-semibold rounded-full bg-emerald-900/60 text-emerald-300 border border-emerald-700/50">
            Groq Llama-3.3-70B Judge (61 PASS / 1 FAIL)
          </span>
          <span class="px-2.5 py-1 text-xs font-semibold rounded-full bg-purple-900/60 text-purple-300 border border-purple-700/50">
            Mention Locations Categorized (Chat / Web / PDF)
          </span>
          <span class="px-2.5 py-1 text-xs font-semibold rounded-full bg-amber-900/60 text-amber-300 border border-amber-700/50">
            1936 Active Status & Murder Involvement Mapped
          </span>
        </div>
        <h1 class="text-3xl sm:text-4xl font-extrabold tracking-tight text-white flex items-center gap-3">
          Vienna Circle RAG: Historical Figures & Mention Provenance Audit
        </h1>
        <p class="text-gray-400 text-sm sm:text-base mt-1 max-w-4xl">
          Complete forensic catalog of all <strong class="text-gray-200">62 identified figures</strong> relating to the <strong class="text-gray-200">1936 Moritz Schlick Murder</strong>.
          Every entity includes granular multi-source traceability (<strong class="text-blue-300">Chat Logs</strong>, <strong class="text-indigo-300">HTML Web Sources</strong>, and <strong class="text-purple-300">German PDF Monograph</strong>), physical presence verification for 1936, relation to the murder, and Judge grounding verdicts.
        </p>
      </div>
      <div class="flex items-center gap-3">
        <button onclick="exportCSV()" class="px-4 py-2 text-xs sm:text-sm font-medium bg-gray-800 hover:bg-gray-700 text-gray-200 rounded-lg border border-gray-700 flex items-center gap-2 transition">
          <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"/></svg>
          Export CSV
        </button>
        <button onclick="copyRawJSON()" id="copy-btn" class="px-4 py-2 text-xs sm:text-sm font-medium bg-blue-600 hover:bg-blue-500 text-white rounded-lg shadow-sm flex items-center gap-2 transition">
          <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 5H6a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2v-1M8 5a2 2 0 002 2h2a2 2 0 002-2M8 5a2 2 0 012-2h2a2 2 0 012 2m0 0h2a2 2 0 012 2v3m2 4H10m0 0l3-3m-3 3l3 3"/></svg>
          Copy JSON
        </button>
      </div>
    </header>

    <!-- Key Metrics Grid -->
    <section class="grid grid-cols-2 md:grid-cols-4 gap-4">
      <div class="bg-gray-900/80 border border-gray-800 rounded-xl p-5 glow-card">
        <div class="text-xs uppercase font-semibold text-gray-400 tracking-wider">Total Entities</div>
        <div class="text-3xl font-black text-white mt-2 flex items-baseline gap-2">
          {total}
          <span class="text-xs font-normal text-gray-400">figures cataloged</span>
        </div>
        <div class="text-xs text-gray-500 mt-1">Chat, Web & PDF corpora</div>
      </div>

      <div class="bg-gray-900/80 border border-emerald-900/50 rounded-xl p-5 glow-card">
        <div class="text-xs uppercase font-semibold text-emerald-400 tracking-wider">Validation Pass Rate</div>
        <div class="text-3xl font-black text-emerald-400 mt-2 flex items-baseline gap-2">
          {pass_rate}%
          <span class="text-xs font-semibold px-2 py-0.5 rounded bg-emerald-950 text-emerald-300 border border-emerald-800">{passed}/{total} PASS</span>
        </div>
        <div class="text-xs text-gray-500 mt-1">1 Rejected (Franz Joseph hallucination)</div>
      </div>

      <div class="bg-gray-900/80 border border-blue-900/50 rounded-xl p-5 glow-card">
        <div class="text-xs uppercase font-semibold text-blue-400 tracking-wider">1936 Active Status</div>
        <div class="text-3xl font-black text-blue-400 mt-2 flex items-baseline gap-2">
          {present_yes} Yes
          <span class="text-xs font-normal text-amber-400">/ {present_no} No</span>
        </div>
        <div class="text-xs text-gray-500 mt-1">Distinguishes 1936 actors vs precursors/scholars</div>
      </div>

      <div class="bg-gray-900/80 border border-purple-900/50 rounded-xl p-5 glow-card">
        <div class="text-xs uppercase font-semibold text-purple-400 tracking-wider">Core Murder Actors</div>
        <div class="text-3xl font-black text-purple-400 mt-2 flex items-baseline gap-2">
          100%
          <span class="text-xs font-normal text-gray-400">Grounded</span>
        </div>
        <div class="text-xs text-gray-500 mt-1">Victim (Schlick), Assassin (Nelböck), Eyewitnesses</div>
      </div>
    </section>

    <!-- Source Provenance Explanation Banner -->
    <section class="bg-gray-900/70 border border-gray-800 rounded-2xl p-6 glow-card">
      <h2 class="text-lg font-bold text-white mb-2 flex items-center gap-2">
        <svg class="w-5 h-5 text-indigo-400" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 6.253v13m0-13C10.832 5.477 9.246 5 7.5 5S4.168 5.477 3 6.253v13C4.168 18.477 5.754 18 7.5 18s3.332.477 4.5 1.253m0-13C13.168 5.477 14.754 5 16.5 5c1.747 0 3.332.477 4.5 1.253v13C19.832 18.477 18.247 18 16.5 18c-1.746 0-3.332.477-4.5 1.253"/></svg>
        Multi-Corpus Ground Truth: Where Are These Figures Mentioned?
      </h2>
      <p class="text-xs sm:text-sm text-gray-400 mb-4">
        Every figure has been scanned and cross-referenced against three distinct primary repositories:
      </p>
      <div class="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
        <div class="p-4 bg-gray-950/80 rounded-xl border border-blue-900/40">
          <span class="font-bold text-blue-400 text-sm block mb-1">💬 1. Local Simulated Chat Logs (321 Files)</span>
          <p class="text-gray-400">
            Roleplay dialogues set on campus in Vienna 1936. Contains student conversations, eyewitness reactions, warnings about Nelböck, and campus resistance (e.g. <em>Elisabeth Schüssler, Anna Schäfer, Gerhart Becker, Friedrich Kurz</em>).
          </p>
        </div>
        <div class="p-4 bg-gray-950/80 rounded-xl border border-indigo-900/40">
          <span class="font-bold text-indigo-400 text-sm block mb-1">🌐 2. Web Sources / HTML Articles (7 Files)</span>
          <p class="text-gray-400">
            Authoritative encyclopedic corpora (Wikipedia, Stanford Encyclopedia of Philosophy, Schlick's Biography). Details philosophical lineages, Circle members, and external geopolitics (e.g. <em>Rudolf Carnap, Otto Neurath, Ludwig Wittgenstein, Kurt Gödel, Ernst Mach</em>).
          </p>
        </div>
        <div class="p-4 bg-gray-950/80 rounded-xl border border-purple-900/40">
          <span class="font-bold text-purple-400 text-sm block mb-1">📄 3. German PDF Monograph (Cless & Bernert 1982)</span>
          <p class="text-gray-400">
            Archival book on Schlick's murder. Contains co-authors (<em>Traude Cless</em>), forensic court transcripts (<em>Reinigungsfrau Wache, Walter Eberl</em>), and Austrian contemporary historians (<em>Karl Stuhlpfarrer, Erika Weinzierl, Herbert Dachs</em>).
          </p>
        </div>
      </div>
    </section>

    <!-- Search & Filter Controls -->
    <section class="bg-gray-900/90 border border-gray-800 rounded-xl p-4 sm:p-5 glow-card space-y-4">
      <div class="flex flex-col md:flex-row gap-3">
        <div class="relative flex-1">
          <svg class="w-5 h-5 absolute left-3.5 top-3 text-gray-500" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"/></svg>
          <input 
            type="text" 
            id="search-input" 
            oninput="filterEntities()"
            placeholder="Search figures, mention descriptions, role context, murder relation, or judge reasoning..." 
            class="w-full pl-11 pr-4 py-2.5 bg-gray-950 border border-gray-800 rounded-lg text-sm text-gray-200 placeholder-gray-500 focus:outline-none focus:border-blue-500 transition"
          >
        </div>
        
        <!-- Filter by Location -->
        <select 
          id="location-filter" 
          onchange="filterEntities()"
          class="bg-gray-950 border border-gray-800 rounded-lg px-3 py-2.5 text-xs sm:text-sm text-gray-200 focus:outline-none focus:border-blue-500"
        >
          <option value="all">📍 All Mention Locations</option>
          <option value="All Sources (Web, Chat & PDF)">🌟 All Sources (Web, Chat & PDF)</option>
          <option value="Both Chat Logs and Web Sources (HTML)">💬🌐 Both Chat & Web Sources</option>
          <option value="Both Chat Logs and German PDF Monograph">💬📄 Both Chat & PDF Monograph</option>
          <option value="Both Web Sources (HTML) and German PDF Monograph">🌐📄 Both Web & PDF Monograph</option>
          <option value="Chat Logs only">💬 Chat Logs only</option>
          <option value="German PDF Monograph only">📄 German PDF Monograph only</option>
          <option value="Web Sources (HTML) only">🌐 Web Sources only</option>
          <option value="Flagged / Hallucinated NER Token">❌ Flagged / Hallucinated Token</option>
        </select>

        <!-- Filter by 1936 Status -->
        <select 
          id="present-filter" 
          onchange="filterEntities()"
          class="bg-gray-950 border border-gray-800 rounded-lg px-3 py-2.5 text-xs sm:text-sm text-gray-200 focus:outline-none focus:border-blue-500"
        >
          <option value="all">⏳ 1936 Presence: All</option>
          <option value="yes">Active in 1936 (Yes)</option>
          <option value="no">Not Active in 1936 (No)</option>
        </select>
      </div>

      <!-- Quick Status Pills -->
      <div class="flex items-center justify-between pt-2 border-t border-gray-800/80 flex-wrap gap-2 text-xs">
        <div class="flex items-center gap-2">
          <span class="text-gray-400 font-semibold mr-1">Judge Status:</span>
          <button onclick="setStatusFilter('ALL')" id="filter-all" class="px-3 py-1 rounded-md font-semibold bg-blue-600 text-white">All ({total})</button>
          <button onclick="setStatusFilter('PASS')" id="filter-pass" class="px-3 py-1 rounded-md font-semibold bg-gray-800 hover:bg-gray-700 text-emerald-400 border border-emerald-800/60">PASS ({passed})</button>
          <button onclick="setStatusFilter('FAIL')" id="filter-fail" class="px-3 py-1 rounded-md font-semibold bg-gray-800 hover:bg-gray-700 text-red-400 border border-red-800/60">FAIL ({failed})</button>
        </div>
        <div id="match-counter" class="text-gray-500 font-mono">
          Showing {total} figures
        </div>
      </div>
    </section>

    <!-- Entity Cards Grid -->
    <section id="entities-container" class="grid grid-cols-1 md:grid-cols-2 gap-4">
      <!-- Injected via JavaScript -->
    </section>

  </div>

  <!-- Detail Modal -->
  <div id="detail-modal" class="fixed inset-0 bg-black/80 backdrop-blur-sm z-50 hidden flex items-center justify-center p-4">
    <div class="bg-gray-900 border border-gray-800 rounded-2xl max-w-2xl w-full max-h-[90vh] overflow-hidden flex flex-col shadow-2xl glow-card">
      <div class="p-6 border-b border-gray-800 flex items-center justify-between">
        <div>
          <span id="modal-idx" class="text-xs font-mono text-gray-500 block"></span>
          <h2 id="modal-name" class="text-xl font-bold text-white"></h2>
        </div>
        <span id="modal-status-badge" class="px-3 py-1 rounded-full text-xs font-bold border"></span>
      </div>
      <div class="p-6 overflow-y-auto custom-scrollbar space-y-4 text-xs sm:text-sm">
        
        <!-- Mention Location Banner in Modal -->
        <div class="bg-blue-950/40 border border-blue-800/60 p-3.5 rounded-xl">
          <span class="text-blue-400 font-bold block mb-1 uppercase tracking-wider text-[11px]">📍 Where Particularly Mentioned:</span>
          <p id="modal-location-desc" class="text-blue-100 font-medium"></p>
          <div class="mt-2 pt-2 border-t border-blue-900/60 flex items-center gap-4 text-[11px] text-blue-300">
            <span id="modal-chat-count"></span>
            <span id="modal-html-count"></span>
            <span id="modal-pdf-badge"></span>
          </div>
        </div>

        <div>
          <span class="text-gray-400 block font-semibold mb-1 uppercase tracking-wider text-[11px]">Role Context & Historical Background</span>
          <p id="modal-role" class="text-gray-200 bg-gray-950 p-3 rounded-lg border border-gray-800"></p>
        </div>
        <div>
          <span class="text-gray-400 block font-semibold mb-1 uppercase tracking-wider text-[11px]">Relation to 1936 Moritz Schlick Murder</span>
          <p id="modal-relation" class="text-gray-200 bg-gray-950 p-3 rounded-lg border border-gray-800"></p>
        </div>
        <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <span class="text-gray-400 block font-semibold mb-1 uppercase tracking-wider text-[11px]">Present in 1936?</span>
            <p id="modal-present" class="text-gray-200 bg-gray-950 p-3 rounded-lg border border-gray-800 font-bold"></p>
          </div>
          <div>
            <span class="text-gray-400 block font-semibold mb-1 uppercase tracking-wider text-[11px]">Forensic Judge Verdict</span>
            <p id="modal-judge" class="text-emerald-300 bg-emerald-950/40 p-3 rounded-lg border border-emerald-800/60"></p>
          </div>
        </div>
        <div>
          <span class="text-gray-400 block font-semibold mb-1 uppercase tracking-wider text-[11px]">Judge Reasoning & Grounding Audit</span>
          <p id="modal-reasoning" class="text-gray-300 bg-gray-950 p-3 rounded-lg border border-gray-800 max-h-36 overflow-y-auto custom-scrollbar font-mono text-xs"></p>
        </div>
      </div>
      <div class="p-4 border-t border-gray-800 bg-gray-950 flex justify-end">
        <button onclick="closeModal()" class="px-5 py-2 bg-gray-800 hover:bg-gray-700 text-white rounded-lg text-xs font-semibold transition">Close</button>
      </div>
    </div>
  </div>

  <!-- Injected Dataset & Interactive Scripts -->
  <script>
    const dataset = {json_str};
    let currentStatusFilter = 'ALL';

    function getLocationBadge(summary) {{
      if (!summary) return 'bg-gray-800 text-gray-300 border-gray-700';
      if (summary.includes('All Sources')) return 'bg-purple-950 text-purple-300 border-purple-800 font-bold';
      if (summary.includes('Both Chat Logs and Web Sources')) return 'bg-cyan-950 text-cyan-300 border-cyan-800';
      if (summary.includes('Both Chat Logs and German PDF')) return 'bg-indigo-950 text-indigo-300 border-indigo-800';
      if (summary.includes('German PDF Monograph')) return 'bg-purple-900/60 text-purple-200 border-purple-700/60';
      if (summary.includes('Chat Logs')) return 'bg-blue-950 text-blue-300 border-blue-800';
      if (summary.includes('Web Sources')) return 'bg-teal-950 text-teal-300 border-teal-800';
      if (summary.includes('Flagged')) return 'bg-red-950 text-red-400 border-red-800';
      return 'bg-gray-800 text-gray-300 border-gray-700';
    }}

    function renderEntities(items) {{
      const container = document.getElementById('entities-container');
      const counter = document.getElementById('match-counter');
      counter.innerText = `${{items.length}} shown`;

      if (items.length === 0) {{
        container.innerHTML = `
          <div class="col-span-2 text-center py-12 text-gray-500 bg-gray-900/40 border border-gray-800 rounded-xl">
            No figures match your search or filter.
          </div>
        `;
        return;
      }}

      container.innerHTML = items.map((item, idx) => {{
        const ext = item.Extraction || {{}};
        const ev = item.Evaluation || {{}};
        const status = ev["Validation Status"] || "ERROR";
        const isPass = status === "PASS";
        const badgeColor = isPass ? "bg-emerald-950 text-emerald-400 border-emerald-800" : "bg-red-950 text-red-400 border-red-800";
        const borderGlow = isPass ? "hover:border-emerald-700/60" : "border-red-900/80 bg-red-950/10";
        const present = ext["Present_1936"] || "Unknown";
        const relation = ext["Relation_To_Murder"] || "No relation recorded";
        const reasoning = ev["Judge Reasoning"] || "";
        const roleContext = item.Entity_Role_Context || ext.Entity_Role_Context || "";
        const whereSummary = item.Where_Mentioned_Summary || ext.Where_Mentioned_Summary || "Historical Research Corpus";
        const locDesc = item.Mention_Location_Description || ext.Mention_Location_Description || roleContext;
        const locBadgeColor = getLocationBadge(whereSummary);

        return `
          <div class="bg-gray-900/80 border border-gray-800 rounded-xl p-4 sm:p-5 glow-card ${{borderGlow}} flex flex-col justify-between">
            <div>
              <div class="flex items-start justify-between gap-2 mb-2">
                <div>
                  <span class="text-xs text-gray-500 font-mono">#${{idx + 1}}</span>
                  <h3 class="text-base font-bold text-white">${{item.Name}}</h3>
                </div>
                <span class="px-2.5 py-0.5 text-xs font-bold rounded-full border ${{badgeColor}}">${{status}}</span>
              </div>

              <!-- Mention Location Pill -->
              <div class="mb-3">
                <span class="inline-block text-[11px] font-semibold px-2.5 py-0.5 rounded-full border ${{locBadgeColor}}">
                  📍 ${{whereSummary}}
                </span>
              </div>

              <!-- Granular Description Box -->
              <div class="mb-3 bg-gray-950/70 p-3 rounded-lg border border-gray-800/80 text-xs">
                <span class="text-indigo-400 font-bold block mb-1">Where Mentioned & Involvement:</span>
                <p class="text-gray-300 leading-relaxed">${{locDesc}}</p>
              </div>

              <div class="space-y-1.5 text-xs">
                <div class="flex items-baseline gap-2">
                  <span class="text-gray-500 font-semibold w-24 shrink-0">1936 Active:</span>
                  <span class="px-2 py-0.5 rounded text-[11px] font-semibold ${{present.toLowerCase() === 'yes' ? 'bg-blue-950 text-blue-300 border border-blue-800/60' : (present.toLowerCase() === 'no' ? 'bg-amber-950 text-amber-300 border border-amber-800/60' : 'bg-gray-800 text-gray-400')}}">
                    ${{present}}
                  </span>
                </div>
                <div class="flex items-start gap-2">
                  <span class="text-gray-500 font-semibold w-24 shrink-0">Murder Relation:</span>
                  <span class="text-gray-300 line-clamp-2">${{relation}}</span>
                </div>
              </div>
            </div>

            <div class="mt-4 pt-3 border-t border-gray-800/80 flex items-center justify-between">
              <span class="text-[11px] text-gray-500 truncate max-w-[240px] sm:max-w-xs" title="${{reasoning}}">
                ⚖️ Judge: ${{reasoning}}
              </span>
              <button onclick="openModal('${{encodeURIComponent(item.Name)}}')" class="text-xs text-blue-400 hover:text-blue-300 font-semibold ml-2 shrink-0">
                Inspect ↗
              </button>
            </div>
          </div>
        `;
      }}).join('');
    }}

    function filterEntities() {{
      const query = document.getElementById('search-input').value.toLowerCase().trim();
      const presentFilter = document.getElementById('present-filter').value.toLowerCase();
      const locationFilter = document.getElementById('location-filter').value;

      const filtered = dataset.filter(item => {{
        const ext = item.Extraction || {{}};
        const ev = item.Evaluation || {{}};
        const status = (ev["Validation Status"] || "").toUpperCase();
        const present = (ext["Present_1936"] || "").toLowerCase();
        const whereSummary = item.Where_Mentioned_Summary || ext.Where_Mentioned_Summary || "";

        // Status filter
        if (currentStatusFilter !== 'ALL' && status !== currentStatusFilter) return false;

        // Present filter
        if (presentFilter !== 'all' && present !== presentFilter) return false;

        // Location filter
        if (locationFilter !== 'all' && whereSummary !== locationFilter) return false;

        // Search query
        if (query) {{
          const name = (item.Name || "").toLowerCase();
          const relation = (ext["Relation_To_Murder"] || "").toLowerCase();
          const reasoning = (ev["Judge Reasoning"] || "").toLowerCase();
          const locDesc = (item.Mention_Location_Description || "").toLowerCase();
          const role = (item.Entity_Role_Context || "").toLowerCase();
          const where = whereSummary.toLowerCase();
          if (!name.includes(query) && !relation.includes(query) && !reasoning.includes(query) && !locDesc.includes(query) && !role.includes(query) && !where.includes(query)) {{
            return false;
          }}
        }}

        return true;
      }});

      renderEntities(filtered);
    }}

    function setStatusFilter(status) {{
      currentStatusFilter = status;
      ['all', 'pass', 'fail'].forEach(s => {{
        const btn = document.getElementById(`filter-${{s}}`);
        if (s.toUpperCase() === status) {{
          btn.className = "px-3 py-1 rounded-md font-semibold bg-blue-600 text-white";
        }} else {{
          btn.className = "px-3 py-1 rounded-md font-semibold bg-gray-800 hover:bg-gray-700 text-gray-400 border border-gray-700";
        }}
      }});
      filterEntities();
    }}

    function openModal(encodedName) {{
      const name = decodeURIComponent(encodedName);
      const item = dataset.find(d => d.Name === name);
      if (!item) return;

      const ext = item.Extraction || {{}};
      const ev = item.Evaluation || {{}};
      const isPass = ev["Validation Status"] === "PASS";

      document.getElementById('modal-name').innerText = item.Name;
      document.getElementById('modal-status-badge').innerText = ev["Validation Status"] || "UNKNOWN";
      document.getElementById('modal-status-badge').className = `px-3 py-1 rounded-full text-xs font-bold border ${{isPass ? 'bg-emerald-950 text-emerald-400 border-emerald-800' : 'bg-red-950 text-red-400 border-red-800'}}`;
      
      document.getElementById('modal-location-desc').innerText = item.Mention_Location_Description || ext.Mention_Location_Description || "Mention location recorded in research corpus.";
      document.getElementById('modal-chat-count').innerText = `💬 Chat Files: ${{item.Matched_Chat_Files_Count ?? 'N/A'}}`;
      document.getElementById('modal-html-count').innerText = `🌐 HTML Articles: ${{item.Matched_HTML_Files_Count ?? 'N/A'}}`;
      document.getElementById('modal-pdf-badge').innerText = `📄 PDF Monograph: ${{item.Matched_PDF ? 'Present' : 'Not Cited'}}`;

      document.getElementById('modal-role').innerText = item.Entity_Role_Context || ext.Entity_Role_Context || "Historical actor cataloged in study.";
      document.getElementById('modal-relation').innerText = ext["Relation_To_Murder"] || "No direct relation to murder recorded.";
      document.getElementById('modal-present').innerText = ext["Present_1936"] || "Unknown";
      document.getElementById('modal-judge').innerText = `${{ev["Validation Status"] || "UNKNOWN"}} - Verified via Groq Llama-3.3-70B`;
      document.getElementById('modal-reasoning').innerText = ev["Judge Reasoning"] || "No reasoning logged.";

      document.getElementById('detail-modal').classList.remove('hidden');
    }}

    function closeModal() {{
      document.getElementById('detail-modal').classList.add('hidden');
    }}

    function copyRawJSON() {{
      navigator.clipboard.writeText(JSON.stringify(dataset, null, 2)).then(() => {{
        const btn = document.getElementById('copy-btn');
        const orig = btn.innerHTML;
        btn.innerHTML = '✓ Copied!';
        setTimeout(() => {{ btn.innerHTML = orig; }}, 2000);
      }});
    }}

    function exportCSV() {{
      window.location.href = 'all_62_names_api_results.csv';
    }}

    // Close modal on escape key
    document.addEventListener('keydown', (e) => {{
      if (e.key === 'Escape') closeModal();
    }});

    // Initial render
    renderEntities(dataset);
  </script>
</body>
</html>
"""

# Write HTML to data/output
out_html_path = PROJECT_ROOT / "data" / "output" / "interactive_audit_dashboard.html"
with open(out_html_path, "w", encoding="utf-8") as f:
    f.write(html_content)

# Write HTML to current artifact directory
ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
artifact_html_path = ARTIFACT_DIR / "interactive_audit_dashboard.html"
with open(artifact_html_path, "w", encoding="utf-8") as f:
    f.write(html_content)

print(f"Generated dashboard at: {out_html_path}")
print(f"Artifact dashboard at: {artifact_html_path}")
