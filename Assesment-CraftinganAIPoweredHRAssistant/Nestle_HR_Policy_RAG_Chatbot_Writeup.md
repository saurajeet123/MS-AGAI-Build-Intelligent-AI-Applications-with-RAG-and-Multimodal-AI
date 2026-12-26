# Nestlé HR Policy RAG Chatbot: Project Write-up

## 1. Project Overview

This project implements a document-grounded conversational assistant for inquiries about Nestlé human resources reports or policy documents. It uses a Retrieval-Augmented Generation (RAG) workflow: an uploaded PDF is extracted and divided into chunks, the chunks are converted to vector embeddings, relevant chunks are retrieved for each question, and GPT-3.5 Turbo generates an answer constrained to the retrieved context.

The expected result is an interactive Gradio interface in which an authorized user uploads an HR PDF, processes it, and asks questions about topics contained in the document. The implementation is designed to reduce unsupported responses and make source traceability easier by exposing PDF page metadata from retrieved documents.

No Nestlé HR PDF was included in the provided workspace. Consequently, the notebook demonstrates the complete workflow but cannot claim to have been evaluated against Nestlé-specific policy content. The supplied PDF must be authorized and current for practical use.

## 2. Objectives

- Extract text from an HR PDF using `PyPDFLoader`.
- Split long PDF text into retrievable chunks with controlled overlap.
- Convert chunks into numerical vector representations using OpenAI embeddings.
- Store and search vectors using Chroma.
- Retrieve context relevant to a user question.
- Generate an answer with GPT-3.5 Turbo from retrieved context only.
- Provide a simple, conversational Gradio interface.
- Cite retrieved PDF page numbers when available.
- Encourage users to verify answers against the source policy and consult HR for case-specific guidance.

## 3. Scope and Limitations

This is an informational document question-answering prototype, not an official Nestlé HR service. It should not be used to make employment decisions or provide definitive legal advice. RAG also has known limitations:

- OCR is required for scanned PDFs that contain images rather than extractable text.
- Similarity search may retrieve incomplete or irrelevant chunks.
- Page numbering is based on loader metadata and may not match printed document page numbers.
- Answers depend on the quality, freshness, and authorization of the uploaded document.
- Uploaded documents may contain sensitive or confidential information.
- Retrieval is currently single-turn and does not maintain an explicit structured conversation state beyond the Gradio chat history.
- The vector store is created in memory and is not persisted across notebook sessions.

## 4. Architecture

### 4.1 Logical Architecture

```mermaid
flowchart LR
    U[User] --> G[Gradio Interface]
    G -->|Upload PDF| P[PDF Temporary File]
    P --> L[PyPDFLoader]
    L --> S[Recursive Text Splitter]
    S --> E[OpenAI Embeddings]
    E --> C[(In-memory Chroma Vector Store)]

    G -->|Question| R[Similarity Retriever]
    C --> R
    R -->|Top K relevant chunks| X[Prompt + Retrieved Context]
    Q[User Question] --> X
    X --> M[GPT-3.5 Turbo]
    M --> A[Grounded Answer]
    R -->|Source metadata| PG[PDF Page Citation]
    A --> G
    PG --> G
    G --> U
```

### 4.2 Runtime Components

| Component | Technology | Responsibility |
|---|---|---|
| Interface | Gradio `Blocks`, `Chatbot`, `File`, `Textbox`, `Button` | PDF upload, processing status, and conversation |
| Document loader | LangChain `PyPDFLoader` | Reads PDF pages and preserves page metadata |
| Text splitter | `RecursiveCharacterTextSplitter` | Splits documents into overlapping retrieval chunks |
| Embedding model | OpenAI `text-embedding-3-small` | Converts chunk text to numeric vectors |
| Vector database | Chroma | Stores vectors and performs similarity search |
| Retriever | LangChain `as_retriever` | Retrieves the top four relevant chunks |
| Answer generator | OpenAI `gpt-3.5-turbo` | Generates answers from prompt and retrieved context |
| QA orchestration | LangChain `RetrievalQA` | Coordinates retrieval and generation |
| State | Gradio `State` | Holds the processed QA chain for the session |

### 4.3 Request and Processing Flow

1. The user uploads a PDF in Gradio.
2. Selecting **Process PDF** invokes `process_pdf`.
3. `PyPDFLoader` loads document pages.
4. `RecursiveCharacterTextSplitter` divides pages into text chunks.
5. OpenAI embeddings convert chunks to vectors.
6. Chroma indexes the vectors in memory.
7. LangChain creates a retriever and `RetrievalQA` chain.
8. The user sends a question.
9. The retriever finds the most similar chunks.
10. The prompt combines those chunks and the question.
11. GPT-3.5 Turbo generates a constrained response.
12. Retrieved source page metadata is appended to the chatbot response.

## 5. Implementation Details

### 5.1 Environment and API Setup

The notebook installs LangChain packages, Chroma, `pypdf`, the OpenAI SDK, and Gradio. It requests `OPENAI_API_KEY` securely at notebook runtime if the environment variable is not already set.

The key should be supplied through the notebook environment or a supported secret mechanism. It should not be hard-coded or saved in notebook output. In shared environments, API usage and billing should be monitored.

### 5.2 PDF Loading and Chunking

`PyPDFLoader` extracts PDF pages and retains metadata such as the PDF page number. The implementation uses `RecursiveCharacterTextSplitter` with a chunk size of 1,200 characters and an overlap of 150 characters.

The overlap preserves context across chunk boundaries. Empty chunks are removed. If no text can be extracted, the application raises an actionable error indicating that OCR may be required.

Chunk size and overlap can be tuned according to document density and model context. Very large chunks may reduce retrieval precision, while very small chunks may split policy statements or procedures.

### 5.3 Embeddings and Vector Storage

The notebook initializes OpenAI embeddings with `text-embedding-3-small`. Each text chunk is embedded and stored in Chroma. Chroma performs vector similarity search when the retriever receives a question.

The current store is ephemeral. For a production deployment, an authenticated persistent store could use Chroma persistence or another approved vector database. Access controls should reflect document confidentiality.

### 5.4 Prompt Design

The prompt requires the model to:

- Use only supplied policy context.
- Answer clearly and concisely.
- Identify when the supplied context is insufficient.
- Avoid inventing policy.
- Avoid employment decisions or legal advice.
- Recommend official HR guidance for case-specific matters.
- Cite PDF page numbers when metadata is available.

The temperature is set to zero to favor consistent and deterministic answers. The system should still be tested for hallucination and retrieval failures.

### 5.5 Question Answering

The retrieval chain uses `RetrievalQA`, `stuff` chain type, and four retrieved documents. `"Stuff"` places the retrieved chunks into one prompt. It is suitable for a small number of short chunks, but a larger document or larger chunk count may require an alternative map or refine strategy.

The chain is created after PDF processing and stored in Gradio state.

### 5.6 Gradio Interface

The interface includes:

- A PDF upload control restricted to `.pdf`.
- A **Process PDF** button.
- A status textbox.
- A multi-turn `Chatbot` display.
- A question textbox and send control.
- Session state for the processed QA chain.

The interface does not launch a public share link (`share=False`) in the notebook. Public or remote deployment requires organizational approval and appropriate security review.

## 6. Notebook Structure

The notebook is organized into the following stages:

1. Environment setup and API key collection.
2. PDF loading and text splitting.
3. Embedding and Chroma vector construction.
4. Prompt and GPT-3.5 Turbo configuration.
5. RetrievalQA construction.
6. Gradio interface and application launch.
7. Submission and verification notes.

## 7. Execution Instructions

1. Open the notebook in a Python 3.10 or newer environment such as VS Code or Colab.
2. Run the package installation cell.
3. Provide an OpenAI API key through the secure prompt or environment.
4. Run the imports and function-definition cells.
5. Run the final Gradio cell.
6. Open the URL printed by Gradio.
7. Upload an authorized, text-extractable HR PDF.
8. Select **Process PDF**.
9. Confirm the chunk-indexing status.
10. Ask questions that are based on the uploaded document.
11. Verify answers and cited page numbers against the PDF.

For PDFs containing only scanned images, OCR must be added before `PyPDFLoader` text extraction can work effectively.

## 8. Test Strategy

Recommended tests include:

- Upload a valid PDF and verify that chunks are indexed.
- Upload no PDF and verify that an upload prompt is shown.
- Upload a corrupted or unsupported file and verify graceful error handling.
- Ask a question explicitly answered in the PDF.
- Ask a question not covered by the PDF and confirm the insufficient-context response.
- Ask a question not in the PDF to test hallucination resistance.
- Verify that cited page numbers correspond to retrieved source chunks.
- Repeat the same question and compare consistency.
- Test with scanned or image-only PDFs.
- Test with very short and very long PDFs.
- Check for API key, PDF, and response data exposure.

Example test questions should be generated from the source document. They should cover named policies, eligibility rules, procedures, reporting contacts, and deadlines if those elements exist in the document.

## 9. Deployment and Operational Considerations

For a practical deployment:

- Use approved file storage and transient processing.
- Encrypt PDF and vector-store data according to organizational policy.
- Authenticate users and restrict confidential documents.
- Enforce upload size and file type limits.
- Add malware and PDF validation.
- Add logging without storing sensitive prompt or document content unnecessarily.
- Use current, approved model and embedding names.
- Pin dependency versions for reproducible environments.
- Add monitoring for API latency, failures, and estimated cost.
- Version and retain a document index for policy audits.
- Add human escalation and official HR contact routes.

Gradio's local or public URL should not be considered a security boundary. Public sharing should be disabled unless specifically approved.

## 10. Security and Responsible Use

- Do not place API keys in source code or notebook output.
- Obtain authorization before uploading corporate documents.
- Apply retention and deletion policies to uploaded PDFs and derived vectors.
- Avoid using the prototype for protected employment decisions.
- Display policy provenance and the document version.
- Inform users that answers can be incomplete or inaccurate.
- Confirm current policy with an authorized HR source.

## 11. Expected Result

The completed application should allow a user to:

1. Upload an HR PDF.
2. Process and index its text.
3. Ask questions in a conversational interface.
4. Receive responses grounded in the document.
5. See PDF source page references.
6. Receive a clear insufficiency message when the document lacks an answer.

Because the source PDF is absent, Nestlé-specific output, accuracy metrics, and a document-specific sample conversation cannot yet be included as verified project evidence.

## 12. Deliverables

- `Nestle_HR_Policy_RAG_Chatbot.ipynb`: complete notebook workflow.
- `Nestle_HR_Policy_RAG_Chatbot_Writeup.md`: project overview, architecture, implementation, testing, and operational guidance.
- Optional: screenshots of the PDF-processing and chat states once the application is running and approved for capture.
- Optional: a sample test report based on an authorized source PDF.

## 13. Conclusion

The project demonstrates the major components of a practical RAG chatbot: PDF ingestion, text chunking, embeddings, vector search, prompt-guided generation, source metadata, and a Gradio user interface. The notebook's core architecture is suitable as a prototype, while production use would require persistent and secured storage, document governance, robust testing, OCR support, dependency pinning, and organizational deployment controls.
