# 《喚光 Light Awakens》｜技術摘要（版本 1.0.1）

| 項目 | 內容 |
|---|---|
| 類型 | 2D 橫向平台動作遊戲（大二期末作品） |
| 引擎 | Unreal Engine 5.8.4，Paper2D + Blueprint |
| 程式 | **沒有自行撰寫 C++**；遊戲邏輯全部是 Blueprint |
| 平台 | Windows 64 位元，Shipping 設定，DirectX 12（SM5 / SM6） |
| 版本 | **1.0.1**（第六階段 A2 重新打包；ProjectVersion=1.0.1）。之後第五階段 E 已在專案中移除 Esc 暫停，**尚未重新打包**（見第 6 節） |
| 遊戲標語 | 用光明點亮黑暗 |
| 關卡 | L_MainMenu（主選單）→ L_Forest「沉睡森林」→ L_Village「永夜之村」 |

## 1. 架構

```
L_MainMenu  ─ BP_LA_MenuGameMode / BP_LA_MenuPlayerController ─ WBP_LA_MainMenu、WBP_LA_Instructions
                                                               └ BP_LA_AudioManager（BGM_LA_Menu）
L_Forest / L_Village ─ BP_LA_GameMode / BP_LA_PlayerController ─ WBP_LA_HUD、WBP_LA_Instructions、WBP_LA_Result
                       │                                         └ BP_LA_AudioManager（BGM_LA_Forest / BGM_LA_Village）
                       ├ BP_LA_Player（PaperCharacter、Enhanced Input、HD Flipbook）
                       ├ BP_LA_MissionManager（任務數值唯一來源，每關一個，參數由實例設定）
                       ├ BP_LA_FireSeed、BP_LA_Lantern、BP_LA_Checkpoint、BP_LA_DeathZone、BP_LA_Goal
                       ├ BP_LA_Ground / Platform / MovingPlatform（Construction Script 鋪 HD 地形圖塊）
                       └ BP_LA_ParallaxBackground（3 層視差 0.10 / 0.35 / 0.65）
共用：BPFL_LA_Audio（LA_PlaySFX、LA_PlayUIClick）
```

### 主要設計

- **單一資料來源**：所有任務數值都只存在 MissionManager 中：火種、路燈、死亡次數、倒數、完成與失敗、重生點。
  - 物件只呼叫它的函式：AddSeed、TryConsumeSeed、AddLitLantern、SetCheckpoint、RegisterDeath。
  - HUD 與結算畫面只讀取它的數值。
- **兩關共用同一套 Blueprint**：差異都放在 MissionManager 的實例參數：
  - 所需火種與路燈數
  - 起始火種
  - 是否限時與 TimeLimit = 60
  - NextLevelName
- **轉場**：第一關完成並進入出口後，依 NextLevelName 用 OpenLevel 載入第二關。第二關沒有下一關，所以完成時顯示結算畫面。
- **介面**：介面都由 PlayerController 建立並管理，每個 World 每種介面最多一個。
  - 沒有暫停功能（第五階段 E）：Esc 未對應任何動作，遊戲過程與第二關倒數不會中斷。WBP_LA_Pause、IA_LA_Pause 資產保留但不使用。
  - 結算：Tick 偵測失敗或最終通關，只呼叫一次 LA_ShowResult。
- **音訊**：
  - 每關由 PlayerController 生成一個 BP_LA_AudioManager。它依關卡名稱選曲，負責 0.8 秒淡入淡出、15 秒警告與結算音效（另保留通用的 IsGamePaused 同步，正常遊玩不會觸發）。
  - 音效在遊戲事件成功後，以單一節點 `LA_PlaySFX` 播放。
  - UI 點擊音設為 UI Sound，換關不會中斷。
- **美術**：HD 角色 Flipbook、道具 Sprite、地形用 PaperGroupedSprite 鋪圖、3 層視差背景。

詳細節點圖與說明：`Blueprints/Blueprint_Logic.md`。

## 2. 遊戲數值（本階段未修改）

| 項目 | 數值 |
|---|---|
| 第一關 | 5 顆火種、3 盞路燈、1 個重生點（BP_LA_Checkpoint）、2 個死亡區、出口 |
| 第二關 | 起始 3 顆火種、3 盞路燈、60 秒倒數（死亡不重設）、移動平台、燈塔 |
| 死亡 | 0.6 秒後在最近啟用的重生點重生（尚未啟用則回到起點），進度保留 |
| 音量 | BGM 0.30；Collect、Lantern、Checkpoint、Death、Gate 0.60；**Jump 0.25**；Warning 0.65；Victory、Failure 0.70；UI_Click 0.40 |
| Sound Class | SC_LA_Master → SC_LA_BGM、SC_LA_SFX、SC_LA_UI |

## 3. 打包設定（第六階段 A 建立，第六階段 A2 沿用）

| 設定 | 值 |
|---|---|
| Build Configuration | Shipping，For Distribution = True，不含除錯檔 |
| Maps To Cook | L_MainMenu、L_Forest、L_Village（UAT 也以 `-map=` 明確指定） |
| Pak | Pak + IoStore，壓縮，共用 Shader Code |
| Prerequisites | 包含（`Engine/Extras/Redist/en-us/vc_redist.x64.exe`） |
| 遊戲預設地圖 | /Game/LightAwakens/Maps/L_MainMenu（第五階段已設定） |
| 視窗標題 | 喚光 Light Awakens（ProjectDisplayedTitle；第五階段 D 起） |

打包指令（UAT）：

```
RunUAT.bat BuildCookRun -project=...\LightAwakens.uproject -noP4 -platform=Win64 -clientconfig=Shipping
  -build -cook -map=/Game/LightAwakens/Maps/L_MainMenu+/Game/LightAwakens/Maps/L_Forest+/Game/LightAwakens/Maps/L_Village
  -stage -pak -iostore -compressed -prereqs -distribution -nodebuginfo -archive -archivedirectory=...\Deliverables\_Build_v1.0.1
  -nocompileeditor -unrealexe="...\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" -unattended -utf8output
```

v1.0.1 的打包輸出 `_Build_v1.0.1/Windows` 之後移到 `Deliverables/LightAwakens_Windows_v1.0.1`（未壓縮版本），內容和 ZIP 相同。第六階段 A 的舊版 `Deliverables/LightAwakens_Windows` 保留未動。

### 本階段修改的專案設定（打包用途，不影響玩法）

1. **`Config/DefaultGame.ini`**：
   - 新增 `[/Script/UnrealEd.ProjectPackagingSettings]` 區段（Shipping、MapsToCook 等）。
   - ProjectName 改為 `Light Awakens`，加上 ProjectDisplayedTitle 與 Description。原本是範本預設的「Third Person BP Game Template」。
2. **`LightAwakens.uproject`**：ModelContextProtocol 與 AllToolsets 兩個編輯器 AI 工具外掛加上 `TargetAllowList: ["Editor"]`。
   - 編輯器內照常使用。
   - 遊戲不包含 MCP 伺服器。
3. 第三人稱範本（ThirdPerson）仍保留在專案中。只有被 GlobalDefaultGameMode 參考到的少數範本 Blueprint 會被一起打包。

### 打包過程遇到的問題與修正

| # | 問題 | 原因 | 修正 |
|---|---|---|---|
| 1 | RunUAT 沒有執行 | 透過 cmd 呼叫時引號錯誤 | 改用 PowerShell 呼叫 |
| 2 | Cook 階段找不到 `LightAwakensEditor.target` | 專案啟用了非預設的執行期外掛 GameplayStateTree，UBT 自動產生暫時的 Target.cs，並用 MSVC 14.51 編譯出專案自己的 Shipping 執行檔（不是自寫 C++）；加上 `-nocompileeditor`，UAT 就去找不存在的專案編輯器 | 指定 `-unrealexe=UnrealEditor-Cmd.exe` |
| 3 | 打包成功，但遊戲內只有主選單 | MapsToCook 寫在 `[/Script/DeveloperToolSettings.ProjectPackagingSettings]`，但 Cooker 讀的是 `[/Script/UnrealEd.ProjectPackagingSettings]`；兩關又只透過 OpenLevel 以名稱載入，不是資產參考，所以沒被打包 | 用 UnrealPak 列出內容才發現。改正區段名稱，並在 UAT 加上 `-map=`。重新打包後三張地圖、全部 UI 與 13 個音訊都在 |

### 第六階段 A2：v1.0.1 重新打包

- 原因：第五階段 D 修訂了正式名稱與介面文字（喚光／永夜之村／重生點／用光明點亮黑暗），第六階段 A 的執行版仍是舊名稱。
- 唯一的設定修改：`Config/DefaultGame.ini` 的 `ProjectVersion` 由 1.0.0.0 改為 **1.0.1**。玩法、美術、介面、音效與 Blueprint 都沒有修改；Content 與 `Backups/Stage5D_complete_2026-12-10` 逐檔相同。
- 沿用第六階段 A 的 UAT 指令與設定，只把輸出目錄改為 `_Build_v1.0.1`。
- Cook 為完整重新 Cook（log：`FULL COOK ... Deleting previously cooked packages`），沒有沿用舊的打包資料。
- 結果：BUILD SUCCESSFUL，Cook 699 個 package（Cooked 692、平台略過 7），log 中 0 個 Warning／Error，用時約 61 秒。log：`_logs/package6a2.log`。
- Shipping 執行檔與第六階段 A 位元相同：專案沒有自寫 C++，內容只在 pak 裡。

第六階段 A 最後一次打包：BUILD SUCCESSFUL，Cook 699 個 package，Cook 警告 0、錯誤 0。工具鏈為 Visual Studio 18 / MSVC 14.51（UBT 提示不是首選版本）與 Windows SDK 10.0.26100。

## 4. 輸出

正式繳交版本為 **v1.0.1**：

| 檔案 | 大小 |
|---|---|
| `Deliverables/LightAwakens_Windows_v1.0.1.zip` | 373,378,239 bytes（約 356 MB） |
| └ 解壓後 `LightAwakens_Windows_v1.0.1/`（28 個檔案） | 516,868,192 bytes（約 493 MB） |
| └ `LightAwakens.exe`（啟動器） | 171,520 bytes |
| └ `LightAwakens/Binaries/Win64/LightAwakens-Win64-Shipping.exe` | 165,907,456 bytes |
| └ `LightAwakens/Content/Paks/LightAwakens-Windows.ucas` | 246,160,752 bytes |
| `Deliverables/LightAwakens_UE_Project_v1.0.1.zip`（1,132 個檔案） | 252,334,531 bytes（約 241 MB） |

> 第六階段 A 的舊版 `LightAwakens_Windows/`、`LightAwakens_Windows_Shipping.zip`、`LightAwakens_UE5_Project.zip` 仍保留，介面是舊名稱，**不是**正式繳交版本。
> v1.0.1 的 ucas 與舊版大小相同是因為 IoStore 以區塊對齊；兩者內容雜湊不同，新版文字已用解包掃描確認（見測試報告）。

- 專案 ZIP 內容：Config、Content、FinalArt、ArtReference、LightAwakens.uproject、Saved/LAScripts。
- 專案 ZIP 不含：可重新產生的 Binaries、Intermediate、DerivedDataCache、Saved 其他內容，以及 Backups、Deliverables。
- 用 UE 5.8 開啟 .uproject 即可編輯；第一次開啟會重建 Shader 快取。

## 5. 測試工具（只在編輯器中使用，遊戲執行時不依賴）

- **PIE 回歸測試**（`FinalArt/_Pipeline/`）：
  - `la_6a_stage2_test.py`、`la_6a_transition.py`、`la_6a_village_test.py`、`la_6a_cycle.py`、`la_6a_cases.py`
  - `la_4d_parallax_test.py`、`la_5c_audio.py`（音訊監看）
  - `la_5c_launch.py`（載入關卡後執行測試）
- **打包版測試**：
  - `la_6a_exe.ps1`：啟動、截圖、量測音訊輸出。只對遊戲視窗操作，不抓桌面。
  - `la_6a_exeplay.ps1`：真實輸入測試。每次輸入前都確認遊戲是前景視窗，否則中止。
- **節點圖**：`la_6a_graphdump.py`、`la_6a_graphsvg.py`。
- **第六階段 A2**：
  - `la_6a2_prep.py`：打包前檢查 Blueprint 編譯狀態與未存檔內容。
  - `la_6a2_cookscan.py`：在 UnrealPak 解包的內容中搜尋新、舊名稱。
  - `la_6a2_exeplay.ps1`：`la_6a_exeplay.ps1` 的副本，加上同時按住按鍵的功能。結束時一定放開按鍵。
- **第五階段 E（移除 Esc 暫停）**：
  - `la_5e_apply.py`：移除暫停的修改腳本。預設只預覽，加上 apply 才會修改並存檔。
  - `la_5e_esctest.py`：取代舊的「Esc 可暫停」測試，改為驗證 Esc **不會**暫停（倒數、移動平台、角色、視差、音樂都持續）。
  - `la_5e_escspam.py`、`la_5e_esclight.py`：在整段遊玩與結算畫面期間持續送出 Esc。
  - `la_5e_cycle.py`：主選單 ↔ 遊戲循環。原本經由暫停選單返回，改為 Esc 檢查、R 重開，再返回主選單。
  - `la_5e_strscan.py`：資產文字掃描，修正為可讀取含全形空白的字串。
  - `la_6a_graphsvg.py`：修正標題字串錯誤（第 26 行）。

## 6. 第五階段 E：移除 Esc 暫停（專案已修改，尚未重新打包）

- 修改了 4 個資產：BP_LA_PlayerController、IMC_LA_Default、WBP_LA_Instructions、WBP_LA_HUD。Config 與 uproject 沒有改。
- 玩法、數值、美術、音效、60 秒限制、成功與失敗判定都沒有改。
- 詳細內容與測試結果：`FinalArt/Preview/Stage5E_RemovePauseReport.md`。
- `LightAwakens_Windows_v1.0.1/` 與兩個 v1.0.1 ZIP 是修改前打包的版本，仍保有暫停功能。它們沒有被覆寫，需要重新打包後才會包含本次修改。
