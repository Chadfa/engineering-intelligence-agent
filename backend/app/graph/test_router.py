from app.graph.router import route_request


def test_general_question_routes_to_eia():
    state = {"user_message": "Explain Python decorators"}
    assert route_request(state) == "eia"


def test_github_url_routes_to_github():
    state = {
        "user_message": "Analyze https://github.com/Chadfa/engineering-intelligence-agent"
    }
    assert route_request(state) == "github"


def test_github_repository_request_routes_to_github():
    state = {"user_message": "Analyze this GitHub repository"}
    assert route_request(state) == "github"


def test_github_repo_request_routes_to_github():
    state = {"user_message": "Inspect this GitHub repo"}
    assert route_request(state) == "github"
