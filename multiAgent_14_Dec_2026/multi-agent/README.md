# Overview

## Virtual env
No need to create virtual env. While using uv commands, uv takes care of it (creating/activating virt env). Only when using non uv commands, you need to manually activate the virtual env

## To install dependencies for local setup:
```text
uv sync --group local
```
Above installs dependencies listed under dependencies and dependency group "local".  
For env's (dev/...), do not install dependencies under dependency group "local".

## Local Tracing setup:

Install Foundry ToolKit VS Code extension in VS code.
Set env variable ENVIRONMENT to "local". (For env's ex: dev/..., do not set this env variable, so that, traces are sent to Azure Application Insights, from which Microsoft Foundry can read them)  
Since you installed local dependencies as above, send a request and see its trace locally.  
Trace data is not sent outside your laptop.

## Start the server:

```text
uv run fastapi dev
```

## Send a POST request to `/classify` with JSON such as:

```json
{"message": "What is the current weather?"}
```
## Changing agent_config.json
After changing the configuration in `agent_config.json`, restart the server. The configured llm must support the corresponding llm settings.