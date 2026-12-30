# Zikai Zhou Academic Homepage

Source code for [Klayand.github.io](https://klayand.github.io/), the personal academic homepage of Zikai Zhou.

The site is a lightweight static page for research updates, selected publications, experience, service, and profile links. The published site has no runtime dependencies. A small Python build step refreshes public metrics before GitHub Pages serves the static files.

## Repository Structure

- `index.html` contains the page content, metadata, publication entries, and lightbox markup.
- `styles.css` defines the responsive visual system.
- `main.js` handles publication filters/search, mobile navigation, active-section
  links, and the accessible paper-preview dialog. No build step is required.
- `images/` stores the profile image, favicons, web manifest, and paper preview images.
- `data/metrics-config.json` maps repositories, model IDs, and stable Scholar article IDs.
- `data/metrics.json` is the checked-in fallback snapshot; the deployed copy contains the latest successful values.
- `scripts/update_metrics.py` refreshes public metrics and builds `_site/`.
- `scripts/sync_scholar.py` checks the live citation date and can recover a missed public profile refresh.
- `.github/workflows/pages.yml` refreshes and publishes daily and on source updates.
- `tests/test_metrics.py` covers parsing, matching, incomplete profiles, and recovery.
- `images/fonts/` self-hosts DM Sans and Newsreader with their SIL Open Font
  Licenses. `images/icons/` contains Lucide SVGs and its ISC license. The site
  does not request third-party fonts or scripts at runtime.
- `images/projects/` contains locally hosted official Blog covers and the Qwen brand mark.
- `robots.txt` and `sitemap.xml` provide basic search engine metadata.
- `.nojekyll` tells GitHub Pages to publish the static files as-is.

## Local Preview

To preview the generated site with the checked-in snapshot:

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements-metrics.txt
.venv/bin/python scripts/update_metrics.py --offline
python3 -m http.server 8766 --bind 127.0.0.1 --directory _site
```

Then visit `http://127.0.0.1:8766/`. Omit `--offline` to reuse the latest
published snapshot and refresh sources whose last success was at least 23 hours
ago. Use `--force` to refresh all sources immediately. No API key is required.
The workflow's built-in GitHub token raises the GitHub API rate limit.

Validation:

```bash
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python scripts/update_metrics.py --offline
git diff --check
```

## Updating Content

Most updates only require editing `index.html`:

- Citation metrics refresh automatically. When adding papers, verify titles,
  authors, and arXiv/DOI identifiers against the primary paper, then add a
  `data-paper-id` and its stable Scholar ID to `data/metrics-config.json`.
  Never infer acceptance, authorship, or publication additions from citation data.
- Add recent highlights in the `news-section` / `news-strip` section.
- Add or revise research areas in the `research` section.
- List model releases and official resources in the `industry` section. Use
  "Series GitHub" for a shared repository, and only add version-specific links
  after confirming the official destination.
- Industry projects use a responsive three-column gallery with official Blog
  covers, concise contribution summaries, and resource links. Cover images link
  directly to the corresponding Blog. Preserve complete cover artwork with
  `object-fit: contain`; do not overlay more titles or substitute paper cases.
- When an official cover cannot be verified, retain a clearly differentiated
  HTML brand cover instead of borrowing artwork from another model version.
- Add publication entries in the `publications` section. Add `data-selected`
  to an article to include it in the default selected view. All work remains
  available from the filter controls and searchable by title, author, venue,
  and summary. Search starts across the full bibliography.
- Keep venue/status labels accurate: `main.js` classifies recognized accepted
  venues as peer-reviewed and keeps under-review entries with reports/preprints.
- Update roles, service, and contact links in their corresponding sections.

Place new paper preview images under `images/papers/` and reference them with relative paths.

## Presentation Update - 20 November 2026

- Reworked the profile masthead with editorial typography, an unframed portrait,
  compact contact links, and a separate horizontal Scholar snapshot.
- Added numbered research/experience sections and a responsive three-column
  industry gallery, preserving the official cover artwork in full.
- Defaulted to nine selected publications with DA-DMD added first; all 27
  original entries, authors, statuses, abstracts, and paper links are retained.
  The homepage now has 28 curated publications. Added full-text search,
  peer-reviewed/report filters, counts, and an empty-state reset.
- Replaced the preview overlay with a native dialog supporting keyboard access,
  Escape dismissal, focus containment/restoration, and backdrop dismissal.
- Added mobile navigation, section highlighting, reduced-motion handling, and
  a no-JavaScript fallback that exposes the complete bibliography/navigation.
- Validated with Playwright/Chrome at 320, 375, 390, 600, 768, 1024, 1440, and
  1920px: no horizontal overflow or broken visible image assets. Checked filters,
  search/reset, preview focus, and mobile navigation. Citation figures were
  refreshed against Google Scholar on 20 November 2026.

## Content Update - 29 November 2026

- Refreshed the Scholar snapshot to 530 citations, h-index 12, i10-index 13,
  and 131 citations for Golden Noise. The English and Chinese profile pages
  returned matching metrics and 29 profile entries.
- Added Qwen-Image-HD as the first publication, a selected paper, and the newest
  highlight. The homepage now contains 29 curated entries, including 10 selected
  works; the papers/reports metric is the exact curated entry count, not a count
  of accepted papers or first-author papers.
- Kept existing titles, authorship credits, and acceptance/under-review statuses.
  Scholar's older Flash title refers to the existing arXiv identifier, so no
  duplicate was added. The older SE-Protonet profile entry was not treated as a
  newly published work.
- Checked the updated metrics, new article, search/category behavior, preview
  dialog, and mobile navigation with Playwright/Chrome. Existing 28 publication
  entries matched the previous revision; layouts checked at 1440, 390, and 320px.

## Content Update - 11 December 2026

- Refreshed the Scholar snapshot to 560 citations, h-index 12, i10-index 13,
  and 138 citations for Golden Noise. The English and Chinese profile pages
  returned matching metrics and 29 entries.
- Added Qwen-SVG to the project gallery and recent highlights with an explicit
  Contributor credit, as specified by the author. Project descriptions and
  resource links follow the official Qwen-SVG repository and blog. It is a
  project contribution. Subsequently added its December technical report to
  the publication list at the author's request, explicitly marked Contributor.
  The curated list now contains 30 papers/reports, including that contribution;
  this is not presented as 30 first-author or core-author papers.
- Used a static frame of the official Qwen-SVG README banner, resized without
  cropping and compressed to WebP. The source animation remains available on
  the linked official project page.
- Updated the citation snapshot date, footer date, and sitemap together.
- Added daily automatic refresh for project metrics and the Scholar profile,
  plus source-linked citation counts for 28 matched publications. Unmatched
  works are labeled unavailable. Verified failure retention, title
  changes, pagination, explicit zero counts, and no-JavaScript rendering.
- Added dated GitHub Stars and Hugging Face download labels to the project
  gallery. Download counts use the official last-month metric, not lifetime
  totals. Shared Qwen-Image repository counts are marked "series stars".
- Validated with Playwright/Chrome at 1440, 768, 390, and 320px: no horizontal
  overflow, missing images, or runtime errors. Checked the Contributor label,
  project links, updated citation figures, and publication filtering. Existing
  publication entries are unchanged apart from Golden Noise's citation count.

## Metrics Refresh - 13 December 2026

- Refreshed all public sources: 572 citations, h-index 12, i10-index 13, and
  140 citations for Golden Noise; updated every matched paper's count.
- Recovered from the scheduled runner's Scholar HTTP 403 by fetching the public
  profile successfully from the local environment and publishing that verified
  snapshot. All project metrics were fetched again at the same time.
- Updated the checked-in fallback and visible HTML dates so a future upstream
  failure retains this newer snapshot. The daily schedule remains enabled.
- Decoupled deterministic tests from the production snapshot by preserving the
  original sample in `tests/fixtures/metrics.json`; changing counts no longer
  requires changing test expectations. The production snapshot is still validated.

## Content Verification

Citation snapshot updated: 14 December 2026. The public Google Scholar profile
was fetched directly from its English interface. The 11 December snapshot was
previously cross-checked with its Chinese interface. Publication titles and author lists were last cross-checked
against arXiv and ACL Anthology on 9 November 2026. Existing model release
information and cover sources retain their 22 September 2026 verification date.
DA-DMD was separately verified against its arXiv abstract and PDF on
20 November 2026 and added to the selected papers and recent highlights.

- [Google Scholar](https://scholar.google.com/citations?user=u6TjscAAAAAJ&hl=en&pagesize=100):
  579 total citations, h-index 12, i10-index 13, and 141 citations for Golden Noise.
  The full profile contains 29 entries, including preprints and technical reports;
  this is not a count of first-author or accepted conference papers. The homepage
  now contains 31 curated entries including the Qwen-SVG contributor report,
  also reflected in the papers/reports metric.
- [Qwen-Image-2.1](https://arxiv.org/abs/2612.18943) was submitted on 11 December
  2026. The title and the first 14 authors through Zikai Zhou follow arXiv and
  Section 7 of the PDF. The preview comes from the first page of v1. The
  reported 6.70× speedup compares against full attention with eight reference
  images and one output, all at 1024 × 1024.
- [Qwen-SVG](https://github.com/QwenLM/Qwen-SVG) and its
  [official blog](https://qwen.ai/blog?id=qwen-svg): description and resource
  links verified on 11 December 2026. Zikai Zhou is credited as Contributor
  at his request. Its [official technical report](https://github.com/QwenLM/Qwen-SVG/blob/main/Qwen-SVG-tech-report.pdf)
  is dated December 2026 and lists Qwen-Image Team on the first page. Page 19
  explicitly lists Zikai Zhou in the Contributor group, distinct from Core
  Contributor. The publication title and project card link to
  [arXiv 2612.15631](https://arxiv.org/abs/2612.15631), verified on 14 December
  2026. The project card also keeps the original PDF. The report has no entry
  in the public Scholar profile yet, so matching by exact title remains enabled.
- [Qwen-Image-HD](https://arxiv.org/abs/2611.32736): submitted 24 November 2026;
  title, author order, and summary checked against the arXiv abstract and PDF on
  29 November 2026. Zikai Zhou is fourth author; the displayed author list uses
  the first eight names followed by et al. Listed as an arXiv preprint. The
  preview is the official PDF first page, rendered locally with Poppler.
- [DA-DMD](https://arxiv.org/abs/2611.11898): submitted 9 November 2026;
  title and all seven authors verified from arXiv and the PDF. Zikai Zhou is
  first author, with no equal-contribution marker. Listed as an arXiv preprint,
  not an accepted conference paper. The preview is the official PDF first page.
- New entries: [Qwen-Image-PE](https://arxiv.org/abs/2610.33472),
  [Golden Anchor](https://arxiv.org/abs/2610.13217), and
  [Qwen-Image-Layered 1.5](https://aclanthology.org/2026.emnlp-main.2409/).
  Golden Anchor was accepted at ICLR 2027. Layered 1.5 appeared at EMNLP 2026,
  and PE is a preprint.
- [PISA](https://arxiv.org/abs/2602.01077): v4 states acceptance at NeurIPS 2026.
- [D2C](https://arxiv.org/abs/2507.05914): uses the CVPR 2026 camera-ready title
  and author list. The method selects training examples and augments their
  conditioning; it does not synthesize a replacement dataset.
- [Golden Noise](https://arxiv.org/abs/2411.09502),
  [AMD](https://arxiv.org/abs/2602.07345),
  [RF-Sampling](https://arxiv.org/abs/2603.06165),
  [MGT](https://arxiv.org/abs/2411.10781), and
  [Zigzag](https://arxiv.org/abs/2412.10891): public titles and author lists
  aligned with the linked versions. Existing user-provided under-review statuses
  are retained, not upgraded to acceptances.
- Fuguang AI experience is scoped to video data pipelines per the author's
  clarification. End-to-end model-development contributions refer to Qwen Image.
- [Qwen Image 2.1](https://github.com/QwenLM/Qwen-Image-2.1): the official README
  confirms the 20 September release and links to weights, blog, and demo.
- [Qwen Image 3.0 blog](https://qwen.ai/blog?id=qwen-image-3.0) and
  [Qwen Image series repository](https://github.com/QwenLM/Qwen-Image) provide
  public model descriptions and release links for 3.0 and 2.0.
- [Qwen-Image-Flash](https://arxiv.org/abs/2606.03746): title and author order
  follow v3, revised 14 September 2026. The PDF's first page marks Tianhe Wu and
  Zikai Zhou as equal contributors; the homepage preview uses that same page.
- [Qwen-Image-Bench](https://github.com/QwenLM/Qwen-Image-Bench): official
  evaluation repository and judge-model reference.
- [Qwen Image 3.5](https://qwen.ai/blog?id=qwen-image-3.5) was released on 30 December 2026.
  The announcement includes the 500-edit portrait demo, transparent backgrounds,
  and support for up to 10 reference images. See the [QwenCloud model page](https://www.qwencloud.com/models/qwen-image-3.5)
  and [API reference](https://docs.modelstudio.console.alibabacloud.com/en/model-studio/qwen-image-generation-and-editing-api-reference).

The four Qwen Image cards show dated overall ranks. [LMArena](https://arena.ai/company/leaderboard-changelog)
ranks are from 29 December 2026. Its entries for 2.0 and 3.0 are the Pro
variants, with 3.0 Pro listed only for text-to-image. The 2.0 Pro entry
uses the 22 June checkpoint. [Artificial Analysis image editing](https://artificialanalysis.ai/image/leaderboard/editing)
and [text-to-image](https://artificialanalysis.ai/image/leaderboard/text-to-image)
ranks use the standard models on the overall boards as checked on 30 December 2026.
The daily metrics job preserves these snapshots.

Citation figures now refresh automatically through the daily workflow. This
verification section records the 13 December snapshot; current values
and individual successful-fetch timestamps are published in `data/metrics.json`.

## Project Metrics

Snapshot: 13 December 2026. Values were fetched from the public GitHub repository
API (`stargazers_count`) and Hugging Face model API (`downloads`). The latter
matches **Downloads last month** on the corresponding model page.

| Project | GitHub stars | Hugging Face downloads last month |
| --- | ---: | ---: |
| Qwen Image 2.1 | [2,348](https://github.com/QwenLM/Qwen-Image-2.1/stargazers) | [313,237](https://huggingface.co/Qwen/Qwen-Image-2.1) |
| Qwen-SVG | [2,987](https://github.com/QwenLM/Qwen-SVG/stargazers) | No official Qwen model entry found |
| Qwen Image 3.0 / 2.0 | [8,533 series stars](https://github.com/QwenLM/Qwen-Image/stargazers) | No version-specific official Qwen model entry found |
| Qwen-Image-Bench | [169](https://github.com/QwenLM/Qwen-Image-Bench/stargazers) | [17,229](https://huggingface.co/Qwen/Qwen-Image-Bench) |

The Qwen Image 3.5, 3.0, and 2.0 cards share the `QwenLM/Qwen-Image`
repository count, labeled "series stars". Bench downloads refer to its judge model.
The site omits unverified metrics, including version-specific downloads for
Qwen Image 3.5. The labels link to their sources, work without
JavaScript, and make no third-party API requests at page load. Update
the fallback snapshot when adding a source or recovering from an upstream failure. The build updates
labels, accessible descriptions, and successful-fetch dates automatically.
The table above records the dated snapshot, not a live counter.

Validated the original seven metric links, exact values, shared-repository labels,
Contributor credit, and absence of unverified download counts with Playwright
in Chrome. Layout checks at 1440, 768, 390, and 320px found no horizontal
overflow or missing images; `git diff --check` also passed.

## Project Covers

The following are the corresponding official Blog release/share covers. They
are resized to at most 1200px and WebP-compressed locally; no content is cropped
or generated, and their original artwork is preserved.

| Cover | Official source | Original image |
| --- | --- | --- |
| `qwen-35-blog.webp` | [Qwen Image 3.5 Blog](https://qwen.ai/blog?id=qwen-image-3.5) | [English release cover](https://img.alicdn.com/imgextra/i1/O1CN01MG8ZeZHseCJ29R4a_!!6000000000154-2-tps-1060-636.png), 1060 × 636, lossless WebP |
| `qwen-svg-banner.webp` | [Qwen-SVG Blog](https://qwen.ai/blog?id=qwen-svg) | Static midpoint frame of the official English `Qwen-SVG-Banner-Loop_EN.webp` in the [Qwen-SVG README](https://github.com/QwenLM/Qwen-SVG#readme), resized to 1200 × 675 without cropping |
| `qwen-21-blog.webp` | [Qwen Image 2.1 Blog](https://qwen.ai/blog?id=qwen-image-2.1), also [published by Alibaba Cloud](https://www.alibabacloud.com/blog/qwen-image-2-1-compact-efficient-and-unified-image-creation_603586) | [Release banner](https://qianwen-res.oss-accelerate.aliyuncs.com/Qwen-Image/image2.1/banner_en.png) |
| `qwen-30-blog.webp` | [Qwen Image 3.0 Blog](https://qwen.ai/blog?id=qwen-image-3.0), also [published by Alibaba Cloud](https://www.alibabacloud.com/blog/qwen-image-3-0-rich-content-authentic-details-deep-knowledge_603385) | [Release banner](https://yqintl.alicdn.com/a1f75ad93428d26aab1b1eecb1f328c26191a05b.png) |
| `qwen-20-blog.webp` | [Qwen Image 2.0 Blog](https://qwen.ai/blog?id=qwen-image-2.0), also [published by Alibaba Cloud](https://www.alibabacloud.com/blog/qwen-image-2-0-professional-infographics-exquisite-photorealism_602880) | [Release banner](https://yqintl.alicdn.com/2893b60c7304fe38b7082af8f9b89b1ac9d14447.png) |
| `qwen-bench-blog.webp` | [Qwen-Image-Bench Blog](https://www.alibabacloud.com/blog/qwen-image-bench-beyond-basic-generation-%E2%80%94-evaluating-t2i-models-in-complex-scenarios_603335) | [Blog share cover (og:image)](https://yqintl.alicdn.com/ac13008efe163afffa1115967d7b85ad91d16846.jpeg) |

Flash/Turbo uses an HTML brand cover because its official blog cover could
not be verified. The Qwen mark is from the
[official Qwen site](https://qwen.ai/home), downloaded from its
[brand asset](https://img.alicdn.com/imgextra/i4/O1CN01OXv3EM1FN8t9W4P79_!!6000000000474-2-tps-80-80.png)
and stored unchanged as `images/projects/qwen.png`.

## Automatic Refresh and Deployment

GitHub Actions builds and publishes the static site from `source` on each push
and daily at **09:17 Asia/Shanghai (01:17 UTC)**. Scheduled runs may be queued by
GitHub. The workflow can also be run from the Actions tab; enable `force_refresh`
to fetch immediately. Pages uses **GitHub Actions** as its publishing source.

The build reads the last deployed `data/metrics.json` first, merges it with the
checked-in fallback, then fetches sources independently:

- GitHub REST API: repository `stargazers_count`.
- Hugging Face public model API: last-month `downloads`, not lifetime totals.
- Public Google Scholar profile with citations, h-index, i10-index, and article
  counts. The request uses the [public profile](https://scholar.google.com/citations?user=u6TjscAAAAAJ&hl=en&pagesize=100)
  without the pagination parameter excluded by [Scholar's crawler rules](https://scholar.google.com/robots.txt).
  If the profile no longer fits on one page (up to 100 articles), the build
  retains the last complete snapshot and reports the issue.

Scholar articles use verified stable IDs; renamed works such as Qwen-Image-Flash
remain matched correctly. Newly configured articles without an ID can match one
unique exact normalized title. Ambiguous or missing matches show **Citations
unavailable**. As of 14 December 2026, 28 papers matched the profile.
Qwen-Image-2.1, Qwen-SVG and *The Blessing of Smooth Initialization for Video
Diffusion Models* still await a match. An empty
citation cell for a verified Scholar article is displayed as **0 citations**.
Homepage papers/reports remains the curated bibliography count, not a sum of
Scholar rows. Missing articles retain any earlier verified count with its own date.

If a source is rate-limited, returns a challenge page, times out, or produces
invalid/incomplete data, its last successful values and dates remain unchanged.
Other sources still update. The page notes retained figures, and the Actions
summary reports the failure. Google Scholar availability cannot be guaranteed;
no counts are fabricated or silently replaced with a different citation index.

### Recovering a missed Scholar update

The scheduled build skips Scholar if a successful snapshot already exists for
the current calendar day in Shanghai. GitHub and Hugging Face refresh independently.
The deployment checks the latest published data before replacing it. If that
check fails three times, the deployed site stays in place.

An optional local check runs with the same virtual environment described above
and an authenticated GitHub CLI with permission to start the Pages workflow.

```bash
.venv/bin/python scripts/sync_scholar.py
```

The helper checks the published timestamp first. If the update is missing,
it reads the public profile once, validates the profile and article IDs,
and sends only public counts, titles, identifiers and the observation time to
the workflow on `source`. GitHub verifies the data again, keeps the newest
snapshot, and publishes the static site. The helper checks the deployed counts.
No credentials or profile HTML are sent as workflow inputs. A local scheduler
requires the computer to be awake and online with access to GitHub and Scholar.
Use `--force` only to test the recovery path after an earlier successful check.

The generated artifact contains only the public static page, assets, and metric
snapshot. There are no daily source commits, no automated PR merges, and no
browser API polling. The workflow needs `contents: read` for the build and
`pages: write` / `id-token: write` for deployment. Source branch protection is
preserved. Public GitHub repositories can have scheduled workflows disabled
after 60 days without repository activity; re-enable the workflow in Actions if
GitHub pauses it.

To publish content changes, merge the PR into `source`; the workflow handles
refresh and deployment. The last deployed site remains available if a build or
deployment fails. Tests and an offline build also run on pull requests.

The live site is available at [https://klayand.github.io/](https://klayand.github.io/).
