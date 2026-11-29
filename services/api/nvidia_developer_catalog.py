"""Curated NVIDIA developer ecosystem seed catalogue.

This is an explicitly reviewed directory of official landing pages. It does
not crawl, scrape, or infer the contents of linked API/model/documentation pages.
"""
from __future__ import annotations

import hashlib
import json

from fastapi import APIRouter, Header, HTTPException, Request

from resource_intelligence import require_scanner_token

router = APIRouter(prefix="/v1/resource-intelligence/nvidia", tags=["resource-intelligence"])

# Official NVIDIA destinations reviewed as catalogue entry points.
# Individual API endpoints, model versions and release data require separate
# source-specific connectors and must not be inferred from these landing pages.
NVIDIA_DEVELOPER_CATALOG = (
    {
        "slug": "nvidia-platforms-tools",
        "title": "NVIDIA Platforms and Tools",
        "url": "https://developer.nvidia.com/platforms-and-tools",
        "description": "Official directory spanning NVIDIA developer platforms, SDKs, APIs and tools across simulation, accelerated computing, AI and cloud development.",
        "resource_type": "Developer Platform Catalogue",
        "category": "developer_platforms",
        "products": ["Omniverse", "Cosmos", "CUDA", "CUDA-X", "Nsight", "NVIDIA NGC"],
        "capabilities": ["platform_discovery", "sdk_discovery", "api_discovery"],
    },
    {
        "slug": "nvidia-api-documentation",
        "title": "NVIDIA API Documentation",
        "url": "https://docs.nvidia.com/",
        "description": "Official NVIDIA documentation hub, including API documentation, product documentation, developer guides and release information.",
        "resource_type": "API and Documentation Catalogue",
        "category": "api_catalogue",
        "products": ["NIM", "CUDA-X", "NeMo", "TensorRT", "Triton"],
        "capabilities": ["api_reference", "documentation", "release_information"],
    },
    {
        "slug": "nvidia-build-api-catalog",
        "title": "NVIDIA Build API and Model Catalog",
        "url": "https://build.nvidia.com/",
        "description": "NVIDIA hosted API and model discovery entry point for AI models, microservices and interactive developer demonstrations.",
        "resource_type": "Hosted API and Model Catalogue",
        "category": "hosted_api_catalogue",
        "products": ["NIM", "Nemotron"],
        "capabilities": ["hosted_inference_api_discovery", "model_discovery"],
    },
    {
        "slug": "nvidia-ngc-catalog",
        "title": "NVIDIA NGC Catalog",
        "url": "https://catalog.ngc.nvidia.com/",
        "description": "NVIDIA catalogue entry point for GPU-optimised containers, pretrained models, SDKs, resources and Helm charts.",
        "resource_type": "Software and Model Catalogue",
        "category": "software_model_catalogue",
        "products": ["NVIDIA AI Enterprise", "CUDA", "NeMo", "TensorRT", "Triton"],
        "capabilities": ["container_discovery", "model_discovery", "sdk_discovery"],
    },
    {
        "slug": "cuda-toolkit",
        "title": "CUDA Toolkit Documentation",
        "url": "https://docs.nvidia.com/cuda/",
        "description": "CUDA installation, programming guides, compiler references, runtime and driver APIs, libraries, profiling tools and release notes.",
        "resource_type": "SDK and API Documentation",
        "category": "sdk_api",
        "products": ["CUDA", "cuBLAS", "cuFFT", "cuRAND", "cuSOLVER", "cuSPARSE", "CUPTI"],
        "capabilities": ["gpu_compute", "runtime_api", "driver_api", "compiler", "profiling"],
    },
    {
        "slug": "nvidia-nim",
        "title": "NVIDIA NIM for Developers",
        "url": "https://developer.nvidia.com/nim",
        "description": "Developer entry point for NVIDIA NIM inference microservices, deployment guidance and industry-standard inference APIs.",
        "resource_type": "Inference API Platform",
        "category": "inference_api",
        "products": ["NIM", "TensorRT-LLM", "vLLM", "SGLang"],
        "capabilities": ["inference_api", "model_serving", "self_hosted_inference"],
    },
    {
        "slug": "nvidia-tensorrt",
        "title": "NVIDIA TensorRT SDK",
        "url": "https://developer.nvidia.com/tensorrt",
        "description": "TensorRT developer entry point for inference optimisation, runtime, model compilation and deployment tooling.",
        "resource_type": "SDK",
        "category": "sdk",
        "products": ["TensorRT", "TensorRT-LLM", "Model Optimizer"],
        "capabilities": ["inference_optimisation", "quantisation", "runtime"],
    },
    {
        "slug": "nvidia-nemo",
        "title": "NVIDIA NeMo",
        "url": "https://docs.nvidia.com/nemo/",
        "description": "Documentation entry point for NVIDIA NeMo APIs and software supporting development, customisation and deployment of generative AI and agent systems.",
        "resource_type": "AI Framework and API Documentation",
        "category": "ai_framework",
        "products": ["NeMo"],
        "capabilities": ["agent_development", "model_customisation", "training"],
    },
    {
        "slug": "nvidia-triton",
        "title": "NVIDIA Triton Inference Server",
        "url": "https://docs.nvidia.com/triton-inference-server/index.html",
        "description": "Documentation entry point for multi-framework model serving, inference backends, deployment and serving configuration.",
        "resource_type": "Inference Server Documentation",
        "category": "inference_server",
        "products": ["Triton Inference Server"],
        "capabilities": ["model_serving", "inference", "deployment"],
    },
    {
        "slug": "nvidia-omniverse",
        "title": "NVIDIA Omniverse Developer Platform",
        "url": "https://developer.nvidia.com/omniverse",
        "description": "Developer entry point for Omniverse APIs, SDKs and services for OpenUSD-based 3D workflows and simulation.",
        "resource_type": "Simulation Platform and SDK",
        "category": "simulation_sdk",
        "products": ["Omniverse", "OpenUSD", "RTX"],
        "capabilities": ["simulation", "digital_twins", "3d_workflows"],
    },
    {
        "slug": "nvidia-cosmos",
        "title": "NVIDIA Cosmos",
        "url": "https://developer.nvidia.com/platforms-and-tools",
        "description": "Developer entry point for world foundation models, tokenizers, guardrails and data-processing tools for physical AI and robotics workflows.",
        "resource_type": "World Foundation Model Platform",
        "category": "foundation_model_platform",
        "products": ["Cosmos"],
        "capabilities": ["world_models", "physical_ai", "robotics", "synthetic_data"],
    },
    {
        "slug": "nvidia-isaac",
        "title": "NVIDIA Isaac Robotics Platform",
        "url": "https://developer.nvidia.com/isaac",
        "description": "Developer entry point for NVIDIA robotics development tools, simulation and accelerated robotics workflows.",
        "resource_type": "Robotics SDK and Platform",
        "category": "robotics_sdk",
        "products": ["Isaac", "Isaac Sim", "Isaac ROS"],
        "capabilities": ["robotics", "simulation", "perception"],
    },
    {
        "slug": "nvidia-jetson",
        "title": "NVIDIA Jetson Developer Platform",
        "url": "https://developer.nvidia.com/embedded/learn/getting-started-jetson",
        "description": "Developer entry point for Jetson edge AI hardware software, JetPack SDK and embedded AI development.",
        "resource_type": "Edge AI SDK and Platform",
        "category": "edge_ai_sdk",
        "products": ["Jetson", "JetPack", "Linux for Tegra"],
        "capabilities": ["edge_ai", "embedded_inference", "robotics"],
    },
    {
        "slug": "nvidia-rapids",
        "title": "NVIDIA RAPIDS",
        "url": "https://rapids.ai/",
        "description": "Official RAPIDS project entry point for GPU-accelerated data science, analytics and machine learning libraries.",
        "resource_type": "Data Science SDK and Libraries",
        "category": "data_science_sdk",
        "products": ["cuDF", "cuML", "cuGraph", "RAPIDS"],
        "capabilities": ["gpu_dataframes", "machine_learning", "graph_analytics"],
    },
    {
        "slug": "nvidia-riva",
        "title": "NVIDIA Riva",
        "url": "https://developer.nvidia.com/riva",
        "description": "Developer entry point for speech AI services and application development.",
        "resource_type": "Speech AI SDK and API",
        "category": "speech_ai",
        "products": ["Riva"],
        "capabilities": ["speech_to_text", "text_to_speech", "speech_ai"],
    },
    {
        "slug": "nvidia-morpheus",
        "title": "NVIDIA Morpheus",
        "url": "https://developer.nvidia.com/morpheus-cybersecurity",
        "description": "Developer entry point for GPU-accelerated cybersecurity AI and streaming data analytics workflows.",
        "resource_type": "Cybersecurity AI SDK",
        "category": "cybersecurity_sdk",
        "products": ["Morpheus"],
        "capabilities": ["cybersecurity", "streaming_analytics", "gpu_data_processing"],
    },
    {
        "slug": "nvidia-merlin",
        "title": "NVIDIA Merlin",
        "url": "https://developer.nvidia.com/merlin",
        "description": "Developer entry point for GPU-accelerated recommender system development and deployment.",
        "resource_type": "Recommendation Systems SDK",
        "category": "recommendation_sdk",
        "products": ["Merlin"],
        "capabilities": ["recommendation_systems", "ranking", "personalisation"],
    },
    {
        "slug": "nvidia-aerial",
        "title": "NVIDIA Aerial",
        "url": "https://developer.nvidia.com/topics/telecommunications/ai-aerial",
        "description": "Developer entry point for accelerated RAN and telecommunications software development.",
        "resource_type": "Telecommunications SDK",
        "category": "telecommunications_sdk",
        "products": ["Aerial"],
        "capabilities": ["telecommunications", "ran", "accelerated_networking"],
    },
    {
        "slug": "nvidia-software-directory",
        "title": "NVIDIA Software and Applications Directory",
        "url": "https://www.nvidia.com/en-us/software/",
        "description": "Official software directory spanning AI, physical AI, models by use case, SDKs, application frameworks and cloud services.",
        "resource_type": "Software and Product Directory",
        "category": "software_directory",
        "products": ["NeMo", "Nemotron", "NIM", "Cosmos", "Isaac", "RAPIDS", "Aerial"],
        "capabilities": ["software_discovery", "model_family_discovery", "sdk_discovery"],
    },
)


def build_seed_records() -> list[dict]:
    """Return deterministic metadata-only records from the reviewed manifest."""
    records = []
    for seed in NVIDIA_DEVELOPER_CATALOG:
        metadata = {
            "catalogue_slug": seed["slug"],
            "category": seed["category"],
            "products": seed["products"],
            "capabilities": seed["capabilities"],
            "source_type": "curated_official_landing_page",
            "verification_scope": "official_entry_point_only",
        }
        record = {
            "provider": "nvidia_developer",
            "canonical_url": seed["url"],
            "title": seed["title"],
            "description": seed["description"],
            "resource_type": seed["resource_type"],
            "products": seed["products"],
            "learning_levels": [],
            "featured": False,
            "link_label": "Official NVIDIA developer resource",
            "published_at": None,
            "rights_status": "metadata_only",
            "source_feed_url": "https://developer.nvidia.com/platforms-and-tools",
            "metadata": metadata,
        }
        hash_payload = json.dumps(
            {key: value for key, value in record.items() if key != "source_record_hash"},
            sort_keys=True, ensure_ascii=False,
        ).encode("utf-8")
        record["source_record_hash"] = hashlib.sha256(hash_payload).hexdigest()
        records.append(record)
    return records


@router.post("/catalog/seed", status_code=200)
async def seed_nvidia_developer_catalog(
    request: Request,
    scanner_token: str | None = Header(default=None, alias="X-ORIOM7-RESOURCE-SCANNER-TOKEN"),
):
    """Import the reviewed official NVIDIA developer directory into the catalogue."""
    require_scanner_token(request, scanner_token)
    pool = getattr(request.app.state, "database_pool", None)
    if pool is None:
        raise HTTPException(status_code=503, detail={"code": "database_not_configured"})

    records = build_seed_records()
    inserted = updated = unchanged = 0
    async with pool.acquire() as connection:
        async with connection.transaction():
            for item in records:
                old_hash = await connection.fetchval(
                    "SELECT source_record_hash FROM public_resource_catalog WHERE provider = $1 AND canonical_url = $2",
                    item["provider"], item["canonical_url"],
                )
                await connection.execute(
                    """INSERT INTO public_resource_catalog
                       (provider, canonical_url, title, description, resource_type, products,
                        learning_levels, featured, link_label, published_at, rights_status,
                        source_feed_url, source_record_hash, metadata)
                       VALUES ($1, $2, $3, $4, $5, $6, $7, FALSE, $8, NULL,
                               'metadata_only', $9, $10, $11::jsonb)
                       ON CONFLICT (provider, canonical_url) DO UPDATE SET
                         title = EXCLUDED.title, description = EXCLUDED.description,
                         resource_type = EXCLUDED.resource_type, products = EXCLUDED.products,
                         link_label = EXCLUDED.link_label,
                         source_feed_url = EXCLUDED.source_feed_url,
                         source_record_hash = EXCLUDED.source_record_hash,
                         metadata = EXCLUDED.metadata, last_seen_at = NOW(), updated_at = NOW()""",
                    item["provider"], item["canonical_url"], item["title"], item["description"],
                    item["resource_type"], item["products"], item["learning_levels"],
                    item["link_label"], item["source_feed_url"], item["source_record_hash"],
                    json.dumps(item["metadata"]),
                )
                if old_hash is None:
                    inserted += 1
                elif old_hash == item["source_record_hash"]:
                    unchanged += 1
                else:
                    updated += 1
            await connection.execute(
                """INSERT INTO public_resource_scan_runs
                   (provider, source_url, feed_hash, discovered_count, inserted_count,
                    updated_count, unchanged_count, completed_at)
                   VALUES ('nvidia_developer', $1, $2, $3, $4, $5, $6, NOW())""",
                "curated://nvidia-developer-catalog",
                hashlib.sha256("".join(item["source_record_hash"] for item in records).encode()).hexdigest(),
                len(records), inserted, updated, unchanged,
            )
    return {
        "provider": "nvidia_developer",
        "discovered": len(records),
        "inserted": inserted,
        "updated": updated,
        "unchanged": unchanged,
        "rights_status": "metadata_only",
        "note": "Curated official landing-page directory. It is not a live enumeration of individual API operations, model versions, SDK releases, datasets or benchmarks. No linked content was fetched.",
    }
