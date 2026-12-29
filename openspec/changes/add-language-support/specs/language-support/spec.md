# Spec Delta

## Purpose

Pupils who are still learning German, or read with difficulty, need the same tasks in simpler words.

## ADDED Requirements

### Requirement: Simpler language and word list
The system SHALL create a version with simpler language and/or a word list without changing tasks or solutions.

#### Scenario: Both
- **WHEN** the teacher creates both for a sheet
- **THEN** the new PDFs contain simpler texts, the word list and unchanged solutions

#### Scenario: Changed number
- **WHEN** the model changes a number in a question
- **THEN** the original question is kept and a note is shown
