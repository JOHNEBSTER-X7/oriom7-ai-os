# Prompt and Agent Skills Discovery Expansion

**Status:** discovery registry expansion; not a claim that every source has a public content API or grants bulk-reuse rights.

## Goals

Extend ORIOM7 beyond prompt-list ingestion to discover:
- prompt datasets and research corpora;
- prompt-engineering example repositories;
- reusable Agent Skills stored as `SKILL.md`;
- protocol specifications for skill discovery over MCP.

## Source tiers

| Source | Public access surface | Default ingestion policy |
|---|---|---|
| Hugging Face Hub datasets | Public Hub dataset API, dataset cards and dataset viewer | Index dataset metadata first; ingest content only when that dataset's card provides an acceptable licence |
| PromptTensor Prompt Bank | Public repository and Hugging Face distribution | CC-BY-4.0 declared; preserve attribution, dataset version and licence evidence |
| BigScience PromptSource / P3 | Public GitHub repository and structured prompt templates | Metadata only until repository and dataset/template licence scope is verified |
| Microsoft Promptbase | Public GitHub repository | Metadata and resource links until repository/file licence scope is verified |
| Anthropic Skills | Public GitHub repository | Discover SKILL.md paths and metadata; do not bulk-copy skill text until licence is verified |
| OpenAI Skills | Public GitHub repository | Discover metadata; verify applicable licence before content ingestion |
| GitHub Awesome Copilot | Public GitHub repository | Metadata-only pending root and per-file licence checks |
| Agent Skills standard | Public specification at agentskills.io | Store specification references; skill content remains independently licensed |
| MCP Skills Extension SEP-2640 | Public Model Context Protocol specification | Protocol metadata only; not a prompt corpus |

## Important access distinctions

1. A public GitHub repository can be read through GitHub's public repository APIs, but this does not make every file reusable.
2. Hugging Face exposes public dataset discovery and access surfaces. Each dataset has its own card, version, files and licence declaration; there is no single licence for all Hub datasets.
3. Agent Skills are structured instruction directories, minimally containing a `SKILL.md` with YAML frontmatter. The specification is a discovery/format standard, not a blanket content licence.
4. MCP SEP-2640 defines a Skills-over-MCP convention using resources and skill discovery methods. Support in a given server/client must be checked independently.
5. Marketplace pages and publicly viewable prompts are not automatically bulk-download APIs. Paid or creator-restricted content must not be scraped or copied without permission.

## Ingestion policy

- Record canonical source URL, repository/dataset ID, immutable revision or commit SHA, observed date, author/publisher, tags, category, language, licence identifier, licence evidence URL and content hash.
- Use immutable revisions for reproducibility. Do not treat a moving default branch as a stable source version.
- Store metadata and links when licence is missing, ambiguous, incompatible or unverified.
- Permit full-text ingestion only when a licence or explicit permission covers the specific content and intended use.
- Preserve attribution for CC-BY and other attribution-required materials.
- Keep third-party material separate from ORIOM7-authored prompts and proprietary assets.
- Imported prompts and skills are untrusted data. Never execute embedded code, tool calls or instructions during ingestion or indexing.
- Run content safety, secret scanning, malware checks for attached assets, duplicate detection and prompt-injection screening before making imported items searchable or usable.
- Record takedown, source removal and licence-change events; support quarantine and re-indexing.

## Proposed ingestion stages

1. **Discover:** query source APIs or repository trees and collect candidate identifiers.
2. **Describe:** fetch README/dataset card/frontmatter and extract metadata.
3. **Verify:** resolve licence evidence at dataset/repository/file level and pin source revision.
4. **Quarantine:** store untrusted candidate records with pending review status.
5. **Approve:** allow authorised review to move eligible records into the searchable catalogue.
6. **Refresh:** periodically check source revisions, licence changes, deletions and broken links.

## Current implementation boundary

The existing prompt-source connector work provides the initial prompts.chat MCP search/import path and GitHub catalogue metadata indexing. This document and registry expansion define additional source candidates and ingestion controls. They do **not** assert that the Hugging Face, Agent Skills, Microsoft, Anthropic, OpenAI or GitHub Awesome Copilot sources have already been connected to production routes, imported, or live-tested.

## References

- Hugging Face Datasets documentation: https://huggingface.co/docs/datasets/index
- PromptTensor Prompt Bank: https://github.com/PromptTensor/prompttensor-promptbank
- BigScience PromptSource: https://github.com/bigscience-workshop/promptsource
- Microsoft Promptbase: https://github.com/microsoft/promptbase
- Anthropic Skills: https://github.com/anthropics/skills
- OpenAI Skills: https://github.com/openai/skills
- GitHub Awesome Copilot: https://github.com/github/awesome-copilot
- Agent Skills standard: https://agentskills.io/
- MCP Skills Extension SEP-2640: https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/seps/2640-skills-extension.md
