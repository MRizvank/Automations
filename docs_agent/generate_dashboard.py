import json
import os

OUTPUT_BASE_DIR = "docs_agent/output"
DASHBOARD_FILE = "docs_agent/output/api_dashboard.html"

def generate_dashboard():
    all_data = []
    project_reports = {}
    
    if not os.path.exists(OUTPUT_BASE_DIR):
        print("❌ Output directory not found.")
        return

    # Look for structured_docs.json and quality_report.json in all subdirectories
    for root, dirs, files in os.walk(OUTPUT_BASE_DIR):
        project_name = os.path.basename(root)
        
        if "structured_docs.json" in files:
            path = os.path.join(root, "structured_docs.json")
            try:
                with open(path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    for item in data:
                        item["project"] = project_name
                    all_data.extend(data)
                print(f"📖 Loaded {len(data)} docs from project: {project_name}")
            except Exception as e:
                print(f"⚠️ Error loading {path}: {e}")
                
        if "quality_report.json" in files:
            path = os.path.join(root, "quality_report.json")
            try:
                with open(path, "r") as f:
                    project_reports[project_name] = json.load(f)
            except: pass

    if not all_data:
        print("❌ No structured data found in any project folders.")
        return

    html = """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>OmniDoc: Multi-Project API Intelligence</title>
        <style>
            :root {
                --primary: #2563eb;
                --primary-dark: #1e40af;
                --bg: #0f172a;
                --card: #1e293b;
                --text: #f8fafc;
                --text-muted: #94a3b8;
                --code: #000000;
                --accent: #38bdf8;
                --success: #10b981;
                --warning: #f59e0b;
                --error: #ef4444;
            }
            body {
                font-family: 'Inter', system-ui, sans-serif;
                background-color: var(--bg);
                color: var(--text);
                margin: 0;
                display: flex;
            }
            .sidebar {
                width: 320px;
                height: 100vh;
                background: var(--card);
                border-right: 1px solid #334155;
                overflow-y: auto;
                position: fixed;
            }
            .main {
                margin-left: 320px;
                padding: 40px;
                flex: 1;
                min-height: 100vh;
            }
            .search-box {
                padding: 20px;
                position: sticky;
                top: 0;
                background: var(--card);
                border-bottom: 2px solid var(--primary);
                z-index: 10;
            }
            input {
                width: 100%;
                padding: 12px;
                background: #0f172a;
                border: 1px solid #334155;
                border-radius: 8px;
                color: white;
                outline: none;
            }
            input:focus { border-color: var(--accent); }
            .doc-list {
                list-style: none;
                padding: 10px;
            }
            .project-label {
                font-size: 10px;
                font-weight: bold;
                text-transform: uppercase;
                color: var(--accent);
                margin-top: 15px;
                margin-bottom: 5px;
                padding-left: 15px;
                border-left: 2px solid var(--accent);
            }
            .doc-item {
                padding: 10px 15px;
                cursor: pointer;
                border-radius: 6px;
                margin-bottom: 4px;
                font-size: 13px;
                transition: 0.2s;
                color: var(--text-muted);
                white-space: nowrap;
                overflow: hidden;
                text-overflow: ellipsis;
            }
            .doc-item:hover {
                background: #334155;
                color: var(--text);
            }
            .doc-item.active {
                background: var(--primary);
                color: white;
                font-weight: 600;
            }
            .card {
                background: var(--card);
                padding: 25px;
                border-radius: 12px;
                border: 1px solid #334155;
                margin-bottom: 24px;
            }
            h1, h2, h3, h4 { color: white; margin-top: 0; }
            pre {
                background: var(--code);
                color: #10b981;
                padding: 20px;
                border-radius: 8px;
                overflow-x: auto;
                font-size: 13px;
                border: 1px solid #334155;
            }
            .badge {
                padding: 4px 10px;
                border-radius: 100px;
                font-size: 11px;
                font-weight: 700;
                text-transform: uppercase;
                margin-right: 12px;
            }
            .GET { background: #064e3b; color: #34d399; }
            .POST { background: #1e3a8a; color: #93c5fd; }
            .PUT { background: #78350f; color: #fbbf24; }
            .DELETE { background: #7f1d1d; color: #f87171; }
            
            .section-grid {
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
                gap: 20px;
                margin-bottom: 30px;
            }
            .tag {
                display: inline-block;
                background: #334155;
                padding: 2px 8px;
                border-radius: 4px;
                font-size: 12px;
                margin: 2px;
            }
            .parameter-table {
                width: 100%;
                border-collapse: collapse;
                margin-top: 10px;
            }
            .parameter-table th, .parameter-table td {
                text-align: left;
                padding: 10px;
                border-bottom: 1px solid #334155;
                font-size: 13px;
            }
            .required { color: #f87171; font-weight: bold; }
            .hidden { display: none; }
            
            .quality-score {
                font-size: 48px;
                font-weight: bold;
                text-align: center;
                margin: 20px 0;
            }
        </style>
    </head>
    <body>
        <div class="sidebar">
            <div class="search-box">
                <input type="text" id="search" placeholder="Search across all APIs..." onkeyup="filterDocs()">
            </div>
            <div class="doc-list" id="doc-list">
                <div class="doc-item" onclick="showDoc('quality')" style="border: 1px solid var(--accent); color: var(--accent); font-weight: bold;">🧠 Aura's Self-Analysis</div>
    """

    # Group by project for sidebar
    projects = {}
    for i, doc in enumerate(all_data):
        p = doc.get("project", "others")
        if p not in projects: projects[p] = []
        projects[p].append((i, doc))

    for project, docs in projects.items():
        html += f'<div class="project-label">{project}</div>'
        for i, doc in docs:
            title = doc.get("title") or doc.get("source_file") or f"Doc {i+1}"
            html += f'<div class="doc-item" onclick="showDoc({i})" id="item-{i}">{title}</div>'

    html += """
            </div>
        </div>
        <div class="main" id="content">
            <div style="text-align: center; margin-top: 100px; color: var(--text-muted);">
                <h1 style="font-size: 48px; margin-bottom: 10px;">OmniDoc</h1>
                <p>Discover documented intelligence across projects.</p>
            </div>
        </div>

        <script>
            const data = """ + json.dumps(all_data) + """;
            const reports = """ + json.dumps(project_reports) + """;
            
            function filterDocs() {
                const query = document.getElementById('search').value.toLowerCase();
                data.forEach((doc, i) => {
                    const item = document.getElementById(`item-${i}`);
                    const content = (doc.title + JSON.stringify(doc)).toLowerCase();
                    item.classList.toggle('hidden', !content.includes(query));
                });
            }

            function renderParams(params) {
                if (!params) return '';
                let html = '<h4>Parameters</h4><table class="parameter-table"><tr><th>Field</th><th>Type</th><th>Notes</th></tr>';
                
                (params.required_fields || []).forEach(f => {
                    html += `<tr><td><span class="required">${f.name || f}</span></td><td>${f.type || 'string'}</td><td>${f.desc || 'Required'}</td></tr>`;
                });
                (params.optional_fields || []).forEach(f => {
                    html += `<tr><td>${f.name || f}</td><td>${f.type || 'string'}</td><td>${f.desc || 'Optional'}</td></tr>`;
                });
                (params.editable_fields || []).forEach(f => {
                    html += `<tr><td>${f.name || f}</td><td>${f.type || 'string'}</td><td><span class="tag">Editable</span> ${f.desc || ''}</td></tr>`;
                });
                
                html += '</table>';
                return html;
            }

            function showDoc(index) {
                if (index === 'quality') {
                    renderQuality();
                    return;
                }
                const doc = data[index];
                document.querySelectorAll('.doc-item').forEach(el => el.classList.remove('active'));
                document.getElementById(`item-${index}`).classList.add('active');

                let content = `
                    <div class="card">
                        <div style="display:flex; justify-content:space-between; align-items:flex-start;">
                            <div>
                                <h1 style="margin-bottom:5px;">${doc.title || 'API Component'}</h1>
                                <p style="color:var(--accent)">Source: ${doc.source_file}</p>
                            </div>
                            <span class="badge" style="background:var(--primary)">${doc.project}</span>
                        </div>
                    </div>

                    <div class="section-grid">
                        <div class="card">
                            <h3>🔍 Access Info</h3>
                            <p><strong>Base URL:</strong> <code>${doc.access_info?.base_url || 'N/A'}</code></p>
                            <p><strong>Auth:</strong> ${doc.access_info?.auth_method || 'None'}</p>
                            <p><strong>Details:</strong> ${doc.access_info?.auth_details || 'Inherited'}</p>
                        </div>
                        <div class="card">
                            <h3>⚡ Features</h3>
                            ${(doc.features || []).map(f => `<span class="tag">${f}</span>`).join('') || 'Generic API Access'}
                        </div>
                    </div>
                `;

                if (doc.requirements && doc.requirements.length > 0) {
                    content += `<div class="card"><h3>📋 Requirements</h3><ul>${doc.requirements.map(r => `<li>${r}</li>`).join('')}</ul></div>`;
                }

                if (doc.endpoints && doc.endpoints.length > 0) {
                    content += '<h2>Endpoints</h2>';
                    doc.endpoints.forEach(ep => {
                        content += `
                            <div class="card">
                                <div style="display:flex; align-items:center; margin-bottom:15px;">
                                    <span class="badge ${ep.method}">${ep.method}</span>
                                    <code style="font-size:18px; color:var(--accent)">${ep.path}</code>
                                </div>
                                <p>${ep.description || ''}</p>
                                ${renderParams(ep.parameters)}
                                
                                <div style="display:grid; grid-template-columns: 1fr 1fr; gap:15px; margin-top:20px;">
                                    <div>
                                        <h4>Request Example</h4>
                                        <pre>${ep.request_example || '{}'}</pre>
                                    </div>
                                    <div>
                                        <h4>Response Example</h4>
                                        <pre>${ep.response_example || '{}'}</pre>
                                    </div>
                                </div>
                            </div>
                        `;
                    });
                }

                if (doc.code_samples && doc.code_samples.length > 0) {
                    content += '<h2>Code Samples</h2>';
                    doc.code_samples.forEach(s => {
                        content += `<div class="card"><h4>${s.language}</h4><pre>${s.sample}</pre></div>`;
                    });
                }

                window.scrollTo(0,0);
                document.getElementById('content').innerHTML = content;
            }
            
            function renderQuality() {
                let html = '<h1>🧠 Aura\'s Self-Development Analysis</h1>';
                
                Object.keys(reports).forEach(project => {
                    const r = reports[project];
                    const score = Math.round(((r.total_docs - r.missing_titles) / r.total_docs) * 100);
                    const color = score > 80 ? 'var(--success)' : score > 50 ? 'var(--warning)' : 'var(--error)';
                    
                    html += `
                        <div class="card">
                            <h2>Project: ${project}</h2>
                            <div class="section-grid">
                                <div>
                                    <div class="quality-score" style="color:${color}">${score}%</div>
                                    <p style="text-align:center">Knowledge Fidelity Score</p>
                                </div>
                                <div>
                                    <p><strong>Total Documents:</strong> ${r.total_docs}</p>
                                    <p><strong>Identified Titles:</strong> ${r.total_docs - r.missing_titles}</p>
                                    <p><strong>Endpoints Discovered:</strong> ${r.total_docs - r.empty_endpoints}</p>
                                    <p><strong>Last Synthesis:</strong> ${new Date(r.last_updated).toLocaleString()}</p>
                                </div>
                            </div>
                        </div>
                    `;
                });
                
                document.getElementById('content').innerHTML = html;
            }
        </script>
    </body>
    </html>
    """

    os.makedirs(os.path.dirname(DASHBOARD_FILE), exist_ok=True)
    with open(DASHBOARD_FILE, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"✨ Multi-Project Dashboard generated: {DASHBOARD_FILE}")

if __name__ == "__main__":
    generate_dashboard()
