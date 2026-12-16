```mermaid
flowchart LR
T["<b>Tarea</b><br/>issue + repositorio"] --> A["<b>Agente</b><br/>Claude Opus 5.5"]
A --> S["<b>Sensores</b><br/>(harness)"]
S -- "realimentación" --> A
S -. "escalado" .-> H["<b>Persona</b>"]
H -. "pista" .-> A
S --> J["<b>Juez</b><br/>tests ocultos"]
J --> M["<b>Métricas</b>"]
G["<b>Guías</b><br/>(harness)"] --> A

    classDef harness fill:#fde7dc,stroke:#eb6834,color:#0b0b0b
    classDef human fill:#d9f2e8,stroke:#1baf7a,color:#0b0b0b
    classDef base fill:#ffffff,stroke:#52514e,color:#0b0b0b
    class G,S harness
    class H human
    class T,A,J,M base
```