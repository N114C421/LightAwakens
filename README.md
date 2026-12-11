<div align="center">

# 喚光 Light Awakens

**用光明點亮黑暗**

2D 橫向平台動作遊戲｜Unreal Engine 5.8 · Paper2D · 純 Blueprint｜大二期末作品

![Engine](https://img.shields.io/badge/Unreal%20Engine-5.8.4-0E1128?logo=unrealengine)
![Paper2D](https://img.shields.io/badge/Paper2D-2D%20Platformer-3B5BA5)
![Blueprint](https://img.shields.io/badge/Logic-100%25%20Blueprint-1F6FEB)
![Platform](https://img.shields.io/badge/Platform-Windows%2064--bit-555)

<img src="Docs/Screenshots/01_MainMenu.png" width="820" alt="喚光 Light Awakens 主選單">

</div>

---

## 目錄

1. [遊戲介紹](#遊戲介紹)
2. [遊戲畫面](#遊戲畫面)
3. [操作方式](#操作方式)
4. [關卡設計](#關卡設計)
5. [開發環境與開啟專案](#開發環境與開啟專案)
6. [專案結構](#專案結構)
7. [Blueprint 架構](#blueprint-架構)
8. [代表性 Blueprint 節點圖](#代表性-blueprint-節點圖)
9. [測試紀錄](#測試紀錄)
10. [素材來源](#素材來源)
11. [AI 使用揭露](#ai-使用揭露)
12. [下載遊戲](#下載遊戲)
13. [版本紀錄](#版本紀錄)

---

## 遊戲介紹

世界陷入永夜，森林沉睡，村莊失去了燈火。
玩家扮演提燈的小小守護者，在黑暗中收集「火種」，一盞一盞點亮路燈，讓光明重回大地。

| 項目 | 內容 |
|---|---|
| 類型 | 2D 橫向平台動作 |
| 關卡 | 主選單 → 第一關「沉睡森林」 → 第二關「永夜之村」 |
| 核心玩法 | 移動與跳躍、收集火種、消耗火種點亮路燈、重生點、限時挑戰 |
| 美術風格 | 2D 手繪奇幻童話風，深藍、靛紫搭配暖金色燈光；三層視差背景 |
| 程式 | 遊戲邏輯全部以 Blueprint 製作，沒有自行撰寫 C++ |

### 遊戲特色

- **火種與路燈的資源循環**：火種是收集品，也是點燈的消耗品，玩家需要規劃路線。
- **兩種節奏的關卡**：第一關是自由探索與平台跳躍；第二關給 3 顆起始火種與 60 秒倒數，強調路線與時間壓力。
- **重生點**：死亡後 0.6 秒在最近啟用的重生點復活，已取得的進度會保留。
- **完整的遊戲流程**：主選單、操作說明、HUD、勝利與失敗結算、背景音樂與音效。
- **HD 2D 美術整合**：角色 Flipbook 動畫、無縫拼接地形、三層視差背景。

---

## 遊戲畫面

> 以下截圖來自目前最新的專案版本（已移除 Esc 暫停功能），在 Unreal Editor 中以 1280×720 執行遊戲後擷取遊戲視窗，畫面包含實際的 UMG 介面。

| 主選單 | 操作說明 |
|---|---|
| <img src="Docs/Screenshots/01_MainMenu.png" width="420"> | <img src="Docs/Screenshots/02_Instructions.png" width="420"> |
| **第一關：沉睡森林** | **第二關：永夜之村（60 秒倒數）** |
| <img src="Docs/Screenshots/03_Forest_SleepingForest.png" width="420"> | <img src="Docs/Screenshots/04_Village_EternalNight.png" width="420"> |
| **通關結算：光明重現** | **失敗結算** |
| <img src="Docs/Screenshots/05_Result_Victory.png" width="420"> | <img src="Docs/Screenshots/06_Result_Failure.png" width="420"> |

---

## 操作方式

| 按鍵 | 動作 |
|---|---|
| `A` / `D` 或 `←` / `→` | 左右移動 |
| `Space` / `W` / `↑` | 跳躍 |
| `E` | 點亮路燈（需要持有火種） |
| `R` | 重新挑戰本關 |
| 滑鼠左鍵 | 操作遊戲介面（主選單、操作說明、結算畫面） |

> 遊戲中**沒有暫停功能**。按 `Esc` 不會暫停，第二關的 60 秒倒數會持續進行。
> 要回到主選單，請從結算畫面選擇「返回主選單」。

---

## 關卡設計

### 主選單 `L_MainMenu`

開始遊戲、操作說明、離開遊戲（會先顯示確認框）。播放主選單背景音樂。

### 第一關「沉睡森林」 `L_Forest`

| 項目 | 設計 |
|---|---|
| 目標 | 收集 **5** 顆火種，點亮 **3** 盞路燈，開啟出口後進入第二關 |
| 場景 | 可行走寬度約 4,400 UU；左右邊界牆、多層平台 |
| 機關 | 淺坑（可走下去取火種再跳上來）、深坑與尖刺（死亡區） |
| 重生點 | 1 個，啟用後死亡會在此復活 |
| 時間 | 不限時，讓玩家熟悉移動、跳躍與點燈 |
| 轉場 | 任務完成後出口開啟，進入出口約 3 秒後自動載入第二關 |

設計重點：先在安全的地面教玩家「拿火種 → 按 E 點燈」，再把火種放在平台和淺坑等需要跳躍的位置，最後以深坑考驗跳躍。

### 第二關「永夜之村」 `L_Village`

| 項目 | 設計 |
|---|---|
| 目標 | 用開場的 **3** 顆火種，在 **60 秒**內點亮全部 **3** 盞路燈，並抵達中央燈塔 |
| 機關 | 移動平台、高低差屋頂與平台 |
| 倒數 | 死亡不會重設倒數；剩 15 秒時播放警告音效；時間到即失敗 |
| 結算 | 通關顯示「光明重現」與剩餘時間、死亡次數；失敗顯示重新挑戰選項 |

設計重點：火種不多也不少，剛好 3 顆對應 3 盞燈，失誤的代價是時間而不是資源，讓第二關的重點落在路線與操作的精準度。

### 兩關共用同一套 Blueprint

兩關的差異都放在 `BP_LA_MissionManager` 的實例參數中：所需火種、所需路燈、起始火種、是否限時、時間長度、下一關名稱。新增關卡時只需要擺放物件並調整這些參數，不必複製或修改 Blueprint。

---

## 開發環境與開啟專案

| 項目 | 版本／說明 |
|---|---|
| 引擎 | **Unreal Engine 5.8.4**（Epic Games Launcher 版） |
| 2D 系統 | Paper2D（Sprite、Flipbook、PaperGroupedSprite） |
| 輸入 | Enhanced Input |
| 介面 | UMG（Widget Blueprint） |
| 程式 | Blueprint（沒有 C++ 原始碼，不需要 Visual Studio 就能開啟與編輯） |
| 作業系統 | Windows 11 64 位元 |
| 打包 | Windows 64 位元 Shipping、DirectX 12 |

### 啟用的外掛（皆為 UE 5.8 內建，不需另外下載）

| 外掛 | 用途 |
|---|---|
| `GameplayStateTree` | 專案範本預設啟用的外掛 |
| `ModelingToolsEditorMode` | 編輯器工具（僅編輯器） |
| `ModelContextProtocol`、`AllToolsets` | 編輯器內 AI 輔助工具（僅編輯器，不會打包進遊戲） |

### 如何開啟

1. 安裝 Git LFS，再 clone 本專案（或用 GitHub Desktop clone，它會自動下載 LFS 檔案）：
   ```bash
   git lfs install
   git clone <本 Repository 的網址>
   ```
2. 以 **Unreal Engine 5.8** 開啟 `LightAwakens.uproject`。第一次開啟需要編譯 Shader，請稍候。
3. 編輯器啟動後會開啟 `L_MainMenu`，按下 **Play** 即可從主選單開始遊玩。

> 若 `.uasset` 檔案只有幾百 bytes、Unreal 無法讀取，代表 LFS 檔案沒有下載，請執行 `git lfs pull`。

---

## 專案結構

```
LightAwakens_GitHub/
├─ LightAwakens.uproject
├─ Config/                       專案設定（預設地圖、輸入、打包設定）
├─ Content/LightAwakens/
│  ├─ Maps/                      L_MainMenu、L_Forest、L_Village
│  ├─ Blueprints/                遊戲邏輯（17 個 Blueprint）
│  ├─ UI/                        WBP_LA_MainMenu、Instructions、HUD、Result（Pause 已停用）
│  ├─ Input/                     Enhanced Input 動作與對應表
│  ├─ HD/                        正式 HD 美術：Texture、Sprite、Flipbook
│  ├─ Audio/                     BGM、SFX、Sound Class
│  └─ Sprites/ Textures/ Characters/ Flipbooks/ Backgrounds/ Tiles/   早期原型素材（保留作為備用）
├─ Docs/
│  ├─ Screenshots/               最新遊戲截圖
│  ├─ Blueprints/                節點圖 PNG 與 Blueprint_Logic.md
│  ├─ TechnicalSummary.md        技術摘要
│  └─ Stage5E_RemovePauseReport.md  移除暫停功能的修改與測試報告
└─ Tools/Pipeline/               美術匯入、PIE 自動化測試、節點圖輸出等編輯器腳本（遊戲執行時不需要）
```

---

## Blueprint 架構

```
L_MainMenu ─ BP_LA_MenuGameMode / BP_LA_MenuPlayerController ─ WBP_LA_MainMenu、WBP_LA_Instructions
                                                              └ BP_LA_AudioManager（主選單音樂）
L_Forest / L_Village ─ BP_LA_GameMode / BP_LA_PlayerController ─ WBP_LA_HUD、WBP_LA_Instructions、WBP_LA_Result
                       │                                         └ BP_LA_AudioManager（關卡音樂、倒數警告、結算音效）
                       ├ BP_LA_Player              PaperCharacter、Enhanced Input、HD Flipbook 動畫
                       ├ BP_LA_MissionManager      任務數值的唯一資料來源
                       ├ BP_LA_FireSeed / Lantern / Checkpoint / DeathZone / Goal
                       ├ BP_LA_Ground / Platform / MovingPlatform   Construction Script 鋪設 HD 地形圖塊
                       └ BP_LA_ParallaxBackground  三層視差背景（0.10 / 0.35 / 0.65）
共用函式庫：BPFL_LA_Audio（LA_PlaySFX、LA_PlayUIClick）
```

| Blueprint | 職責 |
|---|---|
| `BP_LA_MissionManager` | 保存火種、路燈、死亡次數、倒數、重生點、勝敗狀態。其他物件只呼叫它的函式（AddSeed、TryConsumeSeed、AddLitLantern、SetCheckpoint、RegisterDeath），HUD 只讀取它的數值 |
| `BP_LA_Player` | 移動、跳躍、互動、死亡與重生、依狀態切換 Idle／Run／Jump 動畫 |
| `BP_LA_PlayerController` | 建立並管理所有介面（每種介面最多一個）、輸入模式、R 重新挑戰、結算流程 |
| `BP_LA_Lantern` | 玩家在範圍內按 E 時呼叫 `TryLight`，有火種才會點亮 |
| `BP_LA_Goal` | 任務完成後開啟出口（第一關）或點亮燈塔（第二關） |
| `BP_LA_AudioManager` | 依關卡選曲、0.8 秒淡入淡出、剩 15 秒警告、勝敗音效 |
| `BP_LA_ParallaxBackground` | 以攝影機位移計算每層背景位置，每幀由初始值直接計算，不累積誤差 |

### 設計原則

- **單一資料來源**：所有任務數值只存在 MissionManager，避免 HUD 與物件各自計數造成不一致。
- **資料驅動的關卡**：兩關共用 Blueprint，差異只在實例參數。
- **外觀與碰撞分離**：HD 美術只換顯示元件，碰撞箱與原型完全相同，換美術不會改變手感。

---

## 代表性 Blueprint 節點圖

以下節點圖由專案中實際的 Blueprint 圖表資料輸出（節點、連線與 Pin 數值都是讀取自專案），完整說明見 [`Docs/Blueprints/Blueprint_Logic.md`](Docs/Blueprints/Blueprint_Logic.md)。

**任務完成判斷：`BP_LA_MissionManager` · CheckMission**
收集火種數與點亮路燈數都達標、而且尚未完成時，標記完成、顯示訊息並開啟出口。

![CheckMission](Docs/Blueprints/BP_LA_MissionManager__CheckMission.png)

**點燈：`BP_LA_Lantern` · TryLight**
向 MissionManager 嘗試消耗一顆火種：成功才切換為點亮的路燈、顯示光暈並計入點亮數；火種不足時顯示提示。

![TryLight](Docs/Blueprints/BP_LA_Lantern__TryLight.png)

**消耗火種：`BP_LA_MissionManager` · TryConsumeSeed**

![TryConsumeSeed](Docs/Blueprints/BP_LA_MissionManager__TryConsumeSeed.png)

**關卡控制器：`BP_LA_PlayerController` · EventGraph**（最新版，已移除暫停）

![PlayerController](Docs/Blueprints/BP_LA_PlayerController__EventGraph.png)

<details>
<summary>更多節點圖（角色、火種、出口、音訊）</summary>

**`BP_LA_Player` · EventGraph**
![Player](Docs/Blueprints/BP_LA_Player__EventGraph.png)

**`BP_LA_FireSeed` · EventGraph**
![FireSeed](Docs/Blueprints/BP_LA_FireSeed__EventGraph.png)

**`BP_LA_MissionManager` · AddSeed**
![AddSeed](Docs/Blueprints/BP_LA_MissionManager__AddSeed.png)

**`BP_LA_MissionManager` · AddLitLantern**
![AddLitLantern](Docs/Blueprints/BP_LA_MissionManager__AddLitLantern.png)

**`BP_LA_MissionManager` · SetCheckpoint**
![SetCheckpoint](Docs/Blueprints/BP_LA_MissionManager__SetCheckpoint.png)

**`BP_LA_Goal` · OpenGoal**
![OpenGoal](Docs/Blueprints/BP_LA_Goal__OpenGoal.png)

**`BP_LA_AudioManager` · EventGraph / LA_StartMusic / LA_UpdatePause / LA_CheckMission**
![AudioManager EventGraph](Docs/Blueprints/BP_LA_AudioManager__EventGraph.png)
![LA_StartMusic](Docs/Blueprints/BP_LA_AudioManager__LA_StartMusic.png)
![LA_UpdatePause](Docs/Blueprints/BP_LA_AudioManager__LA_UpdatePause.png)
![LA_CheckMission](Docs/Blueprints/BP_LA_AudioManager__LA_CheckMission.png)

> `LA_UpdatePause` 是依 `IsGamePaused` 同步音樂的通用機制。玩家暫停功能移除後，正常遊玩不會觸發它。

</details>

---

## 測試紀錄

專案採「分階段開發、每階段測試後才進入下一階段」的方式進行。自動化測試以 Python 腳本在 Unreal Editor 的 PIE（Play In Editor）中執行，透過 Enhanced Input 送入真實的輸入，並逐格檢查遊戲狀態。腳本放在 [`Tools/Pipeline/`](Tools/Pipeline)。

### 最新版本（移除 Esc 暫停後）的 PIE 測試結果

| 測試 | 結果 |
|---|---|
| 第一關完整任務（收集、點燈、死亡與重生、出口） | **36 / 36 通過** |
| 第一關 → 第二關轉場 | **9 / 9 通過** |
| 第二關邏輯（倒數、移動平台、燈塔、勝敗判定） | **25 / 25 通過** |
| Esc 不會暫停：沉睡森林／永夜之村 | **14 / 14**、**15 / 15 通過**（倒數、角色、移動平台、視差背景、音樂都持續） |
| 真實輸入機器人通關第二關（同時連按 Esc 92 次） | 通關，剩餘 46.04 秒，暫停 0 次 |
| 主選單 ↔ 遊戲循環 3 次 | 每種介面最多 1 個，無殘留 |
| 音訊監看（17,804 個畫面） | 同時最多 1 首 BGM；剩 15 秒警告、勝敗音效、10 種音效都正確觸發 |
| 22 個 Blueprint 編譯狀態 | 全部 UP_TO_DATE |
| 本 Repository 的完整性檢查 | 以 UE 5.8 對本資料夾執行 Cook（3 張地圖）：630 個 package，**0 錯誤、0 警告** |

指定的 20 項驗收測試全部通過，詳見 [`Docs/Stage5E_RemovePauseReport.md`](Docs/Stage5E_RemovePauseReport.md)。

### 尚需手動確認的項目

- 實體 Esc 鍵在打包版中的行為（PIE 中按 Esc 會結束 PIE，因此以「輸入對應表沒有 Esc」和「直接送出暫停動作也沒有效果」兩種方式驗證）。
- 實際用滑鼠點擊按鈕（自動測試觸發的是按鈕的 OnClicked 事件）。
- 1280×720 以外的解析度排版、音樂與音效的主觀聽感。

---

## 素材來源

| 類別 | 來源 |
|---|---|
| 角色、道具、地形、建築、背景（HD 美術） | 依本專案規格，以 **ChatGPT 圖像生成**製作，再經自製前處理流程（去背、縮放、切格、對齊、接縫檢查）匯入 Unreal |
| 早期原型圖（`Sprites/`、`Textures/` 等） | 專案自行製作的簡單佔位圖 |
| 背景音樂與音效 | 本專案原創的程式合成音訊，沒有使用第三方錄音或音樂素材 |
| 字型 | Unreal Engine 內建字型，未匯入外部字型檔 |
| 引擎與外掛 | Unreal Engine 5.8 與其內建外掛 |

- 本 Repository **不包含** Epic Games 的範本內容（ThirdPerson、Mannequin、LevelPrototyping 等），也沒有使用 Marketplace／Fab 素材。
- 本 Repository 不包含任何 API 金鑰、帳號或登入憑證。

---

## AI 使用揭露

本作品在開發過程中使用了生成式 AI，使用方式如下：

| 工具 | 用途 |
|---|---|
| **ChatGPT（圖像生成）** | 依作者提供的美術規格（尺寸、比例、風格、色調）生成角色動畫、道具、地形與背景圖片 |
| **Claude Code（Anthropic）** | 在作者逐階段指示與驗收下，協助：透過 Unreal MCP 建立與修改 Blueprint、撰寫美術匯入與 PIE 自動化測試腳本、Windows 打包、節點圖輸出、測試報告與本 README 的撰寫 |

作者負責的部分：遊戲概念與世界觀、關卡目標與規則、每個開發階段的需求與驗收、美術方向與生成素材的挑選、介面用字、試玩回饋與最終決策。

所有 AI 產出都經過實際在 Unreal 中執行與測試；未經驗證的項目會在測試紀錄中明確列出。

---

## 下載遊戲

Windows 版本的遊戲 ZIP 與完整專案 ZIP 會放在本 Repository 的 [**Releases**](../../releases) 頁面，不放在 Git 中。

1. 下載並解壓縮 Windows 版 ZIP。
2. 執行 `LightAwakens.exe`。
3. 若出現缺少 VCRUNTIME／MSVCP 的訊息，請先安裝資料夾內 `Engine/Extras/Redist/en-us/vc_redist.x64.exe`。

系統需求：Windows 10／11 64 位元，支援 DirectX 12 或 11 的顯示卡，約 520 MB 硬碟空間。

---

## 版本紀錄

| 版本 | 內容 |
|---|---|
| 1.0.0 | 第一次完整打包：主選單、兩個關卡、UI、音樂與音效 |
| 1.0.1 | 正式名稱與介面文字修訂（喚光／沉睡森林／永夜之村／重生點） |
| 目前專案 | 移除 Esc 暫停功能；R 鍵改為「重新挑戰本關」；操作說明改為「滑鼠左鍵：操作遊戲介面」 |

---

<div align="center">

喚光 Light Awakens · 大二期末作品 · Made with Unreal Engine 5

</div>
