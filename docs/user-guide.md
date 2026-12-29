# User guide

[Deutsch](handbuch.md) · **English**

"Übungsblatt" (exercise sheet) creates new worksheets from your existing worksheets and the Baden-Württemberg curriculum (Bildungsplan). You describe what you want and get one PDF for each of the levels G, M and E, plus one PDF with all solutions.

The app starts in German. You switch it to English in the [first step of the setup](#1-switch-to-english). The worksheets and the commands for the Terminal stay in German.

**Contents:** [Overview](#overview) · [What you need](#what-you-need) · [Install](#install) · [Set up once](#set-up-once) · [Create a worksheet](#create-a-worksheet) · [Privacy and copyright](#privacy-and-copyright) · [Costs](#costs) · [Troubleshooting](#troubleshooting) · [Advanced use](#advanced-use)

> **Check every worksheet before you use it.** An AI writes the tasks and solutions, and it makes mistakes. The app only recalculates simple arithmetic itself.
>
> The app has only been tested with a simulated AI. How good the tasks are and what they really cost is unknown. Start with a small amount of credit.

## Overview

This is how a worksheet is made:

1. **Collection:** The app reads your worksheets and splits them into single tasks.
2. **Request:** You write what you want and choose subject, class and levels.
3. **Selection:** The app looks for matching standards in the curriculum and similar tasks in your collection. You see the price and change the selection if something does not fit.
4. **Creation:** The AI writes new tasks with solutions. Your tasks serve as examples.
5. **Checking:** You look at the worksheet, improve single tasks and print the PDFs.

Reading, searching and making PDFs happen on your Mac. A request goes to the AI only when you create a worksheet. Textbook pages and other publisher material are never included if they are marked as such.

## What you need

- a Mac with Safari 17.2 or newer (to check, open Safari and choose **Safari > About Safari** in the menu at the top)
- an internet connection
- an account with some credit at [Eden AI](https://app.edenai.run/) or [OpenRouter](https://openrouter.ai/). These services pass your request on to the AI. Eden AI is the default.
- your own worksheets as PDF, Word, PowerPoint or text. You can also work without them. The tasks are then based only on the curriculum and your description.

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
- **Remove:** `uv tool uninstall uebungsblatt`. Your worksheets are kept. The texts of your collection in `~/Library/Application Support/uebungsblatt-cli` and the key in the keychain also stay until you delete them.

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
2. Under **Origin**, choose where the material comes from:

   | Origin | Meaning | Is it sent to the AI? |
   |---|---|---|
   | Made by me | You wrote it yourself. | yes, if you use it as a template |
   | Open licence (OER) | The licence allows reuse. | yes, if you use it as a template |
   | Publisher material | Textbook, workbook, bought worksheets | no |
   | as in uebung.toml | You have not chosen anything. New material counts as publisher material unless a [uebung.toml](#folder-with-uebungtoml) says otherwise. | depends on the file |

   **Important:** Your choice applies to all files in the folder and its subfolders. Keep textbook pages in a separate folder outside it, and read that folder in as "Publisher material". Only material marked as publisher material in a `uebung.toml` always stays that way.

3. If you like, enter **Subject** and **Class**. The worksheets are then only offered as templates there. Write the subject in German as in the list of subjects, so `Mathematik` and not "Mathe" or "Maths". The code `M` also works.
4. Click **Read in** and check the **Origin** column in the table. If something is wrong, read the file in again with the correct details.

![Collection with tasks that were read in](bilder/en/3-sammlung.png)

*The picture shows the app in a browser. Its own window also has the button **Choose folder** at the top right. The subfolder with the textbook is protected by a `uebung.toml` here.*

The app splits each file into single tasks. Your files stay where they are and are not changed. If you add or change files later, read the folder in again and choose the origin again. Otherwise new files count as publisher material. Deleted files stay in the collection. To remove them, use `uebung entfernen` in the Terminal, followed by the path of the file or folder.

## Create a worksheet

### 1. Describe it

Click **New sheet** and write what you want under **What do you want to create?**. Write in German, because the app compares your words with your worksheets and the curriculum. A clear topic helps, for example "Bruchrechnung, Thema Fußball" (fractions, topic football). Choose the subject, the class, the number of tasks and the levels. Then click **Find matches**.

![Entering a request](bilder/en/4-wunsch.png)

### 2. Check the selection

The app suggests standards from the curriculum and matching tasks from your collection. The best ones are already ticked. Change the selection if something does not fit. If you change the description, class or number of tasks above, click **Find matches** again. Nothing has been sent to the AI so far.

![Suggested standards and templates](bilder/en/5-auswahl.png)

- Move the mouse over a template to see the beginning of its text.
- Grey templates are publisher material and cannot be ticked.
- Next to the button you see the estimated and the highest cost of one request.
- **What is sent?** shows the full text of your request. Only fixed rules for the AI are added to it.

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

Click **Open folder with PDFs**. It contains a PDF for each level you chose, for example `G.pdf`, and `Lösungen.pdf` with the solutions for all levels. Double-click a PDF to open it and print it with ⌘ + P.

You find earlier worksheets in the app under **Worksheets** on the left, and in the Finder in your home folder under `Unterricht/material/`.

## Privacy and copyright

- **Only this is sent to the AI:** your description, subject, class, levels, number of tasks, the ticked standards and templates, and fixed rules for the AI. If tasks are missing and the app asks again, it also sends the titles of the finished tasks. Everything goes to the service you chose.
- **Do not write anything about pupils in the description.** Before you create a worksheet, check under **What is sent?** whether the templates contain names. The app does not remove them.
- **Publisher material** stays on your Mac as long as the origin is correct. Do not choose "Made by me" for a folder that also contains textbook pages.
- **Eden AI:** The app uses Eden AI's EU address and only offers models that Eden AI lists as available in the EU. **OpenRouter:** The app requires providers that, according to OpenRouter, do not store your input for their own purposes. They may be outside the EU.
- Ask your school whether you may use such a service for work.

## Costs

Loading the curriculum, reading in files, searching, editing and making PDFs are free. Only **Create worksheet** costs money. You see the estimated price next to the button first. The price in the picture above is only an example. If tasks are missing from the answer, the app asks at most once more. This costs extra, at worst the same amount again.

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
| "No readable text found" | The file is probably a scan or photo. The app cannot read these yet. |
| A file is missing, and there is no message. | The app only reads PDF, Word, PowerPoint and text. It skips other files such as photos or Pages documents. Save Pages documents as PDF. |
| An old `.ppt` file is not read. | Install [LibreOffice](https://www.libreoffice.org) or save the file as `.pptx`. |
| My task is not offered as a template. | Check subject and class under **Collection**. The subject must be `Mathematik` or `M`, not "Mathe" or "Maths". Use a word in your description that appears in the task. |
| A template is grey although I made it. | Under **Collection**, type the path of exactly this file, for example `~/Documents/Mathe/brueche.docx`, and read it in as "Made by me". If it stays grey, a `uebung.toml` in the folder says `herkunft = "verlag"`. Change it there. |
| "did not accept the key" | Copy the key again. Check that the right service is chosen in the app. |
| My subject is not in the list. | Some versions exist only as PDF. They cannot be loaded yet. |

The app does not take over pictures and drawings from your worksheets, and it cannot create any.

## Advanced use

Almost everything also works in the Terminal without the window. Only tasks have to be edited by hand there, in the file `blatt.json`. Then run `uebung pdf FOLDER`. `uebung --help` shows all commands, and `uebung neu --help` shows the options of one command.

```sh
uebung schluessel eden                      # enter the API key
uebung plan faecher                         # codes and versions of all subjects
uebung plan laden M --fassung V2            # load the mathematics curriculum
uebung einlesen ~/Documents/Mathe --herkunft eigen --fach M --klasse 6
uebung neu "Bruchrechnung, Thema Fußball" --fach M --klasse 6
```

| Command | Purpose |
|---|---|
| `uebung neu … --vorschau` | shows the request, sends nothing |
| `uebung neu … --frisch` | creates a new worksheet even for the same request |
| `uebung neu … --standard "3.1.1 (16)" --aufgabe 12` | sets the standard and template yourself |
| `uebung sammlung brüche` | searches for tasks and shows their numbers |
| `uebung entfernen FOLDER` | takes files out of the collection without deleting them |
| `uebung plan suchen "Flächeninhalt" --fach M` | searches for standards |
| `uebung pdf FOLDER` | makes the PDFs of a worksheet again |
| `uebung einstellen --sprache en` | shows messages in English. The commands stay German. |
| `uebung modelle` | shows AI models with prices |
| `uebung einstellen --modell NAME` | chooses another model |
| `uebung einstellen --ordner FOLDER` | keeps worksheets, curricula and layouts somewhere other than `~/Unterricht`. You have to move existing files yourself. |

### Folder with uebung.toml

A file called `uebung.toml` in a folder remembers subject, class and origin, and can order several worksheets at once.

```sh
uebung vorbereiten ~/Documents/Mathe        # creates the file
open -e ~/Documents/Mathe/uebung.toml       # opens it so you can fill it in
uebung los ~/Documents/Mathe                # reads the folder and creates all worksheets
```

The new file says `herkunft = "verlag"` (publisher). For your own material, change this to `"eigen"` (own), or none of it is used as a template. A finished file can look like this:

```toml
fach = "M"                                  # subject
klasse = "6"                                # class
herkunft = "eigen"                          # origin: eigen, offen (open licence) or verlag

[[blatt]]                                   # one section for each worksheet
wunsch = "Bruchrechnung, Thema Fußball"     # what you want

[[blatt]]
wunsch = "Flächeninhalt von Rechtecken"
niveau = "GM"                               # levels
anzahl = 3                                  # number of tasks
```

The details also apply to subfolders. A subfolder can have its own file, for example with `herkunft = "verlag"` for textbook pages. This stays in force even if you read in the whole folder as "Made by me". `uebung los` asks before it sends the request for each worksheet.

### Your own layout

```sh
uebung layout neu schule                    # creates ~/Unterricht/layouts/schule
uebung pdf FOLDER --layout schule           # tries it on a finished worksheet
uebung einstellen --layout schule           # uses it from now on
```

Font, colours, header and arrangement are in `layout.typ`, written in the typesetting language [Typst](https://typst.app/docs). To add a school logo, put it in the same folder and insert it with `#image("logo.png", width: 2cm)`. In the window, you choose the layout under **Settings**. A new layout appears there after you restart the app. Finished PDFs only change when you run `uebung pdf FOLDER`.
