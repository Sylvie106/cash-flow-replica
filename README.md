# Workshop Cash Flow

A Python example that turns a fictional workshop budget into an Excel workbook. The workshop makes a surplus of 300, yet its balance falls to −1,350 before ticket receipts arrive. The two worksheets show when the shortfall occurs and how much each session contributes.

## Run the example

Use Python 3.10 or newer. Run these commands from the repository root.

```sh
python -m pip install -r requirements.txt
python src/main.py
python -m unittest discover -s tests -v
```

The default input is [examples/workshop.json](examples/workshop.json). The program writes `out/workshop.xlsx` and replaces any existing file at that path. Use `--config` for another JSON file and `--output` for a different workbook path.

## Check the numbers

The venue costs 1,200 up front. Materials cost 150 in each of the next two periods. Ticket payments arrive in the last two periods in a 1 to 2 ratio.

| Period | Receipts | Expenses | Net cash flow | Running balance |
| ---: | ---: | ---: | ---: | ---: |
| 0 | 0 | 1,200 | −1,200 | −1,200 |
| 1 | 0 | 150 | −150 | −1,350 |
| 2 | 600 | 150 | 450 | −900 |
| 3 | 1,200 | 0 | 1,200 | 300 |

Compare these values with the **Cash Flow** worksheet. In **Stage CF**, the morning session contributes 450 and the afternoon session contributes −150. Together they account for the full surplus of 300.

## Change the schedule

- `totalPeriods` is the last period index. A value of 3 includes periods 0 through 3.
- In the input, a positive `amount` records an expense and a negative value records a receipt. The report subtracts expenses from receipts.
- `distribution` accepts `even`, `s_curve` or a list of nonnegative weights. The list must have one weight per period of `duration` and a positive sum. The engine normalizes the weights.
- `stageAllocation` maps stage IDs to weights. Omitting it divides a direct item equally among stages.
- `isGlobalCost` marks shared items such as materials. The default allocation uses each active stage's share of direct expenses in the period. When there are no direct expenses, active stages share the cost equally.

The CLI reports an internal rate of return per period. The Newton solver can find different roots when cash flows change sign repeatedly. It returns `n/a` if convergence fails or the series lacks both signs.

This is a programming example. Financing and tax treatments are simplified. Keep personal input files and generated workbooks out of version control.

[MIT license](LICENSE)
