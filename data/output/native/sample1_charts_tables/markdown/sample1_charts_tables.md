Table 1: Versions and configuration options considered for each tested asset. * denotes the default setting.

| Asset        | Version   | OCR       | Layout                     | Tables              |
|--------------|-----------|-----------|----------------------------|---------------------|
| Docling      | 2.5.2     | EasyOCR * | default                    | TableFormer (fast)* |
| Marker       | 0.3.10    | Surya *   | default                    | default             |
| MinerU       | 0.9.3     | auto *    | doclayout_yolo             | rapid table*        |
| Unstructured | 0.16.5    |           | hires with table structure |                     |

Figure 2: Dataset categories and sample counts for documents and pages.

<!-- image -->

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

## 5.3 Benchmarking Methodology

We implemented several measures to enable a fair and reproducible benchmark across all tested assets. Specifically, the experimental setup accounts for the following factors:

- All assets are installed in the latest available versions, in a clean Python environment, and configured to use the state-of-the-art processing options and models, where applicable. We selectively disabled non-essential functionalities to achieve a compatible feature-set across all compared libraries.
- When running experiments on CPU, we inform all assets of the desired CPU thread budget of 8 threads, via the OMP\_NUM\_THREADS environment variable and any accepted configuration options. The L4 GPU on our AWS EC2 VM is hidden.
- When running experiments on the L4 GPU, we enable CUDA acceleration in all accepted configuration options, ensure the GPU is visible and all required runtimes for AI inference are installed with CUDA support.

Table 1 provides an overview of the versions and configuration options we considered for each asset.

## 5.4 Results

Figure 3: Distribution of conversion times for all documents, ordered by number of pages in a document, on all system configurations. Every dot represents one document. Log/log scale is used to even the spacing, since both number of pages and conversion times have long-tail distributions.

<!-- image -->

Chart Type: scatter_chart | Title: Distribution of conversion times for all documents, ordered by number of pages in a document, on all system configurations | X-Axis: Number of pages | Y-Axis: sec | Legends: x86 CPU, M3 Max, L4 GPU | Confidence: 0.922

Scatter chart

| Series   |   Points Detected | Number of pages Range   |   sec Min |   sec Median |   sec Max |
|----------|-------------------|-------------------------|-----------|--------------|-----------|
| x86 CPU  |                42 | 0.99–701.6              |      1.51 |        45.04 |    1314.8 |
| M3 Max   |                45 | 0.98–702.2              |      0.68 |        20.75 |     574.9 |
| L4 GPU   |                50 | 0.99–702.2              |      0.23 |         9.34 |     238.3 |

Runtime Characteristics To analyze Docling's runtime characteristics, we begin by exploring the relationship between document length (in pages) and conversion time. As shown in Figure 3, this relationship is not strictly linear, as documents differ in their frequency of tables and bitmap elements (i.e., scanned content). This requires OCR or table structure recognition models to engage dynamically when layout analysis has detected such elements.

By breaking down the runtimes to a page level, we receive a more intuitive measure for the conversion speed (see also Figure 4). Processing a page in our benchmark dataset requires between 0.6 sec (5 th percentile) and 16.3 sec (95 th percentile), with a median of 0.79 sec on the x86 CPU. On the M3 Max SoC, it achieves 0.26/0.32/6.48 seconds per page (.05/median/.95), and on the Nvidia L4 GPU it achieves 57/114/2081 milliseconds per page (.05/median/.95). The

Figure 4: Contributions of PDF backend and AI models to the conversion time of a page (in seconds per page). Lower is better. Left: Ranges of time contributions for each model to pages it was applied on (i.e., OCR was applied only on pages with bitmaps, table structure was applied only on pages with tables). Right: Average time contribution to a page in the benchmark dataset (factoring in zero-time contribution for OCR and table structure models on pages without bitmaps or tables).

<!-- image -->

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

Figure 5: Conversion time in seconds per page on our dataset in three scenarios, across all assets and system configurations. Lower bars are better. The configuration includes OCR and table structure recognition (fast table option on Doccling and MinerU, hi res in unstructured, as shown in table 1).

<!-- image -->

Chart Type: bar_chart | Title: Conversion time in seconds per page on our dataset in three scenarios, across all assets and system configurations | Y-Axis: sec/page | Legends: x86 CPU, M3 Max, L4 GPU | Categories: Docling, Marker, Mineru, Unstructured | Confidence: 0.941

Bar chart

| Category     |   x86 CPU | M3 Max   |   L4 GPU |
|--------------|-----------|----------|----------|
| Docling      |      3.07 | 1.23     |     0.49 |
| Marker       |     16.34 | 4.16     |     0.83 |
| Mineru       |       3.3 | N/A      |      0.2 |
| Unstructured |      4.16 | 2.67     |     4.05 |

where it supports the enhancement of the knowledge taxonomy.

Doccling is also available and officially maintained as a system package in the Red Hat ® Enterprise Linux ® AI (RHEL AI) distribution, which seamlessly allows to develop, test, and run the Granite family of large language models for enterprise applications.

Figure 6: Ecosystem of Doccling integrations contributed by the Doccling team or the broader community. Doccling is already used for RAG, model fine-tuning, large-scale datasets creation, information extraction and agentic workflows.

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

Doccling's modular architecture allows an easy extension of the model library and pipelines. In the future, we plan to extend Doccling with several additional models, such as a figure-classifier model, an equation-recognition model and a code-recognition model. This will help improve the quality of conversion for specific types of content, as well as augment extracted document metadata with additional information. Furthermore, we will focus on building an open-source quality evaluation framework for the tasks performed by Doccling, such as layout analysis, table structure recognition, reading order detection, text transcription, etc. This will allow transparent quality comparisons based on publicly available benchmarks such as DP-Bench (Zhong 2020), OmnidDocBench(Ouyang et al. 2024) and others. Results will be published in a future update of this technical report.

The codebase of Doccling is open for use under the MIT