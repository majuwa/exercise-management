# Spec Delta

## ADDED Requirements

### Requirement: Read folders of worksheets
The system SHALL read PDF, DOCX, DOC, PPTX, PPT, Markdown and text files from given folders, split them into tasks, and keep equations and automatic numbers.

#### Scenario: Mixed folder
- **WHEN** the teacher reads a folder that also contains a scan
- **THEN** the readable files are added and the scan is named with the reason

#### Scenario: Repeated reading
- **WHEN** the same folder is read again
- **THEN** unchanged files are skipped and changed files replace their old tasks

### Requirement: Leave the choice of templates to the teacher
The system SHALL allow every task in the collection as a template, whatever its source, and SHALL show the chosen templates before sending.

#### Scenario: Matching tasks
- **WHEN** tasks in the collection match a request
- **THEN** the best ones are chosen as templates, and the teacher can replace them or cancel before anything is sent

### Requirement: Settings file in a folder
The system SHALL read subject and class from `uebung.toml` in a worksheet folder, let subfolders override them, and create every worksheet listed in the file with one command.

#### Scenario: Subfolder with its own file
- **WHEN** a folder is set to class 6 and a subfolder to class 7
- **THEN** tasks from the subfolder are only offered for class 7

#### Scenario: Mistake in the file
- **WHEN** the file contains an unknown or missing setting
- **THEN** the system names it and sends nothing
