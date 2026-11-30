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
| 6–54 | 12–106 | **The Act itself**: sections 1 to 115 | Yes |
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
Body pages also **end with a column of margin line numbers** (`5 10 15 … 55`, one per line). In the TOC these appear in the *middle* of the text. They'll show up in chunks as stray numbers unless removed.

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

### Traps for pattern matching
- Searching for `CHAPTER 1` also matches `CHAPTER 10` and `CHAPTER 11`. Match whole words or numbers.
- A pattern like "number + full stop at the start of a line" also matches the **table of contents** (`1.\nDefinitions`) and the **numbered items in the Schedule**, where numbering restarts at 1 for each amended Act.

## Decisions

- **Table of contents: dropped.** A chunk listing every section title would loosely match almost any question and crowd out the real sections. (Possible later use: a map of section number → title → chapter, built from the body instead.)
- **Schedule: dropped.** It describes changes to *other* Acts, which is rarely what a POPIA question is after.
- **Afrikaans page (file page 9): dropped.** It duplicates the English page before it.

**Pages to keep:** 1 (long title + preamble, if kept) and 6–54, excluding 9.

## Open questions

- **Preamble (page 1)**: keep it? It explains *why* the Act exists (the constitutional right to privacy, free flow of information), which is useful for "what is POPIA for?" questions. Section 2 ("Purpose of Act") covers similar ground. Keeping it as one small chunk costs little.
