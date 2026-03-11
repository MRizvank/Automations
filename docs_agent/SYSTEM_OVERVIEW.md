# API & Technical Documentation Pipeline: System Overview

## 📋 Table of Contents
1. [Introduction](#introduction)
2. [Architecture](#architecture)
3. [Components](#components)
    - [Crawler (docscrawler)](#crawler)
    - [Extractor Agent (docs_agent)](#extractor-agent)
4. [Universal Intelligence Architecture](#universal-intelligence)
5. [Process Workflow](#process-workflow)
6. [Requirements](#requirements)

---

## 🚀 Introduction <a name="introduction"></a>
The Documentation Pipeline is a **Universal Technical Intelligence** engine powered by **Aura**. It is designed to autonomously crawl, comprehend, and structure any form of technical documentation—from REST APIs and GraphQL schemas to Framework guides (NestJS, React), CLI tools, and SDK references. It transforms unstructured web content into a structured, queryable knowledge base.

## 🏗 Architecture <a name="architecture"></a>
The system follows a three-stage pipeline:
1. **Deep Crawl**: High-performance Playwright-based exploration with depth (D10) and per-domain isolation.
2. **Universal Extraction**: Aura (Ollama/Qwen2.5) classifies the content (API, Guide, Tool) and applies a dynamically tuned extraction schema.
3. **Structured Synthesis**: Results are mapped into a unified JSON format that includes key concepts, code examples, CLI commands, and API endpoints.

---

## 🛠 Components <a name="components"></a>

### 1. Crawler (`docscrawler`) <a name="crawler"></a>
- **Purpose**: Precision scraping of complex documentation sites.
- **Features**: 
    - **Per-Domain Isolation**: Prevents URL leakage between projects.
    - **JS-Ready**: Uses Playwright with `networkidle` waiting for modern SPAs.
    - **Depth & Scale**: Configured for D10 depth and 500-page missions.

### 2. Simultaneous Synthesis (`doc_bridge.py`)
- **AuraBridge**: The real-time connective tissue. It triggers LLM analysis *instantly* as the crawler saves a page, ensuring the knowledge base grows in real-time.

### 3. Universal Extractor Agent (`docs_agent`) <a name="extractor-agent"></a>
- **LLM Agent**: `extractor_agent.py` (Aura, powered by Qwen2.5)
- **Universal Schema**: Automatically switches between API-first and Concept-first extraction modes.
- **Cleaners**: `html_parser.py` strips UI noise (sidebars, nav) to focus on pure documentation quality.

---

## 🧠 Universal Intelligence Architecture <a name="universal-intelligence"></a>
Aura's new extraction schema (v2.0) handles:
- **api_reference**: Methods, Paths, Parameter Tables, Request/Response JSON.
- **framework_guide**: Architecture concepts, Decorators, Dependency Injection patterns.
- **tool_docs**: CLI command flags, Configuration keys, Environment variables.
- **tutorial**: Multi-step code blocks and best practices.

---

## 🔄 Process Workflow <a name="process-workflow"></a>
1. **Discovery**: `crawler.py` follows links within the root domain.
2. **Pre-processing**: `html_parser.py` reduces token usage by targeting content-rich selectors.
3. **Classification**: Aura determines the document type (e.g., `framework_guide`).
4. **Extraction**: Structured fields are saved directly to `structured_docs.json`.
5. **Quality Check**: `smart_extract.py` generates a quality score and type distribution report.

---

## 📦 Requirements <a name="requirements"></a>
- **Runtime**: Python 3.10+
- **LLM Server**: Ollama running `qwen2.5:7b-instruct-q4_K_M`.
- **Dependencies**: `playwright`, `beautifulsoup4`, `lxml`.

