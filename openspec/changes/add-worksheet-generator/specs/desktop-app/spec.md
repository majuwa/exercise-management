# Spec Delta

## Purpose

Lets a teacher install and use the app on a MacBook like any other Mac program, without a terminal or additional software.

## ADDED Requirements

### Requirement: Run as a Mac application
The system SHALL be delivered as a macOS application that runs in its own window and needs no other software.

#### Scenario: First start
- **WHEN** the teacher drags the app into the Applications folder and opens it
- **THEN** the app window appears without a terminal, a browser tab or a further installation

### Requirement: Quit completely
The system SHALL stop all of its background processes when the teacher quits the app.

#### Scenario: Quit
- **WHEN** the teacher quits the app
- **THEN** none of its processes keep running and saved worksheets remain

### Requirement: Start once
The system SHALL run at most once at a time.

#### Scenario: Open twice
- **WHEN** the teacher opens the app while it is already running
- **THEN** the existing window comes to the front

### Requirement: Open files from the app
The system SHALL let the teacher open an exported PDF, or show it in the Finder, from the app window.

#### Scenario: Open a PDF
- **WHEN** the teacher clicks an exported worksheet
- **THEN** it opens in the Mac's default PDF program

### Requirement: Stay closed to other programs
The system SHALL NOT open a network port or accept requests from websites or other programs.

#### Scenario: Website tries to use the app
- **WHEN** a website is open in the teacher's browser while the app is running
- **THEN** it has no way to reach the app or to trigger a model call
