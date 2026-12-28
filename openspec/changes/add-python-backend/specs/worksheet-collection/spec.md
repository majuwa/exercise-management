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

### Requirement: Keep publisher material local
The system SHALL treat files as publisher material unless marked otherwise and SHALL NOT send their text to a model. A publisher mark in `uebung.toml` SHALL win over an origin given for a whole folder.

#### Scenario: Unmarked files match a request
- **WHEN** only unmarked tasks match a request
- **THEN** none of them is sent and the system says how many were left out

### Requirement: Settings file in a folder
The system SHALL read subject, class and origin from `uebung.toml` in a worksheet folder, let subfolders override them, and create every worksheet listed in the file with one command.

#### Scenario: Subfolder with textbook pages
- **WHEN** a folder is marked as own material and a subfolder as publisher material
- **THEN** only tasks from outside the subfolder can be sent

#### Scenario: Mistake in the file
- **WHEN** the file contains an unknown or missing setting
- **THEN** the system names it and sends nothing
