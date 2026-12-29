# Spec Delta

## Purpose

Create slides for one lesson from a teacher's request, their own worksheets and the curriculum, as files the teacher can present and change.

## ADDED Requirements

### Requirement: Create slides from a request
The system SHALL create a slide deck from the same inputs as a worksheet: request, subject, class, levels, standards and templates. The teacher SHALL be able to choose 4 to 15 slides, not counting the title slide, solution slides and continuation slides.

#### Scenario: Deck for a lesson
- **WHEN** the teacher chooses slides, asks for "Brüche addieren" with levels G, M and E and confirms
- **THEN** a deck is created that starts with a title slide and contains at least one slide with tasks for G, M and E

### Requirement: Show and limit cost
The system SHALL show the full request and its expected and highest price before sending, use one paid request per deck, repeat at most once for missing slides, respect the monthly limit, and reuse the result of an identical request.

#### Scenario: Limit reached
- **WHEN** a request for slides could exceed the monthly limit
- **THEN** nothing is sent

#### Scenario: Same request again
- **WHEN** the teacher sends an identical request for slides
- **THEN** the stored deck is used at no cost

### Requirement: Editable PowerPoint file and PDF
The system SHALL save each deck as a PowerPoint file and as a PDF with the same slides in the same order. In the PowerPoint file, text SHALL be editable text, titles SHALL be recognised as slide titles, and supported formulas SHALL be editable equations.

#### Scenario: Change a slide in PowerPoint
- **WHEN** the teacher opens the file in PowerPoint
- **THEN** titles, text and formulas can be edited like those typed in PowerPoint

#### Scenario: Program without equation support
- **WHEN** a program cannot show PowerPoint equations
- **THEN** the formula appears as readable text, such as 1/2 + 1/3

#### Scenario: Unknown formula
- **WHEN** a formula uses notation the app does not know
- **THEN** both files show it as the text that was written

### Requirement: Solutions stay separate
The system SHALL place solutions on their own slide after the tasks, never on the task slide, and SHALL create this slide without a model.

#### Scenario: Tasks are shown to the class
- **WHEN** a slide with tasks is presented
- **THEN** no solution is visible until the next slide

### Requirement: Readable slides
The system SHALL continue content that does not fit on another slide with the same title instead of cutting it off or making it too small to read.

#### Scenario: Long explanation
- **WHEN** an explanation is too long for one slide
- **THEN** it continues on a second slide with the same title

### Requirement: Speaker notes
The system SHALL give each content slide short notes for the teacher. The PowerPoint file SHALL contain them as speaker notes, and the PDF SHALL not contain them.

#### Scenario: Presenting
- **WHEN** the teacher opens the presenter view
- **THEN** the notes are visible there and not on the slide

### Requirement: Check results
The system SHALL recompute simple calculations in tasks and report wrong solutions to the teacher, but SHALL NOT print the warning on a slide.

#### Scenario: Wrong solution
- **WHEN** a solution does not match its calculation
- **THEN** the app names the slide and task, and the slide itself shows no warning

### Requirement: Edit slides in the app
The system SHALL show a preview of all slides and let the teacher edit and delete single slides without using a model.

#### Scenario: Correct a slide
- **WHEN** the teacher changes a slide in the app and saves
- **THEN** preview, PowerPoint file and PDF show the change at no cost

### Requirement: Keep the teacher's own changes
The system SHALL NOT overwrite a PowerPoint file that was changed outside the app.

#### Scenario: File changed in PowerPoint
- **WHEN** the teacher has changed the PowerPoint file and then edits a slide in the app
- **THEN** the changed file stays as it is, a new file is created next to it, and the app says so

### Requirement: Read presentations with formulas
The system SHALL read text boxes that contain PowerPoint equations when a presentation is added to the collection.

#### Scenario: Deck as a source
- **WHEN** a deck created by the app is read into the collection
- **THEN** its text and formulas are found by the search
