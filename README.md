# Spatial disparities in simulated patrol detection

A reproducible generative-model audit across Baltimore and Chicago.

Authors: Pronob Kumar Barman (University of Maryland, Baltimore County) and Pronoy Kumar Barman (Jagannath University)

Correspondence: pbarman1@umbc.edu

## Read the paper

- [Manuscript (PDF)](manuscript.pdf)
- [Technical supplement (PDF)](Additional_file_1_supplement.pdf)
- [Result tables and protocol (ZIP)](Additional_file_2_result_tables.zip)
- LaTeX sources: [manuscript](manuscript.tex) and [supplement](Additional_file_1_supplement.tex), with figures in `figures/`

The manuscript has not been peer reviewed or published in a journal.

Versions 1 and 2 of the [arXiv preprint](https://arxiv.org/abs/2603.18987v2) and the [original code repository](https://github.com/pronob29/predictive-policing-bias-gan) came before this reanalysis. Their numbers and code do not match the results here.

## What the study measures

We simulate patrol placement in two cities and ask how often archived incident locations are detected in different groups of census tracts. The group labels describe tracts and do not identify the race of any person. The results depend on the recorded incidents and on the simulation settings. They do not measure racial disparities in real police contact, crime that was never recorded, or the causal effect of any policing policy.

The main experiment has 560 trajectories and 6,160 monthly evaluations, with 20 paired seeds per condition. Months within a trajectory are not independent. Two simpler rules, resampling of past locations and uniform placement over the city, serve as benchmarks.

We also tested CTGAN for geographic balancing. It did not produce a complete annual trajectory for any seed, so we make no claim about its annual effect on disparities. The original extraction and filtering logs for the incident data were not available, and the manuscript discusses this limitation.

## Download the replication files

Download all eight replication archives (Additional files 3 to 10) from the [v1.0.0 release](https://github.com/pronob29/predictive-policing-spatial-audit/releases/tag/v1.0.0). Each one is a complete ZIP file under 20 MB, so do not join them together. Extract them all into the same folder, where they will fill a shared `revision/` directory:

```python
from pathlib import Path
from zipfile import ZipFile

for archive in sorted(Path('.').glob('Additional_file_*_replication_*.zip')):
    with ZipFile(archive) as z:
        z.extractall('.')
```

The `revision/` directory holds the incident inputs, census extracts, tract boundaries, source hashes, saved runs and analysis code. Every archived file is listed in `replication_volume_manifest.json`. The large tract-month table is not included because the code rebuilds it from the saved runs.

## Reproduce the saved results

Use Python 3.13. From inside `revision/`, run:

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-lock.txt
python code/test_simulation.py
python code/summarize.py --root .
python code/regression.py --root . --bootstrap 250
python code/validate_results.py .
```

The `code/` folder in this repository is for browsing. Run the copies inside `revision/`, which sit next to the data they need.

To rerun the simulations, copy `data/` and `protocol.json` to a new folder and pass that folder to the scripts with `--root`. Start from an empty folder whenever you change the inputs, code or settings, because the scripts reuse saved runs that have the same file name. A full rerun takes a lot of computing time. The saved outputs are enough to check the reported counts.

To build the manuscript, run pdfLaTeX twice on `manuscript.tex` from the repository root. BibTeX is not needed.

## Declarations

This research received no external funding. The authors declare no known competing financial interests or personal relationships that could have influenced this work. The study uses public incident records and Census data, and it involved no participant recruitment or intervention. We do not claim formal ethics approval or exemption from an institution.

OpenAI Codex was used for drafting, language editing and LaTeX formatting of the manuscript. It also assisted with code auditing, implementing the revised analyses, and regenerating results and figures. The research concept and original study are the authors' contributions, and the authors are responsible for the design, analysis, results and conclusions.

## Data sources and reuse

Source URLs and file hashes are recorded in the source manifest inside the replication archives. The municipal and Census data remain under the terms of their providers, and this repository adds no new license. Please check the source records before reusing or redistributing the data. The original code is kept in the archives only as a record of the earlier analysis.
