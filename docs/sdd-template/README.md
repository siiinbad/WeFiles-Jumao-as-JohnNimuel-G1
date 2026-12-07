# SDD template and source

The final submission is [the updated SDD](../WeFiles-Jumao-as-JohnNimuel-G1-SDD.pdf).
It follows the user-supplied **Jumao-as-John_Nimuel-SDD 1.pdf**, version 0.1,
October 7, 2026. Source PDF SHA-256:
`e132a3ba350b24d5ddd1cd90f78e68432553dcf35c52cd867daabbe35d09ce41`.
The original Downloads file is unchanged.

The revised PDF retains the university banner and cover layout, Play typography,
blue numbered section headings, revision-history table, contents with page
references, five-column feature descriptions, four-column business rules and data
dictionary, bordered tables, crow's foot diagrams, and submission checklist.
The original sections 1.0-4.4 remain in order. The template's proposed-system
heading remains; its text explicitly describes the implemented system.
Deployment, verification and future-work details are included in those sections.

Cover page numbering is omitted, and the revision-history page is page 1,
following the template. The contents and bookmarks are generated from the actual
section positions. The PDF retains the required system/student/section filename
and includes both deployment and repository links on its cover.

`sdd-data.json` contains the reviewed feature descriptions, business rules and
actual Django schema, including 79 fields across 11 application/framework tables.
ForeignKey deletion policies describe Django's deletion collector; the diagram's
session binding is explicitly an application association, without a user FK.
Unbuilt features remain future work or excluded. Application baseline and
evidence dates are fixed snapshots; check them before updating the document.

The university banner was extracted from the supplied cover without changing it.
The full Play font files come from Google's official font repository:

- [Play-Regular.ttf](https://github.com/google/fonts/blob/main/ofl/play/Play-Regular.ttf)
- [Play-Bold.ttf](https://github.com/google/fonts/blob/main/ofl/play/Play-Bold.ttf)
- [SIL Open Font License](https://github.com/google/fonts/blob/main/ofl/play/OFL.txt), retained as `OFL.txt`.

The full fonts preserve the template's typography while covering the new text;
the subset fonts embedded in the original PDF omit some required characters.

From the project directory, using the Python environment for documentation:

```text
python -m pip install -r requirements-docs.txt
python scripts/generate_sdd.py
```

The builder reads these local assets and content. It does not load `.env`, query
the database, change application behavior, access GitHub, or contact the deployed
app. Render every page of a revised PDF and check links, numbering, diagram
relationships, table continuations and field coverage before committing it.
