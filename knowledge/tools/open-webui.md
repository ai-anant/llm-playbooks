---
title: Open WebUI
slug: open-webui
role: Client
tagline: A self-hosted chat UI that treats any OpenAI-compatible endpoint as its model list.
repo: https://github.com/open-webui/open-webui
docs: https://docs.openwebui.com
order: 8
---

## What it is

Open WebUI is a self-hosted web application — Python/FastAPI server, Svelte front end — that looks
like a hosted chat product and points at whatever OpenAI-compatible base URL you give it. Because
llama-swap exposes exactly that interface, every entry in this catalogue appears in its model picker
without per-model configuration.

Beyond chat it carries multi-user accounts, conversation history, document upload with retrieval,
prompt presets and tool calling. Most of that is optional; the useful core is "a URL field and a
model list".

## Where it shows up here

It is the client in front of these rigs — the reason the gateway needs stable model names, capability
metadata (vision input, reasoning efforts, max output tokens) and distinct entries rather than one
generic endpoint.

## What to know before adopting

- **It holds the conversation, not the model.** Which is why entry names must survive restarts: a
  renamed model silently becomes a new model in every stored chat.
- **Capabilities come from the gateway.** If an entry does not advertise image input, the UI will not
  offer it. Vision entries here pass a projector file for exactly that reason.
- **Feature surface grows faster than the release notes.** Pin a version if a workflow depends on
  behaviour, and keep the RAG pipeline separate if retrieval quality matters.
- **It is not an auth boundary for the models.** Anyone with the URL can spend your GPU time; put the
  gateway on a private network or behind your own auth.
