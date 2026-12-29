# Proposal

## Why

The word search only finds tasks and standards that share a word with the request. "Wahrscheinlichkeit" does not find a task about throwing dice, and "Rabatt" does not find the standard about percentages. The teacher wants a search by meaning that runs on the Mac.

## What Changes

- An optional search by meaning, next to the word search. It is off until the teacher turns it on.
- Turning it on downloads a language model once (about 210 MB). After that it works offline and free of charge.
- It ranks the tasks of the collection and the curriculum standards.

Out of scope: embeddings from an online provider, and search in pictures and diagrams. The design records what the research found for both.

## Capabilities

### New Capabilities

- `local-semantic-search`: finding tasks and standards by meaning on the teacher's computer.

### Modified Capabilities

None.

## Impact

- New dependencies: `onnxruntime`, `tokenizers`, `numpy` (about 110 MB installed).
- New files in the data folder: `modelle/` and `vektoren.sqlite`.
- One new address: `huggingface.co`, only for the download of the model.
