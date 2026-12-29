# Spec Delta

## ADDED Requirements

### Requirement: Choose sources automatically
The system SHALL find matching tasks and curriculum standards for a request locally, and SHALL let the teacher name them instead.

#### Scenario: Related words
- **WHEN** the teacher asks for "Bruchrechnung"
- **THEN** tasks about "Brüche" are chosen and unrelated tasks are not

### Requirement: Show before sending
The system SHALL show the chosen sources and the estimated cost and ask before sending, unless told to skip the question.

#### Scenario: Preview
- **WHEN** the teacher asks for a preview
- **THEN** the full request is shown and nothing is sent

### Requirement: Control cost
The system SHALL use one request per worksheet, repeat at most once for missing tasks, respect a monthly limit, and reuse results of identical requests.

#### Scenario: Limit reached
- **WHEN** a request could exceed the monthly limit
- **THEN** nothing is sent

### Requirement: Check results
The system SHALL recompute simple calculations and point out wrong solutions.

#### Scenario: Wrong solution
- **WHEN** a solution does not match its calculation
- **THEN** the command and the solutions PDF both point it out
