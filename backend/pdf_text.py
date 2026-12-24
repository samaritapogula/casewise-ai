"""Text the PDF fonts can print: the built-in Helvetica has Western letters only."""


def _prints(char: str) -> bool:
    try:
        return bool(char.encode("cp1252"))
    except UnicodeEncodeError:
        return False


def printable(value) -> str:
    """Drop symbols such as emoji, but refuse words in another script: they would print as black boxes."""
    text = str(value or "").replace("₹", "INR ")
    words = [word for word in text.split() if any(char.isalpha() and not _prints(char) for char in word)]
    if words:
        raise ValueError("PDFs can only print English letters. Please rewrite this in English letters: " + " ".join(words[:5]))
    return "".join(filter(_prints, text))
