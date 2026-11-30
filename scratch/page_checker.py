import pymupdf

path = 'data/raw/popia-act-4-of-2013.pdf'
doc = pymupdf.open(path)

lines_to_check = [
    'placeholder',
    'No. 37067',
    'GOVERNMENT GAZETTE, 26 November 2013',
    'Act No. 4 of 2013',
    'Protection of Personal Information Act, 2013'
]

def check_footer(page_lines):
    """Check the page ends with: the page number, then margin line numbers 5, 10, 15, ..."""
    page_number = page_lines[0].strip()

    # Walk backwards from the last line, collecting lines that are just digits.
    trailing_numbers = []
    for line in reversed(page_lines):
        if not line.strip().isdigit():
            break
        trailing_numbers.append(line.strip())
    trailing_numbers.reverse()

    # Expected: [page number, '5', '10', ..., up to however many line numbers there are].
    line_number_count = len(trailing_numbers) - 1
    expected = [page_number] + [str(5 * i) for i in range(1, line_number_count + 1)]

    if not trailing_numbers:
        return ["footer: no trailing numbers found"]
    if trailing_numbers != expected:
        return [f"footer: expected {expected}, found {trailing_numbers}"]
    return []


print(f"sorting through {doc.page_count} pages")
pages_ok = 0

for page in doc:
    page_lines = page.get_text().splitlines()
    problems = []

    if len(page_lines) < len(lines_to_check):
        problems.append(f"only {len(page_lines)} lines on the page")
    else:
        for index, expected in enumerate(lines_to_check):
            found = page_lines[index].strip()
            if index == 0:
                if not found.isdigit():
                    problems.append(f"line 0: expected a page number, found {found!r}")
            elif found != expected:
                problems.append(f"line {index}: expected {expected!r}, found {found!r}")

        problems.extend(check_footer(page_lines))

    if problems:
        print(f"\npage {page.number} does not match:")
        for problem in problems:
            print(f"  {problem}")
    else:
        pages_ok += 1

print(f"\n{pages_ok} of {doc.page_count} pages OK")
