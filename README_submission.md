# JDMDH submission files

## Main documents

- `JDMDH_submission_manuscript.pdf`: final manuscript for initial JDMDH consideration, with 28 numbered references, the author-supplied contribution roles, no-funding and competing-interest statements, a factual public-data ethics statement, preprint/repository disclosure and an accurate AI-assistance disclosure.
- `Additional_file_1_supplement.pdf`: companion technical supplement.
- `Additional_file_2_result_tables.zip`: machine-readable result tables, protocol and validation records.
- `Additional_file_3_replication_01.zip` through `Additional_file_10_replication_08.zip`: eight ZIP volumes containing the frozen scientific inputs, code, saved experiments and source records. Each is below 20 MB. Extract all eight to the same destination; each contributes files under a shared `revision/` folder. The redundant large tract-month gzip is regenerated from the saved run records using `code/summarize.py`.
- `figures/`: separate vector-PDF diagrams and 300 dpi PNG figures. The article uses Figures 1–4; the supplement uses Figure S1. Figure S2 is an optional legacy-audit illustration.
- `.tex` files: editable LaTeX sources. Compile twice with pdfLaTeX from this folder; the figures are external files in `figures/`. No BibTeX pass is required.

The scientific result tables are unchanged from the validated reanalysis. Changes in this submission version concern declarations, literature coverage, citation accuracy, formatting and packaging. Source-data provenance limitations and the unsuccessful annual CTGAN condition remain disclosed; no institutional ethics approval or exemption is invented.

## Reference coverage

The previous author-review draft contained 12 references, not nine. The final version has **28 references**, retaining **23 of the 24 preprint references** with corrected metadata and descriptions. The preprint's political-knowledge publication is excluded because it cannot support the crime-reporting probability. It is replaced with the Bureau of Justice Statistics victimization report. Additional references identify the earlier preprint, historical code repository and geographic inputs. `reference_audit.json` gives the full mapping and citation order.

## Format

The initial-submission PDF uses a single-column A4 article layout, double-spaced manuscript text, numbered pages and references in first-citation order. Tables, legends, figures and declarations are supplied explicitly. The final published-article template is not applied because JDMDH reserves it for accepted articles.

Current instructions checked on 22 October 2026:
- https://jdmdh.episciences.org/page/submissions/lang/en
- https://jdmdh.episciences.org/public/author_guidelines.pdf

## Reproduce the analysis

After extracting all replication volumes, create a Python 3.13 environment using `revision/requirements-lock.txt`. From the `revision/` folder, the existing saved results can be checked and summarized with:

```sh
python code/test_simulation.py
python code/summarize.py --root .
python code/regression.py --root . --bootstrap 250
python code/validate_results.py .
```

To rerun simulations rather than summarize saved experiments, copy `data/` and `protocol.json` into a **fresh** output folder and pass that folder to `code/simulation.py`, `code/sensitivity.py` and `code/mitigation.py` using `--root`. Existing cached run filenames should only be reused with identical code, inputs and settings. Old article-building scripts are excluded; the final editable manuscript is the `.tex` file supplied alongside this README.

## Upload sequence

Deposit the revised manuscript and supporting files on a repository recognized by JDMDH (arXiv, HAL or Zenodo), then provide that repository identifier in JDMDH's submission system. The existing arXiv version and historical GitHub repository are unchanged. The revised materials are published separately at https://github.com/pronob29/predictive-policing-spatial-audit-jdmdh. Replication ZIP volumes are available from its v1.0.0 release downloads. The outer `JDMDH_submission_bundle.zip` is a download convenience; extract it and use its individually numbered additional files, rather than treating the entire outer bundle as one under-20-MB attachment.

The revised materials are published on GitHub. The manuscript has not been uploaded to arXiv, HAL or Zenodo or submitted to JDMDH.
