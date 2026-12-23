from prompt_discovery import parse_dataset_card_frontmatter, parse_skill_frontmatter

def test_dataset_card_frontmatter_extracts_license_and_tags():
    card = """---
license: cc-by-4.0
language:
  - en
  - fr
tags:
  - prompt
  - instruction
---
Dataset description."""
    parsed = parse_dataset_card_frontmatter(card)
    assert parsed["license"] == "cc-by-4.0"
    assert parsed["language"] == ["en", "fr"]
    assert parsed["tags"] == ["prompt", "instruction"]

def test_dataset_card_without_frontmatter_is_empty():
    assert parse_dataset_card_frontmatter("# Dataset") == {}

def test_skill_frontmatter_requires_name_and_description():
    skill = """---
name: test-skill
description: Helps with tests.
---
Do not persist this body."""
    assert parse_skill_frontmatter(skill) == {
        "name": "test-skill", "description": "Helps with tests."
    }
    assert parse_skill_frontmatter("---\nname: incomplete\n---\nbody") is None
