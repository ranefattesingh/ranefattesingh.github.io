---
title: "Projects"
description: "Things Fattesingh Rane has built: desktop apps, APIs and Go tooling."
layout: "page"
ShowReadingTime: false
ShowPostNavLinks: false
ShowBreadCrumbs: true
---

A selection of things I've built. Everything is open source on [GitHub](https://github.com/ranefattesingh?tab=repositories).

## Featured

### Courier: local-first desktop API client
**Flutter · Dart · Windows / macOS / Linux**

A cross-platform API testing tool with the classic workflow (collections → folders → requests, tabs, environments, history), and no accounts, sign-in or cloud sync: everything stays on your machine. It ships installers for every platform and is distributed through my own Homebrew tap.

[Website & docs](https://ranefattesingh.github.io/courier/) · [Source](https://github.com/ranefattesingh/courier) · [Releases](https://github.com/ranefattesingh/courier/releases/latest)

### Steam Wrap: Steam library API
**Python · FastAPI**

A read-only REST wrapper around the Steam Web API. Given a user's token, it returns their whole library with genre filtering (any/all matching, friendly aliases), a ranked list of similar games from the same library, and groupings by franchise, genre or developer.

[Source](https://github.com/ranefattesingh/steam-wrap)

## Go & backend

- **[Task Tracker CLI](https://github.com/ranefattesingh/task-tracker-cli)**: Go command-line task manager with status tracking and filtering, persisted to local JSON.
- **[GitHub User Activity](https://github.com/ranefattesingh/github-user-activity)**: Go CLI that fetches and formats a user's recent public activity from the GitHub REST API.
- **[Microservices](https://github.com/ranefattesingh/microservices)**: experiments with Go microservice architecture.
- **[Kubernetes demo](https://github.com/ranefattesingh/kubernetes-demo)**: deploying and running Go services on Kubernetes.
- **[Go concurrency patterns](https://github.com/ranefattesingh/go-concurrency-patterns)**: worked examples of Go's concurrency primitives and patterns.

## This website

- **[ranefattesingh.github.io](https://github.com/ranefattesingh/ranefattesingh.github.io)**: Hugo + PaperMod on GitHub Pages. A scheduled GitHub Action pulls my Medium articles through RSS (standard-library Python, matched on Medium post ID) and redeploys the site.
