# Design

## Decisions

- One request sends the finished work and receives the same structure (same schema as creating). Points, writing lines, pictures and the grading key are copied from the original by the app, not taken from the answer.
- A returned task must have the same number of parts per level; otherwise it is requested once more. A part whose question came back unchanged is reported as a warning. If a task is still missing, nothing is saved as a version, because an incomplete version B would be unfair.
- The version is stored in its own folder with `gruppe` set; the original gets "A" and its PDFs are made again. A retake has no group letter.
- Alternative rejected: asking for A and B when creating. The teacher could not correct A first.
- Tasks are matched by a required `nr`, not by position. A retry sends only the missing original tasks. Duplicate numbers and wrong part counts are rejected.
- Drawings and the notes on points come from the answer, because they contain values. A task with a picture keeps the values the picture shows, and the teacher is told to check it.
- The request hash includes the kind, rules, schema and version type. A further version of the same type skips the cache.
- The price is estimated from the real number of parts of the original.
- Valid tasks of an incomplete answer are cached as a partial result, so a new attempt pays only for the missing ones.
