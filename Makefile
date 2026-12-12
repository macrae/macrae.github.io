# seanmacrae.com — the commands you actually need.
#
# `make site` must be HERMETIC: no network, no clock, no environment reads.
# `make migrate` is a separate target precisely so that property is structural
# rather than a promise in a comment.

PY   := $(if $(wildcard .venv/bin/python),.venv/bin/python,python3)
PORT ?= 8000
# A SEPARATE PORT ON PURPOSE. Serving both trees on one port means two
# listeners, one winning the bind, and a page that is silently the other tree.
PREVIEW_PORT ?= 8765

.DEFAULT_GOAL := help
.PHONY: help setup site validate test check serve preview preview-serve \
        migrate clean deploy dev db thumbs themes themes-report activity

help:  ## Show this help
	@grep -hE '^[a-z-]+:.*?## ' $(MAKEFILE_LIST) \
	  | awk 'BEGIN{FS=":.*?## "}{printf "  \033[1m%-12s\033[0m %s\n", $$1, $$2}'

setup:  ## Create .venv and install everything
	uv venv --python 3.12
	uv pip install -e ".[migrate,dev]"

site:  ## Render content/ into docs/   <-- THE GATE TARGET
	$(PY) -m sitegen.build

validate:  ## Check the rendered tree
	$(PY) -m sitegen.validate docs

test:  ## The suite
	$(PY) -m pytest $(PYTEST_ARGS)

check: site validate test  ## What to run before pushing

# BOTH SERVE TARGETS RENDER FIRST, and that is the whole point of them.
# `preview/` is gitignored and only `make preview` writes it, so a stale copy
# shows in no `git status` and survives every `make site`. It served
# three-commit-old markup twice in one session -- once reporting a 404 on a link
# that was already fixed, once showing "Not written yet." on a page that had
# been written. Rendering is fast and docs/ is committed, so a rebuild before
# serving is free and cannot be forgotten.
serve: site  ## Render, then serve the published site
	@echo "  http://localhost:$(PORT)/"
	@cd docs && python3 -m http.server $(PORT)

preview:  ## Build EVERYTHING including staged/archived, to preview/ — never deployed
	$(PY) -m sitegen.build --include-unpublished --out preview
	@echo ""
	@echo "  Staged posts included. This is the SAME renderer with a different"
	@echo "  filter, not a second code path — a renderer kept behind a flag is"
	@echo "  a renderer nobody is testing."
	@echo "  make preview-serve   ->  http://localhost:$(PREVIEW_PORT)/"

preview-serve: preview  ## Render preview/ (staged included) and serve it
	@echo "  http://localhost:$(PREVIEW_PORT)/"
	@cd preview && python3 -m http.server $(PREVIEW_PORT)

# Cloudflare serves docs/ directly, so there is NO assemble step: the bytes
# deployed are the bytes CI byte-diffs. `validate` is a hard dependency rather
# than a habit -- it is what enforces Cloudflare's asset limits, and over them
# a deploy is rejected outright.
#
# CI runs the same `wrangler deploy` on every push to main once the Cloudflare
# secrets exist (.github/workflows/site.yml), so this target is for the first
# deploy and for shipping without pushing.
deploy: site validate  ## Ship to Cloudflare (needs `npx wrangler login`)
	npx wrangler deploy

# The real Worker -- redirects, directory indexes, the 404 status -- over the
# real docs/, locally. `make serve` is a plain file server and does none of it.
dev: site  ## Render, then run the Cloudflare Worker locally on :8787
	npx wrangler dev

activity:  ## Refresh the landing page's "recently updated" data (hand-run; reads sibling repos)
	$(PY) tools/activity.py

db:  ## Apply the D1 schema (only /api uses it)
	npx wrangler d1 execute seanmacrae --remote --file worker/schema.sql

migrate:  ## One-shot WordPress capture + convert. NETWORKED; never in CI.
	$(PY) migrate/fetch_wp.py all
	$(PY) migrate/convert.py

write:  ## EDIT AND SEE: live preview (staged included), rebuilt on every save
	$(PY) tools/write.py $(PREVIEW_PORT)

publish:  ## Check, commit content/ + docs/, push main. make publish MSG="what changed"
	$(PY) tools/publish.py $(MSG)

new:  ## A valid staged page. make new KIND=piece|chapter|essay SLUG=my-thing [IN=piece]
	$(PY) tools/new.py "$(KIND)" "$(SLUG)" "$(IN)"

landing:  ## The landing page's pictures. HAND-RUN: make landing BANNER=<wide photo> EMBLEM=<photo of a drawing> [CROP=l,t,r,b]
	@test -n "$(BANNER)$(EMBLEM)" || (echo "usage: make landing BANNER=<photo> EMBLEM=<photo> [CROP=0,0.15,1,1]"; exit 2)
	$(PY) tools/landing_assets.py $(if $(BANNER),--banner "$(BANNER)") $(if $(EMBLEM),--emblem "$(EMBLEM)") $(if $(CROP),--crop "$(CROP)")

fambam:  ## Import the printed Fambam cards. HAND-RUN: make fambam SRC=<the private folder>
	@test -n "$(SRC)" || (echo "usage: make fambam SRC=<path to the fambam folder>"; exit 2)
	$(PY) tools/fambam_import.py "$(SRC)"

thumbs:  ## Rewrite every thumbnail at the current THUMB_WIDTH. HAND-RUN.
	$(PY) tools/gallery_ingest.py --regenerate-thumbs
	@echo
	@echo "Thumbnails are generated once at ingest, so changing THUMB_WIDTH in"
	@echo "tools/gallery_ingest.py makes every existing one stale until this runs."

themes:  ## Re-cluster the gallery from prompt embeddings. HAND-RUN, never in `site`.
	$(PY) tools/gallery_embed.py          # needs mana-map's venv; re-execs itself
	$(PY) tools/gallery_themes.py --sweep
	$(PY) tools/gallery_themes.py
	@echo
	@echo "Rename anything awkward in content/gallery/themes.json —"
	@echo "themes-auto.json is the brief. Then re-run the last command."

themes-report:  ## How on-topic each theme is. Run it before AND after.
	$(PY) tools/gallery_themes.py --report

clean:  ## Drop caches. Never touches docs/, content/ or archive/.
	rm -rf .pytest_cache preview
	find . -name __pycache__ -type d -not -path "./.venv/*" -exec rm -rf {} +
