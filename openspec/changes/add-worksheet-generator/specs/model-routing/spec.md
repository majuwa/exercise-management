# Spec Delta

## Purpose

Connects the app to a model through a provider the teacher chooses, while keeping the key safe, the data protected, and the cost visible.

## ADDED Requirements

### Requirement: Choose the provider
The system SHALL support Eden AI and OpenRouter and let the teacher switch provider and model in the settings.

#### Scenario: Switch provider
- **WHEN** the teacher switches from Eden AI to OpenRouter and enters a key
- **THEN** the next request goes to OpenRouter and saved worksheets are unchanged

### Requirement: Store keys securely
The system SHALL store provider keys only encrypted, protected by the operating system's keychain, and SHALL NOT write them in plain text to files, logs or the interface.

#### Scenario: Saved key
- **WHEN** the teacher reopens the settings after saving a key
- **THEN** the page shows that a key exists but not the key itself

#### Scenario: No keychain
- **WHEN** the operating system offers no secure storage
- **THEN** the key is kept only until the app is closed

### Requirement: Process data in the EU by default
The system SHALL use the EU endpoint of Eden AI by default and SHALL show when a chosen setup does not guarantee processing in the EU.

#### Scenario: Model not available in the EU
- **WHEN** the EU endpoint does not offer the chosen model
- **THEN** the request fails with an explanation and is not sent elsewhere

### Requirement: Avoid providers that keep data
The system SHALL ask OpenRouter to use only providers that do not collect the submitted data.

#### Scenario: OpenRouter request
- **WHEN** a request is sent through OpenRouter
- **THEN** it excludes providers that collect data

### Requirement: Warn about personal data
The system SHALL remind the teacher next to the instruction field not to enter pupils' personal data.

#### Scenario: Write an instruction
- **WHEN** the teacher opens the form for a new worksheet
- **THEN** the reminder is visible beside the instruction field

### Requirement: Show cost before and after
The system SHALL show an estimated cost before each request and the token use and cost afterwards, marking calculated costs as estimates.

#### Scenario: Before sending
- **WHEN** the teacher has made a selection
- **THEN** the estimated tokens and cost are shown next to the generate button

### Requirement: Enforce a monthly limit
The system SHALL let the teacher set a monthly spending limit and SHALL block requests whose estimated maximum cost would exceed it.

#### Scenario: Limit reached
- **WHEN** a request could exceed the remaining monthly amount
- **THEN** it is not sent and the system shows the remaining amount

### Requirement: Do not pay twice
The system SHALL reuse the saved result when an identical request is repeated, unless the teacher asks for a new variant.

#### Scenario: Same request
- **WHEN** the teacher sends the same request again
- **THEN** the saved result is shown without a model call
