
# System Workflow

```mermaid
flowchart TD
    A[WhatsApp User] --> B[WhatsApp Cloud API]
    B --> C[Python Backend]
    C --> D[Message Preprocessing]
    D --> E[AI / NLP]
    E --> F[RAG Retrieval]
    F --> G[Legal Source Verification]
    G --> H{Reliable Information Found?}
    H -->|Yes| I[Generate AI Answer]
    H -->|No| J[Generate No Verified Information Response]
    I --> K[WhatsApp Cloud API]
    J --> K
    K --> L[User Receives Response]
```
