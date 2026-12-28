# Spec Delta

## Purpose

Turns selected standards, selected exercises and a short instruction into new tasks with solutions that the teacher can check and change before printing.

## ADDED Requirements

### Requirement: Generate from a selection
The system SHALL generate tasks from at least one selected standard, any number of selected exercises, and a free-text instruction describing what to create and how.

#### Scenario: New tasks from an exercise
- **WHEN** the teacher selects a standard and an exercise and writes "same type, new numbers, football context"
- **THEN** the system returns new tasks with solutions for the chosen levels

#### Scenario: No source exercise
- **WHEN** the teacher selects only standards and writes an instruction
- **THEN** the system generates tasks from the standards and the instruction

### Requirement: Differentiate by level
The system SHALL generate all chosen levels (G, M, E) in one request, using each standard's wording for that level.

#### Scenario: Three levels
- **WHEN** the teacher chooses G, M and E
- **THEN** each level has its own version of every task and its own solutions

### Requirement: Send only what is needed
The system SHALL send only the selected standards, the selected exercise parts, the instruction and fixed generation rules.

#### Scenario: Preview the request
- **WHEN** the teacher opens the request preview
- **THEN** it shows the exact text that will leave the computer

### Requirement: Reject unusable results
The system SHALL check that a result has the expected structure and a solution for every item before showing it.

#### Scenario: Missing solution
- **WHEN** a model returns an item without a solution
- **THEN** the system retries the affected part at most once and then names the problem

### Requirement: Edit and regenerate single tasks
The system SHALL let the teacher edit any task or solution by hand and regenerate one task without changing the others.

#### Scenario: Regenerate one task
- **WHEN** the teacher regenerates task 2 with a new instruction
- **THEN** only task 2 changes, and hand edits to other tasks remain

### Requirement: Remind the teacher to check
The system SHALL mark solutions as unchecked until the teacher confirms them.

#### Scenario: Export before checking
- **WHEN** the teacher exports a sheet with unchecked solutions
- **THEN** the system points this out and still allows the export

### Requirement: Save worksheets
The system SHALL save each worksheet with its standards, instruction and tasks, so that it can be reopened and changed later.

#### Scenario: Reopen offline
- **WHEN** the teacher reopens a saved worksheet without an internet connection
- **THEN** they can edit it and export it again
