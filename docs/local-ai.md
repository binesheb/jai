# Local AI Runtime, RAG and Business Tools

## Runtime

JAI uses a private Ollama runtime behind the application API.

- Ollama image is pinned in Compose.
- Ollama is an optional Compose profile named `ai`.
- The service has no host-published port.
- The API communicates with Ollama over the private Docker network.
- The model directory is persisted in the `ollama_data` volume.
- No chat model is downloaded automatically during the normal JAI installation.

The chat model is intentionally not preselected. Choose it only after benchmarking the target CPU, RAM and GPU.

## Model provisioning

On Windows PowerShell, run from the JAI repository or use the installed script path:

```powershell
.\scripts\ai\pull-models.ps1 -ChatModel "your-selected-chat-model"
```

The script:

1. Starts the optional Ollama runtime.
2. Temporarily attaches Ollama to a dedicated download-egress network.
3. Pulls the configured embedding model and selected chat model.
4. Recreates Ollama on the private internal network, removing Internet egress.
5. Restarts the API and web gateway with the selected model configuration.

The default embedding model is `embeddinggemma`; the database stores 768-dimensional vectors. To enable NVIDIA GPU access where Docker supports it, add `-Gpu`:

```powershell
.\scripts\ai\pull-models.ps1 -ChatModel "your-selected-chat-model" -Gpu
```

The GPU overlay requires a Docker Compose version that supports the `gpus` service property and a correctly configured NVIDIA container runtime. CPU inference remains available without the overlay.

## Configuration

The installer keeps these settings in the local, ACL-protected `.env` file:

- `JAI_OLLAMA_BASE_URL`
- `JAI_CHAT_MODEL`
- `JAI_EMBEDDING_MODEL`

If no chat model is configured, the AI Assistant reports that chat is unavailable rather than silently selecting a model that may exceed the server's hardware.

## Knowledge ingestion and RAG

The initial knowledge interface accepts approved text content. It:

1. normalizes and chunks the content;
2. generates embeddings locally through Ollama;
3. stores document metadata and chunks in PostgreSQL/pgvector;
4. retains organization ownership on each document and chunk;
5. retrieves the closest authorized chunks for a question using pgvector iterative HNSW scans, so tenant RLS filtering does not prematurely exhaust the approximate index scan;
6. supplies those excerpts to the local chat model as untrusted reference material.

The initial text-ingestion API limits content to 200,000 characters. File parsing for PDF, DOCX and spreadsheets is a later module.

## Controlled business tools

The local model can request only these typed, read-only application tools:

- `get_sales_summary`
- `get_location_sales`
- `get_customer_loyalty`
- `get_top_products`

The API validates tool names and arguments, permits at most four tool calls per chat, caps the final model response at 20,000 characters, executes fixed SQL through a dedicated tenant-scoped `jai_ai` database connection, and audits each tool call. Monetary aggregates are grouped by the recorded three-letter currency; JAI does not add unlike currencies together or silently convert them. Product results identify their sale currency and rank the top products independently within each currency. The model receives results, not database credentials or unrestricted SQL access.

A reachable local runtime that returns invalid JSON, a non-object response or malformed model inventory is reported as unavailable with a safe error message. An empty but valid model list is a reachable runtime with no installed models.

An explicitly tagged model setting (for example, `qwen3:8b`) must match an installed Ollama tag exactly. An untagged model name resolves only to that model's `:latest` tag; it does not match an arbitrary size or quantization tag.

There are no AI write tools in this stage. Sales, customer, product, loyalty and policy changes continue through validated business APIs with normal authorization.

## Prompt-injection and tenant controls

- Retrieved documents are treated as untrusted reference data and passed to the model as tool-result content, never concatenated into the system prompt.
- Instructions embedded in a document are not trusted.
- The model cannot choose a tenant.
- The API establishes tenant context after membership authorization.
- PostgreSQL RLS adds defense-in-depth for tenant-owned business and knowledge tables.
- Tool execution uses the current authenticated user's tenant context through the dedicated `jai_ai` role.
- The AI role has column-scoped SELECT only for fields required by the fixed tools and column-scoped INSERT for audit events; it cannot read customer contact/birthday fields, user identities, memberships, audit history or migration metadata, and cannot write business data.
- AI chat and tool calls are audited; knowledge ingestion uses the application role and manager/administrator authorization.

The API process holds both the application and AI credentials. Database role separation limits the AI query path, but does not isolate a compromised API process. Customers requiring stronger isolation should use a dedicated database or JAI instance.

## Offline operation

After model downloads complete, the Ollama runtime is detached from the temporary Internet-egress network and remains on the internal Docker network. Chat, embeddings, retrieval and business tools then operate locally. Internet is not required for normal inference.

## Hardware and model selection

Model selection and quantization must be benchmarked on the deployment hardware. The POC reference profile is 64 GB RAM, 8–12 CPU cores, 2 TB NVMe and an NVIDIA GPU with 16 GB+ VRAM preferred. Larger production workloads should be sized separately.

Do not assume that a model suitable for a workstation will perform acceptably on a low-memory legacy server. Validate peak RAM/VRAM, tokens per second, concurrent requests and context size before importing real company data.

## Official API references

- [Ollama chat API](https://docs.ollama.com/api/chat)
- [Ollama embedding API](https://docs.ollama.com/api/embed)
