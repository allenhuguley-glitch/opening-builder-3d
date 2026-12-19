---
description: Record a value read from a document (MDI id, page, value) in docs/DOCUMENT-NOTES.md
argument-hint: "<product> | <document (MDI id)> | <page> | <value>"
---
Rule (person 12/15): every value read from a document is recorded with its MDI id, page and value, in the model's
source list and in docs/DOCUMENT-NOTES.md.

1. Add this as one table row at the end of the table in docs/DOCUMENT-NOTES.md: $ARGUMENTS
   Format: `| Product / family | Document (MDI id) | Page | Value |`. If the MDI id is unknown, run
   `npm run mdi -- <maker> <terms>`; if the document is not in the MDI, write "not in MDI" and the URL.
2. If a row for the same document, page and value is already there, don't add a duplicate.
3. Make sure the model's manifest `source` (or the family script that writes it) cites the same MDI id and page.
Confirm in one line.
