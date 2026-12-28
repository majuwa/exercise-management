# Spec Delta

## Purpose

Gives the teacher the official Baden-Württemberg standards for their subject as selectable, word-for-word entries, without spending any model tokens.

## ADDED Requirements

### Requirement: Import a curriculum PDF
The system SHALL read a Bildungsplan PDF supplied by the teacher and store its content standards locally, without sending the PDF or its text to a model.

#### Scenario: Successful import
- **WHEN** the teacher imports the PDF of a Sekundarstufe I subject
- **THEN** its standards are listed by class band and competence area, with number, wording and level (G, M, E)

#### Scenario: Standard shared by several levels
- **WHEN** one table cell in the PDF covers more than one level
- **THEN** the standard is listed for each of those levels

### Requirement: Never guess the wording
The system SHALL check each import for consistency and SHALL show every standard it could not read reliably as unconfirmed.

#### Scenario: Gap in the numbering
- **WHEN** the imported standards of a competence area skip a number
- **THEN** the import report names the area and the PDF page to check

#### Scenario: Unconfirmed standard selected
- **WHEN** the teacher selects an unconfirmed standard
- **THEN** the system asks them to confirm or correct the wording before it can be used

### Requirement: Reuse converted curricula
The system SHALL accept curricula already stored as Markdown in the teacher's `Unterricht` folder.

#### Scenario: Existing Markdown curriculum
- **WHEN** the data folder contains a converted curriculum for a subject
- **THEN** the subject is available without importing its PDF again

### Requirement: Show the curriculum version
The system SHALL store and show which version of the Bildungsplan each subject was imported from.

#### Scenario: Two versions of one subject
- **WHEN** the teacher has imported two versions of a subject
- **THEN** both are selectable and each is labelled with its version

### Requirement: Browse and select standards
The system SHALL let the teacher filter standards by subject, class band and level, search their text, and select several.

#### Scenario: Search
- **WHEN** the teacher filters by class band 5/6 and searches for "Brüche"
- **THEN** only matching standards of that class band are shown
