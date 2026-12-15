# EXP001 · Evaluator Calibration

Phase 1 / Task 019。指定九個原始 fixture ID 的 21 個小型合成測試臂，來源見 [OLLM 測例](../../../research_notes/code_analysis/P002_OLLM_METRIC_STRESS_TEST_PLAN.md) 與 [P003 測例](../../../research_notes/deep_review/P003_LLMS4OL_STRESS_TEST_PLAN.md)。詳細凍結資料見 [manifest.json](manifest.json)，實測見 [執行報告](../../../research_notes/experiments/EXP001_EVALUATOR_CALIBRATION_REPORT.md)。以工作區 PowerShell 的 `python`（CPython 3.9.0）及標準庫在 CPU 執行。

從工作區根目錄執行：

```powershell
python -B experiments/phase1/exp001_evaluator_calibration/tests/run.py --unit all
```

用 `--unit A`、`B` 或 `C` 限制單元。預設在 `results/` 下用 UTC 時戳開新目錄，`--run-id` 可合併不同單元；若目標單元已有結果需換 ID。每次執行先核所有凍結 fixture 的 SHA-256。結果內另存實際 Python、輸入 manifest hash、程式 hash、預期、觀察、指派、耗時及異常。任何非預期差異使程式失敗，原始輸出仍保存。

## 凍結與澄清

| 單元 | 凍結的輸入及預期 |
|---|---|
| A（11 臂） | 保留 U、空圖、單點、重複概念、相似錯父與反向圖。OL-S04 增加共享 head 配對臂，檢查邊指派滿分時的全域節點映射；OL-S06 增加負 cosine 臂，其他臂保留原本 cosine=.8 與精確 .436。矩陣預期在 `a_expected.json`，邊序為 JSON links 順序，父→子。無推論模型。 |
| B（2 臂） | DR02 的兩邊預測，以及只提交反向對稱邊。固定 `disjointWith` 對稱、`precedes` 有向。三種計分都存實際集合，由公開規格啟發的獨立比較。 |
| C（8 臂） | OL-E13 缺指標，OL-E14 保留同頁錯句、正確支持對照，並附加一個 offset 偏移臂。DR01 保留具證據的 gold 外候選、同一候選缺引用、未述候選，再加「獨立域校驗不成立」情境，原來源字句及 gold 不變。所有 span 為 Unicode 字元的半開區間 `[start,end)`。 |

C 的 `src/evidence.py` 只檢查文件、頁、座標及引用。Evidence verdict、domain verdict 與接受決策在離線測試套用凍結人工標註，其中 `ACCEPT_SOURCE_CLAIM` 只表示該情境可接納其為有來源的陳述。封閉 gold 命中不參與該決策。程式未自動判斷語意、數學或物理，gold 也未供正式建置或停止策略使用。

`PAPER_SPEC` 為指定論文算式，分母未定義時以 `null` 記錄；`SNAPSHOT_BEHAVIOR` 依靜態快照獨立重現含等號門檻、零值保護與例外；`PROJECT_VARIANT` 為專案的明示評分變體。預期缺陷符合斷言時標 `EXPECTED_LIMITATION`。Graph F1、SGConv、Motif、作者原函式執行與 P003 官方榜單留待核。OL-E04 本次只有規格澄清，另外 65 個原始 fixture 保留待執行。


## Release scope
Historical results and internal research notes referenced above are not distributed. Run the command above to generate fresh results.
