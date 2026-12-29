# EnergyBridge-Pref

**Can a model predict when a household will pay more to reduce demand during a grid request?**

For each of **200 synthetic households**, predict three choices between electricity schedules A and B using seven days of past decisions. EnergyPlus 25.2.0 simulates their effects on electricity use, cost and indoor temperature. GPT-6 Luna makes the reference choices in each household’s assigned role.

[Quick start](#quick-start) · [Evaluation](#evaluation) · [Data](#data) · [Human survey](survey/README.md) · [License](LICENSE.md)

## Quick start

Download this repository as a ZIP and extract it. From the directory containing `data/` and `evaluation/`, run the commands below with Python 3.13. The example runs locally without a model or API key.

To check the archive on Linux, run `sha256sum -c SHA256SUMS`. On macOS, use `shasum -a 256 -c SHA256SUMS`. The manifest covers the files inside the ZIP, independent of its name or top-level folder.

```sh
python -m pip install -r evaluation/requirements.txt
python evaluation/example.py
```

The example shows the first unseen household. Here are its last two choices and the first test question. Changes in electricity use and cost are **B minus A**.

| Day | Grid request | Use (kWh) | Daily cost | Peak °C (A → B) | Choice |
| --- | --- | ---: | ---: | ---: | :---: |
| 6 | 20:00–21:00 | −2.98 | +0.62 | 24.5 → 24.5 | B |
| 7 | 17:00–18:00 | +3.92 | −0.60 | 26.5 → 24.5 | B |
| **8** | **16:00–17:00** | **−1.88** | **+0.82** | **24.5 → 26.5** | **?** |

Electricity use and peak indoor temperature refer to the requested hour. Cost covers the full day in relative units.

On day 6, the household paid more to reduce demand. On day 8, B also shifts the wash from 10:10 to 14:10 and raises the peak indoor temperature by 2 °C. Would the household still choose B?

## Evaluation

```sh
python evaluation/example.py demo.parquet
python evaluation/score.py demo.parquet
```

The example always predicts A. Expect **302/600 (50.33%)** overall. To evaluate your model, replace `predict(history, target)` in [example.py](evaluation/example.py) or supply [your own predictions](evaluation/README.md). Use **0 for A** and **1 for B**.

| Split | Households | History · days 1–7 | Test · days 8–10 | Available for fitting |
| --- | ---: | ---: | ---: | --- |
| [Seen](data/EnergyBridge-Pref/seen/) | 120 | 840 | 360 | History only |
| [Unseen](data/EnergyBridge-Pref/unseen/) | 80 | 560 | 240 | None |
| **Total** | **200** | **1,400** | **600** | |

Use the same seven history days for each test question. Keep identifiers, profiles and [answers](answers/) out of the predictor. Report accuracy for each split and across all 600 questions.

## Data

- [EnergyBridge-Pref](data/EnergyBridge-Pref/) contains 200 households selected for recurring trade-offs between daily cost and electricity use during grid requests. Of the 600 test questions, 308 cover unusually low or high costs of reducing demand.
- [EnergyBridge-1000](data/EnergyBridge-1000/) contains 1,000 synthetic households across [eight countries](survey/README.md#household-sources), 125 per country. It includes all 2,000 benchmark comparisons with their original choices. **Do not train on the full pool.**
- [Human survey](survey/README.md) summarizes 200 role-play questionnaires on accepting changes to an existing schedule. Survey feedback guided annotation of the additional 800 households. The original benchmark labels are unchanged.

[Source acknowledgments](LICENSE.md#source-acknowledgments) · [Data license (CC BY-NC 4.0)](LICENSE.md) · [Code license (MIT)](evaluation/LICENSE-CODE.md)
