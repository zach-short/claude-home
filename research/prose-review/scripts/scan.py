"""Review UTF-8 text locally. Findings can reflect intentional language or layout choices."""

import re
import sys
import unicodedata
from pathlib import Path


def reason(char):
    if char in " \r\n\t":
        return None
    if char == "\u00ad":
        return "soft hyphen (optional line break)"
    category = unicodedata.category(char)
    if category == "Cc":
        return "unexpected control"
    name = unicodedata.name(char, "unnamed")
    if category.startswith("Z"):
        return f"spacing or layout ({name})"
    if category == "Cf":
        return f"formatting, script or direction ({name})"
    if name.startswith(("VARIATION SELECTOR", "MONGOLIAN FREE VARIATION SELECTOR")):
        return f"glyph selection ({name})"
    if char in "\u034f\u115f\u1160\u17b4\u17b5\u2800\u3164\uffa0":
        return f"combining mark or blank glyph ({name})"
    return None


def findings(text):
    """Count code points starting at one. Treat CRLF as one line break."""
    line = column = 1
    for index, char in enumerate(text):
        if char == "\n" and index and text[index - 1] == "\r":
            continue
        detail = reason(char)
        if detail:
            yield f"{line}:{column} U+{ord(char):04X} {detail}"
        if char in "\r\n\x85\u2028\u2029":
            line += 1
            column = 1
        else:
            column += 1


def candidate(text):
    """Caller must select only newly drafted English prose, excluding quotes, code and links."""
    visible = text.replace("\u200b", "")
    if (not re.fullmatch(r"[A-Za-z ,.?!\r\n]+", visible)
            or not re.search(r"[A-Za-z]", visible)
            or re.search(r"\.[A-Za-z]|(?:^|[\r\n]) {4}", visible)):
        raise ValueError
    def keep_internal(match):
        start, end = match.span()
        if start == 0 or end == len(text):
            return ""
        if text[start - 1].isspace() or text[end].isspace():
            return ""
        return match.group()

    return re.sub("\u200b+", keep_internal, text)


def main(args):
    clean = args == ["--clean-plain", "-"]
    if not clean and (len(args) != 1 or (args[0] != "-" and args[0].startswith("-"))):
        print("Usage: scan.py FILE | scan.py - | scan.py --clean-plain -", file=sys.stderr)
        return 2
    try:
        data = sys.stdin.buffer.read() if args[-1] == "-" else Path(args[-1]).read_bytes()
        text = data.decode("utf-8")
    except (OSError, UnicodeError):
        print("Cannot read input as UTF-8.", file=sys.stderr)
        return 2

    if clean:
        try:
            result = candidate(text)
        except ValueError:
            print("Cleanup refused. Review this selection manually.", file=sys.stderr)
            return 2
        sys.stdout.buffer.write(result.encode("utf-8"))
    else:
        for finding in findings(text):
            print(finding)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
