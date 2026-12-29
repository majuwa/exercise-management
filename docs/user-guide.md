# User guide

[Deutsch](handbuch.md) · **English**

"Übungsblatt" (exercise sheet) creates new worksheets from your existing worksheets and the Baden-Württemberg curriculum (Bildungsplan). You describe what you want and get one PDF for each of the levels G, M and E, plus one PDF with all solutions. In the same way, you get [exams](#create-an-exam) with points and a grading key, and [slides](#create-slides) for a lesson, as a PowerPoint file and a PDF.

The app starts in German. You switch it to English in the [first step of the setup](#1-switch-to-english). The worksheets, exams and the commands for the Terminal stay in German.

**Contents:** [Overview](#overview) · [What you need](#what-you-need) · [Install](#install) · [Set up once](#set-up-once) · [Create a worksheet](#create-a-worksheet) · [Create an exam](#create-an-exam) · [Create slides](#create-slides) · [Pictures and drawings](#pictures-and-drawings) · [Make more](#make-more-from-a-finished-sheet) · [Word](#save-as-word) · [Whole lesson](#create-a-whole-lesson) · [AI review](#have-it-reviewed-by-the-ai) · [Privacy and copyright](#privacy-and-copyright) · [Costs](#costs) · [Troubleshooting](#troubleshooting) · [Advanced use](#advanced-use)

> **Check every worksheet before you use it.** An AI writes the tasks and solutions, and it makes mistakes. The app only recalculates simple arithmetic itself.
>
> The app has only been tested with a simulated AI. How good the tasks are and what they really cost is unknown. Start with a small amount of credit.

## Overview

This is how a worksheet is made:

1. **Collection:** The app reads your worksheets and splits them into single tasks.
2. **Request:** You write what you want and choose subject, class and levels.
3. **Selection:** The app looks for matching standards in the curriculum and similar tasks in your collection. You see the price and change the selection if something does not fit.
4. **Creation:** The AI writes new tasks with solutions. Your tasks serve as examples.
5. **Checking:** If you like, the AI [reviews the result](#have-it-reviewed-by-the-ai). You look at the worksheet, improve single tasks and print the PDFs.

Reading, searching and making PDFs happen on your Mac, also with the [search by meaning](#5-turn-on-search-by-meaning-optional). A request goes to the AI only when you create or review something.

## What you need

- a Mac with Safari 17.2 or newer (to check, open Safari and choose **Safari > About Safari** in the menu at the top)
- an internet connection
- an account with some credit at [Eden AI](https://app.edenai.run/) or [OpenRouter](https://openrouter.ai/). These services pass your request on to the AI. Eden AI is the default.
- your own worksheets as PDF, Word, PowerPoint or text, or photos and scans of them. You can also work without them. The tasks are then based only on the curriculum and your description.

## Install

There is no version to double-click yet. You need the **Terminal** program once. Open it with ⌘ + Space, type "Terminal" and press Return. A command has finished when an empty input line appears again.

1. Copy this line into the Terminal and press Return:

   ```sh
   curl -LsSf https://astral.sh/uv/install.sh | sh
   ```

   This installs the helper program "uv", which then downloads the app.

2. Close the Terminal and open it again.
3. Copy this line into the Terminal and press Return:

   ```sh
   uv tool install "git+https://github.com/majuwa/exercise-management#subdirectory=backend"
   ```

   If macOS asks for the "command line developer tools", click **Install** and then enter the line again.

4. Start the app:

   ```sh
   uebung start
   ```

The app opens in its own window. Keep the Terminal open while you use it. Next time, you only need step 4.

![The window on first start, already in English](bilder/en/1-start.png)

- **Update:** `uv tool upgrade uebungsblatt`
- **Remove:** `uv tool uninstall uebungsblatt`. Your worksheets are kept. The texts of your collection and the language model in `~/Library/Application Support/uebungsblatt-cli` and the key in the keychain also stay until you delete them.

## Set up once

### 1. Switch to English

Click **Einstellungen** (settings) on the left. Under **Sprache / Language**, choose **English**. The app changes immediately.

### 2. Load the curriculum

1. Click **Settings** on the left, then **Get list of subjects**.
2. Click the **Subject** field, type for example "Mathematik" and choose your subject. The version is in brackets, for example V2. If there are several, check on [bildungsplaene-bw.de](https://www.bildungsplaene-bw.de) which one applies to your class. You can also load several and choose one for each worksheet.
3. Click **Load**. This is free.

![Settings with a loaded curriculum](bilder/en/2-einstellungen.png)

### 3. Enter the API key

The API key is a kind of password that lets the app use your credit.

1. Sign in to [Eden AI](https://app.edenai.run/) and add credit in the billing section.
2. Open the [API Keys](https://app.edenai.run/settings/api-keys) page, create a key and copy it.
3. In the app, go to **Settings** and paste it into **API key**.
4. Check the monthly limit in the field **At most US dollars per month**. The default is 5.
5. Click **Save**. The field is then empty again. The key is now in the keychain, your Mac's password store. If macOS later asks whether the app may use it, agree.

For OpenRouter, you find the keys at [openrouter.ai/keys](https://openrouter.ai/keys). Then choose **OpenRouter** in the app.

### 4. Read in your worksheets

1. Click **Collection**, then **Choose folder**.
2. If you like, enter **Subject** and **Class**. The worksheets are then only offered as templates there. Write the subject in German as in the list of subjects, so `Mathematik` and not "Mathe" or "Maths". The code `M` also works. They apply to all files in the folder and its subfolders.
3. Click **Read in** and check subject and class in the table. If something is wrong, read the file in again with the correct details.

![Collection with tasks that were read in](bilder/en/3-sammlung.png)

*The picture shows the app in a browser. Its own window also has the button **Choose folder** at the top right.*

**Photos and scans.** Scanned PDFs are read like other files. Photos (JPEG, PNG, HEIC) are read when you pick a single photo, or a folder with **Also read photos in the folder** ticked. The text is recognised on your Mac, free of charge, and nothing is sent. Recognition makes mistakes, above all in formulas such as fractions, and it does not read handwriting reliably. Such tasks are marked "please check". Click the task in the table, correct the text, delete any names and click **Save text**. Until you do that, the app never suggests the task as a template on its own.

The app splits each file into single tasks. Your files stay where they are and are not changed. If you add or change files later, read the folder in again. Deleted files stay in the collection. To remove them, use `uebung entfernen` in the Terminal, followed by the path of the file or folder.

### 5. Turn on search by meaning (optional)

Normally the app compares words. "Wahrscheinlichkeit" (probability) then does not find a task about throwing dice. The search by meaning finds it.

1. Go to **Settings** and click **Load and turn on** under **Search by meaning**.
2. Wait until the message "Search by meaning is on" appears. The app loads a language model of about 210 MB and prepares your collection and the curricula. With a large collection this takes a few minutes.

It works on your Mac, free of charge and later without internet. Reading in files takes a little longer. While you use it, the app needs about 700 MB of memory. **Turn off and delete the language model** frees the space again.

### 6. Choose an AI model (optional)

A model is the AI that writes your tasks. One is already set. Under **Settings**, in the section **AI access**, you can choose another one:

1. Click **Model for creating**. The models of your service appear with their price, cheapest first. Type part of a name to search.
2. Under **Model for the AI review**, you can choose a different model for the [review](#have-it-reviewed-by-the-ai). Otherwise the model that writes the tasks also reviews them.
3. Click **Save**.

![Choosing models with their prices](bilder/en/11-modelle.png)

The price is roughly for a worksheet with 4 tasks at three levels, or for its review. The prices in the picture are only examples. The app does not say how good a model is. Very cheap models may make more mistakes. So try a new model with one worksheet first. The choice is kept separately for Eden AI and OpenRouter.

## Create a worksheet

### 1. Describe it

Click **New sheet**, leave **Worksheet** selected and write what you want under **What do you want to create?**. Write in German, because the app compares your description with your worksheets and the curriculum. A clear topic helps, for example "Bruchrechnung, Thema Fußball" (fractions, topic football). Choose the subject, the class, the number of tasks and the levels. Then click **Find matches**.

![Entering a request](bilder/en/4-wunsch.png)

### 2. Check the selection

The app suggests standards from the curriculum and matching tasks from your collection. The best ones are already ticked. Change the selection if something does not fit. If you change the description, class or number of tasks above, click **Find matches** again. Nothing has been sent to the AI so far.

![Suggested standards and templates](bilder/en/5-auswahl.png)

- Move the mouse over a template to see the beginning of its text.
- Next to the button you see the estimated and the highest cost of one request.
- **What is sent?** shows the full text of your request. Only fixed rules for the AI are added to it.

If you tick **Then have it reviewed by the AI**, a [review](#have-it-reviewed-by-the-ai) follows. Its price appears next to the box, and the app remembers your choice.

Click **Create worksheet**. This can take a while.

### 3. View and check it

The finished worksheet opens. Use **G**, **M** and **E** to change the level and **Solutions** to see the solutions.

![Preview with a warning about a wrong result](bilder/en/6-vorschau.png)

A red "Wrong result" at the top means the app found a mistake when recalculating. In the picture it is part b of the first task at level G. The app also reports rounded results as wrong. It cannot recalculate word problems and does not check whether a fraction is fully reduced. So no red message does not mean that everything is right.

### 4. Improve it

The pencil opens a task for editing. The bin next to it deletes the task for all levels. The app asks first, but you cannot undo it.

![Editing a task](bilder/en/7-bearbeiten.png)

| You want | You type |
|---|---|
| a fraction | `$\frac{3}{8}$` |
| a power | `$x^2$` |
| a multiplication sign | `$3 \cdot 4$` |
| a box for the result | `___` (three underscores) |
| lines to write on | a number under **Writing lines for each part** |

In the example, the solution of b) is wrong. Click the pencil next to task 1, go to **Level G**, replace the solution of b) with `$\frac{1}{2}$` and click **Save task**. The app then makes all PDFs again. This is free.

Then switch **Solutions** on again and check that everything looks right. If you still see `$` or `\frac`, a character is missing in the formula. The app does not warn you about this.

### 5. Print it

Click **Open folder with PDFs**. It contains a PDF for each level you chose, for example `G.pdf`, and `Lösungen.pdf`, a separate file with the solutions for all levels. Double-click a PDF to open it and print it with ⌘ + P.

You find earlier worksheets in the app under **Worksheets** on the left, and in the Finder in your home folder under `Unterricht/material/`.

## Create an exam

This creates a written class test (Klassenarbeit).

1. Click **New sheet** and then **Exam** at the top.
2. Describe in German what is tested, and choose the subject, the class, the number of tasks and the levels. Also enter the working time and the **Permitted aids**, for example "Taschenrechner" (calculator). Empty means none.
3. Click **Find matches** and check the selection and the price as for a [worksheet](#2-check-the-selection).
4. Click **Create exam**.

![Details for an exam](bilder/en/12-klassenarbeit-wunsch.png)

As for a worksheet, you get one PDF for each level and one with all solutions. In addition, there is:

- **On the exam:** working time, permitted aids, the points for each task and each part, and space for points and grade.
- **With the solutions:** what the points are for, and the grading key converted to points.

![A finished exam with a preview](bilder/en/13-klassenarbeit.png)

At the top you see how many points there are at each level. The AI is told to distribute them equally and to keep to the working time. Check this yourself, ideally by working through the exam once.

- The pencil next to a task also lets you change the points and the text that says what they are for. Points are whole numbers. The app works out totals and the grading key again.
- **Change details** opens the title, working time, permitted aids and grading key of this exam.

### Grading key

The grading key has five numbers: the percentage of points needed for each of the grades 1 to 5. The default is 90, 70, 50, 30, 10. This is only a suggestion. Under **Settings**, enter your school's key in **Grading key for new exams** and click **Save**. If you leave the field empty, exams have points only and no space for a grade. The app rounds the limits up to half points.

The same key applies to G, M and E. So a grade always refers to the level at which the exam was written.

## Create slides

1. Click **New sheet** and then **Slides** at the top.
2. Describe the lesson in German, for example "Brüche addieren, Einstieg mit Pizza" (adding fractions, starting with pizza). Choose the subject, the class, the levels and 4 to 15 slides. The title slide and the solution slides are added to this number.
3. Click **Find matches** and check the selection and the price as for a [worksheet](#2-check-the-selection).
4. Click **Create slides**.

You get an opening question, explanations, examples, tasks for the chosen levels and a summary, all in German. Solutions are always on a slide of their own after the tasks. If a text is too long, it continues on another slide with the same title.

![Finished slides with a preview](bilder/en/8-folien.png)

- **Open PowerPoint file** shows the slides in the program your Mac uses for PowerPoint files. You can change everything there, including the formulas. Your notes appear in the presenter view.
- **Open PDF** shows the same slides for presenting, without notes.
- The pencil lets you change a slide in the app. The PowerPoint file and the PDF are then made again. This is free.

If you changed the PowerPoint file yourself and then save a slide in the app, your file is kept. The app puts a new one next to it, for example `Folien (2).pptx`. The new file does not contain your changes from PowerPoint. So it is best to choose one of the two ways early.

You write formulas as in [worksheets](#4-improve-it). Some programs do not show PowerPoint formulas. They show plain text such as 1/2 instead. The slides contain no pictures.

Like everything the AI writes, you have to check the slides before you use them. Finished slides are listed under **Worksheets** on the left.

## Pictures and drawings

**Pictures from your worksheets.** When you read in PDF, Word or PowerPoint files, the app keeps their pictures with the task next to them. After **Find matches**, a picture appears below its template. To use it, tick the template and write what it shows in **Describe the picture to use it**, for example "Rechteck, 4 cm breit und 6 cm hoch" (a rectangle). Only your description is sent, never the picture. The AI then writes tasks that fit it, and the app prints the picture next to the task.

You can also add or remove a picture later: click the pencil next to a task, then **Use** on a picture from your templates, or **Choose your own picture**. This is free. Drawings made of shapes inside Word, and drawings that are lines inside a PDF, are not taken over. Take a screenshot of them and add it as your own picture.

**Drawings with exact values.** Tick **Drawings** next to the levels. The AI may then add number lines, coordinate systems with points and straight lines, rectangles, triangles, circles, fraction strips and bar charts. The app draws them itself from the values, so labels and lengths are right. Each level can have its own values. In the editing window you can remove a drawing. Slides have no pictures or drawings.

## Make more from a finished sheet

Open a finished worksheet or exam and click **Make from this**. Each choice is one request. You see the price and what is sent, and nothing goes out until you click **Send**. The result is a new sheet in its own folder, which you can edit and print like any other.

| Choice | You get |
|---|---|
| **Group B with other numbers** | The same tasks and points with other numbers. The pages of the two groups say "Gruppe A" and "Gruppe B". Start from group A for a third group. |
| **Retake exam** (for a worksheet: **New version with other numbers**) | The same without a group letter, for pupils who missed the exam. |
| **Practice sheet with checklist** | Similar tasks to practise with, and a list "Ich kann …" with boxes for "sicher" (sure) and "noch üben" (still to practise). |
| **Simple language and word list** | The same tasks in simple German and a list of difficult words. You can also choose only one of the two. Numbers and solutions stay as they are. |

Read the notes after creating. The app tells you, for example, if a question still has the same numbers, or if it kept the old wording because a number would have changed. If a task has a picture, check that the picture fits the new numbers. In language lessons, the wording itself may be what is tested.

If the AI delivers only some of the tasks of a second group or a simpler version, nothing is saved as a sheet. The usable tasks are remembered, and the next attempt only asks for the missing ones.

## Save as Word

Open a worksheet or exam and click **Save as Word**. You get one Word file for each level and one with the solutions, in the same folder as the PDFs. This is free. Formulas are Word formulas that you can edit, and drawings are pictures. The look is similar to the PDF, not identical, and your own layout is not used.

Changes in Word do not come back into the app. If you changed a Word file and save again, your file is kept and the new one gets a number, for example `G (2).docx`.

## Create a whole lesson

Click **New sheet** and then **Whole lesson**. Describe the lesson and click **Find matches**. You get slides, a worksheet with 4 tasks and homework with 2 tasks that fit each other, in three folders. There are three requests, one after the other. The price shown includes all of them, also one repeat each for missing tasks. If one step fails, you keep what is finished.

## Have it reviewed by the AI

In a review, the AI looks for mistakes in a worksheet, an exam or slides. It solves the tasks itself and compares its results with the solutions, also for word problems. A [different model](#6-choose-an-ai-model-optional) than the one that wrote the tasks may find mistakes the first one misses. A review costs one more request. There are two ways:

- **Right after creating:** Tick **Then have it reviewed by the AI** before you create the worksheet or slides.
- **Later:** Open the finished worksheet or slides and click **Start review**. The app shows the price and what is sent. Click **Send for review**. After changes, you can click **Review again**.

![Findings of a review next to the worksheet](bilder/en/9-pruefung.png)

Each finding names the place and the problem. Nothing changes until you decide:

- **Accept** puts the suggestion into the worksheet or slides and makes the files again, including the solutions. This is free.
- **Dismiss** removes the finding.
- If there is no suggestion, improve the task yourself with the pencil and then dismiss the finding.

If you change a text that a finding refers to, the finding disappears. The review also misses mistakes and sometimes objects to something that is right. So check everything yourself anyway. It only sees what is saved in the app, not your changes in PowerPoint.

### Set what the AI looks for

Under **Settings**, the section **AI review** has a description each for worksheets, exams, solutions and slides. Change them as you like, for example "Achte auf einfache Sprache für Kinder, die Deutsch lernen" (look for simple language for children learning German). Then click **Save descriptions**. **Restore built-in ones** brings back the original texts.

![Descriptions for the review in the settings](bilder/en/10-beschreibungen.png)

## Privacy and copyright

- **Only this is sent to the AI:** your description, subject, class, levels, number of tasks or slides, the ticked standards and templates, and fixed rules for the AI. For an exam, also the working time and permitted aids. If tasks are missing and the app asks again, it also sends the titles of the finished tasks. The same applies to slides. If you describe pictures, the descriptions are sent, not the pictures. **Make from this** sends the finished sheet's tasks, without pupils' data, its standards, and for an exam its points and working time. A whole lesson passes the slide titles and points on to the worksheet, and its tasks on to the homework. For a review, it sends the finished worksheet or slides with solutions, the standards, your description of the worksheet and your description of the review. Everything goes to the service you chose.
- **The search by meaning sends nothing.** Only the language model is downloaded once, from huggingface.co.
- **Do not write anything about pupils in the description.** Before you create a worksheet, check under **What is sent?** whether the templates contain names. The app does not remove them.
- **Copyright:** The app does not check whether you may send a template to an AI. You decide this, for example for pages from a textbook. Only tick what you are allowed to send.
- **Eden AI:** The app uses Eden AI's EU address and only offers models that Eden AI lists as available in the EU. **OpenRouter:** The app requires providers that, according to OpenRouter, do not store your input for their own purposes. They may be outside the EU.
- Ask your school whether you may use such a service for work.

## Costs

Loading the curriculum, reading in files, searching, editing and making PDFs are free. Only **Create worksheet**, **Create exam**, **Create slides** and each choice under **Make from this** cost money, one request each. A whole lesson is three requests, and a [review](#have-it-reviewed-by-the-ai) costs one more. You see the estimated price next to the button first. The price in the picture above is only an example. If tasks or slides are missing from the answer, the app asks at most once more. This costs extra, at worst the same amount again.

If a request could exceed the monthly limit, it is not sent. You can see what you have used under **Settings**. If you send exactly the same request again, you get a free copy of the first worksheet without your changes. If tasks were missing the first time, the request is sent again. For new tasks, change the description a little.

## Troubleshooting

| Problem | Solution |
|---|---|
| `command not found: uv` | Close the Terminal and open it again. If that does not help, repeat step 1 of the installation. |
| `command not found: uebung` | Enter `uv tool update-shell`. Then close the Terminal and open it again. |
| "No key is stored" | Enter the key under **Settings** and click **Save**. |
| "This request could cost up to …" | Your monthly limit is too low. Raise it under **Settings** or wait until next month. |
| A folder "does not exist" | Check the path. It uses the English folder name even if the Finder shows a German one, for example `~/Documents/Mathe`. |
| The window does not open or stays empty. | `uebung start --browser` opens the app in the browser. The button **Choose folder** is missing there. Type the folder instead, for example `~/Documents/Mathe`. |
| "No readable text found" | The file has no text the app can recognise. Try a sharper, straight photo. |
| A file is missing, and there is no message. | The app reads PDF, Word, PowerPoint and text from a folder, and photos only with **Also read photos in the folder** ticked. It skips other files such as Pages documents. Save them as PDF. |
| An old `.ppt` file is not read. | Install [LibreOffice](https://www.libreoffice.org) or save the file as `.pptx`. |
| My task is not offered as a template. | Check subject and class under **Collection**. The subject must be `Mathematik` or `M`, not "Mathe" or "Maths". Use a word in your description that appears in the task, or turn on the [search by meaning](#5-turn-on-search-by-meaning-optional). |
| "The language model cannot be loaded" | Check the internet connection and click **Load and turn on** again. A school network may block huggingface.co. Then try it at home. |
| "did not accept the key" | Copy the key again. Check that the right service is chosen in the app. |
| "The AI review did not work" | Your worksheet is saved. The reason follows in the message. Open the worksheet and click **Start review** to try again. |
| A model is "not available" or "no longer available". | The service does not offer it any more. Choose [another one](#6-choose-an-ai-model-optional) under **Settings** and click **Save**. |
| The models have no prices. | The app could not load the list. The reason is shown below it. Check the internet connection and open **Settings** again. |
| My subject is not in the list. | Some versions exist only as PDF. They cannot be loaded yet. |

## Advanced use

Almost everything also works in the Terminal without the window. Only tasks have to be edited by hand there, in the file `blatt.json`. Then run `uebung pdf FOLDER`. `uebung --help` shows all commands, and `uebung neu --help` shows the options of one command.

```sh
uebung schluessel eden                      # enter the API key
uebung plan faecher                         # codes and versions of all subjects
uebung plan laden M --fassung V2            # load the mathematics curriculum
uebung einlesen ~/Documents/Mathe --fach M --klasse 6
uebung neu "Bruchrechnung, Thema Fußball" --fach M --klasse 6
uebung klassenarbeit "Bruchrechnung" --fach M --klasse 6 --zeit 45 --hilfsmittel "Taschenrechner"
uebung folien "Brüche addieren" --fach M --klasse 6 --anzahl 8
uebung stunde "Brüche addieren" --fach M --klasse 6
```

| Command | Purpose |
|---|---|
| `uebung neu … --vorschau` | shows the request, sends nothing |
| `uebung neu … --frisch` | creates a new worksheet even for the same request |
| `uebung neu … --standard "3.1.1 (16)" --aufgabe 12` | sets the standard and template yourself |
| `uebung klassenarbeit … --vorschau` | shows the request for an exam. All options of `uebung neu` work here too. |
| `uebung folien … --vorschau` | shows the request for slides. `--frisch`, `--standard` and `--aufgabe` work here too. |
| `uebung neu … --pruefen` | has the result reviewed by the AI afterwards. Also works with `uebung klassenarbeit`, `uebung folien` and `uebung los`. |
| `uebung pruefen FOLDER` | has a finished worksheet, exam or slides reviewed. `--vorschau` only shows the request. |
| `uebung neu … --zeichnungen` | lets the AI add drawings; also for `klassenarbeit` and `stunde` |
| `uebung neu … --aufgabe 12 --bild "12=Rechteck, 4 cm mal 6 cm"` | uses the picture of task 12 from your collection |
| `uebung bild FOLDER 2 photo.png` | puts a picture on task 2 of a finished sheet; without a file it is removed |
| `uebung variante FOLDER` | group B; `--nachschrieb` for a retake |
| `uebung ueben FOLDER` | practice sheet with checklist |
| `uebung sprache FOLDER` | simple language and word list; `--nicht-einfach` or `--keine-woerter` for only one |
| `uebung word FOLDER` | saves Word files |
| `uebung einlesen FOLDER --fotos` | also reads photos |
| `uebung text 12` | shows the text of task 12; `--aendern` opens an editor |
| `uebung sammlung brüche` | searches for tasks and shows their numbers |
| `uebung entfernen FOLDER` | takes files out of the collection without deleting them |
| `uebung plan suchen "Flächeninhalt" --fach M` | searches for standards |
| `uebung pdf FOLDER` | makes the PDFs of a worksheet or the files of a slide deck again |
| `uebung einstellen --sprache en` | shows messages in English. The commands stay German. |
| `uebung einstellen --suche lokal` | turns on the search by meaning; `--suche wort` turns it off |
| `uebung einstellen --pruefen` | always has new worksheets, exams and slides reviewed; `--nicht-pruefen` turns this off |
| `uebung einstellen --notenschluessel "90, 70, 50, 30, 10"` | sets the grading key for new exams; `""` means no grades |
| `uebung modelle` | shows AI models with prices |
| `uebung einstellen --modell NAME` | chooses another model |
| `uebung einstellen --pruefmodell NAME` | chooses a separate model for the AI review; `--pruefmodell ""` goes back to the same one |
| `uebung einstellen --ordner FOLDER` | keeps worksheets, curricula and layouts somewhere other than `~/Unterricht`. You have to move existing files yourself. |

### Folder with uebung.toml

A file called `uebung.toml` in a folder remembers subject and class, and can order several worksheets at once.

```sh
uebung vorbereiten ~/Documents/Mathe        # creates the file
open -e ~/Documents/Mathe/uebung.toml       # opens it so you can fill it in
uebung los ~/Documents/Mathe                # reads the folder and creates all worksheets
```

A finished file can look like this:

```toml
fach = "M"                                  # subject
klasse = "6"                                # class

[[blatt]]                                   # one section for each worksheet
wunsch = "Bruchrechnung, Thema Fußball"     # what you want

[[blatt]]
wunsch = "Flächeninhalt von Rechtecken"
niveau = "GM"                               # levels
anzahl = 3                                  # number of tasks
```

The details also apply to subfolders. A subfolder can have its own file, for example with a different class. `uebung los` asks before it sends the request for each worksheet.

### Your own layout

```sh
uebung layout neu schule                    # creates ~/Unterricht/layouts/schule
uebung pdf FOLDER --layout schule           # tries it on a finished worksheet
uebung einstellen --layout schule           # uses it from now on
```

Font, colours, header and arrangement are in `layout.typ`, written in the typesetting language [Typst](https://typst.app/docs). To add a school logo, put it in the same folder and insert it with `#image("logo.png", width: 2cm)`. In the window, you choose the layout under **Settings**. A new layout appears there after you restart the app. Finished PDFs only change when you run `uebung pdf FOLDER`. Sheets with points, pictures, drawings, a group letter, a checklist or a word list use your layout only if it shows them, like the built-in one (a new layout made now does). Otherwise the app uses the built-in one for them, so that nothing is missing. The layout does not apply to slides. You change their look in PowerPoint.
