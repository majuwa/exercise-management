# Spec Delta

## Purpose

Teachers want to change sheets in Word and share them with colleagues.

## ADDED Requirements

### Requirement: Save as Word
The system SHALL write Word files with the same content as the PDFs.

#### Scenario: Exam
- **WHEN** the teacher saves an exam as Word
- **THEN** each level file shows points and the solutions file shows the grading key

#### Scenario: Changed file
- **WHEN** a Word file was edited and is exported again
- **THEN** the edited file stays and a new one is written
