# Spec Delta

## Purpose

Keeps the teacher's existing exercises in one local place, so that they can be found, selected as a starting point, and used within their usage rights.

## ADDED Requirements

### Requirement: Import exercises
The system SHALL import exercises from PDF, DOCX, Markdown and plain text files and extract their text locally.

#### Scenario: Import a Word file
- **WHEN** the teacher adds a DOCX file with exercises
- **THEN** its text appears in the library and the original file is unchanged

#### Scenario: Scan without text
- **WHEN** the teacher adds a PDF that contains only scanned images
- **THEN** the system says that it found no text and does not add an empty exercise

### Requirement: Select parts of an exercise
The system SHALL let the teacher choose which parts of an imported file to use, so that only those parts are sent to a model.

#### Scenario: One task out of a sheet
- **WHEN** the teacher selects one task from a sheet with eight
- **THEN** the request contains that task and none of the other seven

### Requirement: Record usage rights
The system SHALL require each imported exercise to be marked as own material, openly licensed, or publisher material.

#### Scenario: Missing mark
- **WHEN** the teacher imports a file without choosing a mark
- **THEN** it is treated as publisher material until they choose one

### Requirement: Keep publisher material local
The system SHALL NOT send the text of publisher material to a model.

#### Scenario: Publisher material selected
- **WHEN** the teacher selects publisher material as a starting point
- **THEN** the system explains why its text cannot be sent and offers to describe the task type in the teacher's own words instead

### Requirement: Search exercise text
The system SHALL let the teacher search the text of their exercises locally, without using a model.

#### Scenario: Keyword search
- **WHEN** the teacher searches for "Bruchrechnung" without an internet connection
- **THEN** the exercises containing that word are listed

### Requirement: Tag and find exercises
The system SHALL let the teacher tag exercises with subject, class and topic, and filter by them.

#### Scenario: Filter by class
- **WHEN** the teacher filters by Mathematik and class 6
- **THEN** only exercises with both tags are shown
