# Diversity Profile for Structured Data

This repository contains the code for the thesis "Quantification of Diversity in Structured Data".
To visualize and facilitate the understanding and interpretation of a selected collection and application of diversity measures in the diversity dimensions of **Coverage** and **Heterogeneity**, a prototypical user interface (UI) for the diversity profile has been developed. This repository contains the code for this UI.

[![Streamlit App](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://diversity-profile.streamlit.app)

### Installation

This tool is a streamlit app. To run it, you need to install streamlit and further dependencies for the calculation of the diversity dimensions **Coverage** and **Heterogeneity**.

The dependencies are pinned for **Python 3.10** (see `.python-version`). The setup script creates a virtual environment in `.venv` and installs everything into it — no conda required. It uses [uv](https://docs.astral.sh/uv/) if it is installed, and falls back to `venv` + `pip` otherwise:

```bash
./setup.sh
```

Add `--dev` to also install the dependencies for the notebooks in `notebooks/` and the scripts in `experiments/`:

```bash
./setup.sh --dev
```

#### Installing manually

If you prefer to manage the environment yourself, create a Python 3.10 environment and install `requirements.txt` into it with pip or uv. Everything in it is pure Python, so no compiler is involved:

```bash
pip install -r requirements.txt
```

`requirements-dev.txt` additionally pulls in `bounter`, which is compiled — see below.

#### About the bounter dependency

Frequency profiling used to count patterns with a CountMinSketch from `bounter`, a C extension. `bounter` was last released in 2022, ships an sdist only, and its C sources predate compilers that treat `-Wincompatible-pointer-types` and `-Wint-conversion` as errors rather than warnings — gcc 14 and later, clang 16 and later. A source build therefore fails on any current toolchain, including the one Streamlit Community Cloud builds on.

The app now counts exactly instead, in pure Python (`calculate_rowbased_exact`), so it has no compiled dependency at all. The trade-off is memory: the sketch was a fixed-size approximation, while exact counting holds one entry per observed pattern, so memory grows with the number of distinct patterns rather than staying constant.

`bounter` remains a `--dev` dependency because `experiments/test_cms_error.py` benchmarks the sketch's error against the exact counts. On Linux it installs from a prebuilt `manylinux2014` wheel under this repository's [releases](https://github.com/shubhaguha/diversity-profile/releases), built by `.github/workflows/build-bounter-wheels.yml`; elsewhere `setup.sh` builds it from source with the flags above.

### Deploying to Streamlit Community Cloud

Community Cloud installs with `uv`, which reads `.python-version` from the repository. The Python version is otherwise set in **Advanced settings** when the app is first deployed, and changing it afterwards requires deleting and redeploying the app.

### Usage

To run the app, simply execute the following command:

```bash
source .venv/bin/activate
streamlit run diversity_profile.py
```

The app will open in your browser. The main code is located in `diversity_profile.py`. The code for the visualization of the diversity dimensions is located in `src/st_output.py`.
Further calculation on the coverage calculation is imported from the `src/coverage.py` file.
The frequency profiling is done in `src/frequency_profiling.py`.

The app currently includes a selection of pre-defined datasets which are stored in the `data` folder. You can add your own datasets by adding them to the `data` folder and adding them to the `datasets` list in `st_output.py`.
The datasets 'ACSIncome' and 'UKRoadSafety' that are mentioned in the thesis can be reproduced by running the `0_create_datasets_pipeline.ipynb` script in the `notebooks` folder.

### Tests

The tests in `tests/` cover the frequency profiling, the coverage calculation and the heterogeneity measures against the small `data/toy_example.csv` dataset. They need the `--dev` dependencies:

```bash
.venv/bin/python -m pytest
```

They run on every push and pull request via GitHub Actions (`.github/workflows/tests.yml`), which also checks that the app starts.

Note that the `test_*.py` files in `experiments/` are *not* tests — they are the benchmark scripts used for the thesis and expect datasets that are not part of this repository. `pytest.ini` excludes them from collection.
