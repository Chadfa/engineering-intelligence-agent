from app.agents.claim_validator import (
    classify_claim,
    _existence_names,
    _technology_claim_is_dependency,
)

def test_plural_dependencies_are_recognized_by_matcher():
    claim = "The requirements.txt file lists dependencies including FastAPI, Pydantic, and Starlette."
    assert _technology_claim_is_dependency(claim)

def test_plural_dependencies_are_recognized():
    claim = "The requirements.txt file lists dependencies including FastAPI, Pydantic, and Starlette."
    assert classify_claim(claim) == "capability"


def test_multiple_root_files_are_extracted():
    claim = (
        "The repository contains a .env.example file, "
        "a .gitignore file, a LICENSE file, and a README.md file."
    )
    assert _existence_names(claim) == [
        ".env.example",
        ".gitignore",
        "LICENSE",
        "README.md",
    ]


def test_backend_directory_is_not_a_capability_claim():
    claim = "The repository includes a backend directory with multiple subdirectories and files."
    assert classify_claim(claim) in {"existence", "structure"}
