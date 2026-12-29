# Design

## Decisions

- One request. The model returns new texts for title, instruction, extra text and questions, and a list of difficult words with short explanations. The app keeps solutions, points, drawings and pictures from the original.
- If a rewritten question has other numbers than the original, the original question is kept and the teacher is told.
- Only the word list: the answer contains only the list, which keeps it short and cheap.
- The result is stored as its own sheet in a new folder.
- Tasks are matched by `nr`. Numbers, formulas and gap counts are compared in every rewritten field; on a difference the original field is kept and reported.
- For language subjects the teacher is warned that the wording may be what is tested.
- Same size estimate and partial cache as versions, with an allowance for the word list.
