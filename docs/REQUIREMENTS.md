# Requirement register

Every anchor inherits the complete acceptance text in the master handoff. No gate is closed by file presence.

| ID | Package | Dependencies | State | Evidence |
|---|---|---|---|---|
| A1 | Installable application and capability baseline | none. | OPEN | — |
| A2 | Strict research object schemas and canonical identity | A1. | OPEN | — |
| A3 | Transactional workspace, project history and recovery | A2. | OPEN | — |
| A4 | Content-addressed artifact store and bounded imports | A2,A3. | OPEN | — |
| A5 | Shared service, SDK and CLI foundation | A1,A2,A3,A4. | OPEN | — |
| B1 | Typed tabular intake and native previews | A5. | OPEN | — |
| B2 | Document, array and media catalog | A4,A5. | OPEN | — |
| B3 | Scientific metadata, tags and collections | B1,B2. | OPEN | — |
| B4 | Bounded search, facets and catalog navigation | B3. | OPEN | — |
| B5 | Provenance graph and artifact version navigation | A3,B3,B4. | OPEN | — |
| C1 | Research questions, protocols and observation records | A5,B3,B5. | OPEN | — |
| C2 | Reviewed reference activity registry and execution | C1,B1,B2. | OPEN | — |
| C3 | External evidence intake and run identity | B5,C1,C2. | OPEN | — |
| C4 | Evidence verification, numerical comparison and rerun | C2,C3. | OPEN | — |
| C5 | Claims, evidence links and research review | C1,C3,C4. | OPEN | — |
| D1 | Inert capability catalog and compatibility matrix | A5,B4,C3. | OPEN | — |
| D2 | Neutral artifact and research exchange contracts | B1,B2,C3,D1. | OPEN | — |
| D3 | Pinned scientific reports and reference rendering | C4,C5,D2. | OPEN | — |
| D4 | Research evidence bundles and archive verification | A4,D2,D3. | OPEN | — |
| D5 | Backup, restore and project comparison | A3,B5,C4,D4. | OPEN | — |
| E1 | Local workspace shell and project navigation | A5,B5,C5,D5. | OPEN | — |
| E2 | Artifact explorer and scientific inspection | E1,B1,B2,B4. | OPEN | — |
| E3 | Research map, protocols and evidence review | E1,C1,C5,B5. | OPEN | — |
| E4 | Activities, comparisons and capability center | E1,C2,C4,D1. | OPEN | — |
| E5 | Report builder and complete research examples | E2,E3,E4,D3,D4,D5. | OPEN | — |
| F1 | Export, portability and offline usability gate | E5. | OPEN | — |
| F2 | Recovery, resource limits and adversarial integrity gate | F1,C4,D5. | OPEN | — |
| F3 | Independent scientific and provenance qualification | F2,A5,B5,C5,D5,E5. | OPEN | — |
| F4 | Performance evidence, graphical README and rights | F1,F2,F3. | OPEN | — |
| F5 | Exact-revision full release qualification and closure | F1,F2,F3,F4. | OPEN | — |
| G1 | Adapter specification and conformance kit | F5. | OPEN | — |
| G2 | Explicit local launch and supervised adapter processes | G1. | OPEN | — |
| G3 | Actual scientific workstation exchange adapters | G1,G2,D2. | OPEN | — |
| G4 | Notebook, experiment and workflow run adapters | G1,G2,C3. | OPEN | — |
| G5 | Adapter lifecycle, compatibility and isolation gate | G1,G2,G3,G4. | OPEN | — |
| H1 | Research plan contracts and target closure | F5,G1. | OPEN | — |
| H2 | Delegated workflow execution and lifecycle mapping | H1,G4,G5. | OPEN | — |
| H3 | Delegated experimental campaigns and evidence aggregation | H1,G4,C5. | OPEN | — |
| H4 | Cross-workstation typed handoffs and provenance assembly | H2,H3,G3. | OPEN | — |
| H5 | Integrated campaign recovery and acceptance gate | H1,H2,H3,H4. | OPEN | — |
| I1 | Structured literature and citation management | F5,B4,C5. | OPEN | — |
| I2 | Research knowledge graph and semantic queries | I1,B5. | OPEN | — |
| I3 | Evidence matrices and systematic review workflow | I1,I2,C5. | OPEN | — |
| I4 | Method comparison and cross-study reproducibility assessment | I3,C4,H4. | OPEN | — |
| I5 | Research integrity and knowledge assessment gate | I1,I2,I3,I4. | OPEN | — |
| J1 | Large catalog indexing and bounded incremental scans | F5,B4. | OPEN | — |
| J2 | Streaming artifact archive and storage tiers | J1,D4,D5. | OPEN | — |
| J3 | Long-running campaigns and external execution reconciliation | H5,J2. | OPEN | — |
| J4 | Optional AetherGrid resource delegation | G5,H5,J3. | OPEN | — |
| J5 | Durability and scalability gate | J1,J2,J3,J4. | OPEN | — |
| K1 | Research object packaging and standards mappings | F5,D4,I2. | OPEN | — |
| K2 | Cross-project collections and shared immutable resources | K1,J2. | OPEN | — |
| K3 | Portable project exchange and explicit merge conflicts | K1,K2,D5. | OPEN | — |
| K4 | Local review collaboration and optional signed evidence | K3,I5. | OPEN | — |
| K5 | Interoperability and collaborative research gate | K1,K2,K3,K4. | OPEN | — |
| L1 | Multidisciplinary laboratory dashboard and research navigation | G5,H5,I5,J5,K5. | OPEN | — |
| L2 | Advanced research reports and publication packages | L1,I5,K5. | OPEN | — |
| L3 | Extension architecture and compatibility lifecycle | L1,G5,K5. | OPEN | — |
| L4 | Native packaging, upgrades and long-term recovery | L1,L2,L3,J5. | OPEN | — |
| L5 | Final 60-package qualification and release dossier | L1,L2,L3,L4. | OPEN | — |
