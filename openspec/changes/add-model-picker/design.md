# Design

## Context

See proposal.md for the motivation. `Zugang.modelle()` already loads and filters the provider's list without a key. Each provider has its own model names, so the setting for the model exists once per provider.

## Goals / Non-Goals

**Goals:** a teacher can compare prices and choose without knowing what a token is, and a problem with the list never blocks the other settings.

**Non-Goals:** recommending a model. The app has no measured data on quality.

## Decisions

### Price for a typical worksheet, not per million tokens

| Option | Assessment |
|---|---|
| **Expected price of a worksheet with 4 tasks at three levels** | Comparable at a glance, uses the same estimate as the price before sending, and includes the extra cost of models that always reason |
| Price per million tokens | Exact, but means nothing to a teacher. `uebung modelle` still shows it |

The choice for the review shows the price of reviewing that worksheet. Both lists are sorted by the price they show.

### Load the list when the settings are opened

Loading at the start would slow down every start and fail without internet. A button would be one more step. If loading fails, the reason is shown, the saved choice stays, and everything else can be saved. Opening the settings again tries again.

### An empty setting means the same model

`pruefmodell_<provider>` is empty by default. A teacher who later changes the model for creating then also changes the review, as long as no separate one was chosen.

### A missing review model does not block creating

Providers remove models. If the saved model for creating is gone, nothing can be sent and the message points to the settings. If only the review model is gone, the worksheet can still be created, and the message appears in place of the price of the review.

### Only models that answer directly

OpenRouter lists variants ending in `:batch` that work only through its batch interface. They look half as expensive and would be near the top. The list names the supported endpoints, so the app leaves out models without chat completions. If an entry names no endpoints, it is kept.

## Risks / Trade-offs

- The cheapest model is first and may be poor → the note under the choice says that very cheap models may make more mistakes.
- The typical price is an estimate → the real estimate for each request is still shown before sending.
