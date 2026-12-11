# 《喚光 Light Awakens》｜第五階段 E：移除遊戲暫停功能報告

- 日期：2026-12-10
- 引擎：UE 5.8.4（Paper2D + Blueprint，沒有新增 C++，遊戲執行時不依賴 Python）
- 備份：
  - 修改前：`Backups/Stage5E_pre_2026-12-10`（專案 + 完整 Deliverables）
  - 完成後：`Backups/Stage5E_complete_2026-12-10`
- 執行順序：本階段在第六階段 A2（v1.0.1 打包）之後執行。**已打包的 v1.0.1 仍有 Esc 暫停，需要重新打包。** 依指示，本階段先停在這裡，等待確認後再打包。

## 1. 實際修改的 Blueprint 與輸入資產

修改前先讀取了 BP_LA_PlayerController 所有圖表的實際結構，再做最小幅度的修改。沒有重建 PlayerController，也沒有刪除任何資產。

| 資產 | 修改內容 | 編譯與存檔 |
|---|---|---|
| `Input/IMC_LA_Default` | 移除 `Escape → IA_LA_Pause` 這一條對應。其餘 9 條（A/D/←/→、Space/W/↑、E、R）不變 | 已存檔 |
| `Blueprints/BP_LA_PlayerController` | 見下方說明 | UP_TO_DATE，已存檔 |
| `UI/WBP_LA_Instructions` | 只改文字，見第 3 節 | UP_TO_DATE，已存檔 |
| `UI/WBP_LA_HUD` | 只改 HelpLabel 文字，見第 3 節 | UP_TO_DATE，已存檔 |

**BP_LA_PlayerController 的修改**（`_Pipeline/la_5e_apply.py`；預設只預覽，套用前先比對預覽結果，紀錄在 `_Reports/apply5e_dry.json`、`apply5e_apply.json`）：

- EventGraph：
  - 刪除 `EnhancedInputAction IA_LA_Pause` 事件，以及它呼叫的 `LA_TogglePause` 節點。
  - BeginPlay：從執行鏈中移除 `CreateWidget(WBP_LA_Pause)` 與 `Set PauseWidget`，前後節點直接相連。
  - BeginPlay 其他步驟都保留：生成 AudioManager、`SetGamePaused(false)`、Game Only 輸入、隱藏游標、建立說明與 HUD、加入輸入對應。
- `LA_TogglePause`、`LA_Pause`：函式保留，內容清空，成為不做任何事的函式。
- `LA_Resume`、`LA_ShowResult`：各移除一個 `RemoveFromParent(PauseWidget)`。暫停選單不再建立，這一步若保留，會對空物件呼叫函式。
  - **結算流程其他步驟完全不變**：設定 bResultShown、關閉說明視窗、`SetGamePaused(false)`、隱藏 HUD、建立結算畫面、切換為 Game and UI 輸入、顯示游標。
  - 依指示，沒有一次刪除所有 `Set Game Paused` 節點。BeginPlay、LA_ShowResult、LA_Resume、LA_RestartLevel、LA_GoMainMenu、LA_PlayFromStart 裡的 `SetGamePaused(false)` 都保留。
- 沒有修改：
  - `BP_LA_AudioManager` 的 `LA_UpdatePause`：只依 `IsGamePaused` 同步音樂，屬於通用機制，維持原樣。
  - `WBP_LA_Pause` 的按鈕邏輯。
  - `IA_LA_Pause` 資產。
  - 這些都保留但不再使用，避免其他引用失效。
- 逐檔比對 `Stage5E_pre` 備份：只有上述 4 個 .uasset 不同。`Config/` 與 `LightAwakens.uproject` 都相同。
- 22 個 Blueprint 全部是 UP_TO_DATE，沒有未存檔內容（`_Reports/status5e_final.json`）。

## 2. 修改前後對照

| 項目 | 修改前 | 修改後 |
|---|---|---|
| 遊戲中按 Esc | 暫停遊戲，顯示暫停選單，顯示游標，音樂暫停，倒數停止 | 沒有任何反應。遊戲、倒數、移動平台、角色動畫、視差背景、背景音樂都持續 |
| 暫停選單 WBP_LA_Pause | 每關 BeginPlay 建立一個，按 Esc 時顯示 | 不建立、不顯示（資產保留） |
| 繼續遊戲 | 再按 Esc 或按「繼續遊戲」 | 不需要 |
| 遊戲中返回主選單 | 從暫停選單 | 從結算畫面的「返回主選單」（依指示不新增遊戲中的按鈕） |
| 重新挑戰 | R、暫停選單、結算畫面 | R、結算畫面 |
| 結算畫面 | 停止玩家操作，顯示游標與按鈕 | 相同（未修改） |
| 背景音樂 | 暫停時暫停 | 遊戲中不會暫停；淡入淡出、循環、15 秒警告、勝敗音效不變 |

## 3. 操作說明與提示文字

在 `WBP_LA_Instructions`，原本的 5 列按鍵維持 5 列，所以版面、間距、配色、字級都沒有變，也沒有多出空白。

| 列 | 修改前 | 修改後 |
|---|---|---|
| 1 | A / D 或 ← →｜左右移動 | 不變 |
| 2 | Space / W / ↑｜跳躍 | 不變 |
| 3 | E｜點亮路燈 | 不變 |
| 4 | R｜重新開始本關 | R｜**重新挑戰本關** |
| 5 | Esc｜暫停遊戲 | **滑鼠左鍵｜操作遊戲介面** |

- **第 4 列的用字**：我先照指定文字改成「重新挑戰目前關卡」。PIE 截圖顯示這 8 個字超出左欄，壓到中間的分隔線。所以改為「重新挑戰本關」：
  - 與原本的「重新開始本關」一樣是 6 個字。
  - 與結算畫面的「重新挑戰」按鈕用語一致。
  - 意思和「重新挑戰目前關卡」相同。
  - 如果你一定要完整的「重新挑戰目前關卡」，需要加寬按鍵欄或縮小字級，請告訴我。
- **HUD 下方的按鍵提示**（`WBP_LA_HUD.HelpLabel`）：
  - 修改前：「A/D 移動　Space 跳躍　E 點燈　R 重新開始　Esc 暫停」
  - 修改後：「A/D 移動　Space 跳躍　E 點燈　R 重新挑戰」
  - 字型、位置、顏色都不變。
  - 這段文字是看 PIE 截圖時發現的。第五階段 D 的文字掃描腳本會跳過含全形空白的字串，所以先前沒有找到它。已修正為 `_Pipeline/la_5e_strscan.py`，重新掃描全部資產。
- **最終文字掃描**（`_Reports/strscan5e_after.json`）：
  - 「Esc」「暫停」「繼續遊戲」只出現在不再建立的 `WBP_LA_Pause` 資產裡。
  - 另外有兩個內部變數的顯示名稱「Music Paused」「Pause Widget」，玩家看不到。
- 遊戲名稱、標語「用光明點亮黑暗」、沉睡森林、永夜之村、重生點，都沒有修改。

## 4. 測試結果（PIE，1280×720；Esc 透過真實的 Enhanced Input 路徑送入）

> 在 PIE 中直接按實體 Esc 鍵會結束 PIE（這是編輯器的快捷鍵），所以 Esc 用兩種方式驗證：
> 1. **靜態檢查**：IMC 中沒有任何 Escape 對應；執行中的輸入子系統也查不到任何按鍵對應到 IA_LA_Pause。
> 2. **動態檢查**：直接送出 IA_LA_Pause。這是 Esc 唯一曾觸發的動作，用來確認即使被觸發也不會造成任何影響。

### 新增的 Esc 測試（`la_5e_esctest.py`，取代舊的「Esc 可暫停」測試）

每次測試約 4～8 秒遊戲時間。期間持續往右移動，跳一次，並送出 21 次 Esc（12 次間隔送出，加上 8 個畫面內連續送出）。每個畫面都做檢查。

| 檢查 | 第一關 沉睡森林 | 第二關 永夜之村 |
|---|---|---|
| E0a IMC 沒有 Escape 對應／E0b 執行中查不到 IA_LA_Pause 的按鍵 | PASS／PASS | PASS／PASS |
| E1 任何一個畫面都沒有暫停 | PASS（227 個畫面，21 次 Esc） | PASS（227 個畫面，21 次 Esc） |
| E2 沒有建立或顯示 WBP_LA_Pause | PASS（0 個） | PASS（0 個） |
| E3 游標沒有顯示／E4 bPaused 維持 false／E5 輸入沒有被封鎖 | PASS | PASS |
| E6 遊戲時間正常前進 | PASS（4.54 秒） | PASS（7.12 秒） |
| E7 按 Esc 時角色可以移動 | PASS（x −400 → 874） | PASS（x −400 → 374，前方是牆） |
| E8 跳躍高度 | PASS（最高 z = 298.2，與第五階段 D 的 298.1 相同） | PASS（298.2） |
| E9 角色動畫持續播放 | PASS（Idle／Jump） | PASS（Idle／Run／Jump，227 個畫面中播放位置都持續前進） |
| E10 倒數持續 | 第一關沒有限時 | **PASS：倒數減少 7.117 秒，等於經過的遊戲時間 7.117 秒** |
| E11 移動平台持續移動 | 第一關沒有移動平台 | PASS（x 1146.9 → 1404.6） |
| E12 視差背景跟著鏡頭移動 | PASS | PASS |
| E13 背景音樂持續播放（PLAYING，bMusicPaused = false） | PASS | PASS |
| 合計 | **14/14**（另有 1 項不適用） | **15/15** |

結果檔：`_Reports/esc5e_forest.json`、`esc5e_village.json`

> 測試腳本本身修正過兩次（遊戲沒有修改）：
> - E2 原本把類別預設物件（CDO）也算成一個實例，改為排除 CDO。
> - E9 原本只在 5 個時間點看動畫。第二關角色當時剛好被牆擋住，看到的都是 Idle。改為每個畫面都記錄。

### 結算畫面與整段遊玩中的 Esc（`la_5e_escspam.py`、`la_5e_esclight.py`）

| 情境 | 結果 |
|---|---|
| 第二關閒置到超時，整段每秒送 1 次 Esc | 共 70 次，其中 15 次在失敗畫面出現之後。都沒有暫停，沒有暫停選單，游標沒有改變，結算畫面沒有被關閉，倒數沒有停止。倒數自然走到 0，顯示失敗結算 |
| 通關畫面出現後，每 0.5 秒送 1 次，共 6 秒 | 11 次都在通關畫面期間。結算畫面維持，游標維持顯示，沒有暫停 |
| 真實輸入機器人通關，同時每 0.25 秒送 1 次輕量的 Esc | 92 次 Esc，696 個畫面中暫停 0 次。**通關時剩 46.04 秒**（第五階段 D 為 46.06 秒） |

> **需要說明的一次失敗**：第一次「機器人通關 + Esc」是和重量級的 `la_5e_escspam.py` 一起執行。這個腳本每次送 Esc 都會掃描所有介面物件，造成畫面卡頓。依位置反應的機器人因此在第二關第一盞路燈前衝過頭（x = 657），按 E 沒有點亮，最後超時。
> - 同一關改為單獨執行機器人：正常通關（剩 42.09 秒）。
> - 改用不做掃描的輕量 Esc 腳本，同時執行機器人：同樣正常通關。
> - 所以判斷這次失敗是測試工具造成的卡頓，與遊戲無關。這次失敗留在紀錄中，沒有隱藏。

### 既有回歸測試（第五階段 D 腳本的 5E 副本，只改輸出檔名；這些腳本原本就沒有暫停相關測試）

| 測試 | 結果 |
|---|---|
| 第一關完整任務 `la_5e_stage2_test.py` | **36/36**（不重複計算）。包含死亡後回到重生點、「已啟用重生點」等文字 |
| 第一關 → 第二關轉場 `la_5e_transition.py` | **9/9**（3.30 秒自動載入；HUD 顯示「永夜之村」、60 秒） |
| 第二關邏輯 `la_5e_village_test.py` | **25/25** |
| 主選單 ↔ 遊戲循環 ×3 `la_5e_cycle.py`（舊版經由暫停選單返回，已改寫） | 10 次進入關卡：每種介面最多 1 個，WBP_LA_Pause 一直是 0，0 殘留，進入時都沒有暫停。主選單有游標，遊戲中沒有游標。6 次 Esc 檢查都沒有暫停 |
| R 鍵重新挑戰 | 第一關：遊戲時間 22.9 → 重新開始，角色回到起點 (−400, 94)。第二關：倒數回到 60 秒，3 個火種 |
| 失敗結算「重新挑戰」 | 重新載入永夜之村：57.8 秒並持續倒數，3 個火種，0 盞路燈，沒有游標，沒有暫停 |
| 通關結算「再次遊玩」 | 回到沉睡森林，全部歸零 |
| 通關結算「返回主選單」 | 回到 L_MainMenu，主選單介面 1 個，有游標 |
| 主選單「操作說明」「返回」「開始遊戲」「離開遊戲 → 取消」 | 正常。確認框會顯示，按取消後關閉 |
| 音訊監看（17,804 個畫面） | 同時可聽見的 BGM 最多 1 個；Menu／Forest／Village 三首都有播放；**Warning 3 次，都在剩 14.98～15.00 秒時**；Failure 3 次，Victory 2 次；全部 10 種音效都有觸發；整段沒有任何暫停的畫面 |
| 音量設定 `la_5e_check.py` | 與第五階段 D 完全相同（**Jump 0.25**，BGM 0.30）；打包設定也相同 |

### 指定的 20 項測試

| # | 項目 | 結果 |
|---|---|---|
| 1 | 主選單正常顯示 | PASS（Stage5E_MainMenu.png） |
| 2 | 操作說明不再出現 Esc 暫停 | PASS（Stage5E_Instructions.png；文字掃描） |
| 3 | 第一關按 Esc 不會暫停 | PASS（esc5e_forest E1–E4） |
| 4 | 第二關按 Esc 不會暫停 | PASS（esc5e_village E1–E4） |
| 5 | 連續按 Esc 多次不會異常 | PASS（8 個畫面內連按 8 次；整段遊玩 92 次） |
| 6 | 按 Esc 時倒數持續 | PASS（E10；超時測試中倒數沒有停止） |
| 7 | 按 Esc 時可以移動與跳躍 | PASS（E7、E8） |
| 8 | 按 Esc 時移動平台正常運作 | PASS（E11） |
| 9 | 按 Esc 時背景音樂持續播放 | PASS（E13；音訊監看） |
| 10 | 不會建立或顯示暫停選單 | PASS（E2；循環測試 WBP_LA_Pause = 0） |
| 11 | 游標與輸入模式不會因 Esc 改變 | PASS（E3、E5；結算畫面中的游標也沒有被改變） |
| 12 | R 可以重新挑戰目前關卡 | PASS |
| 13 | 第一關任務正常 | PASS（36/36） |
| 14 | 第一關到第二關的轉場正常 | PASS（9/9） |
| 15 | 第二關限時挑戰與通關正常 | PASS（25/25；機器人通關兩次） |
| 16 | 超時後顯示失敗結算 | PASS（自然倒數 60 秒；Stage5E_Failure.png） |
| 17 | 結算畫面所有按鈕正常 | PASS（重新挑戰、再次遊玩、返回主選單） |
| 18 | 結算不受 Esc 影響 | PASS（失敗畫面 15 次、通關畫面 11 次） |
| 19 | 背景音樂與音效正常觸發 | PASS（音訊監看） |
| 20 | 修改過的 Blueprint 都已編譯並存檔 | PASS（22 個都是 UP_TO_DATE，沒有未存檔內容） |

## 5. 預覽圖（`FinalArt/Preview/`，用 Windows PrintWindow 擷取 PIE 浮動視窗，包含 UMG 介面）

- `Stage5E_MainMenu.png`
- `Stage5E_Instructions.png`：5 列按鍵，第 5 列是滑鼠左鍵。
- `Stage5E_ForestHUD.png`：下方提示不再有 Esc。
- `Stage5E_VillageHUD.png`
- `Stage5E_Victory.png`：剩餘 00:43。
- `Stage5E_Failure.png`

本階段沒有產生任何暫停選單截圖。

## 6. 更新的作品文件

- **已更新**：
  - `FinalArt/README.md`：新增第五階段 E 一節；第五階段 A/B 的標題註明暫停功能已移除。
  - `Deliverables/README_Play.txt`：
    - 操作方式移除 Esc，新增「滑鼠左鍵」，並註明沒有暫停功能。
    - 註明目前的 v1.0.1 執行檔仍有暫停，需要重新打包。
  - `Deliverables/TechnicalSummary.md`：
    - 架構圖移除 WBP_LA_Pause。
    - 介面與音訊說明改為沒有暫停。
    - 新增測試工具列表與第 6 節。
  - `Deliverables/Blueprints/Blueprint_Logic.md`：PlayerController 一節改為目前的邏輯；註明 LA_UpdatePause 是通用機制。
  - `Deliverables/Blueprints/{svg,png}/BP_LA_PlayerController__EventGraph`：依目前的 Blueprint 重新匯出。
  - `Deliverables/Final_TestReport.md`：只在開頭加上說明。內文是 v1.0.1 執行檔的測試紀錄，那個版本仍有暫停，所以保留原文。
- **另外修正**：
  - 節點圖繪圖腳本 `la_6a_graphsvg.py` 第 26 行，原本誤用控制字元。這個錯誤讓 `BP_LA_AudioManager__LA_CheckMission` 和 PlayerController 的圖出現錯誤橫幅，而且只畫出一部分。
  - 這個問題在第六階段 A 就已存在，v1.0.1 專案 ZIP 中的這張圖也受影響。
  - 已修正並重新輸出兩張圖。其餘 12 張沒有這個字元，不受影響。
- **舊版保存在 `Deliverables/_history/`**：`README_Play_Stage6A2_v1.0.1.txt`、`TechnicalSummary_Stage6A2_v1.0.1.md`。
- **不存在，未建立**：`Deliverables/Portfolio/`、`Deliverables/NotionPortfolio/`、`Portfolio_Context.md`、GitHub `README.md`。
- **未修改（歷史紀錄）**：
  - `FinalArt/Preview/UI_TestReport.md`
  - `Stage5D_TextRevisionReport.md`
  - `FinalArt/Audio/Audio_TestReport.md`
  - `Deliverables/_history/*`
  - `_logs/*`
  - 所有舊備份
- **舊版暫停截圖**：以下檔案保留在原位，沒有刪除：
  - `Deliverables/Screenshots_v1.0.1/EXE101_06_Pause.png`、`EXE101_07_Resume.png`
  - `FinalArt/Preview/UI_Pause.png`、`Stage5D_Pause.png`、`Stage5D_43_Pause.png`
  - 這些都屬於舊版本。**重新打包並整理新版繳交資料時，不會放入這些截圖。**

## 7. 尚未驗證

1. **打包後的 EXE**：本階段依指示沒有重新打包。`Deliverables/LightAwakens_Windows_v1.0.1/` 與兩個 v1.0.1 ZIP 仍是有暫停功能的舊版，沒有被覆寫。新版需要你確認後才會打包。
2. **實體 Esc 鍵**：PIE 中按實體 Esc 會結束 PIE，所以本階段用「IMC 中沒有 Escape 對應」加上「送出 IA_LA_Pause 也沒有影響」來驗證。在打包版中實際按 Esc 的結果，要等重新打包後才能測。
3. **實體滑鼠點擊**：按鈕測試是觸發按鈕的 OnClicked 事件，和滑鼠點擊執行的是同一段程式，但不是實際用滑鼠點擊。
4. **其他解析度**：本階段只測 1280×720。第 4 列文字縮短後，在 4:3 與全螢幕的排版沒有截圖確認。
5. **主觀聽感**：音效與音樂只用程式確認有播放、播放時機正確，實際聽起來如何需要你確認。
6. **「重新挑戰本關」用字**：與指定的「重新挑戰目前關卡」不同（原因見第 3 節），請確認是否接受。
