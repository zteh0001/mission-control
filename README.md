# Mission Control — MCP Tool Plane (Repo + AWS + Agents)

This repository is the **control plane** for a personal “Mission Control” workflow:
- Standardize how assistants (Kiro / Amazon Q CLI now, Copilot agent later) can **inspect** your repo safely.
- Optionally let assistants **inspect AWS** (read-only) using your local AWS CLI credentials.
- Provide a stable, versioned place to add more “tools” over time (RAG tools, planners, dispatchers).

> Important: MCP is **not a model**. It’s a **tool protocol**. MCP servers expose *tools* (functions) that clients (assistants) can call.

---

## 1) What MCP does in this repo

### Without MCP
When you chat with an assistant, it only knows what you paste into the chat. It cannot:
- list your repo files,
- open a specific file,
- search your codebase,
- or inspect AWS resources

…unless you manually copy/paste everything.

### With MCP (this repo)
You run local MCP servers that expose tools. Then an assistant (via Kiro/Amazon Q CLI) can call tools such as:
- `list_files(pattern)`
- `read_file(path)`
- `search_text(query, pattern)`
- and optionally AWS read-only commands via an AWS MCP server

This makes the assistant “repo-aware” and “AWS-aware” in a controlled way.

---

## 2) Repo structure

Typical structure (some files are optional depending on your stage):
mission-control/
mcp_servers/
repo_tools.py # MCP server: repo inspection tools (read-only)
rag_tools.py # (optional) MCP server: RAG tools
mission_control/
plan_validate.py # validates plan.json shape (offline)
dispatch_from_plan.py # creates GitHub issues from plan.json
rag/ # (optional) RAG pipeline modules
config/
kb_map.yaml # (optional) maps domains -> knowledge base IDs
docs/
ADR/ # architecture decisions
RAG.md # RAG documentation (separate doc)
requirements.txt
.kiro/settings/mcp.json # Kiro MCP client config



---

## 3) MCP servers in this repo

### A) `mission-tools` — Repo tools (read-only)
File: `mcp_servers/repo_tools.py`

Exposes:
- `list_files(pattern="**/*")` → list repo files
- `read_file(path)` → read a UTF-8 file (safe path check prevents escaping repo root)
- `search_text(query, pattern="**/*")` → find files containing text

**Security posture**
- Read-only by design.
- Path traversal protection prevents reading outside repo root.

---

### B) `aws-readonly` — AWS inspection (read-only)
This is not a file in your repo; it’s a separate MCP server (Python module) that executes AWS API operations using your local AWS credentials/profile.

Key idea:
- The MCP server uses the same AWS profile you use in terminal.
- You keep it read-only via config (e.g., `READ_OPERATIONS_ONLY=true`).

This lets the assistant ask:
- “List my Bedrock Knowledge Bases”
- “Describe my OpenSearch Serverless collection”
- “List S3 objects under a prefix”
- “Show IAM role trust policy”
…without you copying/pasting everything.

> You MUST configure AWS CLI credentials locally (usually `~/.aws/credentials`) and point MCP at a profile (e.g., `AWS_PROFILE=marinecx`).

---

### C) (Optional) `rag-tools` — RAG tools
This is an MCP server you can add later (or now) to expose tools like:
- `rag_retrieve(question, domain, top_k)`
- `rag_ask(question, domain)`

Useful when you want assistants to run retrieval/generation using your AWS Bedrock KB from within the agent/tool environment.

---

## 4) Kiro MCP client configuration

File: `.kiro/settings/mcp.json`

Example configuration with:
- `mission-tools` (repo read-only tools)
- `aws-readonly` (AWS inspection, read-only)
- `rag-tools` (optional)

```json
{
  "mcpServers": {
    "mission-tools": {
      "command": "python3",
      "args": ["mcp_servers/repo_tools.py"],
      "disabled": false,
      "autoApprove": []
    },
    "aws-readonly": {
      "command": "python3",
      "args": ["-m", "awslabs.aws_api_mcp_server.server"],
      "env": {
        "AWS_PROFILE": "marinecx",
        "AWS_REGION": "ap-southeast-1",
        "READ_OPERATIONS_ONLY": "true",
        "AWS_API_MCP_ALLOW_UNRESTRICTED_LOCAL_FILE_ACCESS": "no-access"
      },
      "disabled": false,
      "autoApprove": []
    },
    "rag-tools": {
      "command": "python3",
      "args": ["mcp_servers/rag_tools.py"],
      "disabled": true,
      "autoApprove": []
    }
  }
}

Notes

autoApprove: [] means “do not auto-approve tools by default” (safer).
The AWS MCP server uses:
AWS_PROFILE for credentials selection
AWS_REGION for API calls
Keep AWS tools read-only until you intentionally allow more.

5) Local setup (Python + dependencies)
Create venv
python3 -m venv .venv
source .venv/bin/activate
python --version

Install dependencies
pip install -U pip
pip install -r requirements.txt

6) AWS CLI setup (required for AWS MCP server)
Verify identity
export AWS_PROFILE=marinecx
export AWS_REGION=ap-southeast-1
aws sts get-caller-identity


If the AWS MCP server fails, 90% of the time it’s:

wrong AWS profile name
not logged in (SSO)
missing region
insufficient IAM permissions

7) How to use MCP in practice
A) Repo awareness

In Kiro, you should be able to ask:
“List files under mcp_servers”
“Search for ‘dispatch_from_plan’ and open the file”
“Read docs/RAG.md”

The client will call MCP tools:

list_files
read_file
search_text

B) AWS awareness (read-only)

In Kiro (or any MCP client connected to aws-readonly), ask:
“List my Bedrock Knowledge Bases in ap-southeast-1”
“Describe OpenSearch Serverless collections”
“List S3 objects under s3://<bucket>/<prefix>”

8) Troubleshooting
“Command not found” / “module not found”
Ensure venv is active: source .venv/bin/activate
Ensure deps installed: pip list | grep mcp

AWS errors
AccessDeniedException → your IAM policy lacks permission for that read
ExpiredToken or SSO errors → run aws sso login --profile marinecx
Wrong region → set AWS_REGION=ap-southeast-1
Kiro doesn’t show tools
Restart Kiro after editing .kiro/settings/mcp.json
Validate file is valid JSON:
python -c "import json; json.load(open('.kiro/settings/mcp.json')) ; print('OK')"

9) Security model (recommended defaults)

Keep repo tools read-only.
Keep AWS tools read-only.
Avoid putting secrets in repo files.
Keep .env and any credential files in .gitignore.

