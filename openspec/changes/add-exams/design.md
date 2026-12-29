# Design

## Context

See proposal.md for the motivation. The rules for schools in Baden-Württemberg leave the design of an exam to the teacher:

- The ministry's [handout on assessment at Gemeinschaftsschulen](https://km.baden-wuerttemberg.de/fileadmin/redaktion/m-km/intern/PDF/Publikationen/Gemeinschaftsschule/2017_Leistungsfeststellung__Leistungsbeurteilung_und_Leistungsr%C3%BCckmeldung__an_Gemeinschaftsschulen.pdf) (2017) names separate exams for each level as one of four options. The level should be stated, and the working time should be the same for all. Feedback can be given as points, percentages or grades. There is no fixed factor for converting between levels.
- The [Notenbildungsverordnung](https://www.teachsam.de/politik/brd_pols/strukturprinzipien/rechtsstaat/brd_gesetze/Schulrecht/Bad.-Wuerttmbg/schulrecht_bawue_nv_txt.htm) contains no grading key.

Both were read as a machine-made summary, not in full.

## Goals / Non-Goals

**Goals:** an exam that can be printed and marked, one paid request, the same path as a worksheet.

**Non-Goals:** deciding on grades, managing results.

## Decisions

### A worksheet with extra fields, not a third format

| Option | Assessment |
|---|---|
| **`Blatt` with the field `arbeit`, `Item` with points** | Preview, editing, deleting, review and PDFs work without a second version. Old files still load |
| Own class and file, like slides | Most of the worksheet code would exist twice |

### The model gives points for each part, the app adds up

Models make mistakes when adding, and totals must stay right after editing. So the schema has only `p` (points) and `b` (what they are for) for each part. `l` stays a plain result, so that the app can still recalculate it. Tasks without points count as incomplete and are requested once more, as for worksheets.

### Rules for the model

Three choices are ours and can be changed in `REGELN_ARBEIT`: about 30 % of the points for reproducing, 50 % for applying and 20 % for transferring, one point for two minutes, and the same points for a task at every level. The app shows the totals but does not enforce them.

### Grading key as a setting

Schools agree on their own key, so it is five percentages and not a fixed formula. The default 90, 70, 50, 30, 10 is a linear key. Limits are rounded up to half points. The key is not sent to the model.

### Custom layouts

Custom layouts are copies and may be older than exams. They would print an exam without points and without an error. If a layout does not mention `daten.arbeit`, the built-in one is used.

## Risks / Trade-offs

- The exam may be too long or too hard → the review checks it, and the guide tells the teacher to work through it once.
- Quality with a real model is unknown → task 4.2.
- Notes on points make the answer longer than for a worksheet → they are limited to a few words and left out for a single point.
