# Contributing to VisoBox

Thanks for taking the time to contribute! Here's everything you need to know.

## Commit Message Convention

We follow the [Conventional Commits](https://www.conventionalcommits.org/) spec.
Every commit message must follow this format:

```
<type>: <short description>
```

### Types

| Type | When to use |
|------|-------------|
| `feat` | Adding a new feature |
| `fix` | Bug fix |
| `docs` | Documentation changes only |
| `test` | Adding or fixing tests |
| `refactor` | Code restructure with no behaviour change |
| `chore` | Maintenance (deps, config, CI) |
| `style` | Formatting, whitespace, no logic change |

### Examples

```
feat: add face detection confidence threshold config
fix: handle corrupted WebSocket frame without crashing
docs: update README quickstart section
test: add unit tests for face_detector edge cases
refactor: move DB writes from endpoints.py into crud.py
chore: pin mediapipe to 0.10.9 in requirements.txt
```

## Branch Naming

```
feat/<short-name>     e.g. feat/reconnect-websocket
fix/<short-name>      e.g. fix/frame-size-validation
docs/<short-name>     e.g. docs/api-reference
```

## Running the Project Locally

```bash
cp .env.example .env
docker-compose up --build
```

## Running Tests

```bash
docker-compose exec backend pytest tests/ -v
```
