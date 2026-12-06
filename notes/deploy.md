# Deploy runbook

```bash
python3 site/build.py       # generates site/public/ AND audits it; non-zero exit = do not publish
tools/publish.sh            # force-pushes site/public/ to gh-pages
```

Then wait for Pages to report `built` before judging the result:

```bash
gh api repos/ai-anant/llm-playbooks/pages/builds/latest --jq '.status, .updated_at'
```

## What the audit gates

Inside `build.py`, before anything is published:

- one `<h1>` per page, description ≥ 40 chars, no duplicate `<title>`;
- every internal `href`/`src` resolves to a file in `site/public/`, including `#fragment` ids on both
  same-page and cross-page links;
- every page has an inbound link from another page's `<main>` (nav and footer do not count, or every
  page would pass);
- no unfilled `{{placeholder}}` and no literal `None`/`nan` in output.

If it fails, it prints the page and the reason — fix the source, not the output.

## Analytics

Every page carries the Plausible snippet, inserted once in `site/templates/base.html` and asserted by
the build (a page without `pa-sjpKwHVg4d1VODUkOil7t.js` fails the audit). Do not add a second copy per
page, and do not strip it when trimming a template.

```html
<!-- Privacy-friendly analytics by Plausible -->
<script async src="https://plausible.io/js/pa-sjpKwHVg4d1VODUkOil7t.js"></script>
<script>
  window.plausible=window.plausible||function(){(plausible.q=plausible.q||[]).push(arguments)},plausible.init=plausible.init||function(i){plausible.o=i||{}};
  plausible.init()
</script>
```

## Known traps

- **Subpath.** Project sites serve from `/llm-playbooks/`. Every URL is built through `u()`, which
  prefixes `SITE_BASE`. A hand-written root-relative link in `knowledge/*.md` is fine (the rewriter
  prefixes it), but a *relative* `.md` link is rewritten to a GitHub blob URL — correct for files
  outside the site, wrong for pages inside it. `PAGE_MAP` holds every site-rendered repo file.
- **Asset caching.** CSS and JS are named by content hash (`site.<sha10>.css`), so a rebuild cannot be
  served stale. Do not switch to `?v=` queries.
- **CDN lag.** After a publish, GitHub may serve the previous build for ~10 minutes. Cache-bust
  (`?cb=1`) before concluding a fix did not work.
- **`.nojekyll`.** `publish.sh` writes it; without it Jekyll drops `assets/`-adjacent files starting
  with an underscore.
- **PR snapshot staleness.** `site/data/prs.json` is committed. Run `tools/refresh_prs.py` before a
  publish if any upstream state may have moved.
- **Do not edit `site/public/`.** It is deleted and rebuilt on every run.
