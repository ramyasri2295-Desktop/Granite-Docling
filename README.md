# Docling v2 + Granite-Docling V2 500M + DocLang Evaluation Project

This project implements and evaluates the official **Docling v2** document-processing framework using **IBM Granite-Docling V2 500M** (`ibm-granite/granite-docling-v2-500m`) and its native **DocLang** output representation across both **native PDFs** and **scanned PDFs**.

## Project Structure

```text
├── requirements.txt
├── README.md
├── src/
│   └── granite_docling_pipeline/
│       ├── config.py             # Paths, model preset, HF cache & logging config
│       ├── pdf_inspector.py      # Native vs scanned PDF inspection & scan rasterizer
│       ├── converter.py          # Official Docling v2 VlmPipeline + raw DocLang capture
│       ├── evaluator.py          # DocLang XSD validation, layout & accuracy metrics
│       ├── report_generator.py   # Markdown & JSON comparison report generator
│       ├── web_app.py            # Local browser PDF upload UI (auto-detects native/scanned)
│       └── cli.py                # CLI entry point (inspect / convert / pick / serve)
├── scripts/
│   ├── prepare_sample_pdfs.py    # Prepares native & scanned sample PDFs
│   ├── run_benchmark.py          # Runs full end-to-end benchmark & report generation
│   └── run_web_ui.py             # Starts the drag-and-drop PDF upload Web UI
├── data/
│   ├── input/
│   │   ├── native/               # Native vector/text PDFs
│   │   └── scanned/              # Scanned image-only PDFs (0 embedded text chars)
│   └── output/
│       ├── native/<doc_stem>/    # raw_doclang/, markdown/, json/, images/
│       └── scanned/<doc_stem>/   # raw_doclang/, markdown/, json/, images/
├── reports/
│   ├── comparison_report.md      # Final native vs scanned evaluation report
│   └── benchmark_metrics.json    # Complete machine-readable telemetry
└── tests/
    └── test_pipeline.py          # Compatibility and artifact verification tests
```

## Setup

Create a Python 3.13 virtual environment and install only the required dependencies:

```powershell
uv venv .venv --python 3.13
uv pip install --python .venv\Scripts\python.exe --torch-backend cpu -r requirements.txt
```

## Usage

### 1. Upload or Select a PDF Directly (Auto-Detects Native vs. Scanned)

Start the local browser drag-and-drop upload UI:
```powershell
.venv\Scripts\python.exe scripts\run_web_ui.py
```

Or open a Windows file-picker dialog to select any PDF:
```powershell
$env:PYTHONPATH = "src"
.venv\Scripts\python.exe -m granite_docling_pipeline.cli pick
```

Or pass any PDF path directly to the CLI (auto-detects native vs. scanned by default):
```powershell
$env:PYTHONPATH = "src"
.venv\Scripts\python.exe -m granite_docling_pipeline.cli convert path\to\any.pdf
```

### 2. Sample Benchmark Workflow

Prepare sample native and scanned PDFs:

```powershell
.venv\Scripts\python.exe scripts\prepare_sample_pdfs.py
```

Run the full Docling v2 + Granite-Docling V2 500M benchmark and generate the comparison report:

```powershell
.venv\Scripts\python.exe scripts\run_benchmark.py
```

Run verification tests:

```powershell
.venv\Scripts\python.exe -m unittest discover -s tests -v
```
