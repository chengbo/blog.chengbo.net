# AGENTS.md

This file provides instructions for coding agents working in this repository.

## Project Overview

- Repo type: Python static site generator + Nginx static runtime
- Build entrypoint: `python3 build.py --clean`
- Output directory: `output/`
- Runtime: Nginx serves prebuilt static files from `output/`

## Local Setup

1. Install Python dependencies:

```bash
python3 -m pip install -r requirements.txt
```

2. Build the site:

```bash
python3 build.py --clean
```

3. Run smoke test:

```bash
python3 scripts/smoke_test.py
```

## Required Validation

After edits that affect build/render/output, run:

```bash
python3 build.py --clean
python3 scripts/smoke_test.py
```

Smoke test checks for:
- required files (`index.html`, feeds, sitemap, robots, manifest)
- hashed assets from `asset-manifest.json`
- precompressed `.gz` and `.br` files
- generated `.webp` images

## Docker Workflow

Build and test image stages:

```bash
docker build --target smoke-test -t blog:smoke .
docker build -t blog:latest .
```

Run locally:

```bash
docker run --rm -p 8080:80 blog:latest
```

Quick verification:

```bash
curl -I http://localhost:8080/
curl -I http://localhost:8080/sitemap.xml
curl -I http://localhost:8080/feed.xml
```

## Architecture Notes

- Core code is under `build/`:
  - `build/cli.py`: orchestration
  - `build/loader.py`: content/front matter loading
  - `build/markdown_engine.py`: markdown render + AMP transform
  - `build/render.py`: page rendering
  - `build/assets.py`: static copy, minify, hash
  - `build/sitemap.py`: sitemap generation
  - `build/feeds.py`: RSS/Atom generation
  - `build/images.py`: image optimization + WebP
  - `build/compress.py`: `.gz` and `.br` precompression

## Nginx Notes

- `nginx.conf` in this repo is included as `/etc/nginx/conf.d/default.conf`.
- `load_module` directives must be in main `/etc/nginx/nginx.conf`, not in `conf.d` files.
- Regex locations containing quantifiers (for example `{12}`) should be quoted.

## Configuration Source of Truth

- Site canonical URL comes from `config.toml` `baseurl`.
- Keep `baseurl` set to HTTPS for production sitemap/canonical links.

## Editing Guidelines

- Keep changes minimal and scoped to user request.
- Preserve existing output paths and URL behavior unless asked otherwise.
- Do not remove smoke test checks unless explicitly requested.
- If changing dependencies, update `requirements.txt` and ensure Docker build still passes.
