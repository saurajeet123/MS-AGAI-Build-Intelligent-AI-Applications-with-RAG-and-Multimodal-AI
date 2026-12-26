import os
from typing import Optional

import gradio as gr

try:
    from langchain_community.document_loaders import PyPDFLoader
    from langchain_text_splitters import RecursiveCharacterTextSplitter
    from langchain_openai import OpenAIEmbeddings, ChatOpenAI
    from langchain_chroma import Chroma
    from langchain.chains import RetrievalQA
    from langchain_core.prompts import PromptTemplate

    LANGCHAIN_AVAILABLE = True
except ImportError:
    LANGCHAIN_AVAILABLE = False


QA_PROMPT = None
if LANGCHAIN_AVAILABLE:
    QA_PROMPT = PromptTemplate(
        input_variables=["context", "question"],
        template="""You are an HR policy information assistant. Answer using only the supplied policy context.

Rules:
1. Answer the question clearly and concisely.
2. Quote or closely paraphrase relevant policy language when useful.
3. If the context does not contain enough information, say: "The provided document does not contain enough information to answer that confidently." Do not invent policy.
4. Do not make employment decisions or provide legal advice. Recommend contacting the appropriate HR representative for case-specific guidance.
5. Cite the relevant PDF page number(s) from the metadata if available.

Policy context:
{context}

Question:
{question}

Answer:""",
    )


def load_and_split_pdf(pdf_path: str):
    documents = PyPDFLoader(pdf_path).load()
    if not documents:
        raise ValueError("No pages could be read from the PDF.")

    splitter = RecursiveCharacterTextSplitter(chunk_size=1200, chunk_overlap=150)
    chunks = [chunk for chunk in splitter.split_documents(documents) if chunk.page_content.strip()]
    if not chunks:
        raise ValueError(
            "The PDF contained no extractable text. A scanned PDF may require OCR."
        )
    return chunks


def build_qa_chain(chunks, api_key: str):
    os.environ["OPENAI_API_KEY"] = api_key
    embeddings = OpenAIEmbeddings(model="text-embedding-3-small")
    vector_store = Chroma.from_documents(documents=chunks, embedding=embeddings)
    llm = ChatOpenAI(model="gpt-3.5-turbo", temperature=0)
    return RetrievalQA.from_chain_type(
        llm=llm,
        chain_type="stuff",
        retriever=vector_store.as_retriever(
            search_type="similarity", search_kwargs={"k": 4}
        ),
        chain_type_kwargs={"prompt": QA_PROMPT},
        return_source_documents=True,
    )


def process_pdf(pdf_file, api_key: str):
    if not LANGCHAIN_AVAILABLE:
        return None, "Required Python packages are not installed. See the setup instructions."
    if pdf_file is None:
        return None, "Please upload an authorized HR PDF."
    if not api_key.strip():
        return None, "Please provide an OpenAI API key."

    try:
        chunks = load_and_split_pdf(pdf_file)
        qa_chain = build_qa_chain(chunks, api_key.strip())
        return qa_chain, f"PDF processed successfully: {len(chunks)} text chunks indexed."
    except Exception as exc:
        return None, f"Unable to process PDF: {exc}"


def chat(message: str, history, qa_chain):
    if qa_chain is None:
        return history + [
            {"role": "user", "content": message},
            {
                "role": "assistant",
                "content": "Please provide an API key and upload/process an authorized HR PDF first.",
            },
        ]
    if not message.strip():
        return history

    try:
        result = qa_chain.invoke({"query": message})
        sources = result.get("source_documents", [])
        answer = result["result"].strip()
        if sources:
            pages = sorted(
                {str(doc.metadata.get("page", "unknown")) for doc in sources}
            )
            answer += "\n\nSource page(s): " + ", ".join(pages)
        return history + [
            {"role": "user", "content": message},
            {"role": "assistant", "content": answer},
        ]
    except Exception as exc:
        return history + [
            {"role": "user", "content": message},
            {"role": "assistant", "content": f"The request could not be completed: {exc}"},
        ]


environment_key = os.getenv("OPENAI_API_KEY", "")

with gr.Blocks(title="Nestlé HR Policy Chatbot") as demo:
    gr.Markdown("# Nestlé HR Policy Chatbot")
    gr.Markdown(
        "Upload an authorized HR PDF, process it, and ask document-grounded questions. "
        "Answers are not a substitute for official HR guidance."
    )

    api_key = gr.Textbox(
        label="OpenAI API key",
        value=environment_key,
        type="password",
        placeholder="Set OPENAI_API_KEY or enter it securely here",
    )
    pdf = gr.File(label="HR policy/report PDF", file_types=[".pdf"])
    process_button = gr.Button("Process PDF", variant="primary")
    status = gr.Textbox(label="Status", interactive=False)
    qa_state = gr.State(value=None)

    process_button.click(
        process_pdf,
        inputs=[pdf, api_key],
        outputs=[qa_state, status],
    )

    chatbot = gr.Chatbot(
        label="Conversation",
        height=420,
    )
    message = gr.Textbox(
        label="Question",
        placeholder="Ask about leave, benefits, conduct, or another topic covered by the uploaded document...",
    )
    send = gr.Button("Send")
    send.click(chat, inputs=[message, chatbot, qa_state], outputs=[chatbot])
    message.submit(chat, inputs=[message, chatbot, qa_state], outputs=[chatbot])


if __name__ == "__main__":
    demo.launch(server_name="127.0.0.1", server_port=7860, share=False)
