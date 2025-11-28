import os

# ------------------------------
# Project Structure Definition
# ------------------------------

PROJECT_STRUCTURE = {
    "README.md": "# Multi-Agent A2A + LangGraph Project\n",
    "requirements.txt": "a2a-sdk\nlanggraph\npython-dotenv\n",
    ".env.example": "A2A_API_KEY=\nA2A_SERVER_URL=\n",
    "setup.sh": "#!/bin/bash\n\npip install -r requirements.txt\n",
    
    "host_agent": {
        "__init__.py": "",
        "agent.py": "# Host Agent (LangGraph)\n",
        "config.py": "# Config for host agent\n",
        "state.py": "# Agent state definitions\n"
    },
    "remote_agent": {
        "__init__.py": "",
        "agent_executor.py": "# Remote agent executor\n",
        "server.py": "# Remote A2A server\n",
        "__main__.py": "# Entry point for remote agent\n"
    },
    "mcp_server": {
        "__init__.py": "",
        "server.py": "# MCP server implementation\n",
        "tools.py": "# MCP tools\n"
    },
    "mcp_client": {
        "__init__.py": "",
        "client.py": "# MCP client wrapper\n"
    },
    "utils": {
        "__init__.py": "",
        "logging_config.py": "# Logging config\n"
    },
    "examples": {
        "run_host_agent.py": "# Run host agent\n",
        "run_mcp_server.py": "# Run MCP server\n",
        "run_remote_agent.py": "# Run remote agent\n"
    },
}


# ------------------------------
# Helper Function
# ------------------------------

def create_structure(base_path, structure):
    for name, content in structure.items():
        path = os.path.join(base_path, name)

        # Folder
        if isinstance(content, dict):
            os.makedirs(path, exist_ok=True)
            create_structure(path, content)

        # File
        else:
            # Ensure folder exists
            folder = os.path.dirname(path)
            if folder and not os.path.exists(folder):
                os.makedirs(folder, exist_ok=True)

            with open(path, "w", encoding="utf-8") as f:
                f.write(content)


# ------------------------------
# Main
# ------------------------------

if __name__ == "__main__":
    root = os.getcwd()

    print("\n🚀 Creating project structure...\n")
    create_structure(root, PROJECT_STRUCTURE)
    print("✅ Project structure created successfully!\n")
    print("Run next:  chmod +x setup.sh && ./setup.sh\n")
