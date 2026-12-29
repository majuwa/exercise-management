# Spec Delta

## Purpose

Produces clean, printable A4 worksheets and matching solutions on the teacher's computer, independent of the model that wrote the tasks.

## ADDED Requirements

### Requirement: Export worksheets as PDF
The system SHALL create an A4 PDF for each chosen level with title, name and date lines, numbered tasks and room for answers.

#### Scenario: Export three levels
- **WHEN** the teacher exports a worksheet with G, M and E
- **THEN** one PDF per level is saved in the data folder

### Requirement: Separate solutions
The system SHALL export solutions as a separate PDF that uses the same numbering as the worksheet.

#### Scenario: Solutions file
- **WHEN** the teacher exports a worksheet
- **THEN** the solutions are in their own file and do not appear in any pupil PDF

### Requirement: Create PDFs locally
The system SHALL create PDFs without an internet connection and without using a model.

#### Scenario: Change the layout
- **WHEN** the teacher changes the font size and exports again
- **THEN** a new PDF is created at no cost

### Requirement: Typeset formulas
The system SHALL typeset mathematical formulas in tasks and solutions.

#### Scenario: Fraction
- **WHEN** a task contains a fraction
- **THEN** the PDF shows it with a horizontal fraction bar

### Requirement: Treat generated text as text
The system SHALL print generated text literally, so that no characters in it can act as layout commands or read local files.

#### Scenario: Special characters
- **WHEN** a solution consists only of the character "="
- **THEN** the PDF shows "="

### Requirement: Choose how levels are shown
The system SHALL let the teacher choose whether the pupil PDF names the level, uses a neutral symbol, or shows nothing.

#### Scenario: Neutral symbol
- **WHEN** the teacher chooses the neutral symbol
- **THEN** the pupil PDF does not contain the level letter
