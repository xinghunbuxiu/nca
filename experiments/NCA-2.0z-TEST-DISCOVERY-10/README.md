# NCA-2.0z-TEST-DISCOVERY-10 — unittest 测试发现位置审计

## 背景

在复核 NCA-2.0z 多跳生命周期实验时，发现先前提交 `824810fde43d582a17b00bb7c2f7dc82770be058` 中新增的两个测试方法被放在：

```python
if __name__ == "__main__":
    unittest.main()

    def test_...:
        ...
```

它们不属于 `LifecycleCognitiveCycleTests` 测试类，也位于 `unittest.main()` 调用之后。正常的 `python -m unittest discover -s tests -v` 不会发现这两个方法。

## 失败/缺陷记录

- 先前提交的 Push CI #47096269017、PR CI #47096277225 显示成功，但不能作为这两个多跳场景已执行的证据。
- 这是测试组织/测试发现缺陷，不是推理实现缺陷，也不是推理能力通过的证据。
- 原提交与原始历史保留，不覆盖、不改写。

## 修正

- 修正提交：`c68951a969b1bf00903d41937419353b938d0fcd`。
- 将两个测试方法移回 `LifecycleCognitiveCycleTests` 类中，并将 `unittest.main()` 放回文件末尾。
- 远程文件复核确认两个测试定义位于 main guard 之前。
- 修正提交 Push CI #47099423946 与 PR CI #47099430868 均成功，同一 SHA，85/85 步完成。

## 结论边界

本记录只证明测试组织问题已修正且该提交完整 CI 通过。不能反向声称原始多跳测试曾在先前 CI 中执行。后续新增的多路径测试单独记录于 NCA-2.0z-MULTIPATH-11。
