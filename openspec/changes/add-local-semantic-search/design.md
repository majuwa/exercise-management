# Design

## Context

A collection holds hundreds to a few thousand tasks, a curriculum about 200 standards. Texts are short and German. The app runs on a MacBook and is installed with one command.

## Goals / Non-Goals

**Goals:** find synonyms and everyday descriptions, keep all texts on the computer, no extra program to install, no extra cost per worksheet.

**Non-Goals:** online embeddings, reading pictures.

## Decisions

### EmbeddingGemma 2, text part, 4 bit

Measured with `backend/tests/suchproben.py`: 59 tasks from ten subjects and 58 requests with known matches, most without a common word. "First" is the share of requests whose best result is right. Times are for one request on 4 cores of a Linux server, not on a Mac.

| Model | Download | Licence | First | Among first 3 (share of matches) | Time |
|---|---|---|---|---|---|
| Word search only | 0 | | 0.29 | 0.34 | |
| **EmbeddingGemma 2, q4** | 207 MB | Apache 2.0 | **0.78** | 0.89 | 29 ms |
| EmbeddingGemma 2, q8 | 346 MB | Apache 2.0 | 0.79 | 0.93 | 139 ms |
| EmbeddingGemma 1 (300M), q4 | 218 MB | Gemma terms | 0.78 | 0.89 | 17 ms |
| multilingual-e5-small | 487 MB | MIT | 0.53 | 0.66 | 4 ms |
| Granite 97M multilingual R2 | 415 MB | Apache 2.0 | 0.43 | 0.55 | 6 ms |
| Granite 97M multilingual R2, q8 | 124 MB | Apache 2.0 | 0.36 | 0.50 | 5 ms |

EmbeddingGemma 2 has the free licence and, with a further download, can place pictures in the same vector space. Not measured: Qwen3-Embedding-0.6B and BGE-M3. Both are larger (about 1.1 to 1.2 GB at 16 bit). Published German scores (MIRACL, nDCG@10) are 57.6 for BGE-M3, 56.6 for EmbeddingGemma 1 and 54.2 for Qwen3-0.6B ([comparison](https://wz-it.com/en/blog/best-embedding-models-german/)), so they promise little for the extra size.

The model must not run in 16-bit floating point, because its values overflow there ([report](https://thejenildgohel.medium.com/embeddinggemma-2-one-on-device-model-for-text-images-audio-and-video-read-the-fine-print-eb829d18bee6)). The 4-bit file avoids this.

### ONNX Runtime in the app instead of Ollama

Ollama, LM Studio and MLX run the same model, but the first two are separate programs the teacher would have to install and keep running, and MLX needs Apple silicon. ONNX Runtime is a normal Python package. Packages exist for Macs with Apple and with Intel processors; for older systems an older version is chosen (1.23.2, checked with the model).

The model files come from a fixed revision and are checked with SHA-256, so stored vectors stay comparable.

### SQLite and a full comparison instead of a vector database

Vectors are stored in `vektoren.sqlite`, keyed by model, area and a hash of the text. Every search compares the request with all vectors. For 10,000 tasks, reading took 52 ms and comparing 2 ms. A vector index pays off only far beyond that.

`sqlite-vec` is still before version 1 and warns of breaking changes, and SQLite's own `vec1` has to be compiled. Both would need loadable extensions, which not every Python on a Mac allows. Chroma, LanceDB or Qdrant would add a large dependency for no gain at this size.

The file is a cache. It can be deleted at any time and is filled again. Vectors of removed or changed tasks are deleted.

### Weighted sum with the word search

Score = 0.8 × meaning + 0.2 × words. The word score is relative to its best hit. The similarity of the model is mapped so that 0.66 counts as no match and 0.85 as a full match. Results below 0.1 are dropped.

Measured on the same requests, reciprocal rank fusion was worse (0.62 first) because it gives the weaker word search the same say. A weighted sum also did better in [a study of fusion methods](https://arxiv.org/pdf/2210.11934). The words keep names and rare terms on top.

Result in the app's own search:

| | First | At least one match in first 3 |
|---|---|---|
| Tasks, words | 28 % | 36 % |
| Tasks, meaning and words | 78 % | 90 % |
| Standards (mathematics V2, 26 requests), words | 46 % | 62 % |
| Standards, meaning and words | 58 % | 81 % |

### Pictures and diagrams

Not built. The app reads no pictures yet, so there is nothing to search. What the research suggests for later:

1. **Keep the picture with its task.** Extract pictures from PDF, Word and PowerPoint and store them with the task they stand next to. The text of the task then finds the picture. This costs nothing and covers most worksheets.
2. **Search the picture itself** with the vision part of EmbeddingGemma 2 (109 MB more at 4 bit). It needs no description by a paid model. Drawn diagrams in PDFs are lines, not pictures, and the page area has to be rendered first.
3. **Describe a picture with a paid model** only when the teacher picks it as a template, because then the model must understand it anyway. The description can be stored and reused.

Studies disagree on whether direct picture embeddings or descriptions work better: [embeddings ahead](https://arxiv.org/html/2511.16654v2) (nDCG@5 0.65 against 0.54, 40 questions on slides), [descriptions slightly ahead](https://arxiv.org/html/2410.21943) (older CLIP model). Models with many vectors per page such as ColPali need about 257 KB per page and are too heavy here.

New diagrams in worksheets should come as data that Typst draws, not as generated pictures, so that labels and values are right.

## Risks / Trade-offs

- The test requests were written for this comparison, and the limits 0.66 and 0.85 were chosen on them. Real worksheets can behave differently.
- Requests that fit nothing still found a weak match in 2 of 6 cases. The teacher sees the choice before anything is sent.
- The model takes about 700 MB of memory while the app is open, after the first search.
- Texts beyond 512 tokens are cut for the comparison. The full text still goes into the word search and the request.
