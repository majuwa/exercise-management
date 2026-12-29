# Spec Delta

## ADDED Requirements

### Requirement: Custom layouts
The system SHALL typeset worksheets from a layout folder that the teacher can copy and edit, and SHALL typeset an existing worksheet again without using a model.

#### Scenario: School layout
- **WHEN** the teacher copies the standard layout, adds the school's name and typesets a worksheet with it
- **THEN** the PDFs show the school's name

### Requirement: Text stays literal
The system SHALL print text exactly as written and never run it as layout code.

#### Scenario: Special characters
- **WHEN** a title contains `#` or `*`
- **THEN** the PDF shows these characters
