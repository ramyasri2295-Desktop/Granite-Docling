# Docling v2 + Granite-Docling V2 500M + DocLang Evaluation Report

Generated: `2026-12-08T11:56:04.374903+00:00`

## 1. Environment & Compatibility Verification

| Component | Verified Value |
| :--- | :--- |
| OS / Platform | `Windows-11-10.0.26300-SP0` |
| Python | `3.13.14` |
| CPU Logical Cores | `8` |
| Total System RAM | `15.8 GB` |
| CUDA GPU Available | `False` (CPU inference via PyTorch) |
| Docling | `2.156.0` |
| Transformers | `5.26.0` |
| PyTorch | `2.15.0+cpu` |
| Model Preset | `granite_docling_v2_500m` (`ibm-granite/granite-docling-v2-500m`) |
| Native Format | `DocLang` (`ResponseFormat.DOCLANG`) |

## 2. Document-Level Execution & Resource Telemetry

| Document | Type | Pages | Embedded Chars | Status | Time (s) | VLM Gen (s) | Tokens | Tok/s | Peak RSS (MB) | Delta RSS (MB) |
| :--- | :--- | ---: | ---: | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `native_pdf_with_images_tables_graphs` | native | 3 | 2404 | `success` | 440.32 | 433.62 | 731 | 1.69 | 2525.7 | +876.0 |
| `sample1_charts_tables` | native | 2 | 5761 | `success` | 212.22 | 210.79 | 1407 | 6.67 | 2805.7 | +963.7 |
| `sample2_arch_layout` | native | 1 | 3853 | `success` | 1230.49 | 1229.50 | 815 | 0.66 | 2317.8 | +408.0 |
| `sample1_charts_tables_scanned` | scanned | 2 | 0 | `success` | 347.98 | 346.16 | 1395 | 4.03 | 2372.2 | +858.1 |
| `sample2_arch_layout_scanned` | scanned | 1 | 0 | `success` | 354.83 | 353.01 | 1021 | 2.89 | 1772.7 | +401.2 |
| `sample_scanned_report` | scanned | 3 | 0 | `success` | 204.09 | 201.23 | 501 | 2.49 | 2006.0 | +715.6 |

## 3. Extracted Structure & DocLang Schema Validation

| Document | Type | Raw DocLang Valid | Assembled DocLang Valid | Headings | Tables | Pictures | Charts Extracted | MD Words | Word Recall vs Embedded PDF |
| :--- | :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `native_pdf_with_images_tables_graphs` | native | PASS | PASS | 7 | 3 | 3 | 2 | 500 | 99.1% |
| `sample1_charts_tables` | native | PASS | PASS | 3 | 1 | 5 | 4 | 1466 | 91.0% |
| `sample2_arch_layout` | native | PASS | PASS | 2 | 0 | 1 | 0 | 638 | 91.6% |
| `sample1_charts_tables_scanned` | scanned | PASS | PASS | 3 | 1 | 5 | 4 | 1453 | 92.1% |
| `sample2_arch_layout_scanned` | scanned | PASS | PASS | 2 | 0 | 1 | 0 | 682 | 92.0% |
| `sample_scanned_report` | scanned | PASS | PASS | 9 | 1 | 3 | 1 | 378 | N/A |

## 4. Native PDF vs. Scanned PDF Pairwise Comparison

| Sample Pair | Native Time (s) | Scanned Time (s) | Ratio (Scan/Native) | MD Word F1 | MD Char Sim | Tables (N / S) | Pictures (N / S) | Headings (N / S) | Word Recall (N / S) |
| :--- | ---: | ---: | ---: | ---: | ---: | :---: | :---: | :---: | :---: |
| `sample1_charts_tables` | 212.22 | 347.98 | 1.64x | 93.2% | 90.5% | 1 / 1 | 5 / 5 | 3 / 3 | 91.0% / 92.1% |
| `sample2_arch_layout` | 1230.49 | 354.83 | 0.29x | 94.1% | 84.6% | 0 / 0 | 1 / 1 | 2 / 2 | 91.6% / 92.0% |

### Chart & Graph Detail Extraction Summary

| Document | Type | Fig # | Chart Type | Title | X-Axis | Y-Axis | Legends | Categories | Data Table |
| :--- | :--- | ---: | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `native_pdf_with_images_tables_graphs` | native | 2 | `bar_chart` | Monthly Public Transport Ridership | Month | Ridership (thousand passengers) | Series 1 | Jan, Feb, Mar, Apr, May, Jun | 7x2 |
| `native_pdf_with_images_tables_graphs` | native | 3 | `pie_chart` | Estimated Mode Share | - | - | Bus, Walking/Cycling, Private vehicle, Metro | Bus, Walking/Cycling, Private vehicle, Metro | 5x3 |
| `sample1_charts_tables` | native | 1 | `pie_chart` | Dataset categories and sample counts for docu | - | - | Annual Reports, Patents, CCPdf (misc), Scienc | Annual Reports, Patents, CCPdf (misc), Scienc | 15x4 |
| `sample1_charts_tables` | native | 2 | `scatter_chart` | Distribution of conversion times for all docu | Number of pages | sec | x86 CPU, M3 Max, L4 GPU | - | 4x6 |
| `sample1_charts_tables` | native | 3 | `box_plot + bar_chart` | Contributions of PDF backend and AI models to | - | sec/page | x86 CPU, M3 Max, L4 GPU | Pdf Parse, OCR, Layout, Table Structure, Page | 11x5 |
| `sample1_charts_tables` | native | 4 | `bar_chart` | Conversion time in seconds per page on our da | - | sec/page | x86 CPU, M3 Max, L4 GPU | Docling, Marker, Mineru, Unstructured | 5x4 |
| `sample1_charts_tables_scanned` | scanned | 1 | `pie_chart` | Documents per Category | - | - | Annual Reports, Patents, CCPdf (misc), Scienc | Annual Reports, Patents, CCPdf (misc), Scienc | 15x4 |
| `sample1_charts_tables_scanned` | scanned | 2 | `scatter_chart` | Distribution of conversion times for all docu | Number of pages | sec | x86 CPU, M3 Max, L4 GPU | - | 4x6 |
| `sample1_charts_tables_scanned` | scanned | 3 | `box_plot + bar_chart` | Contributions of PDF backend and AI models to | - | sec/page | x86 CPU, M3 Max, L4 GPU | Pdf Parse, OCR, Layout, Table Structure, Page | 11x5 |
| `sample1_charts_tables_scanned` | scanned | 4 | `bar_chart` | Conversion time in seconds per page on our da | - | sec/page | x86 CPU, M3 Max, L4 GPU | Docling, Marker, Mineru, Unstructured | 5x4 |
| `sample_scanned_report` | scanned | 2 | `bar_chart` | Count of surveyed segments by condition | - | - | Value | Good, Fair, Poor, Very poor | 5x2 |

## 5. Element Verification Details

### `native_pdf_with_images_tables_graphs` (native)
- **Input PDF:** `P:\Granite Docling v2\data\input\native\native_pdf_with_images_tables_graphs.pdf`
- **Raw DocLang:** `P:\Granite Docling v2\data\output\native\native_pdf_with_images_tables_graphs\raw_doclang\combined_raw_doclang.txt`
- **Markdown:** `P:\Granite Docling v2\data\output\native\native_pdf_with_images_tables_graphs\markdown\native_pdf_with_images_tables_graphs.md`
- **JSON:** `P:\Granite Docling v2\data\output\native\native_pdf_with_images_tables_graphs\json\native_pdf_with_images_tables_graphs.json`
- **Headings (7):** ['Bengaluru Urban Mobility: A Sample Data Report', '1. Executive Summary', '2. Mobility Network Overview', '3. Sample Monthly Ridership', '4. Estimated Travel Mode Share', '5. Supporting Observations', '6. Conclusion']
- **Tables (3):** `[{'table_index': 1, 'num_rows': 5, 'num_cols': 3, 'num_cells': 15, 'sample_cells': ['Month', 'Ridership (thousand passengers)', 'Change from previous month', 'January', '42', '—']}, {'table_index': 2, 'num_rows': 3, 'num_cols': 3, 'num_cells': 9, 'sample_cells': ['Month', 'Ridership (thousand passengers)', 'Change from previous month', 'May', '63', '+8.6%']}, {'table_index': 3, 'num_rows': 5, 'num_cols': 3, 'num_cells': 15, 'sample_cells': ['Area', 'Observation', 'Potential action', 'Bus access', 'Some neighbourhoods may be far from frequent route', 'Receive feedback feeder routes and stop spacing.']}]`
- **Pictures / Charts (3):** `[{'picture_index': 1, 'page_no': 1, 'bbox': {'l': 97.66240312500001, 't': 297.621198828125, 'r': 499.93849218750006, 'b': 328.86320312500004, 'coord_origin': 'TOPLEFT'}, 'num_annotations': 0, 'num_captions': 0, 'is_chart': False, 'chart_type': 'flow_chart', 'title': '', 'x_axis_label': '', 'y_axis_label': '', 'legends': [], 'categories': ['Residential areas', 'Feeder bus', 'Metro station', 'Workplace / destination'], 'chart_table_rows': 4, 'chart_table_cols': 3}, {'picture_index': 2, 'page_no': 1, 'bbox': {'l': 101.15034609375, 't': 466.98574843750004, 'r': 492.96260625, 'b': 633.0616660156251, 'coord_origin': 'TOPLEFT'}, 'num_annotations': 0, 'num_captions': 0, 'is_chart': True, 'chart_type': 'bar_chart', 'title': 'Monthly Public Transport Ridership', 'x_axis_label': 'Month', 'y_axis_label': 'Ridership (thousand passengers)', 'legends': ['Series 1'], 'categories': ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun'], 'chart_table_rows': 7, 'chart_table_cols': 2}, {'picture_index': 3, 'page_no': 3, 'bbox': {'l': 196.48745390625, 't': 138.1225453125, 'r': 435.99287109375, 'b': 304.198462890625, 'coord_origin': 'TOPLEFT'}, 'num_annotations': 0, 'num_captions': 1, 'is_chart': True, 'chart_type': 'pie_chart', 'title': 'Estimated Mode Share', 'x_axis_label': '', 'y_axis_label': '', 'legends': ['Bus', 'Walking/Cycling', 'Private vehicle', 'Metro'], 'categories': ['Bus', 'Walking/Cycling', 'Private vehicle', 'Metro'], 'chart_table_rows': 5, 'chart_table_cols': 3}]`

### `sample1_charts_tables` (native)
- **Input PDF:** `P:\Granite Docling v2\data\input\native\sample1_charts_tables.pdf`
- **Raw DocLang:** `P:\Granite Docling v2\data\output\native\sample1_charts_tables\raw_doclang\combined_raw_doclang.txt`
- **Markdown:** `P:\Granite Docling v2\data\output\native\sample1_charts_tables\markdown\sample1_charts_tables.md`
- **JSON:** `P:\Granite Docling v2\data\output\native\sample1_charts_tables\json\sample1_charts_tables.json`
- **Headings (3):** ['5.3 Benchmarking Methodology', '5.4 Results', '8 Future Work and Contributions']
- **Tables (1):** `[{'table_index': 1, 'num_rows': 5, 'num_cols': 5, 'num_cells': 25, 'sample_cells': ['Asset', 'Version', 'OCR', 'Layout', 'Tables', 'Docling']}]`
- **Pictures / Charts (5):** `[{'picture_index': 1, 'page_no': 1, 'bbox': {'l': 71.71875, 't': 176.34375, 'r': 279.703125, 'b': 464.0625, 'coord_origin': 'TOPLEFT'}, 'num_annotations': 0, 'num_captions': 1, 'is_chart': True, 'chart_type': 'pie_chart', 'title': 'Dataset categories and sample counts for documents and pages.', 'x_axis_label': '', 'y_axis_label': '', 'legends': ['Annual Reports', 'Patents', 'CCPdf (misc)', 'Science', 'Law and Regulations', 'Spec sheets', 'Manuals'], 'categories': ['Annual Reports', 'Patents', 'CCPdf (misc)', 'Science', 'Law and Regulations', 'Spec sheets', 'Manuals'], 'chart_table_rows': 15, 'chart_table_cols': 4}, {'picture_index': 2, 'page_no': 1, 'bbox': {'l': 356.203125, 't': 283.078125, 'r': 521.15625, 'b': 448.59375, 'coord_origin': 'TOPLEFT'}, 'num_annotations': 0, 'num_captions': 1, 'is_chart': True, 'chart_type': 'scatter_chart', 'title': 'Distribution of conversion times for all documents, ordered by number of pages in a document, on all system configurations', 'x_axis_label': 'Number of pages', 'y_axis_label': 'sec', 'legends': ['x86 CPU', 'M3 Max', 'L4 GPU'], 'categories': [], 'chart_table_rows': 4, 'chart_table_cols': 6}, {'picture_index': 3, 'page_no': 2, 'bbox': {'l': 105.1875, 't': 54.140625, 'r': 506.8125, 'b': 252.140625, 'coord_origin': 'TOPLEFT'}, 'num_annotations': 0, 'num_captions': 1, 'is_chart': True, 'chart_type': 'box_plot + bar_chart', 'title': 'Contributions of PDF backend and AI models to the conversion time of a page (in seconds per page)', 'x_axis_label': '', 'y_axis_label': 'sec/page', 'legends': ['x86 CPU', 'M3 Max', 'L4 GPU'], 'categories': ['Pdf Parse', 'OCR', 'Layout', 'Table Structure', 'Page Total'], 'chart_table_rows': 11, 'chart_table_cols': 5}, {'picture_index': 4, 'page_no': 2, 'bbox': {'l': 78.890625, 't': 329.484375, 'r': 267.75, 'b': 518.203125, 'coord_origin': 'TOPLEFT'}, 'num_annotations': 0, 'num_captions': 1, 'is_chart': True, 'chart_type': 'bar_chart', 'title': 'Conversion time in seconds per page on our dataset in three scenarios, across all assets and system configurations', 'x_axis_label': '', 'y_axis_label': 'sec/page', 'legends': ['x86 CPU', 'M3 Max', 'L4 GPU'], 'categories': ['Docling', 'Marker', 'Mineru', 'Unstructured'], 'chart_table_rows': 5, 'chart_table_cols': 4}, {'picture_index': 5, 'page_no': 2, 'bbox': {'l': 322.734375, 't': 332.578125, 'r': 553.4296875, 'b': 430.03125, 'coord_origin': 'TOPLEFT'}, 'num_annotations': 0, 'num_captions': 1, 'is_chart': False, 'chart_type': 'network_diagram', 'title': 'Ecosystem of Docling integrations', 'x_axis_label': '', 'y_axis_label': '', 'legends': [], 'categories': ['Docling', 'InstructLab', 'LlamaIndex', 'LangChain', 'Bee Agent Framework', 'spaCy', 'DataPrepKit'], 'chart_table_rows': 7, 'chart_table_cols': 3}]`

### `sample2_arch_layout` (native)
- **Input PDF:** `P:\Granite Docling v2\data\input\native\sample2_arch_layout.pdf`
- **Raw DocLang:** `P:\Granite Docling v2\data\output\native\sample2_arch_layout\raw_doclang\combined_raw_doclang.txt`
- **Markdown:** `P:\Granite Docling v2\data\output\native\sample2_arch_layout\markdown\sample2_arch_layout.md`
- **JSON:** `P:\Granite Docling v2\data\output\native\sample2_arch_layout\json\sample2_arch_layout.json`
- **Headings (2):** ['3 Design and Architecture', '3.1 Docling Document']
- **Tables (0):** `[]`
- **Pictures / Charts (1):** `[{'picture_index': 1, 'page_no': 1, 'bbox': {'l': 93.234375, 't': 55.6875, 'r': 513.984375, 'b': 252.140625, 'coord_origin': 'TOPLEFT'}, 'num_annotations': 0, 'num_captions': 1, 'is_chart': False, 'chart_type': 'flow_chart', 'title': "Figure 1: Sketch of Docling's pipelines and usage model", 'x_axis_label': '', 'y_axis_label': '', 'legends': [], 'categories': ['PDF', 'images', 'PDF Pipeline', 'Parse PDF pages', 'OCR', 'Layout Analysis', 'Table Structure', 'Assemble Document', 'md, html, AsciiDoc, docx, pptx, xlsx', 'Simple Pipeline', 'Parse Markup Format', 'Assemble Document', 'Docling Document', 'Export JSON, Markdown, HTML, Figures, ...', 'Chunking for RAG'], 'chart_table_rows': 7, 'chart_table_cols': 3}]`

### `sample1_charts_tables_scanned` (scanned)
- **Input PDF:** `P:\Granite Docling v2\data\input\scanned\sample1_charts_tables_scanned.pdf`
- **Raw DocLang:** `P:\Granite Docling v2\data\output\scanned\sample1_charts_tables_scanned\raw_doclang\combined_raw_doclang.txt`
- **Markdown:** `P:\Granite Docling v2\data\output\scanned\sample1_charts_tables_scanned\markdown\sample1_charts_tables_scanned.md`
- **JSON:** `P:\Granite Docling v2\data\output\scanned\sample1_charts_tables_scanned\json\sample1_charts_tables_scanned.json`
- **Headings (3):** ['5.3 Benchmarking Methodology', '5.4 Results', '8 Future Work and Contributions']
- **Tables (1):** `[{'table_index': 1, 'num_rows': 5, 'num_cols': 5, 'num_cells': 25, 'sample_cells': ['Asset', 'Version', 'OCR', 'Layout', 'Tables', 'Docling']}]`
- **Pictures / Charts (5):** `[{'picture_index': 1, 'page_no': 1, 'bbox': {'l': 69.328125, 't': 177.890625, 'r': 277.3125, 'b': 465.609375, 'coord_origin': 'TOPLEFT'}, 'num_annotations': 0, 'num_captions': 0, 'is_chart': True, 'chart_type': 'pie_chart', 'title': 'Documents per Category', 'x_axis_label': '', 'y_axis_label': '', 'legends': ['Annual Reports', 'Patents', 'CCPdf (misc)', 'Science', 'Law and Regulations', 'Spec sheets', 'Manuals'], 'categories': ['Annual Reports', 'Patents', 'CCPdf (misc)', 'Science', 'Law and Regulations', 'Spec sheets', 'Manuals'], 'chart_table_rows': 15, 'chart_table_cols': 4}, {'picture_index': 2, 'page_no': 1, 'bbox': {'l': 356.203125, 't': 281.53125, 'r': 521.15625, 'b': 447.046875, 'coord_origin': 'TOPLEFT'}, 'num_annotations': 0, 'num_captions': 1, 'is_chart': True, 'chart_type': 'scatter_chart', 'title': 'Distribution of conversion times for all documents, ordered by number of pages in a document, on all system configurations', 'x_axis_label': 'Number of pages', 'y_axis_label': 'sec', 'legends': ['x86 CPU', 'M3 Max', 'L4 GPU'], 'categories': [], 'chart_table_rows': 4, 'chart_table_cols': 6}, {'picture_index': 3, 'page_no': 2, 'bbox': {'l': 106.3828125, 't': 52.59375, 'r': 509.203125, 'b': 252.140625, 'coord_origin': 'TOPLEFT'}, 'num_annotations': 0, 'num_captions': 1, 'is_chart': True, 'chart_type': 'box_plot + bar_chart', 'title': 'Contributions of PDF backend and AI models to the conversion time of a page (in seconds per page)', 'x_axis_label': '', 'y_axis_label': 'sec/page', 'legends': ['x86 CPU', 'M3 Max', 'L4 GPU'], 'categories': ['Pdf Parse', 'OCR', 'Layout', 'Table Structure', 'Page Total'], 'chart_table_rows': 11, 'chart_table_cols': 5}, {'picture_index': 4, 'page_no': 2, 'bbox': {'l': 78.890625, 't': 327.9375, 'r': 267.75, 'b': 516.65625, 'coord_origin': 'TOPLEFT'}, 'num_annotations': 0, 'num_captions': 1, 'is_chart': True, 'chart_type': 'bar_chart', 'title': 'Conversion time in seconds per page on our dataset in three scenarios, across all assets and system configurations', 'x_axis_label': '', 'y_axis_label': 'sec/page', 'legends': ['x86 CPU', 'M3 Max', 'L4 GPU'], 'categories': ['Docling', 'Marker', 'Mineru', 'Unstructured'], 'chart_table_rows': 5, 'chart_table_cols': 4}, {'picture_index': 5, 'page_no': 2, 'bbox': {'l': 322.734375, 't': 331.03125, 'r': 553.4296875, 'b': 431.578125, 'coord_origin': 'TOPLEFT'}, 'num_annotations': 0, 'num_captions': 1, 'is_chart': False, 'chart_type': 'network_diagram', 'title': 'Ecosystem of Docling integrations', 'x_axis_label': '', 'y_axis_label': '', 'legends': [], 'categories': ['Docling', 'InstructLab', 'LlamaIndex', 'LangChain', 'Bee Agent Framework', 'spaCy', 'DataPrepKit'], 'chart_table_rows': 7, 'chart_table_cols': 3}]`

### `sample2_arch_layout_scanned` (scanned)
- **Input PDF:** `P:\Granite Docling v2\data\input\scanned\sample2_arch_layout_scanned.pdf`
- **Raw DocLang:** `P:\Granite Docling v2\data\output\scanned\sample2_arch_layout_scanned\raw_doclang\combined_raw_doclang.txt`
- **Markdown:** `P:\Granite Docling v2\data\output\scanned\sample2_arch_layout_scanned\markdown\sample2_arch_layout_scanned.md`
- **JSON:** `P:\Granite Docling v2\data\output\scanned\sample2_arch_layout_scanned\json\sample2_arch_layout_scanned.json`
- **Headings (2):** ['3 Design and Architecture', '3.1 Docling Document']
- **Tables (0):** `[]`
- **Pictures / Charts (1):** `[{'picture_index': 1, 'page_no': 1, 'bbox': {'l': 89.6484375, 't': 52.59375, 'r': 512.7890625, 'b': 252.140625, 'coord_origin': 'TOPLEFT'}, 'num_annotations': 0, 'num_captions': 0, 'is_chart': False, 'chart_type': 'flow_chart', 'title': 'Docling Document Processing Pipeline', 'x_axis_label': '', 'y_axis_label': '', 'legends': [], 'categories': ['PDF / images', 'PDF Pipeline (Parse PDF pages -> OCR -> Layout Analysis -> Table Structure -> Assemble Document)', 'Input formats (md, html, AsciiDoc, docx, pptx, xlsx)', 'Simple Pipeline (Parse Markup Format -> Assemble Document)', 'Docling Document', 'Export JSON, Markdown, HTML, Figures, ...', 'Chunking for RAG'], 'chart_table_rows': 7, 'chart_table_cols': 3}]`

### `sample_scanned_report` (scanned)
- **Input PDF:** `P:\Granite Docling v2\data\input\scanned\sample_scanned_report.pdf`
- **Raw DocLang:** `P:\Granite Docling v2\data\output\scanned\sample_scanned_report\raw_doclang\combined_raw_doclang.txt`
- **Markdown:** `P:\Granite Docling v2\data\output\scanned\sample_scanned_report\markdown\sample_scanned_report.md`
- **JSON:** `P:\Granite Docling v2\data\output\scanned\sample_scanned_report\json\sample_scanned_report.json`
- **Headings (9):** ['Road Network Assessment', '1. Executive Summary', '2. Site Photograph', 'Survey Observations', '3. Road Segment Inventory', 'Notes', 'Connectivity and Performance', '4. Road Condition Distribution', '5. Simplified Network Sketch']
- **Tables (1):** `[{'table_index': 1, 'num_rows': 6, 'num_cols': 4, 'num_cells': 24, 'sample_cells': ['Segment ID', 'Road Class', 'Width (m)', 'Condition', 'RD-001', 'Arterial']}]`
- **Pictures / Charts (3):** `[{'picture_index': 1, 'page_no': 1, 'bbox': {'l': 54.64443984375001, 't': 363.393839453125, 'r': 570.8599992187501, 'b': 748.163787109375, 'coord_origin': 'TOPLEFT'}, 'num_annotations': 0, 'num_captions': 1, 'is_chart': False, 'chart_type': 'illustration', 'title': 'Typical two-lane access road (illustrative)', 'x_axis_label': '', 'y_axis_label': '', 'legends': [], 'categories': [], 'chart_table_rows': None, 'chart_table_cols': None}, {'picture_index': 2, 'page_no': 3, 'bbox': {'l': 88.36122187500001, 't': 184.16339375, 'r': 594.1129523437501, 'b': 486.717540625, 'coord_origin': 'TOPLEFT'}, 'num_annotations': 0, 'num_captions': 1, 'is_chart': True, 'chart_type': 'bar_chart', 'title': 'Count of surveyed segments by condition', 'x_axis_label': '', 'y_axis_label': '', 'legends': ['Value'], 'categories': ['Good', 'Fair', 'Poor', 'Very poor'], 'chart_table_rows': 5, 'chart_table_cols': 2}, {'picture_index': 3, 'page_no': 3, 'bbox': {'l': 54.64443984375001, 't': 613.3298738281251, 'r': 584.81177109375, 'b': 777.761475390625, 'coord_origin': 'TOPLEFT'}, 'num_annotations': 0, 'num_captions': 1, 'is_chart': False, 'chart_type': 'network_diagram', 'title': 'Technical Review Report | Page 3', 'x_axis_label': '', 'y_axis_label': '', 'legends': [], 'categories': ['J1', 'J2', 'J3', 'J4', 'J5', 'J6', 'J7'], 'chart_table_rows': 10, 'chart_table_cols': 3}]`

## 6. Processing Observations & Limitations

- Execution ran on CPU-only hardware (no NVIDIA CUDA GPU; torch 2.15.0+cpu with bfloat16).
- Granite-Docling V2 500M processes rendered page images directly via Docling VlmPipeline (images_scale=2.0), so both native and scanned PDFs pass through vision-language decoding into DocLang.
- Structured graph/chart details (chart_type, title, axis labels, legends, categories, numerical values) are extracted identically from cropped native and scanned chart images via ChartDetailEnrichmentModel (RapidOCR PyTorch + OpenCV geometry) and stored in DoclingDocument meta (tabular_chart, description, graph__details).
- Raw per-page DocLang XML outputs and assembled DocLang XML outputs (with chart tabular OTSL and graph__details) all pass doclang XSD 0.10 validation.
