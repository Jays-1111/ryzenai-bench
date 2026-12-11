# 标准性能数据导出

自动化测试平台现在提供标准 Schema v1 导出，既可给人工维护 CSV 使用，也可给 `llm_performance_dashboard` 自动生成 `data.js`。

## Dashboard 导出

启动实时测试看板后，在“性能结果”区域点击：

- `导出 Summary CSV`：生成最新可用汇总结果。
- `导出 Raw CSV`：生成全部原始 attempt 历史。
- `导出 Customer JSON`：生成客户报告候选数据。

也可以直接调用 API：

```text
GET /api/export?record_type=summary&format=csv
GET /api/export?record_type=raw_attempt&format=csv
GET /api/export?record_type=customer_report&format=json
```

导出文件固定写入：

```text
outputs/real/exports/performance_standard_v1_summary.csv
outputs/real/exports/performance_standard_v1_raw.csv
outputs/real/exports/performance_standard_v1_customer.json
```

字段定义见 `docs/PERFORMANCE_DATA_SCHEMA.md`，手工录入模板见 `samples/performance_standard_v1_template.csv`。

## 接入性能展示看板

把标准 CSV/JSON 转换为旧看板使用的 `data.js`：

```powershell
python .\llm_performance_dashboard\convert_standard_data_to_js.py `
  --input .\outputs\real\exports\performance_standard_v1_summary.csv `
  --output .\llm_performance_dashboard\data.js
```

手工 CSV 和自动化 CSV 可以一起输入：

```powershell
python .\llm_performance_dashboard\convert_standard_data_to_js.py `
  --input .\samples\performance_standard_v1_template.csv .\outputs\real\exports\performance_standard_v1_summary.csv `
  --output .\llm_performance_dashboard\data.js
```

转换脚本默认只保留 `status=pass` 的记录。需要调试失败记录时使用 `--include-failed`。

## 数据分层建议

- `raw_attempt`：全部测试历史，适合调试、追踪失败原因和做回归分析。
- `summary`：最新通过结果，适合内部看板默认展示。
- `customer_report`：客户候选结果。当前没有人工发布 UI，因此 `published=false`，后续可增加审核和发布流程。
