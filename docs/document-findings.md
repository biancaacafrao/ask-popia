# Document findings: POPIA Act PDF

Exploration of `data/raw/popia-act-4-of-2013.pdf` before writing the extractor.
Page numbers below are **file pages** (`doc[i]`, starting at 0) unless marked as *Gazette pages* (the number printed on the page).

## Commands used

Run inside `uv run python`:

```python
import pymupdf

doc = pymupdf.open("data/raw/popia-act-4-of-2013.pdf")
doc.page_count            # 76

print(doc[0].get_text())  # cover page
print(doc[1].get_text())  # start of the Act
print(doc[30].get_text()) # a typical body page
print(doc[55].get_text()) # the Schedule

# one-line profile per page: index, characters, first line, last line
for i in range(doc.page_count):
    lines = [l for l in doc[i].get_text().splitlines() if l.strip()]
    print(i, len(doc[i].get_text()), lines[0][:40], lines[-1][:40])
```

## Page map

| File pages | Gazette pages | Content | Keep? |
|---|---|---|---|
| 0 | cover | Gazette cover: notice that the President assented, "AIDS HELPLINE" footer | No |
| 1 | 2 | Long title ("ACT To promote…") and **Preamble** | ? (see below) |
| 2–5 | 4–10 | **Table of contents**: list of chapter and section titles | No (decided) |
| 6–54 | 12–106 | **The Act itself**: sections 1 to 115. ⚠️ Page 6 **starts with the last TOC lines** (`… SCHEDULE / Laws amended by section 110`) before `CHAPTER 1` | Yes, from `CHAPTER 1` on page 6 |
| 9 | 17 | **Afrikaans page** (the only one) | No |
| 55–75 | 108–148 | **Schedule**: amendments to other Acts (Public Protector Act, PAIA, National Credit Act…) | No (decided) |

## Findings

### Language
- The cover note says the gov.za copy only includes the **even-numbered (English) Gazette pages**. Afrikaans was printed on the odd pages.
- **Exception: file page 9 (Gazette p.17) is Afrikaans.** Its header says `Wet No. 4 van 2013` instead of `Act No. 4 of 2013`. It's the Afrikaans version of p.16, so no English content is missing; the page should just be dropped.
- How it was found: search every page for `Wet No. 4 van 2013`. Only page 9 matched.

### Repeated noise on every page
Every page (except the cover) starts with the same 5 lines:
```
<gazette page number>
No. 37067
GOVERNMENT GAZETTE, 26 November 2013
Act No. 4 of 2013
Protection of Personal Information Act, 2013
```
Body pages also end with a **footer**: the **Gazette page number again**, followed by a **column of margin line numbers** (`5 10 15 … 55`, one per line), e.g. page 30 ends `…Promotion of / 58 / 5 / 10 / … / 50`. In the TOC the line numbers appear in the *middle* of the text. They'll show up in chunks as stray numbers unless removed.

Page 1 also has extra noise before the long title: a "GENERAL EXPLANATORY NOTE" about bold and underlined words, with stray `[` and `]` lines. The content starts at `ACT`.

### Header and footer rules: verified

Checked on every page with `scratch/page_checker.py` (73 of 76 pages pass both checks):

- **Header check:** line 0 is all digits (the Gazette page number) and lines 1–4 exactly match the 4 header lines above.
- **Footer check:** walk backwards from the last line while lines are all digits; the result must be exactly `[page number, 5, 10, 15, …]`. An exact match also catches a real line of text that happens to be a bare number just above the footer.

| Page | Result | Why | Plan |
|---|---|---|---|
| 0 | Header and footer fail | Cover page | Drop |
| 1 | Footer fails | **No footer at all**: no page number or line numbers at the bottom; the last line is `(Assented to 19 November 2013)` | Keep: remove the header, leave the end alone |
| 9 | Header fails | Afrikaans (`Wet No. 4 van 2013`) | Drop |

Notes:
- **Schedule pages (55–75)** have a footer with **only the page number**, no line numbers. The check accepts this shape. They're dropped anyway.
- **Conclusion:** for every page being kept, removing the first 5 lines is safe, and removing the trailing number block is safe (on page 1 there is nothing to remove).

### Section structure
A section looks like this in the extracted text: a **title line**, then **number, full stop, optional subsection**:
```
Conflict of interest
45. (1) If any member of the Regulator ...
(2) (a) If a member of the Regulator ...
(i) is present at a meeting ...
```
- Hierarchy: Chapter → (Part A/B…) → (Condition 1–8, in Chapter 3) → section `45.` → subsection `(1)` → paragraph `(a)` → subparagraph `(i)`.
- Definitions (section 1) are one huge section of `‘‘term’’ means …` entries spanning several pages.
- Sections run across page breaks, e.g. the definition of "record" starts on page 7 and continues on page 8.

### Text quirks
- **Ligatures**: `ﬁ` (268×) and `ﬂ` (16×) are single special characters, so searching for "definition" won't match `deﬁnition`. Normalise them to `fi` / `fl`.
- **Hyphenated line breaks**: ~24 places like `ex-\npedient`.
- **Split headings**: `P\nARLIAMENT` (drop cap on page 2).
- **Smart quotes**: definitions use `‘‘ ’’` (two single quotes), not `"`.
- **Missing spaces**: e.g. `thisAct` (page 54). Probably rare; worth knowing about but not fixing.

### Traps for pattern matching
- Searching for `CHAPTER 1` also matches `CHAPTER 10` and `CHAPTER 11`. Match whole words or numbers.
- A pattern like "number + full stop at the start of a line" also matches the **table of contents** (`1.\nDefinitions`) and the **numbered items in the Schedule**, where numbering restarts at 1 for each amended Act.

## Decisions

- **Table of contents: dropped.** A chunk listing every section title would loosely match almost any question and crowd out the real sections. (Possible later use: a map of section number → title → chapter, built from the body instead.)
- **Schedule: dropped.** It describes changes to *other* Acts, which is rarely what a POPIA question is after.
- **Afrikaans page (file page 9): dropped.** It duplicates the English page before it.

**Pages to keep:** 1 (long title + preamble, if kept) and 6–54, excluding 9.

## Cleaning plan for the extractor

For each page kept:
1. Save line 0 (the Gazette page number) as metadata, then remove the 5 header lines.
2. Remove the trailing footer block (page number + line numbers), if there is one.
3. Replace ligatures: `ﬁ` → `fi`, `ﬂ` → `fl`.
4. Rejoin words hyphenated across line breaks (`administra-\ntive` → `administrative`).

Across pages:

5. Page 1: start at `ACT` (skip the explanatory note). Page 6: start at `CHAPTER 1` (skip the leftover TOC).
6. Join the pages into one string, recording where each page starts, so chunks can carry `page_start` / `page_end` (Gazette page numbers).

Test pages: 30 (section 45, typical body page) and 54 (end of the Act, section 115, `thisAct`).

## Open questions

- **Preamble (page 1)**: keep it? It explains *why* the Act exists (the constitutional right to privacy, free flow of information), which is useful for "what is POPIA for?" questions. Section 2 ("Purpose of Act") covers similar ground. Keeping it as one small chunk costs little.

## Reflowing lines (`scratch/reflow.py`)

Joins lines that only wrap because of the printed page, so each line is one unit: heading, section start, subsection, paragraph, definition or bullet. Output: `data/cleaned/popia-act-4-of-2013.units.jsonl`, one `{"text", "page_start", "page_end"}` record per unit (1,199 units from 2,910 lines; 10 units cross a page break).

Rules:
- **New unit** if the line is a heading, follows a heading, or starts a section (`45.`).
- **Marker lines** (`(2)`, `(a)`, `(iii)`, `‘‘term’’`, `●`) start a new unit only if the text before ends a unit (`. ; : — ,`, `or`, `and`). Otherwise they are wrapped cross-references like `subsection\n(1)`: 6 such cases, all correct.
- **Marker alone on its line** (`(b)`) is joined with the line after it.
- **Headings**: the line before each section start (section title), `CHAPTER n` / `Part X` / `Condition n` plus the line after (its title), and all-caps lines (`ACT`, `PREAMBLE`).
- Section starts are only accepted **in sequence** (1, 2, 3…), so a wrapped line starting with a number can't be mistaken for one.

Self-check: **all 115 sections found, in order.**

Quirks found:
- Section 110 is printed `110.The` (no space), so the section pattern allows an optional space.
- **Known issue:** in section 112, the PDF is missing the `;` after `section 69(2)`, so paragraphs (f) and (g) are merged into one unit. Low impact because chunks will be per section; could be fixed by also checking paragraph letters are in sequence.
