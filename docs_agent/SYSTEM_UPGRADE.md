# Universal Documentation Intelligence System v2.0

## 🚀 Overview
The system has been upgraded from an API-only extractor to a **Universal Documentation Intelligence** engine. It can now autonomously crawl, understand, and structure documentation for frameworks, CLI tools, tutorials, SDKs, and conceptual guides.

## 🏗 Key Improvements

### 1. Universal Extraction Schema
The `extractor_agent.py` now uses a generalized intelligence model that adapts its perception based on the content:
- **Frameworks**: Captures core architecture concepts, modular design, and decorators.
- **CLI Tools**: Extracts available commands, flags, and configuration parameters.
- **Tutorials**: Focuses on code examples, step-by-step logic, and best practices.
- **APIs**: Still maintains high-fidelity extraction of endpoints, methods, and schemas.

### 2. High-Performance Crawler (`docscrawler`)
Completely restructured for production reliability:
- **Per-Domain Isolation**: Visited URL tracking is now domain-specific, preventing cross-project collisions.
- **Rate Limiting & Retries**: Implemented a 1.5s delay between requests and a 2-attempt retry logic to respect server load.
- **Safety Brakes**: Max depth (3) and max pages (150) prevent runaway crawls.
- **Smart Filtering**: Automatically ignores assets, images, and non-doc paths (pricing, blog, auth).

### 3. Universal HTML Processing
The `html_parser.py` now supports multiple layout patterns:
- Detects content in **articles**, **main** tags, and specific documentation layout classes (ReadMe, VuePress, NestJS, etc.).
- Strips noise (navbars, footers, sidebars) to maximize LLM context window efficiency.

### 4. Simultaneous Synthesis (`doc_bridge.py`)
- Real-time processing: The bridge triggers LLM extraction *immediately* as each page is saved by the crawler.
- Dynamic Project Naming: Auto-detects project folders from domains (e.g., `docs.nestjs.com` -> `nestjs`).

## 🛠 Usage

### Crawl & Extract (Real-time)
```bash
python doc_bridge.py https://docs.nestjs.com/
```

### Batch Extraction (Existing Raw Files)
```bash
python docs_agent/smart_extract.py [target_project]
```

### Dashboard Visualization
```bash
python docs_agent/generate_dashboard.py
```

## 📊 Quality Scoring
Every project now generates a `quality_report.json` tracking:
- **Total Docs Processed**
- **Completeness Score** (based on presence of key fields)
- **Document Type Distribution** (how much is API vs Guide vs CLI)
