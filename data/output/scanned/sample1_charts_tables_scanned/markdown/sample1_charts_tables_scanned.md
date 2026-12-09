Table 1: Versions and configuration options considered for each tested asset. * denotes the default setting.

| Asset        | Version   | OCR      | Layout                      | Tables              |
|--------------|-----------|----------|-----------------------------|---------------------|
| Docling      | 2.5.2     | EasyOCR* | default                     | TableFormer (fast)* |
| Marker       | 0.3.10    | Surya*   | default                     | default             |
| MinerU       | 0.9.3     | auto*    | doclayout_yolo              | rapid_table*        |
| Unstructured | 0.16.5    |          | hi_res with table structure |                     |

<!-- image -->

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

Figure 2: Dataset categories and sample counts for documents and pages.

## 5.3 Benchmarking Methodology

We implemented several measures to enable a fair and reproducible benchmark across all tested assets. Specifically, the experimental setup accounts for the following factors:

- All assets are installed in the latest available versions, in a clean Python environment, and configured to use the state-of-the-art processing options and models, where applicable. We selectively disabled non-essential functionalities to achieve a compatible feature-set across all compared libraries.
- When running experiments on CPU, we inform all assets of the desired CPU thread budget of 8 threads, via the OMP\_NUM\_THREADS environment variable and any accepted configuration options. The L4 GPU on our AWS EC2 VM is hidden.
- When running experiments on the L4 GPU, we enable CUDA acceleration in all accepted configuration options, ensure the GPU is visible and all required runtimes for AI inference are installed with CUDA support.

Table 1 provides an overview of the versions and configuration options we considered for each asset.

## 5.4 Results

Figure 3: Distribution of conversion times for all documents, ordered by number of pages in a document, on all system configurations. Every dot represents one document. Log/log scale is used to even the spacing, since both number of pages and conversion times have long-tail distributions.

<!-- image -->

Chart Type: scatter_chart | Title: Distribution of conversion times for all documents, ordered by number of pages in a document, on all system configurations | X-Axis: Number of pages | Y-Axis: sec | Legends: x86 CPU, M3 Max, L4 GPU | Confidence: 0.929

Scatter chart

| Series   |   Points Detected | Number of pages Range   |   sec Min |   sec Median |   sec Max |
|----------|-------------------|-------------------------|-----------|--------------|-----------|
| x86 CPU  |                38 | 0.98–664.3              |       1.5 |        46.32 |    1400.2 |
| M3 Max   |                41 | 0.98–664.8              |      0.67 |        22.91 |     613.1 |
| L4 GPU   |                50 | 0.99–668.5              |      0.23 |         9.64 |     251.5 |

Runtime Characteristics To analyze Docling's runtime characteristics, we begin by exploring the relationship between document length (in pages) and conversion time. As shown in Figure 3, this relationship is not strictly linear, as documents differ in their frequency of tables and bitmap elements (i.e., scanned content). This requires OCR or table structure recognition models to engage dynamically when layout analysis has detected such elements.

By breaking down the runtimes to a page level, we receive a more intuitive measure for the conversion speed (see also Figure 4). Processing a page in our benchmark dataset requires between 0.6 sec (5th percentile) and 16.3 sec (95th percentile), with a median of 0.79 sec on the x86 CPU. On the M3 Max SoC, it achieves 0.26/0.32/6.48 seconds per page (.05/median/.95), and on the Nvidia L4 GPU it achieves 57/114/2081 milliseconds per page (.05/median/.95). The

Figure 4: Contributions of PDF backend and AI models to the conversion time of a page (in seconds per page). Lower is better. Left: Ranges of time contributions for each model to pages it was applied on (i.e., OCR was applied only on pages with bitmaps, table structure was applied only on pages with tables). Right: Average time contribution to a page in the benchmark dataset (factoring in zero-time contribution for OCR and table structure models on pages without bitmaps or tables).

<!-- image -->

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

Figure 5: Conversion time in seconds per page on our dataset in three scenarios, across all assets and system configurations. Lower bars are better. The configuration includes OCR and table structure recognition (fast table option on Dolcing and MinerU, hi res in unstructured, as shown in table 1).

<!-- image -->

Chart Type: bar_chart | Title: Conversion time in seconds per page on our dataset in three scenarios, across all assets and system configurations | Y-Axis: sec/page | Legends: x86 CPU, M3 Max, L4 GPU | Categories: Docling, Marker, Mineru, Unstructured | Confidence: 0.943

Bar chart

| Category     |   x86 CPU | M3 Max   |   L4 GPU |
|--------------|-----------|----------|----------|
| Docling      |      3.09 | 1.25     |     0.39 |
| Marker       |      16.3 | 4.12     |     0.79 |
| Mineru       |       3.2 | N/A      |      0.1 |
| Unstructured |      4.06 | 2.57     |     3.95 |

where it supports the enhancement of the knowledge taxonomy.

Docling is also available and officially maintained as a system package in the Red Hat ® Enterprise Linux ® AI (RHEL AI) distribution, which seamlessly allows to develop, test, and run the Granite family of large language models for enterprise applications.

Figure 6: Ecosystem of Docling integrations contributed by the Docling team or the broader community. Docling is already used for RAG, model fine-tuning, large-scale datasets creation, information extraction and agentic workflows.

<!-- image -->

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

## 8 Future Work and Contributions

Docling's modular architecture allows an easy extension of the model library and pipelines. In the future, we plan to extend Docling with several additional models, such as a figure-classifier model, an equation-recognition model and a code-recognition model. This will help improve the quality of conversion for specific types of content, as well as augment extracted document metadata with additional information. Furthermore, we will focus on building an open-source quality evaluation framework for the tasks performed by Docling, such as layout analysis, table structure recognition, reading order detection, text transcription, etc. This will allow transparent quality comparisons based on publicly available benchmarks such as DP-Bench (Zhong 2020), OmnidDocBench(Ouyang et al. 2024) and others. Results will be published in a future update of this technical report.

The codebase of Docling is open for use under the MIT