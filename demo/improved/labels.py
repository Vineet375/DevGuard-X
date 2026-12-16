def label(text):
    if not text:
        raise ValueError("Missing label")
    return text.strip()

