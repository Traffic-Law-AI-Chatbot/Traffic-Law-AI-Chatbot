# 🚦 Sri Lanka Traffic Law AI Chatbot
> **WhatsApp-Based AI Chatbot for Sri Lankan Traffic Law Information and Violation Assistance**  
> Developed strictly in accordance with the Software Requirements Specification (SRS), System Scope, and Research Proposal Objectives.

---

## 📖 Overview

The **Sri Lanka Traffic Law AI Chatbot** is a production-ready, intelligent legal assistance system that provides instant, verified legal information on Sri Lankan traffic laws, violations, fines, penalties, driving regulations, and road signs.

Users can interact with the system using **natural language in English, Sinhala (සිංහල), or Singlish** through **WhatsApp** or via the built-in **Web Chat & WhatsApp Simulator UI**.

### 🌟 Key Highlights
- **100% Grounded in Sri Lankan Law**: Motor Traffic Act (Chapter 203), Amendment Act No. 8 of 2009, and Gazette No. 2352/29 (2023).
- **RAG Architecture**: Retrieval-Augmented Generation powered by **ChromaDB**, **LangChain**, and local ONNX embeddings (`all-MiniLM-L6-v2`).
- **Multi-Provider LLM Support**: Seamlessly connects to **OpenAI** (GPT-4o), **Google Gemini**, or operates offline via a grounded deterministic legal synthesizer.
- **WhatsApp Cloud API Integration**: Handles Meta webhook challenge verification, message parsing, deduplication, and formatted mobile message delivery.
- **Interactive Web Interface & WhatsApp Simulator**: Built-in modern UI to test traffic queries and simulate WhatsApp conversations in the browser.
- **Automated Verification Suite**: 21 unit/integration tests and a 14-scenario benchmark evaluation report achieving **100% accuracy**.

---

## 🏗️ System Architecture

```mermaid
flowchart TD
    A[WhatsApp User] -->|WhatsApp Cloud API| B[FastAPI Webhook /webhook]
    W[Web User] -->|Web UI /api/chat| C[FastAPI Backend]
    B --> C
    C --> D[Message Preprocessor & NLP]
    D --> E{Out of Scope / Greeting?}
    E -->|Yes| F[Out-of-Scope / Greeting Handler]
    E -->|No| G[RAG Hybrid Retriever]
    G --> H[(ChromaDB Vector Store)]
    G --> I[(Traffic Laws Catalog JSON)]
    H --> J[Legal Source Verifier]
    I --> J
    J --> K{Verified Sources Found?}
    K -->|Yes| L[Response Generator - LLM / Legal Synthesizer]
    K -->|No| M[No Verified Info Notice]
    L --> N[WhatsApp Cloud API Dispatcher / JSON API]
    M --> N
    F --> N
    N -->|Delivered| A
```

---

## 📁 Project Directory Structure

```text
Traffic-Law-AI-Chatbot/
│
├── ai-rag/                          # RAG Engine & NLP Preprocessing
│   ├── __init__.py
│   ├── prompts.py                   # System prompts & legal grounding rules
│   └── rag_engine.py                # Retrieval, verification, out-of-scope filter
│
├── backend/                         # FastAPI Backend Application
│   ├── __init__.py
│   ├── config.py                    # Environment & configuration settings
│   ├── main.py                      # FastAPI routes (/webhook, /api/chat, /health)
│   └── static/
│       └── index.html               # Web Chat & WhatsApp Simulator UI
│
├── documentation/                   # SRS, Scope, Validation, Source Register
│   ├── requirements.md              # Software Requirements Specification (SRS)
│   ├── scope.md                     # Project Scope Document
│   ├── source-register.md           # Primary Legal Source Register
│   ├── use-cases.md                 # Use Case Specification
│   ├── validation.md                # Requirements Validation Report
│   └── workflow.md                  # Workflow & Architecture Diagram
│
├── knowledge-base/                  # Official Traffic Law Knowledge Base
│   ├── original-documents/          # Original PDFs & Acts (e.g. 5327.pdf)
│   ├── extracted-text/              # Extracted text files (6 categories)
│   │   ├── 01_traffic_rules.txt
│   │   ├── 02_traffic_violations.txt
│   │   ├── 03_fines_and_penalties.txt
│   │   ├── 04_road_signs_and_markings.txt
│   │   ├── 05_driving_regulations_and_licensing.txt
│   │   └── 06_frequently_asked_questions.txt
│   ├── processed-data/
│   │   ├── traffic_laws_catalog.json # Structured legal database with metadata
│   │   └── indexed_manifest.json     # Manifest of indexed knowledge chunks
│   ├── chroma_db/                   # Persistent ChromaDB vector database
│   └── ingest.py                    # Knowledge base ingestion & indexing script
│
├── testing/                         # Testing & Evaluation Suite
│   ├── test_rag.py                  # RAG & NLP unit tests
│   ├── test_whatsapp.py             # WhatsApp webhook & parser unit tests
│   ├── test_api.py                  # FastAPI endpoint integration tests
│   └── run_evaluation.py            # Quantitative benchmark evaluation script
│
├── whatsapp-integration/            # Meta WhatsApp Cloud API Integration
│   ├── __init__.py
│   ├── client.py                    # WhatsApp message sender & formatter
│   ├── parser.py                    # Webhook payload parser & deduplicator
│   └── simulator.py                 # Mock payload generator for testing
│
├── .env.example                     # Environment configuration template
├── .env                             # Active environment configuration
└── README.md                        # Project documentation & execution guide
```

---

## 🚀 Quick Start Guide

### 1. Prerequisites
- Python 3.10+ (Tested on Python 3.13)
- Windows / Linux / macOS

### 2. Install Required Dependencies
```bash
pip install fastapi uvicorn chromadb pydantic pydantic-settings requests httpx python-dotenv langchain
```
*(Optional for LLM features: `pip install openai google-genai`)*

### 3. Initialize & Index Knowledge Base
Run the ingestion script to parse legal documents, generate local ONNX vector embeddings, and store them into ChromaDB:
```bash
python knowledge-base/ingest.py
```
*Output: `Knowledge base successfully indexed into ChromaDB! Total chunks: 53`*

### 4. Run the FastAPI Server
Start the backend server with live reload:
```bash
uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload
```
or simply:
```bash
python backend/main.py
```

### 5. Access the Web Application
Open your web browser and navigate to:
- **Web Chat & WhatsApp Simulator UI**: [http://localhost:8000/](http://localhost:8000/)
- **Interactive Swagger API Documentation**: [http://localhost:8000/docs](http://localhost:8000/docs)
- **Health Check Endpoint**: [http://localhost:8000/health](http://localhost:8000/health)

---

## 🧪 Testing and Verification

### Run All Unit and Integration Tests
```bash
python -m unittest discover -s testing -p "test_*.py" -v
```
All 21 test cases cover:
- RAG retrieval precision and fine amounts
- Singlish and Sinhala query understanding
- Out-of-scope query rejection (FR-09)
- Meta WhatsApp webhook verification & signature handling
- Message deduplication (anti-spam)
- FastAPI REST endpoints

### Run Benchmark Evaluation Suite
```bash
python testing/run_evaluation.py
```

**Evaluation Results:**
| Metric | Value |
|---|---|
| Total Benchmark Test Cases | 14 |
| Retrieval Success Rate | **100.0%** (11/11) |
| Legal Section Precision | **100.0%** (11/11) |
| Fine Accuracy Rate | **100.0%** (11/11) |
| Out-of-Scope Detection Precision | **100.0%** (3/3) |
| Overall System Accuracy | **100.0%** |
| Average Response Latency | **332 ms** |

---

## 📱 Meta WhatsApp Cloud API Setup

To connect a live WhatsApp number:
1. Go to the [Meta for Developers Portal](https://developers.facebook.com/).
2. Create an App with the **WhatsApp** product enabled.
3. Obtain your **Phone Number ID** and **Permanent Access Token**.
4. Configure them in `.env`:
   ```ini
   WHATSAPP_TOKEN="EAAG..."
   WHATSAPP_PHONE_NUMBER_ID="100000000000000"
   WHATSAPP_VERIFY_TOKEN="traffic_law_verify_token_2026"
   ```
5. In Meta App Dashboard > WhatsApp > Configuration > Webhook:
   - **Callback URL**: `https://your-public-domain.com/webhook`
   - **Verify Token**: `traffic_law_verify_token_2026`
   - Subscribe to the `messages` event.

---

## ⚖️ Legal Disclaimer
This chatbot provides information on Sri Lankan traffic regulations and road safety for public awareness and educational purposes only. It does not constitute formal legal counsel.
