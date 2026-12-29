# Proposal

## Why

The app knows which models the provider offers and what they cost, but only the command line shows them. A teacher who works in the window cannot see or change the model. The AI review also has to use the model that wrote the content, and that model can miss its own mistakes.

## What Changes

- The settings window shows the suitable models of the chosen provider with their price for a typical worksheet, cheapest first and searchable.
- A second choice sets the model for the AI review. By default it is the same model.
- The price of the review names its model, wherever the price is shown.
- The command line gets `uebung einstellen --pruefmodell`.
- Models that OpenRouter offers only for batch jobs are no longer listed, because they cannot answer the app's requests.

Out of scope: a rating of how good a model is, a different provider for the review, and a separate model for slides.

## Capabilities

### New Capabilities

- `model-choice`: choose the models for creating and for reviewing, with prices.

### Modified Capabilities

None.

## Impact

- `einstellungen.py`, `ki.py`, `erzeugen.py`, `dienst.py`, `texte.py`, `gui.py` and `cli.py` are extended. No new dependency.
- Opening the settings loads the public model list of the chosen provider. No key and no content is sent.
- Existing settings stay valid and behave as before.
