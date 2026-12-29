# Spec Delta

## Purpose

Against copying, and for pupils who missed an exam, teachers need the same exam with other numbers.

## ADDED Requirements

### Requirement: Second version
The system SHALL create a version of a finished exam or worksheet with the same number of tasks, parts and points and other values.

#### Scenario: Group B
- **WHEN** the teacher creates a group B of an exam
- **THEN** a new folder holds PDFs marked B, the original's PDFs are marked A and both have the same totals

#### Scenario: Missing task
- **WHEN** the model returns too few tasks twice
- **THEN** no version is saved and the teacher is told
