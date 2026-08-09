# AdStitch Licensing Agreements Intelligence Engine ⚖️🤖

An enterprise-grade, fully local AI pipeline built to ingest, analyze, and query unstructured legal contracts. This system reads PDFs, Word documents, and scanned images, extracts key licensing rights using a local LLM, and stores them in a vector database for instant, cited retrieval.

## 🚀 Key Features

* **Universal Ingestion**: Automatically parses digital PDFs, Word documents (including tables), and scanned contracts via OCR fallback.
* **100% Local & Private**: Uses Ollama (Llama 3) for extraction. No API keys required, and confidential documents never leave the local machine.
* **Semantic Search**: Powered by ChromaDB and Multilingual-E5 embeddings for surgical clause retrieval.
* **Automated Gap Detection**: Identifies whether a proposed media action is `CLEARED`, `RESTRICTED`, or has `NO AGREEMENT ON FILE`.
* **Zero Hallucination Citations**: Every answer provided by the API includes the exact source document name and the raw legal clause text as proof.

---

## 🛠️ Tech Stack

* **Language**: Python 3.11+
* **LLM Engine**: Ollama (Llama 3 / 3.1)
* **Vector Database**: ChromaDB
* **Embeddings**: `intfloat/multilingual-e5-base` (Sentence Transformers)
* **Document Parsing**: PyMuPDF (`fitz`), `python-docx`, Tesseract OCR + OpenCV
* **API Framework**: FastAPI + Uvicorn

---

## 💻 Local Windows Setup

### 1. Prerequisites
* **Python 3.11+**: Ensure Python is added to your Windows PATH.
* **Ollama**: Install from [ollama.com](https://ollama.com) and run `ollama pull llama3` in your terminal.
* **Tesseract OCR**: Install the Windows binary from UB Mannheim and ensure it is located at `C:\Program Files\Tesseract-OCR\tesseract.exe`.

### 2. Installation
Clone this repository and set up your isolated virtual environment:

```cmd
git clone https://github.com/AdStitch/licensing-intelligence.git
cd licensing-intelligence

# Create and activate the virtual environment
python -m venv venv
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

---

## 📂 Folder Structure

```text
licensing-intelligence/
├── module1_ingestion/     # PDF, DOCX, and OCR parsers
├── module2_extraction/    # Llama 3 prompts and extraction logic
├── module3_memory/        # ChromaDB vector store and chunking
├── module4_query/         # Classifier, gap detector, and FastAPI
├── data/
│   ├── raw/               # Drop your input PDFs/Word files here
│   └── processed/         # JSON metadata backups are saved here
├── main.py                # Pipeline runner
├── requirements.txt       # Project dependencies
└── .gitignore             # Keeps databases and raw docs off GitHub
```

---

## ⚙️ How to Use

### 1. Process New Contracts

Place your legal agreements (PDF or DOCX) inside the `data/raw/` folder. Then, run the main pipeline to extract and database the knowledge:

```cmd
python main.py
```

### 2. Start the API Server

Once the pipeline has processed the documents, boot up the query interface:

```cmd
uvicorn module4_query.api:app --reload --port 8000
```

### 3. Test the Endpoints

Navigate to the automatic interactive dashboard in your browser:
👉 **[http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)**

From the dashboard, you can test the **`/query`** endpoint by passing a JSON payload like this:

```json
{
  "action_description": "Can we stream Episode 5 of Show X on social media in India?"
}
```

**Built by:** Shivam Singh | AdStitch Private Limited

---

## 📊 Streamlit Dashboard

A visual, presentation-ready dashboard is available for the API.

### Dashboard Setup

Install the dashboard-specific dependencies (separate from the main pipeline):

```cmd
pip install -r requirements-dashboard.txt
```

### Running the Dashboard

You need **two terminals** open in the project directory:

**Terminal 1 — Start the API backend:**
```cmd
uvicorn module4_query.api:app --port 8000
```

**Terminal 2 — Start the dashboard:**
```cmd
streamlit run dashboard.py
```

The dashboard opens automatically at **[http://localhost:8501](http://localhost:8501)**.

### Optional — Custom API URL

If your backend runs on a different host or port, set the env var before launching:

```cmd
set API_BASE_URL=http://192.168.1.10:8000
streamlit run dashboard.py
```

### Dashboard Tabs

| Tab | What it does |
|-----|-------------|
| **📊 Overview** | Live health check, document count, verdict reference cards |
| **🔍 Query Tester** | Single-action licensing check with verdict badge, AI reasoning, and citation expanders |
| **🗂️ Bulk Audit** | Multi-action audit with Plotly bar chart and Cleared / Restricted / Gaps details |
