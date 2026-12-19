from unittest.mock import patch

from app.graph.eia_graph import eia_graph


def test_graph_returns_response():
    with patch(
        "app.graph.eia_graph.run_eia",
        return_value="EIA test response",
    ):
        result = eia_graph.invoke(
            {
                "user_message": "Explain what an engineering intelligence agent does.",
                "response": "",
            }
        )

    assert "response" in result
    assert isinstance(result["response"], str)
    assert result["response"] == "EIA test response"


def test_github_workflow_returns_analysis():
    mock_github_data = {
        "repository": {"name": "test-repo"},
        "file_tree": [],
        "important_files": {},
    }

    with (
        patch(
            "app.graph.eia_graph.inspect_repository",
            return_value=mock_github_data,
        ) as mock_inspect,
        patch(
            "app.graph.eia_graph.run_eia",
            return_value='{"summary": "Test analysis"}',
        ) as mock_run_eia,
    ):
        result = eia_graph.invoke(
            {
                "user_message": "Analyze https://github.com/test-owner/test-repo",
                "response": "",
                "github_data": None,
            }
        )

    mock_inspect.assert_called_once_with(
        "test-owner",
        "test-repo",
    )
    mock_run_eia.assert_called_once_with(
        "Analyze https://github.com/test-owner/test-repo",
        github_data=mock_github_data,
    )
    assert result["response"] == '{"summary": "Test analysis"}'