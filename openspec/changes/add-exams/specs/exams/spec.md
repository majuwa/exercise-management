# Spec Delta

## Purpose

Create written exams from a teacher's request, their own worksheets and the curriculum, with points and a grading key.

## ADDED Requirements

### Requirement: Create an exam from a request
The system SHALL create an exam from the same inputs as a worksheet, a working time of 10 to 240 minutes and the permitted aids. It SHALL use one paid request, repeat at most once for incomplete tasks and respect the monthly limit.

#### Scenario: Exam for three levels
- **WHEN** the teacher chooses an exam on "Bruchrechnung" with 45 minutes for G, M and E and confirms
- **THEN** one PDF for each level and one PDF with all solutions are created

#### Scenario: Task without points
- **WHEN** the model returns a task in which a part has no points
- **THEN** the task is requested once more

### Requirement: Print what pupils need
The PDF for each level SHALL show the level, working time, permitted aids, the points of each task and part and the total, and SHALL NOT show solutions, notes on points or the grading key.

#### Scenario: No aids
- **WHEN** the teacher leaves the permitted aids empty
- **THEN** the exam says that no aids are permitted

### Requirement: Help with marking
The solutions PDF SHALL show for each part its points and what they are for, and for each level the grading key converted to points.

#### Scenario: Limits in points
- **WHEN** an exam has 23 points and grade 1 needs 90 percent
- **THEN** the solutions show 21 points as the limit for grade 1

### Requirement: Choose the grading key
The system SHALL let the teacher set the key for new exams and change it for a single exam. An empty key SHALL mean an exam without grades.

#### Scenario: Points only
- **WHEN** the key is empty
- **THEN** the exam has no space for a grade and the solutions show only the total

#### Scenario: Key changed before an identical request
- **WHEN** the teacher changes the key and sends an identical request
- **THEN** the stored exam is used at no cost with the new key

### Requirement: Edit points and details
The system SHALL let the teacher edit points, notes, title, working time, aids and key without a model, and SHALL compute all totals and limits again.

#### Scenario: More points for a part
- **WHEN** the teacher raises the points of one part and saves
- **THEN** the totals and limits in all PDFs match the new points

### Requirement: Never lose points in a custom layout
The system SHALL use the built-in layout for an exam if the chosen custom layout does not support exams.

#### Scenario: Older layout
- **WHEN** an exam is created with a custom layout that does not know exams
- **THEN** the PDFs show all points in the built-in layout

### Requirement: Review exams
The AI review SHALL receive points, notes, working time and aids of an exam and SHALL use a description for exams that the teacher can change.

#### Scenario: Own description
- **WHEN** the teacher changes the description for exams and starts a review of an exam
- **THEN** the changed description is sent
