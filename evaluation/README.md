# Evaluation

Run these commands from the directory containing this file with Python 3.13.

```sh
python -m pip install -r requirements.txt
python energybridge.py
python example.py predictions.parquet
python score.py predictions.parquet
```

The data check covers 10,000 comparisons, including the 2,000 in EnergyBridge-Pref. The example predicts A throughout. Its expected counts are **177/360 seen**, **125/240 unseen** and **302/600 overall**. Use a new output path for each run.

## Connect a model

Replace `predict(history, target)` in [example.py](example.py). Each history entry contains `context`, `A`, `B` and the observed `choice`. The target has the same text fields with no choice. Return integer `0` for A or `1` for B.

To read a single case, run `python example.py` or use the loader directly.

```python
from energybridge import examples
from example import model_input

history, target = model_input(next(examples("unseen")))
print([day["choice"] for day in history])
print(target["context"], target["A"], target["B"], sep="\n\n")
```

Use `examples("seen")` and `examples("unseen")` for evaluation. The optional `examples("fit")` view uses days 1–4 to predict days 5–7 of seen households only.

## Score a prediction file

Supply a Parquet file with one row per test comparison. Row order is arbitrary.

| Column | Value |
| --- | --- |
| `conversation_id` | The target ID from `test.parquet`. Keep it outside the model input. |
| `prediction` | Integer 0 or 1 in the displayed A/B order. |

Missing predictions and invalid choices count as errors. Duplicate or unexpected IDs stop scoring. Use `--split seen` or `--split unseen` for a single split. The default evaluates all 600 questions.

For three runs, replace `prediction` with `seed_17`, `seed_29` and `seed_43`. Add `--reference reference.parquet` to compare matched predictions. For PRT, `python energybridge.py --export-prt prt-input` exports the history labels and unlabeled test inputs. The scorer also reads PRT prediction files in JSONL format.

## Shifting cost

[metrics.py](metrics.py) computes the extra daily cost per kWh avoided in the requested hour. Cost and use must move in opposite directions by at least 0.12 relative units and 0.20 kWh, respectively. The low and high tails are at or below 0.288 and at or above 4.32. The scorer reports these groups for unseen households. All questions count toward overall accuracy.

[MIT license](LICENSE-CODE.md)
