import json
from unittest.mock import MagicMock, patch

from app.agents.eia_agent import run_eia


def test_invalid_json_returns_string():
    mock_response = MagicMock()
    mock_response.content = "This is not valid JSON"

    mock_llm = MagicMock()
    mock_llm.invoke.return_value = mock_response

    with patch(
        "app.agents.eia_agent.llm",
        mock_llm,
    ):
        result = run_eia(
            "Analyze https://github.com/test-owner/test-repo",
            github_data={
                "repository": {},
                "file_tree": [],
                "important_files": {},
            },
        )

    assert isinstance(result, str)

    parsed_result = json.loads(result)

    assert parsed_result["summary"] == (
        "The analysis model returned invalid JSON."
    )
    assert parsed_result["claims"] == []
    assert parsed_result["engineering_inferences"] == []
    assert parsed_result["risks"] == []
    assert parsed_result["recommendations"] == []
