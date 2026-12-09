from typing import Any
import ast
import json
import re
import tomli

PYTHON_TECHNOLOGY_ALIASES = {
    "fastapi": "FastAPI",
    "django": "Django",
    "flask": "Flask",
    "starlette": "Starlette",
    "sqlalchemy": "SQLAlchemy",
    "pydantic": "Pydantic",
    "pytest": "pytest",
    "numpy": "NumPy",
    "pandas": "pandas",
}

JAVASCRIPT_TECHNOLOGY_ALIASES = {
    "react": "React",
    "next": "Next.js",
    "express": "Express",
    "typescript": "TypeScript",
}

def extract_python_technologies(source: str) -> list[str]:
    """Extract explicitly imported technologies from Python source."""

    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError, TypeError):
        return []

    technologies = []

    for node in ast.walk(tree):

        if isinstance(node, ast.Import):
            for alias in node.names:
                module = alias.name.split(".")[0]
                technology = PYTHON_TECHNOLOGY_ALIASES.get(module)

                if technology and technology not in technologies:
                    technologies.append(technology)

        elif isinstance(node, ast.ImportFrom):
            if node.module:
                module = node.module.split(".")[0]
                technology = PYTHON_TECHNOLOGY_ALIASES.get(module)

                if technology and technology not in technologies:
                    technologies.append(technology)

    return technologies

def extract_javascript_technologies(source: str) -> list[str]:
    """Extract recognized JavaScript/TypeScript imports."""

    pattern = re.compile(
        r"""(?:\bfrom\s*|\bimport\s*|\brequire\s*\(\s*|\bimport\s*\(\s*)['"]([^'"]+)['"]"""
    )

    technologies = []

    for match in pattern.finditer(source):
        module = match.group(1)

        if module.startswith("."):
            continue

        parts = module.split("/")
        package = (
            "/".join(parts[:2])
            if module.startswith("@") and len(parts) > 1
            else parts[0]
        )

        technology = JAVASCRIPT_TECHNOLOGY_ALIASES.get(package)

        if technology and technology not in technologies:
            technologies.append(technology)

    return technologies


def extract_python_dependencies(content: str) -> list[dict[str, str]]:
    """Extract recognized dependencies from requirements.txt."""

    dependencies = []

    for line in content.splitlines():
        line = line.strip()

        if not line or line.startswith("#"):
            continue

        match = re.match(
            r"^([A-Za-z0-9][A-Za-z0-9._-]*)",
            line,
        )

        if not match:
            continue

        package_name = match.group(1)
        normalized_name = package_name.lower().replace("-", "_").replace(".", "_")

        technology = PYTHON_TECHNOLOGY_ALIASES.get(normalized_name)

        if not technology:
            continue

        dependencies.append(
            {
                "technology": technology,
                "package_name": package_name,
                "version_specifier": line[len(package_name):].strip(),
            }
        )

    return dependencies


def extract_pyproject_dependencies(content: str) -> list[dict[str, str]]:
    """Extract recognized dependencies from pyproject.toml."""

    try:
        data = tomli.loads(content)
    except (tomli.TOMLDecodeError, TypeError):
        return []

    if not isinstance(data, dict):
        return []

    project = data.get("project", {})
    if not isinstance(project, dict):
        return []

    declared_dependencies = project.get("dependencies", [])
    if not isinstance(declared_dependencies, list):
        return []

    dependencies = []

    for requirement in declared_dependencies:
        if not isinstance(requirement, str):
            continue
        match = re.match(
            r"^([A-Za-z0-9][A-Za-z0-9._-]*)",
            requirement,
        )

        if not match:
            continue

        package_name = match.group(1)
        normalized_name = package_name.lower().replace("-", "_").replace(".", "_")

        technology = PYTHON_TECHNOLOGY_ALIASES.get(normalized_name)

        if not technology:
            continue

        dependencies.append(
            {
                "technology": technology,
                "package_name": package_name,
                "version_specifier": requirement[len(package_name):].strip(),
            }
        )

    return dependencies

def extract_package_json_dependencies(content: str) -> list[dict[str, str]]:
    """Extract recognized dependencies from package.json."""

    try:
        data = json.loads(content)
    except (json.JSONDecodeError, TypeError):
        return []

    if not isinstance(data, dict):
        return []

    dependencies = []

    for section in ("dependencies", "devDependencies"):
        declared = data.get(section, {})

        if not isinstance(declared, dict):
            continue

        for package_name, version in declared.items():
            normalized_name = package_name.lower()

            technology = JAVASCRIPT_TECHNOLOGY_ALIASES.get(normalized_name)

            if not technology:
                continue

            dependencies.append(
                {
                    "technology": technology,
                    "package_name": package_name,
                    "version_specifier": str(version),
                }
            )

    return dependencies

def build_evidence(github_data: dict[str, Any]) -> list[dict[str, Any]]:
    """
    Convert retrieved GitHub data into numbered evidence items.

    Each item receives a sequential evidence ID that the LLM can reference.
    Structured metadata is attached without changing the citable claim text.
    """

    evidence = []
    counter = 1
    tree_sha = github_data.get("commit_sha") or github_data.get("tree_sha")

    file_tree = github_data.get("file_tree", [])
    tree_sha_by_path = {
        item.get("path"): item.get("sha")
        for item in file_tree
        if item.get("path")
    }

    def add_evidence(
        category: str,
        claim: str,
        source: str,
        *,
        evidence_type: str,
        subject: str,
        payload: dict[str, Any],
        location: dict[str, Any],
        commit_sha: Any,
        strength_class: str,
        extraction_method: str,
    ):
        nonlocal counter

        evidence.append(
            {
                "id": f"E{counter:03d}",
                "category": category,
                "claim": claim,
                "source": source,
                "evidence_type": evidence_type,
                "subject": subject,
                "payload": payload,
                "location": location,
                "commit_sha": commit_sha,
                "strength_class": strength_class,
                "extraction_method": extraction_method,
            }
        )

        counter += 1

    def add_repository_evidence(field: str, claim: str, value: Any):
        add_evidence(
            "repository",
            claim,
            "GitHub repository metadata",
            evidence_type="repository_metadata",
            subject=f"repository.{field}",
            payload={"field": field, "value": value},
            location={"field": field},
            commit_sha=tree_sha,
            strength_class="observed",
            extraction_method="github_repos_api",
        )

    # ---------------------------------------------------------
    # REPOSITORY METADATA
    # ---------------------------------------------------------

    repository = github_data.get("repository", {})

    if repository:

        if repository.get("name") is not None:
            add_repository_evidence(
                "name",
                f"Repository name is '{repository['name']}'.",
                repository["name"],
            )

        if repository.get("full_name") is not None:
            add_repository_evidence(
                "full_name",
                f"Repository full name is '{repository['full_name']}'.",
                repository["full_name"],
            )

        if repository.get("description") is not None:
            add_repository_evidence(
                "description",
                f"Repository description is '{repository['description']}'.",
                repository["description"],
            )

        if repository.get("language") is not None:
            add_repository_evidence(
                "language",
                f"Primary repository language is '{repository['language']}'.",
                repository["language"],
            )

        if repository.get("default_branch") is not None:
            add_repository_evidence(
                "default_branch",
                f"Default branch is '{repository['default_branch']}'.",
                repository["default_branch"],
            )

        if repository.get("stars") is not None:
            add_repository_evidence(
                "stars",
                f"Repository has {repository['stars']} star(s).",
                repository["stars"],
            )

        if repository.get("forks") is not None:
            add_repository_evidence(
                "forks",
                f"Repository has {repository['forks']} fork(s).",
                repository["forks"],
            )

        if repository.get("open_issues") is not None:
            add_repository_evidence(
                "open_issues",
                f"Repository has {repository['open_issues']} open issue(s).",
                repository["open_issues"],
            )

        if repository.get("default_branch") is not None:
            add_repository_evidence(
                "default_branch",
                f"Repository default branch is '{repository['default_branch']}'.",
                repository["default_branch"],
            )

        if repository.get("visibility") is not None:
            add_repository_evidence(
                "visibility",
                f"Repository visibility is '{repository['visibility']}'.",
                repository["visibility"],
            )

        if repository.get("archived") is not None:
            add_repository_evidence(
                "archived",
                f"Repository archived status is {repository['archived']}.",
                repository["archived"],
            )

    # ---------------------------------------------------------
    # FILE TREE
    # ---------------------------------------------------------

    for item in file_tree:

        path = item.get("path")
        item_type = item.get("type")

        if not path:
            continue

        item_sha = item.get("sha") or tree_sha

        if item_type == "directory":

            add_evidence(
                "directory",
                f"Repository contains directory '{path}'.",
                "GitHub repository file tree",
                evidence_type="tree_fact",
                subject=path,
                payload={"path": path, "type": "directory"},
                location={"path": path},
                commit_sha=item_sha,
                strength_class="observed",
                extraction_method="github_git_trees",
            )

        elif item_type == "file":

            size = item.get("size", 0)

            add_evidence(
                "file",
                f"Repository contains file '{path}' with size {size} bytes.",
                "GitHub repository file tree",
                evidence_type="tree_fact",
                subject=path,
                payload={"path": path, "type": "file", "size": size},
                location={"path": path},
                commit_sha=item_sha,
                strength_class="observed",
                extraction_method="github_git_trees",
            )

    # ---------------------------------------------------------
    # RETRIEVED SOURCE FILES
    # ---------------------------------------------------------

    important_files = github_data.get("important_files", {})

    for path, content in important_files.items():

        if not path:
            continue

        blob_sha = tree_sha_by_path.get(path) or tree_sha

        if content:

            excerpt = content[:1200]

            add_evidence(
                "source_code",
                (
                    f"Source code for '{path}' was retrieved. "
                    f"Relevant source excerpt:\n{excerpt}"
                ),
                path,
                evidence_type="source_retrieval",
                subject=path,
                payload={"path": path, "retrieved": True},
                location={"path": path},
                commit_sha=blob_sha,
                strength_class="observed",
                extraction_method="github_contents_api",
            )
            if path.endswith(".py"):
                technologies = extract_python_technologies(content)

                for technology in technologies:
                    add_evidence(
                        "technology",
                        (
                            f"Source file '{path}' explicitly imports "
                            f"technology '{technology}'."
                        ),
                        path,
                        evidence_type="technology",
                        subject=technology,
                        payload={
                           "technology": technology,
                           "source_path": path,
                           "relation": "imports",
                        },
                        location={"path": path},
                        commit_sha=blob_sha,
                        strength_class="observed",
                        extraction_method="python_ast_imports",
                    )
            if path.endswith((".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs")):
                technologies = extract_javascript_technologies(content)

                for technology in technologies:
                    add_evidence(
                        "technology",
                        (
                            f"Source file '{path}' explicitly imports "
                            f"technology '{technology}'."
                        ),
                        path,
                        evidence_type="technology",
                        subject=technology,
                        payload={
                            "technology": technology,
                            "source_path": path,
                            "relation": "imports",
                        },
                        location={"path": path},
                        commit_sha=blob_sha,
                        strength_class="observed",
                        extraction_method="javascript_imports",
                    )
            if path.endswith("package.json"):
                dependencies = extract_package_json_dependencies(content)

                for dependency in dependencies:
                    technology = dependency["technology"]

                    add_evidence(
                        "technology",
                        (
                            f"Dependency file '{path}' declares "
                            f"technology '{technology}'."
                        ),
                        path,
                        evidence_type="technology",
                        subject=technology,
                        payload={
                            **dependency,
                            "source_path": path,
                            "relation": "declares_dependency",
                        },
                        location={"path": path},
                        commit_sha=blob_sha,
                        strength_class="observed",
                        extraction_method="package_json",
                    )
            if path.endswith("requirements.txt"):
                dependencies = extract_python_dependencies(content)

                for dependency in dependencies:
                    technology = dependency["technology"]

                    add_evidence(
                        "technology",
                        (
                            f"Dependency file '{path}' declares "
                            f"technology '{technology}'."
                        ),
                        path,
                        evidence_type="technology",
                        subject=technology,
                        payload={
                            **dependency,
                            "source_path": path,
                            "relation": "declares_dependency",
                        },
                        location={"path": path},
                        commit_sha=blob_sha,
                        strength_class="observed",
                        extraction_method="requirements_txt",
                    )
            if path.endswith("pyproject.toml"):
                dependencies = extract_pyproject_dependencies(content)

                for dependency in dependencies:
                    technology = dependency["technology"]

                    add_evidence(
                        "technology",
                        (
                            f"Dependency file '{path}' declares "
                            f"technology '{technology}'."
                        ),
                        path,
                        evidence_type="technology",
                        subject=technology,
                        payload={
                            **dependency,
                            "source_path": path,
                            "relation": "declares_dependency",
                        },
                        location={"path": path},
                        commit_sha=blob_sha,
                        strength_class="observed",
                        extraction_method="pyproject_toml",
                    )
        else:

            add_evidence(
                "file",
                f"File '{path}' exists, but its contents were not retrieved.",
                path,
                evidence_type="source_retrieval",
                subject=path,
                payload={"path": path, "retrieved": False},
                location={"path": path},
                commit_sha=blob_sha,
                strength_class="observed",
                extraction_method="github_contents_api",
            )

    return evidence
