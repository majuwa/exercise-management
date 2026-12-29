# Spec Delta

## Purpose

Many tasks, above all in maths, need a picture or a drawing. The app drops the pictures of the teacher's files and cannot draw.

## ADDED Requirements

### Requirement: Keep pictures from files
The system SHALL keep the pictures of imported PDF, Word and PowerPoint files with the task they belong to.

#### Scenario: Picture in a Word task
- **WHEN** a Word file with a picture in task 2 is imported
- **THEN** the picture is offered with task 2 and no picture marker is sent to the model

### Requirement: Pictures on tasks
The system SHALL let the teacher attach a picture to a task and SHALL print it on the level PDFs at no cost.

#### Scenario: Attach a picture
- **WHEN** the teacher picks a picture for task 1 and saves
- **THEN** all level PDFs show it below the instruction

### Requirement: Drawings from data
The system SHALL draw diagrams from values the model returns when drawings are switched on.

#### Scenario: Number line
- **WHEN** the model returns a number line from 0 to 2 with a point at 1.5
- **THEN** the PDF shows that number line

#### Scenario: Impossible triangle
- **WHEN** the model returns sides 1, 2 and 10
- **THEN** the task is requested once more
