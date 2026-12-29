# Tasks

## 1. Data and request

- [x] 1.1 Add working time, aids, key and points to the data format; verify that stored worksheets still load
- [x] 1.2 Add rules, schema and reading of the answer; verify that tasks without points are requested once more and that requests for worksheets stay unchanged
- [x] 1.3 Compute totals and limits; verify rounding and invalid keys

## 2. Output

- [x] 2.1 Extend the built-in layout; verify the text of the PDFs with and without grades, and the use of an older custom layout
- [x] 2.2 Send points and working time to the review; verify with the simulated provider

## 3. Interfaces

- [x] 3.1 Add the choice, the details dialog, points in the task dialog and the settings to the window; verify with simulated clicks
- [x] 3.2 Add `uebung klassenarbeit` and `--notenschluessel`; verify through the command line
- [x] 3.3 Extend both user guides with screenshots, and the developer guide

## 4. Whole path

- [ ] 4.1 Run all tests on Linux and macOS; verify that both CI jobs pass
- [ ] 4.2 Create an exam with a real key; verify difficulty, length, points and price
