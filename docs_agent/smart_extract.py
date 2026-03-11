import os
import json
import sys
import time
import logging
import re
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor

# Add current dir to path for imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from html_parser import clean_html
from extractor_agent import extract_with_llm, RAW_DIR

# Handle paths
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUT_BASE_DIR = os.path.join(BASE_DIR, "docs_agent", "output")
LOG_DIR = os.path.join(BASE_DIR, "docs_agent", "logs")

os.makedirs(LOG_DIR, exist_ok=True)
timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
log_file = os.path.join(LOG_DIR, f"extraction_{timestamp}.log")

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[
        logging.FileHandler(log_file),
        logging.StreamHandler(sys.stdout)
    ]
)


# ==========================================
# PROJECT DETECTION (Universal)
# ==========================================

# Common noise words to skip when determining project name
NOISE_WORDS = {"www", "docs", "api", "reference", "com", "io", "ai", "net", "org", 
               "dev", "wiki", "guide", "documentation", "help", "support", "en", "us"}

def get_project_folder(filename):
    """
    Determines the output folder dynamically from the filename.
    
    Filenames are URL-derived: 'docs.nestjs.com_path_to_page.html'
    Strategy:
    1. Extract domain parts from file name
    2. Skip noise words (www, docs, com, io, etc.)
    3. Return the most meaningful domain segment
    
    Examples:
        'docs.nestjs.com_controllers.html' → 'nestjs'
        'docs.smartflo.com_api_reference.html' → 'smartflo'
        'tailwindcss.com_docs_flex.html' → 'tailwindcss'
    """
    parts = filename.split('_')[0].split('.')
    if len(parts) > 1:
        for part in parts:
            if part.lower() not in NOISE_WORDS and len(part) > 1:
                return part.lower()
        return parts[0].lower()
    return "others"


# ==========================================
# DATA PERSISTENCE
# ==========================================

def save_structured_data(project, results):
    """Saves results to the project-specific folder."""
    project_dir = os.path.join(OUTPUT_BASE_DIR, project)
    os.makedirs(project_dir, exist_ok=True)
    output_file = os.path.join(project_dir, "structured_docs.json")
    
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

def load_existing_data(project):
    """Loads existing results for a project to resume."""
    output_file = os.path.join(OUTPUT_BASE_DIR, project, "structured_docs.json")
    if os.path.exists(output_file):
        try:
            with open(output_file, "r", encoding="utf-8") as f:
                return json.load(f)
        except: pass
    return []

def archive_project_data(project):
    """Saves a timestamped copy of the current project data to a history folder."""
    project_dir = os.path.join(OUTPUT_BASE_DIR, project)
    history_dir = os.path.join(project_dir, "history")
    current_file = os.path.join(project_dir, "structured_docs.json")
    
    if os.path.exists(current_file):
        os.makedirs(history_dir, exist_ok=True)
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        archive_file = os.path.join(history_dir, f"structured_docs_{ts}.json")
        try:
            import shutil
            shutil.copy2(current_file, archive_file)
            logging.info(f"💾 Archived {project} history to: {os.path.basename(archive_file)}")
        except Exception as e:
            logging.error(f"❌ Failed to archive {project} data: {e}")


# ==========================================
# QUALITY ANALYSIS
# ==========================================

def analyze_quality(project, data):
    """Performs quality check on extracted data (universal schema)."""
    total = len(data)
    if total == 0:
        return

    missing_titles = sum(1 for item in data if not item.get("title"))
    
    # Count docs with meaningful content (any of these fields populated)
    content_fields = ["key_concepts", "code_examples", "api_endpoints", 
                      "cli_commands", "classes_and_methods", "configuration"]
    docs_with_content = sum(
        1 for item in data 
        if any(item.get(field) for field in content_fields)
    )
    
    # Count doc types
    doc_types = {}
    for item in data:
        dt = item.get("doc_type", "unknown")
        doc_types[dt] = doc_types.get(dt, 0) + 1

    report = {
        "project": project,
        "total_docs": total,
        "missing_titles": missing_titles,
        "docs_with_content": docs_with_content,
        "empty_docs": total - docs_with_content,
        "doc_types": doc_types,
        "quality_score": round((docs_with_content / max(total, 1)) * 100, 1),
        "last_updated": datetime.now().isoformat()
    }
    
    report_file = os.path.join(OUTPUT_BASE_DIR, project, "quality_report.json")
    with open(report_file, "w") as f:
        json.dump(report, f, indent=2)
    
    logging.info(
        f"📊 [{project}] Quality: {total} docs | "
        f"Score: {report['quality_score']}% | "
        f"Types: {doc_types} | "
        f"Empty: {report['empty_docs']}"
    )


# ==========================================
# FILE PROCESSING
# ==========================================

def process_file(file, processed_sources):
    """Process a single HTML file through the extraction pipeline."""
    path = os.path.join(RAW_DIR, file)
    project = get_project_folder(file)
    logging.info(f"📄 Processing [{project}]: {file}")
    
    try:
        with open(path, "r", encoding="utf-8") as f:
            html_content = f.read()
        
        # Skip tiny files (likely error pages or redirects)
        if len(html_content) < 500:
            logging.warning(f"⏭️ Skipping {file}: too small ({len(html_content)} bytes)")
            return None

        clean_text = clean_html(html_content)
        
        if len(clean_text.strip()) < 100:
            logging.warning(f"⏭️ Skipping {file}: no meaningful content after cleaning")
            return None

        logging.info(f"🧠 Extracting from {file} ({len(clean_text)} chars)...")
        result = extract_with_llm(clean_text, file)
        
        if result:
            logging.info(f"✅ Extracted: {result.get('title', 'Untitled')} from {file}")
            result["source_file"] = file
            return result
        else:
            logging.warning(f"⚠️ No structured data from {file}")
    except Exception as e:
        logging.error(f"❌ Error processing {file}: {str(e)}")
    return None


# ==========================================
# MAIN ORCHESTRATOR
# ==========================================

def run_smart_extraction(target_project=None):
    """
    Main extraction pipeline.
    
    Args:
        target_project: Optional string to filter by project name (e.g., 'nestjs').
                        If None, processes all projects found in RAW_DIR.
    """
    logging.info("🚀 Starting Smart Extraction Pipeline...")
    
    if not os.path.exists(RAW_DIR):
        logging.error(f"❌ Raw data directory missing: {RAW_DIR}")
        return

    # Build dynamic project queues from files
    all_files = [f for f in os.listdir(RAW_DIR) if f.endswith(".html")]
    project_queues = {}
    
    for f in all_files:
        project = get_project_folder(f)
        if target_project and project != target_project:
            continue
        if project not in project_queues:
            project_queues[project] = []
        project_queues[project].append(f)
    
    if not project_queues:
        logging.warning("⚠️ No files found to process.")
        return
            
    logging.info(f"📋 Projects detected: {', '.join(f'{k}({len(v)})' for k, v in project_queues.items())}")

    max_workers = 2  # Safe for local Ollama

    for project, queue in project_queues.items():
        if not queue:
            continue
        
        logging.info(f"\n{'='*50}")
        logging.info(f"📁 Processing project: {project.upper()} ({len(queue)} files)")
        logging.info(f"{'='*50}")
        
        # Save historical snapshot before starting
        archive_project_data(project)
        
        project_results = load_existing_data(project)
        processed_sources = {item["source_file"] for item in project_results}
        
        to_process = [f for f in queue if f not in processed_sources]
        
        if not to_process:
            logging.info(f"✅ Project {project}: all {len(queue)} files already processed.")
            continue

        logging.info(f"🔄 New files to process: {len(to_process)}")

        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            future_results = [executor.submit(process_file, f, processed_sources) for f in to_process]
            
            for i, future in enumerate(future_results):
                result = future.result()
                if result:
                    project_results.append(result)
                    save_structured_data(project, project_results)
                    logging.info(f"  💾 Saved ({i+1}/{len(to_process)})")

        analyze_quality(project, project_results)

    logging.info("\n✅ Smart Extraction Pipeline complete.")


if __name__ == "__main__":
    start_time = time.time()
    
    # Allow CLI target: python smart_extract.py nestjs
    target = sys.argv[1] if len(sys.argv) > 1 else None
    run_smart_extraction(target_project=target)
    
    elapsed = time.time() - start_time
    logging.info(f"⏱️ Total Execution Time: {elapsed:.2f}s")
