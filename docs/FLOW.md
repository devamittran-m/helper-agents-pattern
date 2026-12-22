# Flowcharts

## 1. The whole session

```mermaid
flowchart TD
    A[Person sends requests, some while work is running] --> B[Main agent reads them and updates one task list]
    B --> C[Plan: split the work]
    C --> D{For each task: delegate?}
    D -- yes --> E[Write a brief with the rules repeated]
    E --> F[Start helper in the background]
    D -- no --> G[Queue it for the main agent]
    F --> H[Helper works in its own folder]
    G --> I[Main agent works through its queue]
    H --> J[Notification: helper's final report]
    J --> K[Main agent verifies the report]
    I --> K
    K --> L{All tasks done and checked?}
    L -- no --> I
    L -- yes --> M[One final report to the person]
```

## 2. The real session, as a sequence

```mermaid
sequenceDiagram
    participant P as Person
    participant M as Main agent
    participant H3 as Helper: benefit-rules-eval
    participant H4 as Helper: trading-mandate-eval
    participant H5 as Helper: reconciliation-eval
    P->>M: Build five projects, docs, update my site
    M->>H3: start (fork, brief)
    M->>H4: start (fork, brief)
    M->>H5: start (fork, brief)
    Note over M: writes plan doc
    Note over M: builds expense-policy-eval
    Note over M: builds vendor-bank-fraud-eval
    H3-->>M: notification: 59 tests pass
    H4-->>M: notification: 21 tests pass
    Note over M: re-runs tests, checks authors
    H5-->>M: notification: 25 tests pass
    Note over M: packages, writes docs, updates site
    M->>P: one report with every task and document
```

## 3. Deciding whether to delegate

```mermaid
flowchart TD
    T[Task] --> A{User-facing or irreversible?}
    A -- yes --> MAIN[Main agent]
    A -- no --> B{Depends on other tasks?}
    B -- yes --> MAIN
    B -- no --> C{Smaller than writing a brief?}
    C -- yes --> MAIN
    C -- no --> D{Shares a resource with a helper?}
    D -- yes --> MAIN
    D -- no --> E{Main agent has enough of its own work?}
    E -- no --> MAIN
    E -- yes --> F{Helper limit reached?}
    F -- yes --> MAIN
    F -- no --> G{Needs the conversation so far?}
    G -- yes --> FORK[Fork helper]
    G -- no --> FRESH[Fresh helper]
```

## 4. A helper's life

```mermaid
stateDiagram-v2
    [*] --> Briefed: main agent calls the helper tool
    Briefed --> Working: runs in the background
    Working --> Working: its own tool calls, in its own context
    Working --> Reported: final report
    Working --> Crashed: error
    Reported --> Verified: main agent checks the claims
    Reported --> Flagged: a claim is false
    Crashed --> Flagged
    Verified --> [*]
    Flagged --> [*]: reported to the person, or redone
```

## 5. What a helper sees and returns

```mermaid
flowchart LR
    subgraph In
      B[Brief]
      C[Conversation so far, if a fork]
      T[Tools]
    end
    subgraph Helper
      L[Loop: think, call a tool, read result]
    end
    subgraph Out
      R[One final report]
    end
    B --> L
    C --> L
    T <--> L
    L --> R
```

The helper's intermediate steps stay in its own context. Only the report goes
back, which keeps the main agent's context small, and is why the main agent
has to verify.
