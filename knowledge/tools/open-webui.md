---
title: Open WebUI
slug: open-webui
role: Client
tagline: A chat UI that treats any OpenAI-compatible endpoint as its model list.
repo: https://github.com/open-webui/open-webui
docs: https://docs.openwebui.com
order: 8
---

## What it is

A self-hosted web app, FastAPI plus Svelte, that looks like a hosted chat product and points at
whatever OpenAI-compatible base URL you give it. Accounts, history, document upload with retrieval,
prompt presets and tool calling are all in there.

## Why it is here

It is the client in front of these rigs. It explains two conventions in the catalogue: stable entry
names, because a rename looks like a new model in every stored chat, and capability metadata, because
vision and reasoning efforts are advertised by the gateway rather than discovered by the UI.

## Traps

- It holds the conversation, not the model. Pin a version if a workflow depends on behaviour.
- Capabilities come from the gateway. An entry that does not advertise image input will not offer it.
- It is not an auth boundary for the GPUs. Keep the gateway on a private network or in front of your
  own auth.
