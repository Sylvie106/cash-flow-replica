# Workshop Cash Flow · 分期收支示例

A small Python example that turns a JSON schedule into per-period cash flows and an Excel workbook. The sample uses a fictional workshop with two sessions.

这个示例把一场工作坊的场地费、材料费和门票收入分到各期，生成项目及分场次的现金流。可以用它学习如何把计算逻辑、输入配置和 Excel 导出分开。

## 运行

需要 Python 3.10 或更高版本。在仓库根目录执行以下命令。

```sh
python -m pip install -r requirements.txt
python src/main.py
python -m unittest discover -s tests -v
```

默认读取 [examples/workshop.json](examples/workshop.json)，结果写入 `out/workshop.xlsx`。重复运行会覆盖同名文件。用 `--config` 指定其他 JSON，或用 `--output` 指定另一个 .xlsx 路径。

## 核对示例结果

项目在第 0 期支付场地费 1,200。第 1、2 期各付材料费 150。门票收入共 1,800，按 1∶2 分到第 2、3 期。

| 期数 | 收入 | 支出 | 当期净额 | 累计净额 |
| ---: | ---: | ---: | ---: | ---: |
| 0 | 0 | 1,200 | −1,200 | −1,200 |
| 1 | 0 | 150 | −150 | −1,350 |
| 2 | 600 | 150 | 450 | −900 |
| 3 | 1,200 | 0 | 1,200 | 300 |

打开 **Cash Flow** 可核对上述数字。**Stage CF** 列出两个场次的分摊明细。上午场累计净额为 450，下午场为 −150，合计 300。

## 修改输入

- `totalPeriods` 是最后一期的编号。0 到 3 共四期，`startPeriod` 从 0 开始。
- 在 JSON 中，`amount` 正数代表支出，负数代表收入。报表中的净额按收入减支出计算。
- `distribution` 可取 `even`、`s_curve` 或非负权重数组。数组长度需等于 `duration`，程序将权重归一化。
- `stageAllocation` 可按场次 ID 配置权重。省略时各场次均分。示例用 `isGlobalCost` 标记共同材料费，默认按当期直接支出比例分摊。当期没有直接支出时，活跃场次均分。
- 程序打印每期内部收益率。求解使用牛顿法，可能存在多个根。未收敛或缺少正负两种现金流时显示 `n/a`。

本例用于演示分期、分摊和报表编程。可选的融资与税费计算仅作简化示例。请将自己的输入保存在本地，提交前检查暂存文件。

## License

[MIT](LICENSE)
