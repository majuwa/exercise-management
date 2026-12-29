# Design

## Decisions

- Three requests with the existing kinds, slides first. The titles and key points of the slides go into the worksheet request, and the worksheet's task titles into the homework request. This reuses all checking and retry code; one combined answer would be long, fragile and save only a little input.
- Before the first request, the highest total price must fit into the monthly limit. If a later step fails, what exists is kept and the teacher is told which part is missing.
- The three results are ordinary folders with a common name.
- The text passed from one step to the next is cut to a fixed length, and the shown maximum assumes that length, one repeat per step and the review if switched on. The preview marks the part that is filled in later.
- Finished parts are cached, so repeating after a failure pays only for the missing part.
