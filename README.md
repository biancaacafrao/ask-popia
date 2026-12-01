# ask-popia
Basic RAG system from scratch: ask questions about South Africa's POPIA and get answers that cite the relevant sections.

> **Disclaimer:** This is a personal, educational project. It is **not legal advice**. Answers may be incomplete or wrong; always check the cited source documents and consult a qualified professional for compliance decisions.

## Source documents

The corpus currently contains a single document: the **Protection of Personal Information Act 4 of 2013**, stored in `data/raw/`.

| | |
|---|---|
| **Document** | Protection of Personal Information Act 4 of 2013 |
| **Version** | As enacted: Government Gazette No. 37067, 26 November 2013 |
| **Source** | [gov.za](https://www.gov.za/sites/default/files/gcis_document/201409/3706726-11act4of2013protectionofpersonalinforcorrect.pdf) ([document page](https://www.gov.za/documents/protection-personal-information-act)) |
| **Downloaded** | 30 November 2026 |
| **Last checked for amendments** | 30 November 2026: no amending Act found |

Official legislation is not subject to copyright in South Africa (section 12(8)(a) of the Copyright Act), so the PDF is committed to this repository.

### Keeping it up to date

The PDF is the Act as originally published, not a consolidated version. To check whether its text has since been amended, see:

- [lawlibrary.org.za](https://lawlibrary.org.za/akn/za/act/2013/4/eng@2013-11-26) (Laws.Africa): versions of the Act over time, with amendments applied
- [Acts Online](https://www.acts.co.za/protection_of_personal_informa): amendments and related notices

Regulations, exemptions and Information Regulator notices made under the Act (e.g. the 2018 Regulations and later amendments to them) do not change the Act's text, and are **not yet included** in the corpus.

When you re-check, update the dates in the table above.

## Getting started

Requires [uv](https://docs.astral.sh/uv/).

1. Install the dependencies (this creates the virtual environment in `.venv`):
   ```
   uv sync
   ```
2. Clean the PDF into one record per page, saved to `data/cleaned/popia-act-4-of-2013.jsonl`:
   ```
   uv run python -m ask_popia.page_cleaner
   ```
3. Reflow the cleaned pages so each line is one unit (heading, section, subsection or paragraph), saved to `data/cleaned/popia-act-4-of-2013.units.jsonl`:
   ```
   uv run python -m ask_popia.reflow
   ```
4. Group the units into one chunk per section (plus one for the preamble), saved to `data/cleaned/popia-act-4-of-2013.chunks.jsonl`. Each chunk carries its section number, title, chapter, part, condition and page range, and its text starts with a context line such as `Section 19 — Security measures… (Condition 7 — Security Safeguards)`:
   ```
   uv run python -m ask_popia.chunker
   ```
5. Search the chunks with BM25 keyword search (runs a few example questions):
   ```
   uv run python -m ask_popia.retriever
   ```

Run the steps from the project root, in order: each one reads the previous step's output. Steps 2 and 3 also write a `.txt` preview next to the `.jsonl` file for checking by eye. `data/cleaned/` is ignored by git, so re-run the steps to regenerate it.