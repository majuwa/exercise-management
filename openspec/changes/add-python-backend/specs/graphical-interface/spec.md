# Spec Delta

## ADDED Requirements

### Requirement: Work without the command line
The system SHALL offer a window for loading curricula, reading worksheets, creating a worksheet, checking and editing it, and opening its PDFs.

#### Scenario: From folder to PDF
- **WHEN** the teacher reads a folder, enters a request and confirms the choice
- **THEN** the finished worksheet appears with a preview and its PDFs are saved

#### Scenario: Correct a mistake
- **WHEN** the teacher edits a wrong solution and saves
- **THEN** the PDFs are typeset again without using a model

### Requirement: Send what is shown
The system SHALL send only the request that is currently shown.

#### Scenario: Choice changed
- **WHEN** the teacher deselects a template
- **THEN** creating is disabled until the request and its cost have been updated

### Requirement: Local access only
The system SHALL accept only its own window or browser page.

#### Scenario: Address without the key
- **WHEN** a page is opened without the key of the current start
- **THEN** no data is shown

### Requirement: Choose the language
The system SHALL show its window and messages in German or English, as chosen in the settings. Worksheets SHALL NOT change with this setting.

#### Scenario: Switch to English
- **WHEN** the teacher chooses English in the settings
- **THEN** the window appears in English immediately and after the next start
