# Design

## Context

The rules for requests, cost limits, curriculum pages and checking results were already tested in the Electron app and are carried over.

## Goals / Non-Goals

**Goals:** one command from request to PDF, one model call per worksheet, a backend that a later interface can call directly.

**Non-Goals:** a server, a vector database, bundling.

## Decisions

### Backend functions, thin command line

`cli.py` only reads options and prints. Everything else is in modules without output, so an interface can use the same functions.

### Typst instead of Asciidoctor

The request was for "something like Asciidoctor" with custom layouts. Both turn a text source and a template into a PDF.

| | Typst | Asciidoctor PDF |
|---|---|---|
| Installation | One Python package with the compiler inside | Ruby plus gems |
| Formulas | Built in | `asciidoctor-mathematical`, whose native build failed in our test |
| Layout | Full layout language: columns, boxes, writing lines, logos | YAML theme, Ruby code for anything beyond it |

A layout is a folder with `layout.typ`. It receives the worksheet as `daten.json`. Text from the model is passed as data and never run as Typst code. LaTeX formulas go through a small converter that rejects anything it does not know, so an unknown formula appears as plain text.

### Local retrieval without embeddings

This is retrieval followed by generation, the idea behind RAG, but with a local word search instead of a vector database. It compares word stems and parts of compounds, so "Bruchrechnung" finds "Brüche". It costs nothing and works offline. It cannot find pure synonyms. If that turns out to matter with a real collection, embeddings can replace the function `rangfolge`.

At most three tasks and three standards are sent, and at most 4,000 characters of tasks.

### Reading files

- PDF through pdfplumber, with detection of two-column pages.
- DOCX is read directly, because common readers drop equations and automatic numbers.
- PPTX through python-pptx, in reading order from top to bottom.
- DOC and PPT are converted by LibreOffice, or DOC by macOS `textutil`.

### Publisher material

New files count as publisher material until marked otherwise. Such tasks are never sent. The command says how many were left out.

## Risks / Trade-offs

- Automatic choices can be wrong. They are shown before sending and can be replaced with `--aufgabe` and `--standard`.
- Real worksheets have not been tested yet.
