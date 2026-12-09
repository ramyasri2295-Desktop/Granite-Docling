"""Local web UI for uploading PDFs, auto-detecting native vs. scanned, and running Docling v2."""

from __future__ import annotations

import json
import logging
import mimetypes
import tempfile
import threading
import time
import uuid
import webbrowser
from dataclasses import dataclass, field
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, quote, unquote, urlparse

from .config import PipelineConfig
from .converter import GraniteDoclingRunner, save_uploaded_pdf
from .evaluator import evaluate_record
from .pdf_inspector import inspect_pdf

logger = logging.getLogger(__name__)

MAX_UPLOAD_BYTES = 100 * 1024 * 1024  # 100 MB safety cap


@dataclass
class ProcessingJob:
    """State and results for an asynchronous PDF upload conversion job."""

    job_id: str
    filename: str
    saved_input_path: str
    detected_type: str
    inspection: dict[str, Any]
    force_backend_text: bool
    status: str = "queued"  # queued, running, completed, failed
    created_at: float = field(default_factory=time.time)
    started_at: float | None = None
    finished_at: float | None = None
    error: str | None = None
    result: dict[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        now = time.time()
        elapsed = None
        if self.started_at is not None:
            end = self.finished_at if self.finished_at is not None else now
            elapsed = round(end - self.started_at, 2)
        return {
            "job_id": self.job_id,
            "filename": self.filename,
            "saved_input_path": self.saved_input_path,
            "detected_type": self.detected_type,
            "inspection": self.inspection,
            "force_backend_text": self.force_backend_text,
            "status": self.status,
            "elapsed_sec": elapsed,
            "error": self.error,
            "result": self.result,
        }


class JobManager:
    """Coordinates uploaded PDF conversion jobs through a single GraniteDoclingRunner."""

    def __init__(self, config: PipelineConfig) -> None:
        self.config = config
        self.config.ensure_directories()
        self._runner: GraniteDoclingRunner | None = None
        self._runner_lock = threading.Lock()
        self._jobs: dict[str, ProcessingJob] = {}
        self._jobs_lock = threading.Lock()

    def _get_runner(self) -> GraniteDoclingRunner:
        if self._runner is None:
            self._runner = GraniteDoclingRunner(self.config)
        return self._runner

    def submit(
        self,
        *,
        filename: str,
        pdf_bytes: bytes,
        force_backend_text: bool,
    ) -> ProcessingJob:
        saved_path, inspection = save_uploaded_pdf(filename, pdf_bytes, self.config)
        job_id = uuid.uuid4().hex[:12]
        job = ProcessingJob(
            job_id=job_id,
            filename=saved_path.name,
            saved_input_path=str(saved_path),
            detected_type=inspection.classification,
            inspection=inspection.to_dict(),
            force_backend_text=bool(
                force_backend_text and inspection.classification == "native"
            ),
        )
        with self._jobs_lock:
            self._jobs[job_id] = job

        worker = threading.Thread(
            target=self._run_job,
            args=(job, saved_path),
            daemon=True,
        )
        worker.start()
        return job

    def get(self, job_id: str) -> ProcessingJob | None:
        with self._jobs_lock:
            return self._jobs.get(job_id)

    def _run_job(self, job: ProcessingJob, pdf_path: Path) -> None:
        with self._jobs_lock:
            job.status = "running"
            job.started_at = time.time()

        try:
            with self._runner_lock:
                runner = self._get_runner()
                record = runner.process_pdf(
                    pdf_path,
                    job.detected_type,
                    doc_stem=pdf_path.stem,
                    force_backend_text=job.force_backend_text,
                )
            ref_pdf = pdf_path if job.detected_type == "native" else None
            evaluation = evaluate_record(record, reference_pdf=ref_pdf)

            assert self.config.output_dir is not None
            out_root = self.config.output_dir.resolve()

            def _rel_artifact(path_str: str) -> str:
                rel = Path(path_str).resolve().relative_to(out_root)
                return f"/api/artifact?path={quote(rel.as_posix())}"

            md_path = Path(record.output_paths["markdown"])
            raw_doclang_path = Path(record.output_paths["combined_raw_doclang"])
            assembled_doclang_path = Path(record.output_paths["assembled_doclang"])
            json_path = Path(record.output_paths["json"])

            picture_urls = [
                {"name": Path(p).name, "url": _rel_artifact(p)}
                for p in record.output_paths.get("saved_picture_images", [])
            ]
            page_urls = [
                {"name": Path(p).name, "url": _rel_artifact(p)}
                for p in record.output_paths.get("saved_page_images", [])
            ]

            payload = {
                "record": record.to_dict(),
                "evaluation": evaluation.to_dict(),
                "previews": {
                    "markdown": md_path.read_text(encoding="utf-8") if md_path.exists() else "",
                    "raw_doclang": (
                        raw_doclang_path.read_text(encoding="utf-8")
                        if raw_doclang_path.exists()
                        else ""
                    ),
                    "assembled_doclang": (
                        assembled_doclang_path.read_text(encoding="utf-8")
                        if assembled_doclang_path.exists()
                        else ""
                    ),
                    "graph_details": json.dumps(record.chart_details or [], indent=2),
                    "json": json_path.read_text(encoding="utf-8") if json_path.exists() else "",
                },
                "artifacts": {
                    "markdown_url": _rel_artifact(str(md_path)),
                    "raw_doclang_url": _rel_artifact(str(raw_doclang_path)),
                    "assembled_doclang_url": _rel_artifact(
                        record.output_paths["assembled_doclang"]
                    ),
                    "json_url": _rel_artifact(str(json_path)),
                    "pictures": picture_urls,
                    "pages": page_urls,
                },
            }
            with self._jobs_lock:
                job.result = payload
                job.status = "completed"
                job.finished_at = time.time()
        except Exception as exc:
            logger.exception("Web upload job %s failed", job.job_id)
            with self._jobs_lock:
                job.error = f"{type(exc).__name__}: {exc}"
                job.status = "failed"
                job.finished_at = time.time()


_INDEX_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Docling v2 + Granite-Docling V2 500M Upload</title>
  <style>
    :root {
      --bg: #0f172a;
      --card: #1e293b;
      --border: #334155;
      --text: #e2e8f0;
      --muted: #94a3b8;
      --accent: #38bdf8;
      --green: #22c55e;
      --amber: #f59e0b;
      --red: #ef4444;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0; font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
      background: var(--bg); color: var(--text); line-height: 1.5;
    }
    .container { max-width: 1100px; margin: 0 auto; padding: 28px 20px 60px; }
    h1 { margin: 0 0 6px; font-size: 1.6rem; }
    .subtitle { color: var(--muted); margin: 0 0 24px; font-size: 0.95rem; }
    .card {
      background: var(--card); border: 1px solid var(--border); border-radius: 12px;
      padding: 20px; margin-bottom: 20px;
    }
    .dropzone {
      border: 2px dashed var(--border); border-radius: 10px; padding: 34px 20px;
      text-align: center; cursor: pointer; transition: border-color 0.2s, background 0.2s;
    }
    .dropzone.dragover { border-color: var(--accent); background: rgba(56, 189, 248, 0.08); }
    .btn {
      background: var(--accent); color: #0f172a; border: none; border-radius: 8px;
      padding: 10px 18px; font-weight: 600; cursor: pointer; font-size: 0.95rem;
    }
    .btn:disabled { opacity: 0.5; cursor: not-allowed; }
    .row { display: flex; flex-wrap: wrap; gap: 12px; align-items: center; margin-top: 14px; }
    .badge {
      display: inline-block; padding: 3px 10px; border-radius: 999px;
      font-size: 0.8rem; font-weight: 700; text-transform: uppercase;
    }
    .badge.native { background: rgba(34, 197, 94, 0.18); color: #4ade80; }
    .badge.scanned { background: rgba(245, 158, 11, 0.18); color: #fbbf24; }
    .badge.running { background: rgba(56, 189, 248, 0.18); color: #7dd3fc; }
    .badge.failed { background: rgba(239, 68, 68, 0.18); color: #f87171; }
    .metrics {
      display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr));
      gap: 12px; margin-top: 14px;
    }
    .metric {
      background: #0f172a; border: 1px solid var(--border); border-radius: 8px; padding: 10px 12px;
    }
    .metric .label { color: var(--muted); font-size: 0.78rem; }
    .metric .val { font-size: 1.05rem; font-weight: 600; margin-top: 2px; }
    .tabs { display: flex; gap: 8px; border-bottom: 1px solid var(--border); padding-bottom: 10px; margin-bottom: 12px; }
    .tab {
      background: transparent; color: var(--muted); border: 1px solid var(--border);
      border-radius: 6px; padding: 6px 12px; cursor: pointer; font-size: 0.88rem;
    }
    .tab.active { background: var(--accent); color: #0f172a; border-color: var(--accent); font-weight: 600; }
    pre {
      background: #0f172a; border: 1px solid var(--border); border-radius: 8px;
      padding: 14px; overflow: auto; max-height: 460px; font-size: 0.84rem; white-space: pre-wrap;
    }
    .img-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 14px; }
    .img-card { background: #0f172a; border: 1px solid var(--border); border-radius: 8px; padding: 8px; text-align: center; }
    .img-card img { max-width: 100%; max-height: 280px; border-radius: 4px; }
    .hidden { display: none; }
    a { color: var(--accent); }
    label.opt { display: flex; align-items: center; gap: 8px; color: var(--muted); font-size: 0.9rem; cursor: pointer; }
  </style>
</head>
<body>
  <div class="container">
    <h1>Docling v2 + Granite-Docling V2 500M</h1>
    <p class="subtitle">Upload or select any PDF. The pipeline automatically detects <strong>native</strong> vs. <strong>scanned</strong> PDFs, routes through Docling v2 + Granite-Docling V2 500M, and extracts raw DocLang, Markdown, JSON, and images.</p>

    <div class="card">
      <div id="dropzone" class="dropzone">
        <p style="margin:0 0 8px;font-weight:600;">Drop a PDF here or click to choose a file</p>
        <p style="margin:0;color:var(--muted);font-size:0.86rem;">No manual folder placement required (max 100 MB)</p>
        <input id="fileInput" type="file" accept=".pdf,application/pdf" class="hidden" />
      </div>

      <div id="fileInfo" class="row hidden"></div>

      <div class="row">
        <label class="opt">
          <input id="forceBackendText" type="checkbox" />
          Use embedded PDF text for native PDFs (<code>force_backend_text</code>)
        </label>
        <button id="processBtn" class="btn" disabled>Upload &amp; Process PDF</button>
      </div>
    </div>

    <div id="statusCard" class="card hidden">
      <div class="row" style="margin-top:0; justify-content:space-between;">
        <div>
          <strong id="jobTitle">Processing...</strong>
          <span id="typeBadge" class="badge"></span>
          <span id="statusBadge" class="badge running">queued</span>
        </div>
        <div id="elapsedLabel" style="color:var(--muted);font-size:0.9rem;"></div>
      </div>
      <div id="statusMsg" style="color:var(--muted);margin-top:8px;font-size:0.9rem;"></div>
      <div id="metricsGrid" class="metrics hidden"></div>
    </div>

    <div id="resultsCard" class="card hidden">
      <div class="row" style="margin-top:0; margin-bottom:12px; justify-content:space-between;">
        <strong>Extracted Outputs</strong>
        <div id="downloadLinks" style="font-size:0.88rem; display:flex; gap:12px;"></div>
      </div>
      <div class="tabs">
        <button class="tab active" data-tab="markdown">Markdown</button>
        <button class="tab" data-tab="graph_details">Graph Details</button>
        <button class="tab" data-tab="assembled_doclang">DocLang (With Charts)</button>
        <button class="tab" data-tab="raw_doclang">Raw VLM DocLang</button>
        <button class="tab" data-tab="json">Structured JSON</button>
        <button class="tab" data-tab="images">Extracted Images</button>
      </div>
      <pre id="tab_markdown"></pre>
      <pre id="tab_graph_details" class="hidden"></pre>
      <pre id="tab_assembled_doclang" class="hidden"></pre>
      <pre id="tab_raw_doclang" class="hidden"></pre>
      <pre id="tab_json" class="hidden"></pre>
      <div id="tab_images" class="img-grid hidden"></div>
    </div>
  </div>

  <script>
    const dropzone = document.getElementById('dropzone');
    const fileInput = document.getElementById('fileInput');
    const fileInfo = document.getElementById('fileInfo');
    const processBtn = document.getElementById('processBtn');
    const forceBackendTextEl = document.getElementById('forceBackendText');
    const statusCard = document.getElementById('statusCard');
    const resultsCard = document.getElementById('resultsCard');
    const jobTitle = document.getElementById('jobTitle');
    const typeBadge = document.getElementById('typeBadge');
    const statusBadge = document.getElementById('statusBadge');
    const elapsedLabel = document.getElementById('elapsedLabel');
    const statusMsg = document.getElementById('statusMsg');
    const metricsGrid = document.getElementById('metricsGrid');
    const downloadLinks = document.getElementById('downloadLinks');

    let selectedFile = null;
    let pollTimer = null;

    dropzone.addEventListener('click', () => fileInput.click());
    dropzone.addEventListener('dragover', (e) => { e.preventDefault(); dropzone.classList.add('dragover'); });
    dropzone.addEventListener('dragleave', () => dropzone.classList.remove('dragover'));
    dropzone.addEventListener('drop', (e) => {
      e.preventDefault();
      dropzone.classList.remove('dragover');
      if (e.dataTransfer.files.length) handleFile(e.dataTransfer.files[0]);
    });
    fileInput.addEventListener('change', () => {
      if (fileInput.files.length) handleFile(fileInput.files[0]);
    });

    async function handleFile(file) {
      selectedFile = file;
      processBtn.disabled = true;
      fileInfo.classList.remove('hidden');
      fileInfo.innerHTML = `<span>Selected: <strong>${escapeHtml(file.name)}</strong> (${(file.size/1024).toFixed(1)} KB) — inspecting PDF...</span>`;
      try {
        const res = await fetch('/api/inspect', {
          method: 'POST',
          headers: { 'Content-Type': 'application/pdf', 'X-Filename': encodeURIComponent(file.name) },
          body: file
        });
        const data = await res.json();
        if (!res.ok) throw new Error(data.error || 'Inspection failed');
        fileInfo.innerHTML = `
          <span>Selected: <strong>${escapeHtml(file.name)}</strong></span>
          <span class="badge ${data.classification}">${data.classification}</span>
          <span style="color:var(--muted);font-size:0.88rem;">${data.num_pages} page(s), ${data.total_embedded_chars} embedded text chars</span>
        `;
        processBtn.disabled = false;
      } catch (err) {
        fileInfo.innerHTML = `<span style="color:var(--red);">Error: ${escapeHtml(err.message)}</span>`;
      }
    }

    processBtn.addEventListener('click', async () => {
      if (!selectedFile) return;
      if (pollTimer) clearInterval(pollTimer);
      processBtn.disabled = true;
      resultsCard.classList.add('hidden');
      metricsGrid.classList.add('hidden');
      statusCard.classList.remove('hidden');
      statusBadge.className = 'badge running';
      statusBadge.textContent = 'uploading';
      statusMsg.textContent = 'Uploading PDF and initializing Docling v2 + Granite-Docling V2 500M...';

      try {
        const res = await fetch('/api/process', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/pdf',
            'X-Filename': encodeURIComponent(selectedFile.name),
            'X-Force-Backend-Text': forceBackendTextEl.checked ? 'true' : 'false'
          },
          body: selectedFile
        });
        const job = await res.json();
        if (!res.ok) throw new Error(job.error || 'Upload failed');
        renderJob(job);
        pollTimer = setInterval(() => pollJob(job.job_id), 1500);
      } catch (err) {
        statusBadge.className = 'badge failed';
        statusBadge.textContent = 'error';
        statusMsg.textContent = err.message;
        processBtn.disabled = false;
      }
    });

    async function pollJob(jobId) {
      try {
        const res = await fetch(`/api/jobs/${jobId}`);
        const job = await res.json();
        renderJob(job);
        if (job.status === 'completed' || job.status === 'failed') {
          clearInterval(pollTimer);
          pollTimer = null;
          processBtn.disabled = false;
        }
      } catch (err) {
        console.error(err);
      }
    }

    function renderJob(job) {
      jobTitle.textContent = job.filename;
      typeBadge.className = `badge ${job.detected_type}`;
      typeBadge.textContent = job.detected_type;
      statusBadge.className = `badge ${job.status === 'completed' ? 'native' : job.status === 'failed' ? 'failed' : 'running'}`;
      statusBadge.textContent = job.status;
      elapsedLabel.textContent = job.elapsed_sec != null ? `Elapsed: ${job.elapsed_sec}s` : '';

      if (job.status === 'queued' || job.status === 'running') {
        statusMsg.textContent = `Saved to ${job.saved_input_path}. Running Docling v2 VlmPipeline (Granite-Docling V2 500M -> DocLang)...`;
      } else if (job.status === 'failed') {
        statusMsg.textContent = job.error || 'Processing failed.';
      } else if (job.status === 'completed' && job.result) {
        const r = job.result.record;
        const ev = job.result.evaluation;
        const art = job.result.artifacts;
        const rawValid = (ev.raw_doclang_validations || []).every(v => v.valid);
        statusMsg.textContent = `Saved input: ${job.saved_input_path}`;
        metricsGrid.classList.remove('hidden');
        metricsGrid.innerHTML = `
          <div class="metric"><div class="label">Pipeline Route</div><div class="val">${r.pdf_type.toUpperCase()} (${r.model_preset})</div></div>
          <div class="metric"><div class="label">Conversion Time</div><div class="val">${r.conversion_time_sec}s (${r.tokens_per_second ?? 'N/A'} tok/s)</div></div>
          <div class="metric"><div class="label">Peak Memory RSS</div><div class="val">${r.peak_rss_mb} MB</div></div>
          <div class="metric"><div class="label">DocLang XSD</div><div class="val">${rawValid ? 'PASS' : 'FAIL'}</div></div>
          <div class="metric"><div class="label">Elements</div><div class="val">${ev.heading_count} H / ${ev.table_count} Tbl / ${ev.picture_count} Fig</div></div>
          <div class="metric"><div class="label">Graphs Extracted</div><div class="val">${ev.charts_with_details ?? r.charts_extracted ?? 0}</div></div>
          <div class="metric"><div class="label">Word Recall vs PDF</div><div class="val">${ev.embedded_text_word_recall != null ? (ev.embedded_text_word_recall*100).toFixed(1)+'%' : 'N/A (scanned)'}</div></div>
        `;

        downloadLinks.innerHTML = `
          <a href="${art.markdown_url}" download>Download Markdown</a>
          <a href="${art.raw_doclang_url}" download>Download Raw DocLang</a>
          <a href="${art.assembled_doclang_url}" download>Assembled DocLang</a>
          <a href="${art.json_url}" download>Download JSON</a>
        `;

        document.getElementById('tab_markdown').textContent = job.result.previews.markdown;
        document.getElementById('tab_graph_details').textContent = job.result.previews.graph_details;
        document.getElementById('tab_assembled_doclang').textContent = job.result.previews.assembled_doclang;
        document.getElementById('tab_raw_doclang').textContent = job.result.previews.raw_doclang;
        document.getElementById('tab_json').textContent = job.result.previews.json;

        const imgContainer = document.getElementById('tab_images');
        const allImgs = [...(art.pictures || []), ...(art.pages || [])];
        imgContainer.innerHTML = allImgs.length
          ? allImgs.map(im => `<div class="img-card"><img src="${im.url}" alt="${escapeHtml(im.name)}"/><div style="font-size:0.8rem;color:var(--muted);margin-top:6px;">${escapeHtml(im.name)}</div></div>`).join('')
          : '<p style="color:var(--muted);">No extracted images.</p>';

        resultsCard.classList.remove('hidden');
      }
    }

    document.querySelectorAll('.tab').forEach(btn => {
      btn.addEventListener('click', () => {
        document.querySelectorAll('.tab').forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        const target = btn.dataset.tab;
        ['markdown', 'graph_details', 'assembled_doclang', 'raw_doclang', 'json', 'images'].forEach(name => {
          document.getElementById(`tab_${name}`).classList.toggle('hidden', name !== target);
        });
      });
    });

    function escapeHtml(str) {
      return String(str).replace(/[&<>"']/g, s => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[s]));
    }
  </script>
</body>
</html>
"""


def make_request_handler(job_manager: JobManager) -> type[BaseHTTPRequestHandler]:
    """Create a request handler class bound to job_manager."""

    class UploadRequestHandler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            logger.info("HTTP %s - %s", self.address_string(), format % args)

        def _send_json(self, status: int, payload: dict[str, Any]) -> None:
            body = json.dumps(payload, indent=2).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _read_upload_body(self) -> tuple[str, bytes]:
            length_hdr = self.headers.get("Content-Length")
            if not length_hdr:
                raise ValueError("Missing Content-Length header.")
            length = int(length_hdr)
            if length <= 0 or length > MAX_UPLOAD_BYTES:
                raise ValueError(f"Invalid upload size ({length} bytes; max {MAX_UPLOAD_BYTES}).")
            filename_hdr = unquote(self.headers.get("X-Filename") or "uploaded.pdf")
            data = self.rfile.read(length)
            return filename_hdr, data

        def do_GET(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            if parsed.path == "/":
                body = _INDEX_HTML.encode("utf-8")
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return

            if parsed.path.startswith("/api/jobs/"):
                job_id = parsed.path.removeprefix("/api/jobs/").strip("/")
                job = job_manager.get(job_id)
                if job is None:
                    self._send_json(HTTPStatus.NOT_FOUND, {"error": f"Unknown job_id: {job_id}"})
                    return
                self._send_json(HTTPStatus.OK, job.to_dict())
                return

            if parsed.path == "/api/artifact":
                qs = parse_qs(parsed.query)
                rel_vals = qs.get("path", [])
                if not rel_vals:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Missing path query parameter."})
                    return
                assert job_manager.config.output_dir is not None
                out_root = job_manager.config.output_dir.resolve()
                target = (out_root / unquote(rel_vals[0])).resolve()
                if not target.is_relative_to(out_root) or not target.is_file():
                    self._send_json(HTTPStatus.NOT_FOUND, {"error": "Artifact not found."})
                    return
                mime, _ = mimetypes.guess_type(str(target))
                raw = target.read_bytes()
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", mime or "application/octet-stream")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)
                return

            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Not found"})

        def do_POST(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            if parsed.path == "/api/inspect":
                try:
                    filename, data = self._read_upload_body()
                    if not data.lstrip().startswith(b"%PDF-"):
                        raise ValueError("Uploaded file is not a valid PDF.")
                    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
                        tmp.write(data)
                        tmp_path = Path(tmp.name)
                    try:
                        info = inspect_pdf(tmp_path)
                    finally:
                        tmp_path.unlink(missing_ok=True)
                    payload = info.to_dict()
                    payload["filename"] = Path(filename).name
                    self._send_json(HTTPStatus.OK, payload)
                except Exception as exc:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
                return

            if parsed.path == "/api/process":
                try:
                    filename, data = self._read_upload_body()
                    force_hdr = (self.headers.get("X-Force-Backend-Text") or "false").lower()
                    force_backend_text = force_hdr in {"1", "true", "yes"}
                    job = job_manager.submit(
                        filename=filename,
                        pdf_bytes=data,
                        force_backend_text=force_backend_text,
                    )
                    self._send_json(HTTPStatus.ACCEPTED, job.to_dict())
                except Exception as exc:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
                return

            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Not found"})

    return UploadRequestHandler


def create_server(
    config: PipelineConfig,
    *,
    host: str = "127.0.0.1",
    port: int = 8000,
) -> tuple[ThreadingHTTPServer, JobManager]:
    """Create the HTTP upload server and its JobManager without starting the loop."""
    manager = JobManager(config)
    handler_cls = make_request_handler(manager)
    server = ThreadingHTTPServer((host, port), handler_cls)
    return server, manager


def serve_upload_ui(
    config: PipelineConfig,
    *,
    host: str = "127.0.0.1",
    port: int = 8000,
    open_browser: bool = True,
) -> None:
    """Start the local PDF upload web UI server and block until interrupted."""
    server, _manager = create_server(config, host=host, port=port)
    actual_port = server.server_address[1]
    url = f"http://{host}:{actual_port}/"
    logger.info("Serving Docling v2 Upload UI at %s", url)
    print(f"Docling v2 + Granite-Docling V2 500M Upload UI running at: {url}")
    print("Press Ctrl+C to stop.")
    if open_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        logger.info("Shutting down Upload UI server.")
    finally:
        server.server_close()
