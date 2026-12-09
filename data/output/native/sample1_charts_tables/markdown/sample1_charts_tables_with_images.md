Table 1: Versions and configuration options considered for each tested asset. * denotes the default setting.

| Asset        | Version   | OCR       | Layout                     | Tables              |
|--------------|-----------|-----------|----------------------------|---------------------|
| Docling      | 2.5.2     | EasyOCR * | default                    | TableFormer (fast)* |
| Marker       | 0.3.10    | Surya *   | default                    | default             |
| MinerU       | 0.9.3     | auto *    | doclayout_yolo             | rapid table*        |
| Unstructured | 0.16.5    |           | hires with table structure |                     |

Figure 2: Dataset categories and sample counts for documents and pages.

![Image](file:///P:/Granite%20Docling%20v2/data/output/native/sample1_charts_tables/images/image_000000_5e1fd750359f1d9f74864ccf27f9330f2db037d55ae1d2851fdb7b089c6d7c1a.png)

Chart Type: pie_chart | Title: Dataset categories and sample counts for documents and pages. | Legends: Annual Reports, Patents, CCPdf (misc), Science, Law and Regulations, Spec sheets, Manuals | Categories: Annual Reports, Patents, CCPdf (misc), Science, Law and Regulations, Spec sheets, Manuals | Confidence: 0.942

Pie chart

| Panel                  | Category            | Value   | Percentage (%)   |
|------------------------|---------------------|---------|------------------|
| Documents per Category | Annual Reports      | 20      | 22.3%            |
| Documents per Category | Patents             | N/A     | 5.7%             |
| Documents per Category | CCPdf (misc)        | 39      | 44.3%            |
| Documents per Category | Science             | N/A     | 9.9%             |
| Documents per Category | Law and Regulations | N/A     | 4.5%             |
| Documents per Category | Spec sheets         | N/A     | 4.4%             |
| Documents per Category | Manuals             | N/A     | 8.8%             |
| Pages per Category     | Annual Reports      | 1554    | 39.4%            |
| Pages per Category     | Patents             | N/A     | 3.6%             |
| Pages per Category     | CCPdf (misc)        | 1090    | 27.5%            |
| Pages per Category     | Science             | N/A     | 2.8%             |
| Pages per Category     | Law and Regulations | N/A     | 1.6%             |
| Pages per Category     | Spec sheets         | N/A     | 0.5%             |
| Pages per Category     | Manuals             | 989     | 24.6%            |

{'is_chart': True, 'is_diagram': False, 'is_general_image': False, 'chart_type': 'pie_chart', 'title': 'Dataset categories and sample counts for documents and pages.', 'description': 'Two pie charts showing the distribution of documents and pages across different categories.', 'x_axis_label': '', 'y_axis_label': '', 'legends': ['Annual Reports', 'Patents', 'CCPdf (misc)', 'Science', 'Law and Regulations', 'Spec sheets', 'Manuals'], 'categories': ['Annual Reports', 'Patents', 'CCPdf (misc)', 'Science', 'Law and Regulations', 'Spec sheets', 'Manuals'], 'confidence': '0.942', 'extraction_sources': ['rapidocr', 'opencv', 'gemini_vlm'], 'panels': [{'chart_type': 'pie_chart', 'title': 'Documents per Category', 'x_axis_label': '', 'y_axis_label': '', 'legends': ['Annual Reports', 'Patents', 'CCPdf (misc)', 'Science', 'Law and Regulations', 'Spec sheets', 'Manuals'], 'categories': ['Annual Reports', 'Patents', 'CCPdf (misc)', 'Science', 'Law and Regulations', 'Spec sheets', 'Manuals'], 'data_series': [{'series_name': 'slices', 'points': [{'point_label': 'Annual Reports', 'point_value': '20.0', 'percentage': '22.3', 'share_pct_est': '22.3'}, {'point_label': 'Patents', 'point_value': '5.7', 'percentage': '5.7', 'share_pct_est': '5.7'}, {'point_label': 'CCPdf (misc)', 'point_value': '39.0', 'percentage': '44.3', 'share_pct_est': '44.3'}, {'point_label': 'Science', 'point_value': '9.9', 'percentage': '9.9', 'share_pct_est': '9.9'}, {'point_label': 'Law and Regulations', 'point_value': '4.5', 'percentage': '4.5', 'share_pct_est': '4.5'}, {'point_label': 'Spec sheets', 'point_value': '4.4', 'percentage': '4.4', 'share_pct_est': '4.4'}, {'point_label': 'Manuals', 'point_value': '8.8', 'percentage': '8.8', 'share_pct_est': '8.8'}]}]}, {'chart_type': 'pie_chart', 'title': 'Pages per Category', 'x_axis_label': '', 'y_axis_label': '', 'legends': ['Annual Reports', 'Patents', 'CCPdf (misc)', 'Science', 'Law and Regulations', 'Spec sheets', 'Manuals'], 'categories': ['Annual Reports', 'Patents', 'CCPdf (misc)', 'Science', 'Law and Regulations', 'Spec sheets', 'Manuals'], 'data_series': [{'series_name': 'slices', 'points': [{'point_label': 'Annual Reports', 'point_value': '1554.0', 'percentage': '39.4', 'share_pct_est': '39.4'}, {'point_label': 'Patents', 'point_value': '3.6', 'percentage': '3.6', 'share_pct_est': '3.6'}, {'point_label': 'CCPdf (misc)', 'point_value': '1090.0', 'percentage': '27.5', 'share_pct_est': '27.5'}, {'point_label': 'Science', 'point_value': '2.8', 'percentage': '2.8', 'share_pct_est': '2.8'}, {'point_label': 'Law and Regulations', 'point_value': '1.6', 'percentage': '1.6', 'share_pct_est': '1.6'}, {'point_label': 'Spec sheets', 'point_value': '0.5', 'percentage': '0.5', 'share_pct_est': '0.5'}, {'point_label': 'Manuals', 'point_value': '989.0', 'percentage': '24.6', 'share_pct_est': '24.6'}]}]}], 'extracted_text': ['Documents per Category', 'Spec sheets', 'Law and Regulations', 'Annual Reports', 'CCPdf (misc)', 'Pages per Category', 'Patents', 'Science', 'Manuals', '20', '39', '989', '1554', '1090', 'Categories']}

## 5.3 Benchmarking Methodology

We implemented several measures to enable a fair and reproducible benchmark across all tested assets. Specifically, the experimental setup accounts for the following factors:

- All assets are installed in the latest available versions, in a clean Python environment, and configured to use the state-of-the-art processing options and models, where applicable. We selectively disabled non-essential functionalities to achieve a compatible feature-set across all compared libraries.
- When running experiments on CPU, we inform all assets of the desired CPU thread budget of 8 threads, via the OMP\_NUM\_THREADS environment variable and any accepted configuration options. The L4 GPU on our AWS EC2 VM is hidden.
- When running experiments on the L4 GPU, we enable CUDA acceleration in all accepted configuration options, ensure the GPU is visible and all required runtimes for AI inference are installed with CUDA support.

Table 1 provides an overview of the versions and configuration options we considered for each asset.

## 5.4 Results

Figure 3: Distribution of conversion times for all documents, ordered by number of pages in a document, on all system configurations. Every dot represents one document. Log/log scale is used to even the spacing, since both number of pages and conversion times have long-tail distributions.

![Image](file:///P:/Granite%20Docling%20v2/data/output/native/sample1_charts_tables/images/image_000001_dc41ef340be0425fab006dc49f746d09b71aab189dcf3a63dbe2bcc9ac7a9d47.png)

Chart Type: scatter_chart | Title: Distribution of conversion times for all documents, ordered by number of pages in a document, on all system configurations | X-Axis: Number of pages | Y-Axis: sec | Legends: x86 CPU, M3 Max, L4 GPU | Confidence: 0.922

Scatter chart

| Series   |   Points Detected | Number of pages Range   |   sec Min |   sec Median |   sec Max |
|----------|-------------------|-------------------------|-----------|--------------|-----------|
| x86 CPU  |                42 | 0.99–701.6              |      1.51 |        45.04 |    1314.8 |
| M3 Max   |                45 | 0.98–702.2              |      0.68 |        20.75 |     574.9 |
| L4 GPU   |                50 | 0.99–702.2              |      0.23 |         9.34 |     238.3 |

{'is_chart': True, 'is_diagram': False, 'is_general_image': False, 'chart_type': 'scatter_chart', 'title': 'Distribution of conversion times for all documents, ordered by number of pages in a document, on all system configurations', 'description': 'Scatter plot showing the distribution of conversion times in seconds versus the number of pages for documents across three system configurations: x86 CPU, M3 Max, and L4 GPU.', 'x_axis_label': 'Number of pages', 'y_axis_label': 'sec', 'legends': ['x86 CPU', 'M3 Max', 'L4 GPU'], 'categories': [], 'confidence': '0.922', 'extraction_sources': ['rapidocr', 'opencv', 'gemini_vlm'], 'panels': [{'chart_type': 'scatter_chart', 'title': 'Distribution of conversion times for all documents, ordered by number of pages in a document, on all system configurations', 'x_axis_label': 'Number of pages', 'y_axis_label': 'sec', 'legends': ['x86 CPU', 'M3 Max', 'L4 GPU'], 'categories': [], 'data_series': [{'series_name': 'x86 CPU', 'points': [{'point_label': 'summary', 'point_count': '42', 'x_min': '0.986', 'x_max': '701.56', 'y_min': '1.509', 'y_median': '45.042', 'y_max': '1314.822'}]}, {'series_name': 'M3 Max', 'points': [{'point_label': 'summary', 'point_count': '45', 'x_min': '0.98', 'x_max': '702.189', 'y_min': '0.68', 'y_median': '20.754', 'y_max': '574.92'}]}, {'series_name': 'L4 GPU', 'points': [{'point_label': 'summary', 'point_count': '50', 'x_min': '0.99', 'x_max': '702.189', 'y_min': '0.229', 'y_median': '9.341', 'y_max': '238.297'}]}]}], 'extracted_text': ['x86 CPU', 'M3 Max', 'L4 GPU', 'sec', 'Number of pages', '103', '102', '10^1', '100'], 'notes': ['Log/log scale is used for both axes.']}

Runtime Characteristics To analyze Docling's runtime characteristics, we begin by exploring the relationship between document length (in pages) and conversion time. As shown in Figure 3, this relationship is not strictly linear, as documents differ in their frequency of tables and bitmap elements (i.e., scanned content). This requires OCR or table structure recognition models to engage dynamically when layout analysis has detected such elements.

By breaking down the runtimes to a page level, we receive a more intuitive measure for the conversion speed (see also Figure 4). Processing a page in our benchmark dataset requires between 0.6 sec (5 th percentile) and 16.3 sec (95 th percentile), with a median of 0.79 sec on the x86 CPU. On the M3 Max SoC, it achieves 0.26/0.32/6.48 seconds per page (.05/median/.95), and on the Nvidia L4 GPU it achieves 57/114/2081 milliseconds per page (.05/median/.95). The

Figure 4: Contributions of PDF backend and AI models to the conversion time of a page (in seconds per page). Lower is better. Left: Ranges of time contributions for each model to pages it was applied on (i.e., OCR was applied only on pages with bitmaps, table structure was applied only on pages with tables). Right: Average time contribution to a page in the benchmark dataset (factoring in zero-time contribution for OCR and table structure models on pages without bitmaps or tables).

![Image](file:///P:/Granite%20Docling%20v2/data/output/native/sample1_charts_tables/images/image_000002_1209debda157929b2c7f2a60573b75c11aa6a0a865dcda40fabdbbc1a153d424.png)

Chart Type: box_plot + bar_chart | Title: Contributions of PDF backend and AI models to the conversion time of a page (in seconds per page) | Y-Axis: sec/page | Legends: x86 CPU, M3 Max, L4 GPU | Categories: Pdf Parse, OCR, Layout, Table Structure, Page Total | Confidence: 0.929

Bar chart

| Panel                                                                                                       | Category        | x86 CPU     | M3 Max        | L4 GPU        |
|-------------------------------------------------------------------------------------------------------------|-----------------|-------------|---------------|---------------|
| Contributions of PDF backend and AI models to the conversion time of a page (in seconds per page) (Panel 1) | Pdf Parse       | 0.03–0.0382 | 0.0176–0.0218 | 0.0293–0.0372 |
| Contributions of PDF backend and AI models to the conversion time of a page (in seconds per page) (Panel 1) | OCR             | 8.29–13.39  | 3.01–4.74     | 0.75–1.22     |
| Contributions of PDF backend and AI models to the conversion time of a page (in seconds per page) (Panel 1) | Layout          | 0.53–0.63   | N/A           | N/A           |
| Contributions of PDF backend and AI models to the conversion time of a page (in seconds per page) (Panel 1) | Table Structure | 0.8–1.22    | 0.34–0.52     | 0.19–0.29     |
| Contributions of PDF backend and AI models to the conversion time of a page (in seconds per page) (Panel 1) | Page Total      | 0.7–0.75    | 0.29–0.31     | 0.0724–0.11   |
| Contributions of PDF backend and AI models to the conversion time of a page (in seconds per page) (Panel 2) | Pdf Parse       | 0.085       | 0.043         | 0.074         |
| Contributions of PDF backend and AI models to the conversion time of a page (in seconds per page) (Panel 2) | OCR             | 1.89        | 0.72          | 0.23          |
| Contributions of PDF backend and AI models to the conversion time of a page (in seconds per page) (Panel 2) | Layout          | 0.64        | 0.27          | 0.043         |
| Contributions of PDF backend and AI models to the conversion time of a page (in seconds per page) (Panel 2) | Table Structure | 0.5         | 0.2           | 0.12          |
| Contributions of PDF backend and AI models to the conversion time of a page (in seconds per page) (Panel 2) | Page Total      | 3.1         | 1.24          | 0.47          |

{'is_chart': True, 'is_diagram': False, 'is_general_image': False, 'chart_type': 'box_plot + bar_chart', 'title': 'Contributions of PDF backend and AI models to the conversion time of a page (in seconds per page)', 'description': 'Two subcharts showing time contributions per page: box plot (left) for time ranges per model applied, and bar chart (right) for average time contributions.', 'x_axis_label': '', 'y_axis_label': 'sec/page', 'legends': ['x86 CPU', 'M3 Max', 'L4 GPU'], 'categories': ['Pdf Parse', 'OCR', 'Layout', 'Table Structure', 'Page Total'], 'confidence': '0.929', 'extraction_sources': ['rapidocr', 'opencv', 'gemini_vlm'], 'panels': [{'chart_type': 'box_plot', 'title': 'Contributions of PDF backend and AI models to the conversion time of a page (in seconds per page) (Panel 1)', 'x_axis_label': '', 'y_axis_label': 'sec/page', 'legends': ['x86 CPU', 'M3 Max', 'L4 GPU'], 'categories': ['Pdf Parse', 'OCR', 'Layout', 'Table Structure', 'Page Total'], 'data_series': [{'series_name': 'x86 CPU', 'points': [{'point_label': 'OCR', 'q1': '8.2875', 'median_est': '10.5324', 'q3': '13.3855'}, {'point_label': 'Page Total', 'q1': '0.6961', 'median_est': '0.7245', 'q3': '0.754'}, {'point_label': 'Table Structure', 'q1': '0.7953', 'median_est': '0.9841', 'q3': '1.2178'}, {'point_label': 'Layout', 'q1': '0.5333', 'median_est': '0.5777', 'q3': '0.6258'}, {'point_label': 'Pdf Parse', 'q1': '0.03', 'median_est': '0.0339', 'q3': '0.0382'}]}, {'series_name': 'M3 Max', 'points': [{'point_label': 'OCR', 'q1': '3.0121', 'median_est': '3.7774', 'q3': '4.7371'}, {'point_label': 'Page Total', 'q1': '0.289', 'median_est': '0.3008', 'q3': '0.3131'}, {'point_label': 'Table Structure', 'q1': '0.3391', 'median_est': '0.4197', 'q3': '0.5193'}, {'point_label': 'Pdf Parse', 'q1': '0.0176', 'median_est': '0.0196', 'q3': '0.0218'}]}, {'series_name': 'L4 GPU', 'points': [{'point_label': 'OCR', 'q1': '0.754', 'median_est': '0.9583', 'q3': '1.2178'}, {'point_label': 'Table Structure', 'q1': '0.1938', 'median_est': '0.2367', 'q3': '0.289'}, {'point_label': 'Page Total', 'q1': '0.0724', 'median_est': '0.0884', 'q3': '0.1079'}, {'point_label': 'Pdf Parse', 'q1': '0.0293', 'median_est': '0.033', 'q3': '0.0372'}]}]}, {'chart_type': 'bar_chart', 'title': 'Contributions of PDF backend and AI models to the conversion time of a page (in seconds per page) (Panel 2)', 'x_axis_label': '', 'y_axis_label': 'sec/page', 'legends': ['x86 CPU', 'M3 Max', 'L4 GPU'], 'categories': ['Pdf Parse', 'OCR', 'Layout', 'Table Structure', 'Page Total'], 'data_series': [{'series_name': 'x86 CPU', 'points': [{'point_label': 'Page Total', 'point_value': '3.098', 'percentage': '49.9'}, {'point_label': 'OCR', 'point_value': '1.889', 'percentage': '30.4'}, {'point_label': 'Layout', 'point_value': '0.637', 'percentage': '10.3'}, {'point_label': 'Table Structure', 'point_value': '0.499', 'percentage': '8.0'}, {'point_label': 'Pdf Parse', 'point_value': '0.085', 'percentage': '1.4'}]}, {'series_name': 'M3 Max', 'points': [{'point_label': 'Page Total', 'point_value': '1.242', 'percentage': '50.2'}, {'point_label': 'OCR', 'point_value': '0.722', 'percentage': '29.2'}, {'point_label': 'Layout', 'point_value': '0.265', 'percentage': '10.7'}, {'point_label': 'Table Structure', 'point_value': '0.202', 'percentage': '8.2'}, {'point_label': 'Pdf Parse', 'point_value': '0.043', 'percentage': '1.7'}]}, {'series_name': 'L4 GPU', 'points': [{'point_label': 'Page Total', 'point_value': '0.467', 'percentage': '49.9'}, {'point_label': 'OCR', 'point_value': '0.234', 'percentage': '25.0'}, {'point_label': 'Table Structure', 'point_value': '0.117', 'percentage': '12.5'}, {'point_label': 'Pdf Parse', 'point_value': '0.074', 'percentage': '7.9'}, {'point_label': 'Layout', 'point_value': '0.043', 'percentage': '4.6'}]}]}], 'extracted_text': ['101', 'T', '3.0', 'x86 CPU', 'M3 Max', '2.5', 'L4 GPU', 'sec/page', '100', '2.0', '白', '1.5', '1', '10⁻1', '1.0', '0.5', '10⁻2', '0.0', 'OCR', 'Pdf Parse', 'Layout', 'Page Total', 'Table Structure'], 'notes': ['The left subfigure is a box plot showing time ranges, while the right subfigure is a bar chart showing average time contributions.']}

Figure 5: Conversion time in seconds per page on our dataset in three scenarios, across all assets and system configurations. Lower bars are better. The configuration includes OCR and table structure recognition (fast table option on Doccling and MinerU, hi res in unstructured, as shown in table 1).

![Image](file:///P:/Granite%20Docling%20v2/data/output/native/sample1_charts_tables/images/image_000003_f8dd3f95f219302fc5763221599383e0d1b48bf130da081f0ed1cbfa992a6969.png)

Chart Type: bar_chart | Title: Conversion time in seconds per page on our dataset in three scenarios, across all assets and system configurations | Y-Axis: sec/page | Legends: x86 CPU, M3 Max, L4 GPU | Categories: Docling, Marker, Mineru, Unstructured | Confidence: 0.941

Bar chart

| Category     |   x86 CPU | M3 Max   |   L4 GPU |
|--------------|-----------|----------|----------|
| Docling      |      3.07 | 1.23     |     0.49 |
| Marker       |     16.34 | 4.16     |     0.83 |
| Mineru       |       3.3 | N/A      |      0.2 |
| Unstructured |      4.16 | 2.67     |     4.05 |

{'is_chart': True, 'is_diagram': False, 'is_general_image': False, 'chart_type': 'bar_chart', 'title': 'Conversion time in seconds per page on our dataset in three scenarios, across all assets and system configurations', 'description': 'Bar chart showing conversion time in seconds per page for Docling, Marker, Mineru, and Unstructured across x86 CPU, M3 Max, and L4 GPU configurations.', 'x_axis_label': '', 'y_axis_label': 'sec/page', 'legends': ['x86 CPU', 'M3 Max', 'L4 GPU'], 'categories': ['Docling', 'Marker', 'Mineru', 'Unstructured'], 'confidence': '0.941', 'extraction_sources': ['rapidocr', 'opencv', 'gemini_vlm'], 'panels': [{'chart_type': 'bar_chart', 'title': 'Conversion time in seconds per page on our dataset in three scenarios, across all assets and system configurations', 'x_axis_label': '', 'y_axis_label': 'sec/page', 'legends': ['x86 CPU', 'M3 Max', 'L4 GPU'], 'categories': ['Docling', 'Marker', 'Mineru', 'Unstructured'], 'data_series': [{'series_name': 'x86 CPU', 'points': [{'point_label': 'Marker', 'point_value': '16.344', 'percentage': '60.8'}, {'point_label': 'Unstructured', 'point_value': '4.163', 'percentage': '15.5'}, {'point_label': 'Mineru', 'point_value': '3.301', 'percentage': '12.3'}, {'point_label': 'Docling', 'point_value': '3.071', 'percentage': '11.4'}]}, {'series_name': 'M3 Max', 'points': [{'point_label': 'Marker', 'point_value': '4.163', 'percentage': '51.6'}, {'point_label': 'Unstructured', 'point_value': '2.669', 'percentage': '33.1'}, {'point_label': 'Docling', 'point_value': '1.233', 'percentage': '15.3'}]}, {'series_name': 'L4 GPU', 'points': [{'point_label': 'Unstructured', 'point_value': '4.048', 'percentage': '72.8'}, {'point_label': 'Marker', 'point_value': '0.831', 'percentage': '14.9'}, {'point_label': 'Docling', 'point_value': '0.486', 'percentage': '8.7'}, {'point_label': 'Mineru', 'point_value': '0.199', 'percentage': '3.6'}]}]}], 'extracted_text': ['16', 'x86 CPU', 'M3 Max', '14', 'L4 GPU', '12', 'sec/page', '10', '8', '6', '4', '2', '0', 'Docling', 'Marker', 'Mineru', 'Unstructured'], 'notes': ['Values are estimated visually from the bar heights relative to the y-axis.']}

where it supports the enhancement of the knowledge taxonomy.

Doccling is also available and officially maintained as a system package in the Red Hat ® Enterprise Linux ® AI (RHEL AI) distribution, which seamlessly allows to develop, test, and run the Granite family of large language models for enterprise applications.

Figure 6: Ecosystem of Doccling integrations contributed by the Doccling team or the broader community. Doccling is already used for RAG, model fine-tuning, large-scale datasets creation, information extraction and agentic workflows.

![Image](file:///P:/Granite%20Docling%20v2/data/output/native/sample1_charts_tables/images/image_000004_041c54a162c603ee83c04d1a6ecb06fa2676ba763607a55a25f73850381a54c8.png)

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

{'is_chart': False, 'is_diagram': True, 'is_general_image': False, 'chart_type': 'network_diagram', 'title': 'Ecosystem of Docling integrations', 'description': 'A network diagram showing Docling at the center connected to various integrations such as InstructLab, LlamaIndex, LangChain, Bee Agent Framework, spaCy, and DataPrepKit.', 'x_axis_label': '', 'y_axis_label': '', 'legends': [], 'categories': ['Docling', 'InstructLab', 'LlamaIndex', 'LangChain', 'Bee Agent Framework', 'spaCy', 'DataPrepKit'], 'confidence': '0.975', 'extraction_sources': ['rapidocr', 'opencv', 'gemini_vlm'], 'panels': [], 'diagram_type': 'network_diagram', 'extracted_text': ['InstructLab', 'Llamalndex', 'LangChain', 'Bee Agent Framework', 'spaCy', 'DataPrepKit', 'Docling', 'Bee Agent', 'Framework', 'LlamaIndex', '...'], 'shapes': [{'shape_type': 'circle', 'text': 'Docling mascot image'}], 'nodes': [{'node_id': 'N1', 'node_text': 'Docling', 'node_shape': 'circle', 'confidence': 0.98}, {'node_id': 'N2', 'node_text': 'InstructLab', 'node_shape': 'text', 'confidence': 0.98}, {'node_id': 'N3', 'node_text': 'LlamaIndex', 'node_shape': 'text', 'confidence': 0.98}, {'node_id': 'N4', 'node_text': 'LangChain', 'node_shape': 'text', 'confidence': 0.98}, {'node_id': 'N5', 'node_text': 'Bee Agent Framework', 'node_shape': 'text', 'confidence': 0.98}, {'node_id': 'N6', 'node_text': 'spaCy', 'node_shape': 'text', 'confidence': 0.98}, {'node_id': 'N7', 'node_text': 'DataPrepKit', 'node_shape': 'text', 'confidence': 0.98}], 'connections': [{'source_id': 'N2', 'source_text': 'InstructLab', 'target_id': 'N1', 'target_text': 'Docling', 'directed': False, 'relation': 'connected_to', 'connector_type': 'line', 'confidence': 0.95}, {'source_id': 'N3', 'source_text': 'LlamaIndex', 'target_id': 'N1', 'target_text': 'Docling', 'directed': False, 'relation': 'connected_to', 'connector_type': 'line', 'confidence': 0.95}, {'source_id': 'N4', 'source_text': 'LangChain', 'target_id': 'N1', 'target_text': 'Docling', 'directed': False, 'relation': 'connected_to', 'connector_type': 'line', 'confidence': 0.95}, {'source_id': 'N5', 'source_text': 'Bee Agent Framework', 'target_id': 'N1', 'target_text': 'Docling', 'directed': False, 'relation': 'connected_to', 'connector_type': 'line', 'confidence': 0.95}, {'source_id': 'N6', 'source_text': 'spaCy', 'target_id': 'N1', 'target_text': 'Docling', 'directed': False, 'relation': 'connected_to', 'connector_type': 'line', 'confidence': 0.95}, {'source_id': 'N7', 'source_text': 'DataPrepKit', 'target_id': 'N1', 'target_text': 'Docling', 'directed': False, 'relation': 'connected_to', 'connector_type': 'line', 'confidence': 0.95}], 'relationships': ['Docling is connected to InstructLab', 'Docling is connected to LlamaIndex', 'Docling is connected to LangChain', 'Docling is connected to Bee Agent Framework', 'Docling is connected to spaCy', 'Docling is connected to DataPrepKit'], 'labels_detected': ['InstructLab', 'Llamalndex', 'LangChain', 'Bee Agent Framework', 'spaCy', 'DataPrepKit', 'Docling', 'Bee Agent', 'Framework', 'LlamaIndex', '...']}

## 8 Future Work and Contributions

Doccling's modular architecture allows an easy extension of the model library and pipelines. In the future, we plan to extend Doccling with several additional models, such as a figure-classifier model, an equation-recognition model and a code-recognition model. This will help improve the quality of conversion for specific types of content, as well as augment extracted document metadata with additional information. Furthermore, we will focus on building an open-source quality evaluation framework for the tasks performed by Doccling, such as layout analysis, table structure recognition, reading order detection, text transcription, etc. This will allow transparent quality comparisons based on publicly available benchmarks such as DP-Bench (Zhong 2020), OmnidDocBench(Ouyang et al. 2024) and others. Results will be published in a future update of this technical report.

The codebase of Doccling is open for use under the MIT