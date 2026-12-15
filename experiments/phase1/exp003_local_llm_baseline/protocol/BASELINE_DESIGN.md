# EXP003B · 本地 LLM 單輪基準設計

**PROPOSAL_ONLY。** 目前未開始 B0、B1。EXP003B 優先載入候選為 Qwen/Qwen3-4B-Instruct-2507 BF16，需在個人環境先確認指定 revision 可離線載入、tokenizer／chat template、GPU 記憶體與資源量測。有效 context capacity、GPU 記憶體峰值及 structured output 仍 UNVERIFIED。模型選擇與設定在看 evaluation 輸出前凍結。 [Runtime 盤點](RUNTIME_INVENTORY.md)

| 基準臂 | 唯一控制變因 |
|---|---|
| B0 Single-pass Natural-language Claim Extraction | 逐條自然語言、附原始 span ID。允許在同一條主張中寫明方向、限定語、公式、單位與句內引證。 |
| B1 Single-pass Structured Claim Extraction | 同一知識任務輸出 JSON records，含主張文字及適用具名欄位。缺項留空的語意須明示。原輸出 JSON 解析及結構驗證單獨記錄。 |

1. 使用同一模型與 revision、權重 dtype、量化、chat template、runtime 版本、硬體、原始證據序列、指標、切分與知識抽取目標。共用相同核心指令，只有輸出格式說明不同。兩組皆用一般解碼，若後續需要 JSON constrained decoding，另設消融。
2. 初始建議 `do_sample=false`、同一 seed（若 runtime 支援）、單 bundle 一次生成、同一有效 context cap 8,192 tokens、初始 output cap 2,048 tokens。這些是待 Development／load preflight 確認的設計值。計算 chat template 包裝後的實際 token。超過上限的 bundle 在凍結前用同一證據範圍政策調整，若聯合證據無法保留就撤出該束。正式執行遇截斷或錯誤，保留原樣與原因，納入適用分母。
3. 同一 bundle 給 B0/B1 一次生成，各自存原始輸入／輸出。無驗證／修正迴圈、額外檢索、自我修訂、重試改善或 ontology 建置。B1 原始 JSON 語法失敗仍登錄；可由輸出字面可靠讀得的內容繼續進共同 projection，並照錄失敗及剩餘不可讀比例。任何修復後視圖屬另行診斷。
4. 同一離線 [Claim-level 評分規格](EVALUATION.md) 以文意和可追溯來源核對兩組。另報輸出形式、原生欄位正確率、作用域／公式／角色、JSON 有效及定位可讀率。報模型冷載入／生成壁鐘、每束輸入／輸出 token、呼叫數、停止原因、錯誤、RAM/VRAM 峰值與測量方式、實耗硬體、模型版本、提示與資料 hash。比較重心是離線可達品質；預算差異及效率另欄揭露。
5. 先使用忠實轉錄輸入，隔離 PDF parsing error。實際 parser 產出對照需另凍結輸入再評。晚於 gold 凍結才開啟 evaluation 臂，執行完成不以其分數調 prompt 或選模型。
