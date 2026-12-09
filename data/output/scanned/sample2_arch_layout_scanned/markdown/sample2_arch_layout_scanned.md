<!-- image -->

Chart Type: flow_chart | Title: Docling Document Processing Pipeline | Categories: PDF / images, PDF Pipeline (Parse PDF pages -> OCR -> Layout Analysis -> Table Structure -> Assemble Document), Input formats (md, html, AsciiDoc, docx, pptx, xlsx), Simple Pipeline (Parse Markup Format -> Assemble Document), Docling Document, Export JSON, Markdown, HTML, Figures, ..., Chunking for RAG | Nodes: PDF / images, PDF Pipeline (Parse PDF pages -> OCR -> Layout Analysis -> Table Structure -> Assemble Document), Input formats (md, html, AsciiDoc, docx, pptx, xlsx), Simple Pipeline (Parse Markup Format -> Assemble Document), Docling Document, Export JSON, Markdown, HTML, Figures, ..., Chunking for RAG | Relationships: PDF and images flow into the PDF Pipeline (Build stage), which includes parsing pages, OCR, layout analysis, table structure, and document assembly.; Markup formats (md, html, AsciiDoc, docx, pptx, xlsx) flow into the Simple Pipeline (Build stage), which includes parsing markup and assembling the document.; Both pipelines feed into the Docling Document (Enrich stage).; The Docling Document feeds into the Use stage for export and RAG chunking. | Confidence: 0.962

Flow chart

| Source                               | Relationship   | Target                               |
|--------------------------------------|----------------|--------------------------------------|
| PDF / images                         | leads_to       | PDF Pipeline                         |
| Input formats                        | leads_to       | Simple Pipeline                      |
| PDF Pipeline                         | leads_to       | Docling Document                     |
| Simple Pipeline                      | leads_to       | Docling Document                     |
| Docling Document                     | leads_to       | Export JSON, Markdown, HTML, Figures |
| Export JSON, Markdown, HTML, Figures | leads_to       | Chunking for RAG                     |

Figure 1: Sketch of Docling's pipelines and usage model. Both PDF pipeline and simple pipeline build up a DoclingDocument representation, which can be further enriched. Downstream applications can utilize Docling's API to inspect, export, or chunk the document for various purposes.

to hallucinations, conversion quality, time-to-solution, and compute resource requirements.

The most popular conversion tools today leverage vision-language models (VLMs), which process page images to text and markup directly. Among proprietary solutions, prominent examples include GPT-4 (OpenAI), Claude (Anthropic), and Gemini (Google). In the open-source domain, LLaVA-based models, such as LLaVA-next, are noteworthy. However, all generative AI-based models face two significant challenges. First, they are prone to hallucinations, i.e., their output may contain false information which is not present in the source document — a critical issue when faithful transcription of document content is required. Second, these models demand substantial computational resources, making the conversion process expensive. Consequently, VLM-based tools are typically offered as SaaS, with compute-intensive operations performed remotely in the cloud.

A second category of solutions prioritizes on-premises deployment, either as Web APIs or as libraries. Examples include Adobe Acrobat, Grobid, Maker, MinerU, Unstructured, and others. These solutions often rely on multiple specialized models, such as OCR, layout analysis, and table recognition models. Docling falls into this category, leveraging modular, task-specific models which recover document structures and features only. All text content is taken from the programmatic PDF or transcribed through OCR methods. This design ensures faithful conversion, without the risk of generating false content. However, it necessitates maintaining a diverse set of models for different document components, such as formulas or figures.

Within this category, Docling distinguishes itself through its permissive MIT license, allowing organizations to integrate Docling into their solutions without incurring licensing fees or adopting restrictive licenses (e.g., GPL). Addi-

tionally, Docling offers highly accurate, resource-efficient, and fast models, making it well-suited for integration with many standard frameworks.

In summary, Docling stands out as a cost-effective, accurate and transparent open-source library with a permissive license, offering a reliable and flexible solution for document conversion.

## 3 Design and Architecture

Docling is designed in a modular fashion with extensibility in mind, and it builds on three main concepts: pipelines, parser backends, and the DoclingDocument data model as its centerpiece (see Figure 1). Pipelines and parser backends share the responsibility of constructing and enriching a DoclingDocument representation from any supported input format. The DoclingDocument data model with its APIs enable inspection, export, and downstream processing for various applications, such as RAG.

## 3.1 Docling Document

Docling v2 introduces a unified document representation, DoclingDocument, as a Pydantic data model that can express various common document features, such as:

- • Text, Tables, Pictures, Captions, Lists, and more.

- • Document hierarchy with sections and groups.

- • Disambiguation between main body and headers, footers (furniture).

- • Layout information (i.e., bounding boxes) for all items, if available.

- • Provenance information (i.e., page numbers, document origin).