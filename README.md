# Spatial disparities in simulated patrol detection

A reproducible generative-model audit across Baltimore and Chicago.

**Authors:** Pronob Kumar Barman (University of Maryland, Baltimore County) and Pronoy Kumar Barman (Jagannath University). Correspondence: pbarman1@umbc.edu.

## Read the paper

- [Revised manuscript](JDMDH_submission_manuscript.pdf), prepared for initial consideration by the Journal of Data Mining & Digital Humanities (JDMDH). This is not an accepted or published journal article.
- [Technical supplement](Additional_file_1_supplement.pdf).
- [Results and protocol](Additional_file_2_result_tables.zip).
- [Editable manuscript](JDMDH_submission_manuscript.tex) and [supplement source](Additional_file_1_supplement.tex); figure assets are in `figures/`.

The [earlier arXiv preprint](https://arxiv.org/abs/2603.18987) and [historical implementation](https://github.com/pronob29/predictive-policing-bias-gan) predate this reanalysis. Their numerical claims and code must not be assumed to match this revision.

## What this study measures

The analysis compares simulated detection of archived incident locations within Census-demographic areas. Geographic group labels describe tracts, not individual race. Results are conditional on recorded inputs and specified simulation assumptions; they do not measure actual racial disparities in police contact, latent crime or real-world causal effects.

The main experiment comprises 560 trajectories and 6,160 dependent monthly evaluations, with 20 paired seeds per condition. Simpler empirical and uniform-area policies provide benchmarks. The specified CTGAN geographic-balancing procedure yields no complete annual replacement trajectory; annual CTGAN mitigation effects are not claimed. Original raw extraction/filtering logs were unavailable, a provenance limitation documented in the manuscript.

## Download the replication materials

Download **all eight** numbered replication archives (Additional files 3–10) from the [versioned release downloads](https://github.com/pronob29/predictive-policing-spatial-audit-jdmdh/releases/tag/v1.0.0) and extract them into the same directory. The archives are release assets; code and manuscript files are browsable in the main repository. Each is a separate valid ZIP file below 20 MB and contributes to one shared `revision/` directory. These are not split pieces that should be concatenated.

```python
from pathlib import Path
from zipfile import ZipFile
for archive in sorted(Path('.').glob('Additional_file_*_replication_*.zip')):
    with ZipFile(archive) as z:
        z.extractall('.')
```

The extracted directory contains frozen incident inputs, official demographic extracts and geography, source hashes, saved experiment records and analysis code. `replication_volume_manifest.json` inventories every archived file. `Additional_file_2_result_tables.zip` also supplies the main machine-readable tables separately. The large tract-month count table is regenerated from saved run records; it is not an additional input.

## Reproduce saved results

Use Python 3.13 and `revision/requirements-lock.txt`. From the extracted `revision/` directory:

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-lock.txt
python code/test_simulation.py
python code/summarize.py --root .
python code/regression.py --root . --bootstrap 250
python code/validate_results.py .
```

The `code/` directory in this repository exposes the same scientific scripts for browsing; run the archived copies from the extracted `revision/` directory with the supplied inputs. To rerun simulations, copy `data/` and `protocol.json` to a fresh directory and use the scripts' `--root` option. Do not reuse cached run filenames after changing inputs, code or settings. Full reruns are computationally expensive; the saved outputs support independent count-based verification.

Compile the manuscript twice with pdfLaTeX from the repository root. No BibTeX pass is required. JDMDH reserves its published-article template for accepted papers; this PDF uses its initial-submission manuscript conventions.

## Declarations

This research received no external funding. The authors declare that they have no known competing financial interests or personal relationships that could have influenced the work reported in this paper. The study uses secondary public incident records and Census data, with no participant recruitment or intervention. No formal institutional ethics approval or exemption is asserted.

**AI assistance:** An AI language assistant (OpenAI Codex) was used for manuscript drafting, language editing and LaTeX formatting, and assisted with code auditing, implementation of revised analyses, and regeneration of results and figures. The research concept and original study are the authors' contributions; the authors retain responsibility for the research design, analysis, results and conclusions.

## Provenance and reuse

Official source URLs and hashes are retained in the archived source manifest. Third-party municipal and Census data remain subject to the terms of their respective providers. No new blanket license is imposed on these materials by this repository. See the source records before redistribution or reuse. The historical code is retained only as labeled audit evidence inside the replication archives.

## Submission status

This repository makes the revised materials publicly accessible. It does not constitute journal submission. JDMDH requires a manuscript identifier from a recognized publication repository such as arXiv, HAL or Zenodo. No journal acceptance or archival DOI is claimed.
