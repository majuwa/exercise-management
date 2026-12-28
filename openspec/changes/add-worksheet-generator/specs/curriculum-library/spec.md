# Spec Delta

## Purpose

Gives the teacher the official Baden-Württemberg standards for their subject as selectable, word-for-word entries, without spending any model tokens.

## ADDED Requirements

### Requirement: Import a curriculum from the official website
The system SHALL load the content standards of a chosen Sekundarstufe I subject from bildungsplaene-bw.de and store them locally, without using a model.

#### Scenario: Successful import
- **WHEN** the teacher imports a Sekundarstufe I subject
- **THEN** its standards are listed by class band and competence area, with number, wording and level (G, M, E)

#### Scenario: Standard shared by several levels
- **WHEN** one table cell in the curriculum covers more than one level
- **THEN** the standard is listed for each of those levels

#### Scenario: Formulas
- **WHEN** a standard contains a formula
- **THEN** the formula is kept and shown typeset

#### Scenario: Website not reachable
- **WHEN** the website cannot be reached or its structure is not recognised
- **THEN** curricula that are already imported stay usable and the system offers the PDF import

### Requirement: Import a curriculum PDF
The system SHALL import a Bildungsplan PDF supplied by the teacher when the website cannot be used, without sending it to a model.

#### Scenario: PDF supplied by the teacher
- **WHEN** the teacher selects a downloaded Bildungsplan PDF
- **THEN** its standards are listed in the same way as after a website import

### Requirement: Never guess the wording
The system SHALL check each import for consistency and SHALL show every standard it could not read reliably as unconfirmed.

#### Scenario: Gap in the numbering
- **WHEN** the imported standards of a competence area skip a number
- **THEN** the import report names the area and links to its source

#### Scenario: Unconfirmed standard selected
- **WHEN** the teacher selects an unconfirmed standard
- **THEN** the system asks them to confirm or correct the wording before it can be used

### Requirement: Reuse converted curricula
The system SHALL accept curricula already stored as Markdown in the teacher's `Unterricht` folder.

#### Scenario: Existing Markdown curriculum
- **WHEN** the data folder contains a converted curriculum for a subject
- **THEN** the subject is available without importing it again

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
