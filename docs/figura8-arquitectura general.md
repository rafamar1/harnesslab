```mermaid
flowchart LR
autor["<b>Autor</b><br/><i>[Persona]</i><br/>Lanza el experimento<br/>y da pistas en el escenario<br/>con verificación humana"]

    subgraph MAC["MacBook Pro de 14 pulgadas (2021) · Apple M1 Pro, 16 GB · macOS 27.0.1 [Nodo de despliegue]"]
        hl["<b>harnesslab</b><br/><i>[Contenedor: Python 3.13]</i><br/>Ejecutor, harness (guías,<br/>sensores y escalado) y juez"]
        cc["<b>Claude Code</b><br/><i>[Contenedor: CLI 2.1.330 vía<br/>claude-agent-sdk 0.2.187]</i><br/>Bucle del agente"]
        copia["<b>Copia de pylint</b><br/><i>[Contenedor: una por intento,<br/>sin historial de git]</i><br/>Código sobre el que trabaja el agente"]
        envs["<b>Entornos por tarea</b><br/><i>[Contenedor: uv, con el astroid<br/>de cada commit]</i><br/>pytest, ruff y pylint"]
        datos[("<b>data/ y runs/</b><br/><i>[Almacén: JSONL,<br/>CSV y JSON]</i><br/>Tareas, registro de selección<br/>e intentos")]
    end

    subgraph ANT["Infraestructura de Anthropic [Nube]"]
        modelo["<b>Claude Opus 5.5</b><br/><i>[Sistema externo:<br/>claude-opus-5-5]</i><br/>Modelo evaluado"]
    end

    subgraph GH["GitHub [Nube]"]
        repo["<b>pylint-dev/pylint</b><br/><i>[Sistema externo]</i><br/>Repositorio e issues"]
    end

    autor -- "Ejecuta y da pistas<br/>[consola]" --> hl
    hl -- "Lanza el agente<br/>[Claude Agent SDK]" --> cc
    cc -- "Peticiones al modelo<br/>[HTTPS, suscripción Pro]" --> modelo
    cc -- "Lee, edita y ejecuta órdenes" --> copia
    hl -- "Ejecuta sensores y juez" --> envs
    hl -- "Lee tareas y guarda intentos" --> datos
    repo -. "Solo al construir las tareas<br/>[git y API de GitHub]" .-> hl

    classDef person fill:#08427B,stroke:#052E56,color:#ffffff
    classDef container fill:#438DD5,stroke:#2E6295,color:#ffffff
    classDef external fill:#999999,stroke:#6B6B6B,color:#ffffff
    class autor person
    class hl,cc,copia,envs,datos container
    class modelo,repo external
    style MAC fill:#ffffff,stroke:#444444,stroke-dasharray:6 4
    style ANT fill:#ffffff,stroke:#444444,stroke-dasharray:6 4
    style GH fill:#ffffff,stroke:#444444,stroke-dasharray:6 4