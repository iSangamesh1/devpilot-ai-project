# Module 3: Chunking
# Why we can't embed whole documents

# A doc page might have 5,000 words covering ten topics. If you turn it into one vector, that vector is a blurry average of all ten topics, and a question about one topic matches it weakly. Three reasons to chunk:

# Precision: one chunk should be about one idea, so its vector is sharp.
# Context window and cost: you send only the top few chunks to the LLM, not whole pages.
# Model limits: embedding models have a maximum input length.
# The trade-off
# Chunks too small (a sentence): they lose context. "Set it to 512" is meaningless without knowing what "it" is.
# Chunks too big (a whole page): the vector gets blurry, and you send lots of irrelevant text to the LLM.
# A common starting point for docs is 500–1,000 characters (roughly 125–250 tokens), and you tune it using evaluation in Module 6. Don't guess, measure.
# Strategies, from simplest to smartest
# Fixed-size: cut every N characters. Simple, but it slices mid-sentence and mid-code-block.
# Recursive / separator-aware: try to split on paragraph breaks first, then lines, then sentences, then words, so pieces stay natural. (LangChain's RecursiveCharacterTextSplitter does this, and we'll meet it in Module 8.)
# Structure-aware: for Markdown, split on headings so each chunk belongs to one section. This is the best fit for docs.
# Semantic: split where the meaning shifts, detected by embedding similarity between sentences. More expensive, and usually not needed first.
# Two key techniques
# Overlap: repeat the last bit of one chunk at the start of the next, so a fact split across a boundary still appears whole in one chunk. Typically 10–20% of the chunk size.
# Metadata: attach source, heading and chunk_id to every chunk. Later this gives you citations ("from page X, section Y") and filtering (only Terraform docs). We also prepend the heading to the chunk text, so a chunk like "Set to 512" starts with "Lambda > Memory size" and its embedding carries that context.
# Code: chunking_basics.py

# We write it by hand first, so you see what the libraries later do for you.

import re
from dataclasses import dataclass

SAMPLE_DOC = """# Lambda functions

AWS Lambda runs your code without you managing servers.

## Memory size

Use the memorySize property to set how much memory your function gets.
The value is in MB and can range from 128 to 10240. CPU power scales
with memory, so a larger value also makes the function faster.

```yaml
functions:
  hello:
    handler: handler.hello
    memorySize: 512
```

## Timeout

Use the timeout property to limit how long a function can run, in seconds.
The default is 6 seconds in the Serverless Framework, and the maximum
for Lambda is 900 seconds (15 minutes).

## Environment variables

Define environment variables under the environment key. They are available
to your code at runtime. Do not store secrets in plain text; use a secrets
manager instead.
"""

@dataclass
class Chunk:
    text: str
    source: str
    heading: str
    chunk_id: int

def fixed_size_chunks(text: str, size: int = 300) -> list[str]:
    """The naive approach: cut every `size` characters, ignoring structure."""
    return [text[i:i + size] for i in range(0, len(text), size)]

def split_sections(markdown: str) -> list[tuple[str, str]]:
    """Split a Markdown doc into (heading, body) pairs on lines starting with #."""
    sections = []
    heading = "Introduction"
    buffer = []
    for line in markdown.splitlines():
        if re.match(r"^#{1,6}\s", line):
            if "".join(buffer).strip():
                sections.append((heading, "\n".join(buffer).strip()))
            heading = line.lstrip("#").strip()
            buffer = []
        else:
            buffer.append(line)
    if "".join(buffer).strip():
        sections.append((heading, "\n".join(buffer).strip()))
    return sections

def markdown_chunks(markdown: str, source: str,
                    max_chars: int = 500, overlap: int = 80) -> list[Chunk]:
    chunks: list[Chunk] = []
    for heading, body in split_sections(markdown):
        # Small section -> one chunk. Large section -> pack paragraphs up to max_chars.
        pieces, current = [], ""
        for para in body.split("\n\n"):
            if current and len(current) + len(para) + 2 > max_chars:
                pieces.append(current)
                current = current[-overlap:] + "\n\n" + para  # carry overlap forward
            else:
                current = f"{current}\n\n{para}" if current else para
        if current:
            pieces.append(current)

        for piece in pieces:
            chunks.append(Chunk(
                text=f"{heading}\n\n{piece}",   # prepend heading for context
                source=source,
                heading=heading,
                chunk_id=len(chunks),
            ))
    return chunks

if __name__ == "__main__":
    print("=== FIXED-SIZE (naive) ===")
    for i, c in enumerate(fixed_size_chunks(SAMPLE_DOC)):
        print(f"--- chunk {i} ({len(c)} chars) ---\n{c}\n")

    print("\n=== MARKDOWN-AWARE ===")
    for c in markdown_chunks(SAMPLE_DOC, source="lambda-functions.md"):
        print(f"--- chunk {c.chunk_id} | heading: {c.heading} | {len(c.text)} chars ---")
        print(c.text, "\n")