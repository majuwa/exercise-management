# Spec Delta

## Purpose

A lesson needs slides, a worksheet and homework on one topic; today that is three separate runs.

## ADDED Requirements

### Requirement: Create a lesson
The system SHALL create slides, worksheet and homework from one request after showing the total price.

#### Scenario: All three
- **WHEN** the teacher confirms a lesson on fractions
- **THEN** three folders are created

#### Scenario: Limit
- **WHEN** the highest total does not fit the monthly limit
- **THEN** nothing is sent
