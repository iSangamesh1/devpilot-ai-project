from pathlib import Path
from langchain_text_splitters import MarkdownHeaderTextSplitter
from pathlib import Path
from langchain_text_splitters import MarkdownHeaderTextSplitter
from langchain_ollama import OllamaEmbeddings, ChatOllama
from langchain_chroma import Chroma
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough

DB_DIR = "chroma_lc"
embeddings = OllamaEmbeddings(model="nomic-embed-text")

# This version checks whether the database actually has content, and it stops with a clear error when docs/ is empty, so it can't fail silently.
# 1. Open the store; if it is empty, ingest the docs (split by heading, embed, store)
store = Chroma(collection_name="devpilot_lc", embedding_function=embeddings, persist_directory=DB_DIR)
if not store.get(limit=1)["ids"]:
    splitter = MarkdownHeaderTextSplitter(
        headers_to_split_on=[("#", "title"), ("##", "heading")],
        strip_headers=False,                      # keep the heading text in the chunk
    )
    docs = []
    for path in sorted(Path("docs").glob("*.md")):
        for d in splitter.split_text(path.read_text(encoding="utf-8")):
            d.metadata["source"] = path.name
            docs.append(d)
    if not docs:
        raise RuntimeError("No .md files found in docs/")
    store.add_documents(docs)
    print(f"ingested {len(docs)} chunks")

# 2. Retriever
retriever = store.as_retriever(search_kwargs={"k": 3})

# 3. Prompt
prompt = ChatPromptTemplate.from_messages([
    ("system", """You are DevPilot, an assistant for developers.

    Rules:
    - Use ONLY the numbered context below. Do not use outside knowledge, even if you know the answer.
    - If the context does not clearly answer the question, reply exactly: "I don't know based on the provided docs."
    - After each fact, cite the context number like [1].
    - Be concise."""),
    ("human", "Context:\n{context}\n\nQuestion: {question}"),
])


def format_docs(docs):
    return "\n\n".join(f"[{i}] ({d.metadata['source']})\n{d.page_content}"
                       for i, d in enumerate(docs, start=1))


# 4. The chain
# The chain: the dictionary at the start runs the retriever on the question, formats the chunks, and passes the original question through unchanged. Then the prompt, LLM and parser follow.
llm = ChatOllama(model="llama3.2", temperature=0)
chain = {"context": retriever | format_docs,
         "question": RunnablePassthrough()} | prompt | llm | StrOutputParser()

if __name__ == "__main__":
    print(chain.invoke("What is the longest a function is allowed to run?"))
    # chain.invoke(question) runs the whole pipeline, like answer() did.
