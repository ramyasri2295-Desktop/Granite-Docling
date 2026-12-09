Table 1: Versions and configuration options considered for each tested asset. * denotes the default setting.

| Asset        | Version   | OCR      | Layout                      | Tables              |
|--------------|-----------|----------|-----------------------------|---------------------|
| Docling      | 2.5.2     | EasyOCR* | default                     | TableFormer (fast)* |
| Marker       | 0.3.10    | Surya*   | default                     | default             |
| MinerU       | 0.9.3     | auto*    | doclayout_yolo              | rapid_table*        |
| Unstructured | 0.16.5    |          | hi_res with table structure |                     |

![Image](file:///P:/Granite%20Docling%20v2/data/output/scanned/sample1_charts_tables_scanned/images/image_000000_52e2a5063f6189cd548743eb72059daed0b5ba9ba4317d3363b187757fa4fb84.png)

Chart Type: pie_chart | Title: Documents per Category | Legends: Annual Reports, Patents, CCPdf (misc), Science, Law and Regulations, Spec sheets, Manuals | Categories: Annual Reports, Patents, CCPdf (misc), Science, Law and Regulations, Spec sheets, Manuals | Confidence: 0.941

Pie chart

| Panel                  | Category            | Value   | Percentage (%)   |
|------------------------|---------------------|---------|------------------|
| Documents per Category | Annual Reports      | 20      | 22.1%            |
| Documents per Category | Patents             | 5       | 6.1%             |
| Documents per Category | CCPdf (misc)        | 39      | 44.4%            |
| Documents per Category | Science             | N/A     | 9.8%             |
| Documents per Category | Law and Regulations | 4       | 4.3%             |
| Documents per Category | Spec sheets         | 4       | 4.6%             |
| Documents per Category | Manuals             | 8       | 8.6%             |
| Pages per Category     | Annual Reports      | 1554    | 38.8%            |
| Pages per Category     | Patents             | 151     | 3.7%             |
| Pages per Category     | CCPdf (misc)        | 1090    | 27.6%            |
| Pages per Category     | Science             | N/A     | 2.7%             |
| Pages per Category     | Law and Regulations | 68      | 1.4%             |
| Pages per Category     | Spec sheets         | N/A     | 0.7%             |
| Pages per Category     | Manuals             | 989     | 25.2%            |

{'is_chart': True, 'is_diagram': False, 'is_general_image': False, 'chart_type': 'pie_chart', 'title': 'Documents per Category', 'description': 'Two pie charts showing Documents per Category and Pages per Category with a shared legend for categories.', 'x_axis_label': '', 'y_axis_label': '', 'legends': ['Annual Reports', 'Patents', 'CCPdf (misc)', 'Science', 'Law and Regulations', 'Spec sheets', 'Manuals'], 'categories': ['Annual Reports', 'Patents', 'CCPdf (misc)', 'Science', 'Law and Regulations', 'Spec sheets', 'Manuals'], 'confidence': '0.941', 'extraction_sources': ['rapidocr', 'opencv', 'gemini_vlm'], 'panels': [{'chart_type': 'pie_chart', 'title': 'Documents per Category', 'x_axis_label': '', 'y_axis_label': '', 'legends': ['Annual Reports', 'Patents', 'CCPdf (misc)', 'Science', 'Law and Regulations', 'Spec sheets', 'Manuals'], 'categories': ['Annual Reports', 'Patents', 'CCPdf (misc)', 'Science', 'Law and Regulations', 'Spec sheets', 'Manuals'], 'data_series': [{'series_name': 'slices', 'points': [{'point_label': 'Annual Reports', 'point_value': '20.0', 'percentage': '22.1', 'share_pct_est': '22.1'}, {'point_label': 'Patents', 'point_value': '5.0', 'percentage': '6.1', 'share_pct_est': '6.1'}, {'point_label': 'CCPdf (misc)', 'point_value': '39.0', 'percentage': '44.4', 'share_pct_est': '44.4'}, {'point_label': 'Science', 'point_value': '9.8', 'percentage': '9.8', 'share_pct_est': '9.8'}, {'point_label': 'Law and Regulations', 'point_value': '4.0', 'percentage': '4.3', 'share_pct_est': '4.3'}, {'point_label': 'Spec sheets', 'point_value': '4.0', 'percentage': '4.6', 'share_pct_est': '4.6'}, {'point_label': 'Manuals', 'point_value': '8.0', 'percentage': '8.6', 'share_pct_est': '8.6'}]}]}, {'chart_type': 'pie_chart', 'title': 'Pages per Category', 'x_axis_label': '', 'y_axis_label': '', 'legends': ['Annual Reports', 'Patents', 'CCPdf (misc)', 'Science', 'Law and Regulations', 'Spec sheets', 'Manuals'], 'categories': ['Annual Reports', 'Patents', 'CCPdf (misc)', 'Science', 'Law and Regulations', 'Spec sheets', 'Manuals'], 'data_series': [{'series_name': 'slices', 'points': [{'point_label': 'Annual Reports', 'point_value': '1554.0', 'percentage': '38.8', 'share_pct_est': '38.8'}, {'point_label': 'Patents', 'point_value': '151.0', 'percentage': '3.7', 'share_pct_est': '3.7'}, {'point_label': 'CCPdf (misc)', 'point_value': '1090.0', 'percentage': '27.6', 'share_pct_est': '27.6'}, {'point_label': 'Science', 'point_value': '2.7', 'percentage': '2.7', 'share_pct_est': '2.7'}, {'point_label': 'Law and Regulations', 'point_value': '68.0', 'percentage': '1.4', 'share_pct_est': '1.4'}, {'point_label': 'Spec sheets', 'point_value': '0.7', 'percentage': '0.7', 'share_pct_est': '0.7'}, {'point_label': 'Manuals', 'point_value': '989.0', 'percentage': '25.2', 'share_pct_est': '25.2'}]}]}], 'extracted_text': ['Documents per Category', 'Annual Reports', 'CCPdf (misc)', 'Pages per Category', 'Patents', 'Science', 'Spec sheets', 'Law and Regulations', 'Categories', 'Manuals', '4', '5', '8', '20', '39', '151', '989', '68', '1554', '1090']}

Figure 2: Dataset categories and sample counts for documents and pages.

## 5.3 Benchmarking Methodology

We implemented several measures to enable a fair and reproducible benchmark across all tested assets. Specifically, the experimental setup accounts for the following factors:

- All assets are installed in the latest available versions, in a clean Python environment, and configured to use the state-of-the-art processing options and models, where applicable. We selectively disabled non-essential functionalities to achieve a compatible feature-set across all compared libraries.
- When running experiments on CPU, we inform all assets of the desired CPU thread budget of 8 threads, via the OMP\_NUM\_THREADS environment variable and any accepted configuration options. The L4 GPU on our AWS EC2 VM is hidden.
- When running experiments on the L4 GPU, we enable CUDA acceleration in all accepted configuration options, ensure the GPU is visible and all required runtimes for AI inference are installed with CUDA support.

Table 1 provides an overview of the versions and configuration options we considered for each asset.

## 5.4 Results

Figure 3: Distribution of conversion times for all documents, ordered by number of pages in a document, on all system configurations. Every dot represents one document. Log/log scale is used to even the spacing, since both number of pages and conversion times have long-tail distributions.

![Image](file:///P:/Granite%20Docling%20v2/data/output/scanned/sample1_charts_tables_scanned/images/image_000001_a076da5b01fa0f71f1b494e8f9364d2b6754db0f270852c2d236f7dfdd4f9b57.png)

Chart Type: scatter_chart | Title: Distribution of conversion times for all documents, ordered by number of pages in a document, on all system configurations | X-Axis: Number of pages | Y-Axis: sec | Legends: x86 CPU, M3 Max, L4 GPU | Confidence: 0.929

Scatter chart

| Series   |   Points Detected | Number of pages Range   |   sec Min |   sec Median |   sec Max |
|----------|-------------------|-------------------------|-----------|--------------|-----------|
| x86 CPU  |                38 | 0.98–664.3              |       1.5 |        46.32 |    1400.2 |
| M3 Max   |                41 | 0.98–664.8              |      0.67 |        22.91 |     613.1 |
| L4 GPU   |                50 | 0.99–668.5              |      0.23 |         9.64 |     251.5 |

{'is_chart': True, 'is_diagram': False, 'is_general_image': False, 'chart_type': 'scatter_chart', 'title': 'Distribution of conversion times for all documents, ordered by number of pages in a document, on all system configurations', 'description': 'Scatter plot showing the distribution of conversion times in seconds versus the number of pages across three system configurations: x86 CPU, M3 Max, and L4 GPU.', 'x_axis_label': 'Number of pages', 'y_axis_label': 'sec', 'legends': ['x86 CPU', 'M3 Max', 'L4 GPU'], 'categories': [], 'confidence': '0.929', 'extraction_sources': ['rapidocr', 'opencv', 'gemini_vlm'], 'panels': [{'chart_type': 'scatter_chart', 'title': 'Distribution of conversion times for all documents, ordered by number of pages in a document, on all system configurations', 'x_axis_label': 'Number of pages', 'y_axis_label': 'sec', 'legends': ['x86 CPU', 'M3 Max', 'L4 GPU'], 'categories': [], 'data_series': [{'series_name': 'x86 CPU', 'points': [{'point_label': 'summary', 'point_count': '38', 'x_min': '0.982', 'x_max': '664.303', 'y_min': '1.503', 'y_median': '46.323', 'y_max': '1400.152'}]}, {'series_name': 'M3 Max', 'points': [{'point_label': 'summary', 'point_count': '41', 'x_min': '0.985', 'x_max': '664.829', 'y_min': '0.669', 'y_median': '22.91', 'y_max': '613.098'}]}, {'series_name': 'L4 GPU', 'points': [{'point_label': 'summary', 'point_count': '50', 'x_min': '0.988', 'x_max': '668.474', 'y_min': '0.226', 'y_median': '9.642', 'y_max': '251.53'}]}]}], 'extracted_text': ['103', 'x86 CPU', 'M3 Max', 'L4 GPU', '102', 'sec', '10^1', '100', '101', 'Number of pages'], 'notes': ['Log/log scale is used for both axes.']}

Runtime Characteristics To analyze Docling's runtime characteristics, we begin by exploring the relationship between document length (in pages) and conversion time. As shown in Figure 3, this relationship is not strictly linear, as documents differ in their frequency of tables and bitmap elements (i.e., scanned content). This requires OCR or table structure recognition models to engage dynamically when layout analysis has detected such elements.

By breaking down the runtimes to a page level, we receive a more intuitive measure for the conversion speed (see also Figure 4). Processing a page in our benchmark dataset requires between 0.6 sec (5th percentile) and 16.3 sec (95th percentile), with a median of 0.79 sec on the x86 CPU. On the M3 Max SoC, it achieves 0.26/0.32/6.48 seconds per page (.05/median/.95), and on the Nvidia L4 GPU it achieves 57/114/2081 milliseconds per page (.05/median/.95). The

Figure 4: Contributions of PDF backend and AI models to the conversion time of a page (in seconds per page). Lower is better. Left: Ranges of time contributions for each model to pages it was applied on (i.e., OCR was applied only on pages with bitmaps, table structure was applied only on pages with tables). Right: Average time contribution to a page in the benchmark dataset (factoring in zero-time contribution for OCR and table structure models on pages without bitmaps or tables).

![Image](file:///P:/Granite%20Docling%20v2/data/output/scanned/sample1_charts_tables_scanned/images/image_000002_12ea77b8075ce772bf86ff8cc5da736f47b05e1c0c8f377ba6e2a2ff23fd0adc.png)

Chart Type: box_plot + bar_chart | Title: Contributions of PDF backend and AI models to the conversion time of a page (in seconds per page) | Y-Axis: sec/page | Legends: x86 CPU, M3 Max, L4 GPU | Categories: Pdf Parse, OCR, Layout, Table Structure, Page Total | Confidence: 0.937

Bar chart

| Panel                                                                                                       | Category        | x86 CPU      | M3 Max        | L4 GPU       |
|-------------------------------------------------------------------------------------------------------------|-----------------|--------------|---------------|--------------|
| Contributions of PDF backend and AI models to the conversion time of a page (in seconds per page) (Panel 1) | Pdf Parse       | 0.0299–0.038 | 0.0171–0.0223 | 0.0291–0.037 |
| Contributions of PDF backend and AI models to the conversion time of a page (in seconds per page) (Panel 1) | OCR             | 8.2–12.89    | 2.98–4.69     | 0.75–1.18    |
| Contributions of PDF backend and AI models to the conversion time of a page (in seconds per page) (Panel 1) | Layout          | 0.52–0.6     | N/A           | N/A          |
| Contributions of PDF backend and AI models to the conversion time of a page (in seconds per page) (Panel 1) | Table Structure | 0.77–1.18    | 0.32–0.5      | 0.19–0.27    |
| Contributions of PDF backend and AI models to the conversion time of a page (in seconds per page) (Panel 1) | Page Total      | 0.66–0.71    | 0.31–0.9      | 0.0683–0.1   |
| Contributions of PDF backend and AI models to the conversion time of a page (in seconds per page) (Panel 2) | Pdf Parse       | 0.077        | 0.035         | 0.077        |
| Contributions of PDF backend and AI models to the conversion time of a page (in seconds per page) (Panel 2) | OCR             | 1.88         | 0.71          | 0.23         |
| Contributions of PDF backend and AI models to the conversion time of a page (in seconds per page) (Panel 2) | Layout          | 0.62         | 0.26          | 0.035        |
| Contributions of PDF backend and AI models to the conversion time of a page (in seconds per page) (Panel 2) | Table Structure | 0.48         | 0.18          | 0.088        |
| Contributions of PDF backend and AI models to the conversion time of a page (in seconds per page) (Panel 2) | Page Total      | 3.08         | 1.22          | 0.45         |

{'is_chart': True, 'is_diagram': False, 'is_general_image': False, 'chart_type': 'box_plot + bar_chart', 'title': 'Contributions of PDF backend and AI models to the conversion time of a page (in seconds per page)', 'description': 'Two-panel chart showing conversion time contributions (sec/page). Left: Box plot showing ranges of time contributions for each model. Right: Bar chart showing average time contribution to a page in the benchmark dataset.', 'x_axis_label': '', 'y_axis_label': 'sec/page', 'legends': ['x86 CPU', 'M3 Max', 'L4 GPU'], 'categories': ['Pdf Parse', 'OCR', 'Layout', 'Table Structure', 'Page Total'], 'confidence': '0.937', 'extraction_sources': ['rapidocr', 'opencv', 'gemini_vlm'], 'panels': [{'chart_type': 'box_plot', 'title': 'Contributions of PDF backend and AI models to the conversion time of a page (in seconds per page) (Panel 1)', 'x_axis_label': '', 'y_axis_label': 'sec/page', 'legends': ['x86 CPU', 'M3 Max', 'L4 GPU'], 'categories': ['Pdf Parse', 'OCR', 'Layout', 'Table Structure', 'Page Total'], 'data_series': [{'series_name': 'x86 CPU', 'points': [{'point_label': 'OCR', 'q1': '8.2019', 'median_est': '10.2831', 'q3': '12.8924'}, {'point_label': 'Page Total', 'q1': '0.6551', 'median_est': '0.6817', 'q3': '0.7095'}, {'point_label': 'Table Structure', 'q1': '0.7684', 'median_est': '0.9507', 'q3': '1.1762'}, {'point_label': 'Layout', 'q1': '0.5156', 'median_est': '0.5584', 'q3': '0.6048'}, {'point_label': 'Pdf Parse', 'q1': '0.0299', 'median_est': '0.0337', 'q3': '0.038'}]}, {'series_name': 'M3 Max', 'points': [{'point_label': 'OCR', 'q1': '2.9845', 'median_est': '3.7417', 'q3': '4.6912'}, {'point_label': 'Page Total', 'q1': '0.311', 'median_est': '0.5295', 'q3': '0.9014'}, {'point_label': 'Table Structure', 'q1': '0.3194', 'median_est': '0.4004', 'q3': '0.5021'}, {'point_label': 'Pdf Parse', 'q1': '0.0171', 'median_est': '0.0196', 'q3': '0.0223'}]}, {'series_name': 'L4 GPU', 'points': [{'point_label': 'OCR', 'q1': '0.7483', 'median_est': '0.9381', 'q3': '1.1762'}, {'point_label': 'Table Structure', 'q1': '0.1876', 'median_est': '0.226', 'q3': '0.2723'}, {'point_label': 'Page Total', 'q1': '0.0683', 'median_est': '0.0833', 'q3': '0.1017'}, {'point_label': 'Pdf Parse', 'q1': '0.0291', 'median_est': '0.0328', 'q3': '0.037'}]}]}, {'chart_type': 'bar_chart', 'title': 'Contributions of PDF backend and AI models to the conversion time of a page (in seconds per page) (Panel 2)', 'x_axis_label': '', 'y_axis_label': 'sec/page', 'legends': ['x86 CPU', 'M3 Max', 'L4 GPU'], 'categories': ['Pdf Parse', 'OCR', 'Layout', 'Table Structure', 'Page Total'], 'data_series': [{'series_name': 'x86 CPU', 'points': [{'point_label': 'Page Total', 'point_value': '3.077', 'percentage': '50.2'}, {'point_label': 'OCR', 'point_value': '1.879', 'percentage': '30.6'}, {'point_label': 'Layout', 'point_value': '0.618', 'percentage': '10.1'}, {'point_label': 'Table Structure', 'point_value': '0.48', 'percentage': '7.8'}, {'point_label': 'Pdf Parse', 'point_value': '0.077', 'percentage': '1.3'}]}, {'series_name': 'M3 Max', 'points': [{'point_label': 'Page Total', 'point_value': '1.222', 'percentage': '50.7'}, {'point_label': 'OCR', 'point_value': '0.713', 'percentage': '29.6'}, {'point_label': 'Layout', 'point_value': '0.257', 'percentage': '10.7'}, {'point_label': 'Table Structure', 'point_value': '0.183', 'percentage': '7.6'}, {'point_label': 'Pdf Parse', 'point_value': '0.035', 'percentage': '1.5'}]}, {'series_name': 'L4 GPU', 'points': [{'point_label': 'Page Total', 'point_value': '0.448', 'percentage': '51.3'}, {'point_label': 'OCR', 'point_value': '0.225', 'percentage': '25.8'}, {'point_label': 'Table Structure', 'point_value': '0.088', 'percentage': '10.1'}, {'point_label': 'Pdf Parse', 'point_value': '0.077', 'percentage': '8.8'}, {'point_label': 'Layout', 'point_value': '0.035', 'percentage': '4.0'}]}]}], 'extracted_text': ['3.0', '10^1', 'x86 CPU', 'M3 Max', '2.5', 'L4 GPU', 'sec/page', '100', '2.0', '白', '1.5', '10-1', '1.0', 'I', '0.5', '10⁻2', '0.0', 'OCR', 'Pdf Parse', 'Layout', 'Page Total', 'Table Structure'], 'notes': ['Left panel is a box plot on logarithmic scale, right panel is a bar chart on linear scale.']}

Figure 5: Conversion time in seconds per page on our dataset in three scenarios, across all assets and system configurations. Lower bars are better. The configuration includes OCR and table structure recognition (fast table option on Dolcing and MinerU, hi res in unstructured, as shown in table 1).

![Image](file:///P:/Granite%20Docling%20v2/data/output/scanned/sample1_charts_tables_scanned/images/image_000003_03c7e2a7e1fadf4bf2575908ac969af86b1c6a2a6fe8664e6ca05ef7cc9c36a5.png)

Chart Type: bar_chart | Title: Conversion time in seconds per page on our dataset in three scenarios, across all assets and system configurations | Y-Axis: sec/page | Legends: x86 CPU, M3 Max, L4 GPU | Categories: Docling, Marker, Mineru, Unstructured | Confidence: 0.943

Bar chart

| Category     |   x86 CPU | M3 Max   |   L4 GPU |
|--------------|-----------|----------|----------|
| Docling      |      3.09 | 1.25     |     0.39 |
| Marker       |      16.3 | 4.12     |     0.79 |
| Mineru       |       3.2 | N/A      |      0.1 |
| Unstructured |      4.06 | 2.57     |     3.95 |

{'is_chart': True, 'is_diagram': False, 'is_general_image': False, 'chart_type': 'bar_chart', 'title': 'Conversion time in seconds per page on our dataset in three scenarios, across all assets and system configurations', 'description': 'A bar chart comparing conversion time in seconds per page across different tools (Docling, Marker, Mineru, Unstructured) for three hardware configurations (x86 CPU, M3 Max, L4 GPU).', 'x_axis_label': '', 'y_axis_label': 'sec/page', 'legends': ['x86 CPU', 'M3 Max', 'L4 GPU'], 'categories': ['Docling', 'Marker', 'Mineru', 'Unstructured'], 'confidence': '0.943', 'extraction_sources': ['rapidocr', 'opencv', 'gemini_vlm'], 'panels': [{'chart_type': 'bar_chart', 'title': 'Conversion time in seconds per page on our dataset in three scenarios, across all assets and system configurations', 'x_axis_label': '', 'y_axis_label': 'sec/page', 'legends': ['x86 CPU', 'M3 Max', 'L4 GPU'], 'categories': ['Docling', 'Marker', 'Mineru', 'Unstructured'], 'data_series': [{'series_name': 'x86 CPU', 'points': [{'point_label': 'Marker', 'point_value': '16.303', 'percentage': '61.2'}, {'point_label': 'Unstructured', 'point_value': '4.064', 'percentage': '15.2'}, {'point_label': 'Mineru', 'point_value': '3.202', 'percentage': '12.0'}, {'point_label': 'Docling', 'point_value': '3.087', 'percentage': '11.6'}]}, {'series_name': 'M3 Max', 'points': [{'point_label': 'Marker', 'point_value': '4.122', 'percentage': '51.9'}, {'point_label': 'Unstructured', 'point_value': '2.57', 'percentage': '32.4'}, {'point_label': 'Docling', 'point_value': '1.249', 'percentage': '15.7'}]}, {'series_name': 'L4 GPU', 'points': [{'point_label': 'Unstructured', 'point_value': '3.949', 'percentage': '75.6'}, {'point_label': 'Marker', 'point_value': '0.789', 'percentage': '15.1'}, {'point_label': 'Docling', 'point_value': '0.387', 'percentage': '7.4'}, {'point_label': 'Mineru', 'point_value': '0.1', 'percentage': '1.9'}]}]}], 'extracted_text': ['16', 'x86 CPU', 'M3 Max', '14', 'L4 GPU', '12', 'sec/page', '10', '8', '6', '4', '2', '0', 'Docling', 'Marker', 'Mineru', 'Unstructured'], 'notes': ['Lower bars indicate better performance.']}

where it supports the enhancement of the knowledge taxonomy.

Docling is also available and officially maintained as a system package in the Red Hat ® Enterprise Linux ® AI (RHEL AI) distribution, which seamlessly allows to develop, test, and run the Granite family of large language models for enterprise applications.

Figure 6: Ecosystem of Docling integrations contributed by the Docling team or the broader community. Docling is already used for RAG, model fine-tuning, large-scale datasets creation, information extraction and agentic workflows.

![Image](file:///P:/Granite%20Docling%20v2/data/output/scanned/sample1_charts_tables_scanned/images/image_000004_52d77fe9caeac6675baae32a20a8c156b2c8a8ff36dba80f407ca7415f6f56bd.png)

Chart Type: network_diagram | Title: Ecosystem of Docling integrations | Categories: Docling, InstructLab, LlamaIndex, LangChain, Bee Agent Framework, spaCy, DataPrepKit | Nodes: Docling, InstructLab, LlamaIndex, LangChain, Bee Agent Framework, spaCy, DataPrepKit | Relationships: Docling is connected to InstructLab; Docling is connected to LlamaIndex; Docling is connected to LangChain; Docling is connected to Bee Agent Framework; Docling is connected to spaCy; Docling is connected to DataPrepKit | Confidence: 0.975

Other

| Source              | Relationship   | Target   |
|---------------------|----------------|----------|
| InstructLab         | connected_to   | Docling  |
| LlamaIndex          | connected_to   | Docling  |
| LangChain           | connected_to   | Docling  |
| Bee Agent Framework | connected_to   | Docling  |
| spaCy               | connected_to   | Docling  |
| DataPrepKit         | connected_to   | Docling  |

{'is_chart': False, 'is_diagram': True, 'is_general_image': False, 'chart_type': 'network_diagram', 'title': 'Ecosystem of Docling integrations', 'description': 'Network diagram showing Docling at the center connected to various integrations including InstructLab, LlamaIndex, LangChain, Bee Agent Framework, spaCy, DataPrepKit, and others.', 'x_axis_label': '', 'y_axis_label': '', 'legends': [], 'categories': ['Docling', 'InstructLab', 'LlamaIndex', 'LangChain', 'Bee Agent Framework', 'spaCy', 'DataPrepKit'], 'confidence': '0.975', 'extraction_sources': ['rapidocr', 'opencv', 'gemini_vlm'], 'panels': [], 'diagram_type': 'network_diagram', 'extracted_text': ['InstructLab', 'Llamalndex', 'LangChain', 'Bee Agent Framework', 'spaCy', 'DataPrepKit', 'Docling', 'Bee Agent', 'Framework', '...'], 'shapes': [{'shape_type': 'circle', 'text': 'Docling'}], 'nodes': [{'node_id': 'N1', 'node_text': 'Docling', 'node_shape': 'circle', 'confidence': 1.0}, {'node_id': 'N2', 'node_text': 'InstructLab', 'node_shape': 'text', 'confidence': 1.0}, {'node_id': 'N3', 'node_text': 'LlamaIndex', 'node_shape': 'text', 'confidence': 0.998}, {'node_id': 'N4', 'node_text': 'LangChain', 'node_shape': 'text', 'confidence': 1.0}, {'node_id': 'N5', 'node_text': 'Bee Agent Framework', 'node_shape': 'text', 'confidence': 1.0}, {'node_id': 'N6', 'node_text': 'spaCy', 'node_shape': 'text', 'confidence': 0.999}, {'node_id': 'N7', 'node_text': 'DataPrepKit', 'node_shape': 'text', 'confidence': 1.0}], 'connections': [{'source_id': 'N2', 'source_text': 'InstructLab', 'target_id': 'N1', 'target_text': 'Docling', 'directed': False, 'relation': 'connected_to', 'connector_type': 'line', 'confidence': 0.95}, {'source_id': 'N3', 'source_text': 'LlamaIndex', 'target_id': 'N1', 'target_text': 'Docling', 'directed': False, 'relation': 'connected_to', 'connector_type': 'line', 'confidence': 0.95}, {'source_id': 'N4', 'source_text': 'LangChain', 'target_id': 'N1', 'target_text': 'Docling', 'directed': False, 'relation': 'connected_to', 'connector_type': 'line', 'confidence': 0.95}, {'source_id': 'N5', 'source_text': 'Bee Agent Framework', 'target_id': 'N1', 'target_text': 'Docling', 'directed': False, 'relation': 'connected_to', 'connector_type': 'line', 'confidence': 0.95}, {'source_id': 'N6', 'source_text': 'spaCy', 'target_id': 'N1', 'target_text': 'Docling', 'directed': False, 'relation': 'connected_to', 'connector_type': 'line', 'confidence': 0.95}, {'source_id': 'N7', 'source_text': 'DataPrepKit', 'target_id': 'N1', 'target_text': 'Docling', 'directed': False, 'relation': 'connected_to', 'connector_type': 'line', 'confidence': 0.95}], 'relationships': ['Docling is connected to InstructLab', 'Docling is connected to LlamaIndex', 'Docling is connected to LangChain', 'Docling is connected to Bee Agent Framework', 'Docling is connected to spaCy', 'Docling is connected to DataPrepKit'], 'notes': ['Figure 6 from the document illustrating the Docling ecosystem.'], 'labels_detected': ['InstructLab', 'Llamalndex', 'LangChain', 'Bee Agent Framework', 'spaCy', 'DataPrepKit', 'Docling', 'Bee Agent', 'Framework', '...']}

## 8 Future Work and Contributions

Docling's modular architecture allows an easy extension of the model library and pipelines. In the future, we plan to extend Docling with several additional models, such as a figure-classifier model, an equation-recognition model and a code-recognition model. This will help improve the quality of conversion for specific types of content, as well as augment extracted document metadata with additional information. Furthermore, we will focus on building an open-source quality evaluation framework for the tasks performed by Docling, such as layout analysis, table structure recognition, reading order detection, text transcription, etc. This will allow transparent quality comparisons based on publicly available benchmarks such as DP-Bench (Zhong 2020), OmnidDocBench(Ouyang et al. 2024) and others. Results will be published in a future update of this technical report.

The codebase of Docling is open for use under the MIT