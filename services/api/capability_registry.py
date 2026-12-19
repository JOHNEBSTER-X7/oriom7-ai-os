"""Machine-readable inventory of ORIOM7 integrations and agent capabilities.

Catalog entries describe integration targets and implementation state. They do
not imply that credentials, subscriptions, external accounts or deployments exist.
"""
from __future__ import annotations

from fastapi import APIRouter

router = APIRouter(prefix="/v1/capabilities", tags=["capabilities"])

LLM_PROVIDERS = [
    {"id": "openai", "category": "llm", "adapter": "responses_api", "status": "implemented_configurable"},
    {"id": "deepseek", "category": "llm", "adapter": "responses_api", "status": "implemented_configurable"},
    {"id": "mistral", "category": "llm", "adapter": "chat_completions", "status": "implemented_configurable"},
    {"id": "groq", "category": "llm", "adapter": "chat_completions", "status": "implemented_configurable"},
    {"id": "together", "category": "llm", "adapter": "chat_completions", "status": "implemented_configurable"},
    {"id": "fireworks", "category": "llm", "adapter": "chat_completions", "status": "implemented_configurable"},
    {"id": "openrouter", "category": "llm", "adapter": "chat_completions", "status": "implemented_configurable"},
    {"id": "perplexity", "category": "llm", "adapter": "chat_completions", "status": "implemented_configurable"},
    {"id": "nvidia_nim", "category": "llm", "adapter": "chat_completions", "status": "implemented_configurable"},
    {"id": "ollama", "category": "llm", "adapter": "chat_completions_local", "status": "implemented_configurable"},
    *[{"id": name, "category": "llm", "adapter": "dedicated_required", "status": "planned"}
      for name in ("anthropic", "google_gemini", "amazon_bedrock", "azure_ai_foundry",
                   "huggingface", "cohere", "alibaba_qwen", "meta_llama", "microsoft_phi",
                   "replicate", "modal", "cloudflare_workers_ai")],
]

CAPABILITY_GROUPS = {
    "model_modalities": [
        "text_generation", "reasoning", "structured_output", "tool_calling", "streaming",
        "vision_understanding", "image_generation", "image_editing", "speech_to_text",
        "text_to_speech", "realtime_audio", "video_understanding", "video_generation",
        "embeddings", "reranking", "moderation", "translation", "code_generation",
    ],
    "connector_protocols": [
        "mcp_client", "mcp_server", "mcp_oauth", "mcp_resources", "mcp_prompts",
        "mcp_tools", "openapi", "webhooks", "oauth2", "oidc", "saml", "event_bridge",
    ],
    "plugin_types": [
        "first_party_connectors", "third_party_connectors", "private_enterprise_plugins",
        "industry_plugins", "browser_extensions", "workflow_plugins", "developer_sdk_plugins",
    ],
    "automation_tools": [
        "scheduled_jobs", "event_triggers", "webhook_triggers", "approval_gates",
        "workflow_builder", "retry_and_dead_letter", "human_in_the_loop", "agent_delegation",
        "browser_automation", "desktop_automation", "api_workflows", "notifications",
    ],
    "non_automation_tools": [
        "search", "research", "document_analysis", "data_analysis", "code_workspace",
        "visualisation", "knowledge_management", "translation", "accessibility",
        "comparison", "simulation", "report_generation", "media_studio",
    ],
}

INDUSTRY_SPECIALISTS = {
    "finance_banking_insurance": ["financial_analyst", "treasury_analyst", "credit_analyst", "risk_officer", "compliance_analyst", "fraud_analyst", "actuarial_analyst", "investment_researcher"],
    "legal_government_public_sector": ["legal_researcher", "contract_analyst", "policy_analyst", "regulatory_monitor", "procurement_analyst", "casework_assistant"],
    "healthcare_life_sciences": ["clinical_literature_researcher", "medical_coding_assistant", "pharmacovigilance_analyst", "clinical_trial_researcher", "healthcare_operations_analyst"],
    "manufacturing_industrials": ["industrial_engineer", "quality_analyst", "maintenance_planner", "supply_chain_analyst", "semiconductor_process_researcher", "digital_twin_analyst"],
    "energy_mining_utilities": ["energy_market_analyst", "renewables_analyst", "mining_geologist_assistant", "asset_integrity_analyst", "environmental_compliance_analyst"],
    "retail_ecommerce_consumer": ["merchandising_analyst", "catalogue_agent", "pricing_analyst", "customer_support_agent", "marketplace_operations_agent", "demand_forecaster"],
    "agriculture_food_hospitality": ["agronomy_researcher", "food_safety_analyst", "restaurant_operations_agent", "hospitality_revenue_analyst", "food_supply_chain_agent"],
    "construction_real_estate": ["quantity_surveying_assistant", "property_researcher", "planning_analyst", "project_controls_agent", "facilities_management_agent"],
    "logistics_trade_transport": ["customs_documentation_agent", "trade_compliance_agent", "freight_analyst", "route_planner", "warehouse_operations_agent"],
    "education_research_media": ["academic_researcher", "curriculum_designer", "learning_coach", "editorial_researcher", "media_producer", "fact_checker"],
    "technology_telecom_cyber": ["software_engineer", "devops_engineer", "security_analyst", "data_engineer", "telecom_network_analyst", "product_manager"],
    "travel_environment_nonprofit": ["travel_researcher", "sustainability_analyst", "impact_measurement_agent", "grant_researcher", "programme_operations_agent"],
}

CONNECTOR_TARGETS = [
    "Google Workspace", "Microsoft 365", "Outlook", "Gmail", "SharePoint", "OneDrive",
    "Dropbox", "Box", "Notion", "Slack", "Microsoft Teams", "GitHub", "GitLab",
    "Linear", "Jira", "Confluence", "Salesforce", "HubSpot", "Stripe", "Shopify",
    "PostgreSQL", "MySQL", "MongoDB", "Redis", "Snowflake", "BigQuery", "Databricks",
    "AWS", "Azure", "Google Cloud", "S3-compatible storage", "SFTP", "REST APIs",
    "GraphQL APIs", "webhooks", "calendar", "contacts", "CRM", "ERP", "HRIS",
]

@router.get("")
async def capability_catalog():
    """Return the declared integration and specialist capability inventory."""
    return {
        "version": "1.0",
        "llm_providers": LLM_PROVIDERS,
        "capability_groups": CAPABILITY_GROUPS,
        "industry_specialists": INDUSTRY_SPECIALISTS,
        "connector_targets": CONNECTOR_TARGETS,
        "important_note": (
            "Catalog presence is not a claim of a live connection. Only entries "
            "marked implemented_configurable have an adapter in this codebase; "
            "credentials and external permissions must be configured separately."
        ),
    }
