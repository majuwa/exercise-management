# Spec Delta

## Purpose

Many existing worksheets are on paper. The app skips photos and scanned PDFs.

## ADDED Requirements

### Requirement: Read photos and scans
The system SHALL recognise the text of photos and scanned PDF pages on the computer.

#### Scenario: Scanned PDF
- **WHEN** a PDF without a text layer is imported
- **THEN** its tasks appear in the collection, marked as recognised

#### Scenario: No recognition available
- **WHEN** neither system recognition nor Tesseract exists
- **THEN** the file is reported with a sentence on what to install

### Requirement: Correct recognised text
The system SHALL let the teacher edit the text of a task in the collection.

#### Scenario: Correct a fraction
- **WHEN** the teacher changes a task's text and saves
- **THEN** search and templates use the new text
