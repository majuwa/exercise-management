# Spec Delta

## Purpose

Let the teacher choose the AI models for creating and for reviewing, with prices that can be compared.

## ADDED Requirements

### Requirement: Choose a model with its price
The system SHALL show in the settings window the suitable models of the chosen provider with the expected price of a typical worksheet, cheapest first, and SHALL let the teacher search and choose one. This SHALL NOT require an API key.

#### Scenario: Choose another model
- **WHEN** the teacher chooses a model and saves
- **THEN** the next worksheet is created with it and its price is shown before sending

#### Scenario: Change the provider
- **WHEN** the teacher selects the other provider
- **THEN** the models of that provider are shown, with the choice saved for it

### Requirement: Separate model for the review
The system SHALL let the teacher choose a different model for the AI review, and SHALL use the model for creating until one is chosen. The price of the review SHALL name its model.

#### Scenario: Different review model
- **WHEN** the teacher has chosen a model for the review and creates a worksheet with the review
- **THEN** the worksheet comes from the first model and the review from the second

#### Scenario: No separate choice
- **WHEN** no model for the review is chosen
- **THEN** the review uses the model for creating

### Requirement: Only usable models
The system SHALL list only models that can answer the app's requests directly.

#### Scenario: Batch variant
- **WHEN** the provider lists a variant that works only for batch jobs
- **THEN** it is not offered

### Requirement: Problems with the list
The system SHALL keep the saved choice and all other settings usable when the list cannot be loaded or no longer contains the saved model.

#### Scenario: No internet
- **WHEN** the list cannot be loaded
- **THEN** the reason is shown and the other settings can still be saved

#### Scenario: Review model removed
- **WHEN** the saved model for the review is no longer offered
- **THEN** a worksheet can still be created, and the app says that the review model is not available
