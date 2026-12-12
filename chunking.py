def split_text(text: str, size: int = 1000, overlap: int = 200) -> list[str]:
    if size <= 0:
        raise ValueError("size deve essere maggiore di 0")
    if not 0 <= overlap < size:
        raise ValueError("overlap deve essere >= 0 e minore di size")

    text = text.strip()
    chunks = []
    start = 0
    while start < len(text):
        end = start + size
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= len(text):  # abbiamo raggiunto la fine del testo
            break
        start = end - overlap  # il prossimo chunk riparte "indietro" di overlap caratteri
    return chunks