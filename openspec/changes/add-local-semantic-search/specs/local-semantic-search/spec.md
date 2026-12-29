# Spec Delta

## ADDED Requirements

### Requirement: Search by meaning on this computer
The system SHALL, when the search by meaning is on, rank tasks and curriculum standards by meaning together with the word search, and SHALL NOT send any text of the collection, the curriculum or the request for it.

#### Scenario: No common word
- **WHEN** the teacher asks for "Wahrscheinlichkeit" and the collection has a task about throwing a dice
- **THEN** the task is found although it does not contain the word

#### Scenario: Rare word
- **WHEN** the teacher searches for a name that stands in one task
- **THEN** this task is found

### Requirement: Turn on and off
The system SHALL keep the search by meaning off until the teacher turns it on, SHALL show the size of the download before, and SHALL delete the model and the vectors when it is turned off.

#### Scenario: Turn on
- **WHEN** the teacher turns it on
- **THEN** the model is downloaded with visible progress, and all existing tasks and curricula are prepared

#### Scenario: Download fails
- **WHEN** the download stops or a file is not the expected one
- **THEN** a message says so, the file is not used, and the word search keeps working

### Requirement: Keep up with the collection
The system SHALL prepare new and changed tasks when they are read, compute each text only once, and delete the vectors of removed tasks.

#### Scenario: Folder read again
- **WHEN** one of many files has changed
- **THEN** only its new tasks are computed
