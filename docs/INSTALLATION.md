# Installation and development setup

NexKore is currently developed as a Windows desktop application using Tauri, React, and an optional Python runtime.

## Prerequisites

- Windows 10/11 with WebView2 Runtime.
- Node.js 20 or newer and npm.
- Rust stable with the `x86_64-pc-windows-msvc` target.
- Visual Studio Build Tools with the **Desktop development with C++** workload, including the MSVC linker (`link.exe`).
- Python 3.11 or newer for AI workflows; it is optional for launching the shell.

Run native commands from a Visual Studio Developer PowerShell if Cargo cannot locate `link.exe`.

## Run the desktop app

From the repository root:

```powershell
npm ci
npm run dev
```

The first launch initializes the local database. In NexKore, create a task and choose **Start with Alex** to start an AI workflow.

## Run the UI in a browser

```powershell
npm run dev:web
```

Then open `http://127.0.0.1:1420/`. This is for UI development; native storage and AI runtime commands require the Tauri desktop shell.

## Build an installer

```powershell
npm run build
npm run tauri -- build
```

Tauri installer bundles are written under `apps/desktop/src-tauri/target/release/bundle`. Python and a secure OS credential-store backend remain prerequisites for AI workflows in the packaged app.

## AI runtime dependencies

To enable provider API-key storage, install the optional Python runtime dependencies:

```powershell
python -m pip install -r backend/requirements-runtime.txt
```

Local endpoints that do not need a key may run without the credential-store package. NexKore does not install or start Ollama for you.
