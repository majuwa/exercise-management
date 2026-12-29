# Spec Delta

## Purpose

Let an AI critically review created worksheets, their solutions and slides, and let the teacher decide on each finding.

## ADDED Requirements

### Requirement: Optional review when creating
The system SHALL offer a review by an AI when a worksheet or slides are created, SHALL show its expected price before sending, and SHALL be off until the teacher turns it on.

#### Scenario: Review turned on
- **WHEN** the teacher turns on the review and creates a worksheet
- **THEN** the worksheet appears together with the findings of the review

#### Scenario: Review turned off
- **WHEN** the teacher creates slides without the review
- **THEN** no request for a review is sent

### Requirement: Review of finished work
The system SHALL let the teacher start a review for an existing worksheet or slide deck, and SHALL show the price and the request before sending.

#### Scenario: Review after editing
- **WHEN** the teacher edits a worksheet, starts the review and confirms the price
- **THEN** the current version is reviewed and its findings replace the earlier ones

### Requirement: Review solutions
The system SHALL include the solutions in the review of worksheets and slides, and SHALL ask the reviewer to solve every part before comparing.

#### Scenario: Wrong solution of a word problem
- **WHEN** the reviewer finds that a solution is wrong
- **THEN** the finding names the task, level and part and, if possible, a corrected solution

### Requirement: Teacher decides
The system SHALL NOT change a worksheet or slides because of a review until the teacher accepts a finding. Accepting SHALL update all files at no cost.

#### Scenario: Accept a finding
- **WHEN** the teacher accepts a finding with a corrected solution
- **THEN** the solution is replaced, the PDF with the solutions is made again and the finding disappears

#### Scenario: Dismiss a finding
- **WHEN** the teacher dismisses a finding
- **THEN** it disappears and nothing else changes

#### Scenario: Text changed since the review
- **WHEN** the teacher has changed the text a finding refers to
- **THEN** the finding is no longer offered

### Requirement: Editable review descriptions
The system SHALL let the teacher edit in the settings what the reviewer looks for, separately for worksheets, solutions and slides, and SHALL offer to restore the built-in descriptions.

#### Scenario: Own description
- **WHEN** the teacher changes the description for worksheets and saves it
- **THEN** the next review of a worksheet uses it

### Requirement: Failed review loses nothing
The system SHALL save the created files before the review, respect the monthly limit for the review, and report a failed or unreadable review as failed.

#### Scenario: Unreadable answer
- **WHEN** the answer of the reviewer cannot be read
- **THEN** the worksheet is kept and the app says that the review failed

#### Scenario: Limit reached
- **WHEN** the review could exceed the monthly limit
- **THEN** the worksheet is kept, no review is sent and the app says so
