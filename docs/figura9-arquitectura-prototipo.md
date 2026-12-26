```mermaid
flowchart TB
autor["<b>Autor</b><br/><i>[Persona]</i><br/>Lanza el experimento y da pistas<br/>en el tercer escenario"]

    subgraph HL["harnesslab [Contenedor: Python 3.13]"]
        cli["<b>Consola</b><br/><i>[cli.py y config.py]</i><br/>Comandos y configuración"]
        tasks["<b>Construcción del conjunto</b><br/><i>[tasks/]</i><br/>Selecciona y valida las tareas"]
        run["<b>Ejecutor</b><br/><i>[runner.py]</i><br/>Lleva cada intento<br/>de principio a fin"]
        met["<b>Métricas y gráficas</b><br/><i>[metrics/ y report/]</i><br/>Pass@k, coste y CO₂"]
        agente["<b>Agente</b><br/><i>[agent/]</i><br/>Abre la sesión y registra<br/>lo que hace el agente"]
        har["<b>Harness</b><br/><i>[harness/]</i><br/>Guías, sensores<br/>y escalado a la persona"]
        juez["<b>Juez</b><br/><i>[evaluation/]</i><br/>Pasa los tests ocultos"]
    end

    cc["<b>Claude Code</b><br/><i>[Contenedor: CLI vía<br/>Claude Agent SDK]</i><br/>Bucle del agente"]
    data[("<b>data/</b><br/><i>[Almacén: JSONL y CSV]</i><br/>Tareas y registro<br/>de selección")]
    runs[("<b>runs/</b><br/><i>[Almacén: JSON]</i><br/>Intentos guardados")]

    autor -- "Comandos" --> HL
    cli --> tasks
    cli --> run
    cli --> met
    tasks --> data
    run -.-> data
    run --> agente
    run --> har
    run --> juez
    run --> runs
    met -.-> runs
    agente -- "Mensajes" --> cc

    classDef person fill:#08427B,stroke:#052E56,color:#ffffff
    classDef container fill:#438DD5,stroke:#2E6295,color:#ffffff
    classDef component fill:#CFE3F7,stroke:#2E6295,color:#1a1a1a
    classDef harness fill:#FBE9E0,stroke:#E07A50,stroke-width:2px,color:#1a1a1a
    class autor person
    class cc,data,runs container
    class cli,tasks,run,met,agente,juez component
    class har harness
    style HL fill:#ffffff,stroke:#444444,stroke-dasharray:6 4
```