# EXP002 · Information Preservation

Task 020。凍結抽取輸出後，分測聚合、正規化與撤回、匯出及表示 round-trip。本目錄為可重跑的獨立實驗，來源文字均為既有 Stress Test Plans 定義的合成文字。原筆記只規定部分日期、名稱與頁段格式，本實驗把尚未指定的值具體化。來源 quote、位置、版本和人工語意須在知識驗收中分開。資料目錄包含輸入、候選／固定回覆、離線 oracle 及手算預期。

## 原始規格與轉寫

- OL-T03 用實際根字串 `Main topic classifications` 展開 R，保留 `a → b`。輸入一筆有兩行、後加同 ID 一筆。OL-T04 保留 8／2、99／1 與門檻。α 的 paper 分位採常用線性插值，β＝1−p，結果與該口徑綁定。OL-E09 保留原句、去負號負例，具體化一維對照 k=2、∇T=3。 [P002 原規格](../../../research_notes/code_analysis/P002_OLLM_METRIC_STRESS_TEST_PLAN.md) · [聚合行為](../../../research_notes/code_analysis/P002_OLLM_AGGREGATION.md)
- ED-S04 明填兩個「依賴」原詞的詞義和固定選擇，字面分支跳過排名與回覆。ED-L02 保留 A v1 同一個 span，複製的是輸入紀錄。ED-L05 用原始 EDC 規格，文件 A 的 v1→v2 改模式 B 8→9 MPa，文件 B 的 v1 保模式 A 12 MPa。P010 引用省略文件 ID，P011 引用另加 8.5 MPa 的告警推導，均保留在原筆記。EXP002 以告警索引作第二個衍生項測遞移失效，未添加 fixture ID。ED-E07 直接保留兩分句及同一 span。 [P009 原規格](../../../research_notes/code_analysis/P009_EDC_STRESS_TEST_PLAN.md) · [P010 引用](../../../research_notes/code_analysis/P010_AUTOSCHEMAKG_STRESS_TEST_PLAN.md) · [P011 引用](../../../research_notes/deep_review/P011_REASONING_STRESS_TEST_PLAN.md)
- AS01 的日期是合成測例的兩個未指定日期，A 與 B 共用原句，日期存在 metadata；C 重述 A。時間／因果是凍結的角色化引用，允許兩種定位使用同一原文字句。固定 concept CSV 只提供一個節點橋。AS02 按原規格 3 個 span、式(2)、兩前提及低溫例外，單位／量綱為由定義導出之標註，原文沒有單位。 [P010 原規格](../../../research_notes/code_analysis/P010_AUTOSCHEMAKG_STRESS_TEST_PLAN.md)
- C 的原樣臂保留來源 CSV 的欄位和可觀測分支。專案臂使用同一 JSONL 的凍結 identity、角色、版本與定位 metadata，差異衡量表示是否保留已給欄位。D 四臂共用完全相同的文字條款與結構化輸入。兩種欄位化方法欄位較多，資源與下游效益待驗。 [P010 匯出查證](../../../research_notes/code_analysis/P010_AUTOSCHEMAKG_AGGREGATION_AND_ABLATION.md)

## 執行

在 workspace 根目錄執行下列命令。需 Python 3.9 或更新版本，使用標準庫與 CPU。

```powershell
python -B experiments/phase1/exp002_information_preservation/tests/run.py --unit all
```

指定 `--unit A` 等可獨立執行，`--run-id` 可將不同單元放在同一 run。預設以 UTC 時間建立新目錄，相同 run 的同一單元拒絕覆蓋。A–C 正式結果及 D 首跑在 `results/task020/`，D 的最終結果在 `results/task020-d-verified/`，第一次重跑也保存。程式驗證 fixture SHA-256，記錄 run 時各程式與分層檔案的 hash。C 寫出每臂實際 JSONL、CSV、GraphML，並保留 GraphML 標準庫讀回資料。CSV／GraphML 欄位外層與 XML 鍵使用本實驗序列化，位元組與作者輸出未比對。D 的 JSON wire 內嵌於結果。


## Release scope
Historical results and internal research notes referenced above are not distributed. Run the command above to generate fresh results.
