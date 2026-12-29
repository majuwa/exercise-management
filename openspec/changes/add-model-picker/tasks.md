# Tasks

## 1. Models

- [x] 1.1 Leave out models without chat completions; verify with a sample entry
- [x] 1.2 Add the setting for the review model and use it for price and review; verify that the review is sent to it and that a missing one does not block creating

## 2. Interfaces

- [x] 2.1 Add both choices with prices to the settings window; verify with simulated clicks, including a change of provider and a failed list
- [x] 2.2 Add `--pruefmodell`; verify through the command line

## 3. Documentation

- [x] 3.1 Extend both user guides with new screenshots, and the developer guide; verify every step in the demo

## 4. Whole path

- [ ] 4.1 Run all tests on Linux and macOS; verify that both CI jobs pass
- [ ] 4.2 Load the real list of both providers; verify names and prices in the window
