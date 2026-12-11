# ORIOM7 Universal Engineering Stack Intelligence v1

## Product objective

Recommend evidence-backed technology stacks for a stated product, research question or engineering problem. Recommendations should cover software, hardware, data, scientific methods, standards, testing and operational requirements.

## Stack dimensions

1. Languages and language runtimes.
2. Frameworks, libraries and SDKs.
3. Compilers, build systems and package managers.
4. Operating systems and runtime environments.
5. Databases, search and knowledge-graph technologies.
6. Cloud, edge, networking and messaging.
7. AI models, inference runtimes and accelerators.
8. Hardware, processors, sensors and development boards.
9. Simulation, modelling and scientific computing.
10. Security, cryptography and privacy controls.
11. Standards, regulatory and assurance references.
12. Testing, benchmarking, formal verification and observability.
13. Data sources, datasets and licensing.
14. Skills, facilities and specialist personnel.
15. Deployment, lifecycle, support and cost assumptions.

## Recommendation workflow

1. Parse the user's problem and identify constraints.
2. Map the problem to taxonomy domain IDs and cross-cutting topics.
3. Retrieve candidate resources and evidence.
4. Filter by licensing, version support, platform compatibility and maturity.
5. Compare viable options against explicit criteria.
6. Produce a reference architecture with alternatives and trade-offs.
7. Identify safety, security, regulatory and certification obligations.
8. Provide a phased prototype-to-production plan.
9. Attach sources and confidence to each material recommendation.
10. Require specialist review for safety-critical or regulated systems.

## Output contract

Each stack recommendation should include:
- problem_summary
- assumptions_and_constraints
- domain_ids
- architecture_layers[]
- recommended_components[]
- alternatives[]
- compatibility_notes[]
- evidence_sources[]
- rights_and_licensing_notes[]
- security_and_safety_considerations[]
- validation_plan[]
- estimated_complexity (qualitative, justified)
- unknowns_and_open_questions[]
- generated_at
- taxonomy_version

A recommendation is not a certification, professional engineering sign-off or proof of regulatory compliance.

## Application grade model

Use engineering capability profiles rather than arbitrary prestige labels:
- G1 Standard: bounded functionality, modest scale and ordinary assurance.
- G2 Professional: production operations, integration, monitoring and tested security.
- G3 Enterprise: resilience, access governance, observability, scaling and operational controls.
- G4 Advanced: high-performance, real-time, AI, simulation, hardware or complex integration.
- G5 Mission-/safety-critical or frontier: rigorous hazard analysis, traceability, formal methods where appropriate, independent verification and relevant certification.

A product may require different grades for different subsystems. Grade assignment must be justified by measurable requirements and verification evidence.

## DRAGO X TECHNOLOGY handoff

ORIOM7 may produce a research dossier and candidate architecture. With customer authorisation, DRAGO X TECHNOLOGY can scope a separate engagement for feasibility, design, prototyping, integration, testing and commercialisation. The handoff must preserve source citations, licence terms, uncertainty and customer constraints.
