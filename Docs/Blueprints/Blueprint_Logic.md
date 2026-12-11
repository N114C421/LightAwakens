# 《喚光》Light Awakens｜代表性 Blueprint 節點圖與程式邏輯說明

## 關於這些圖

- **資料來源**：`FinalArt/_Pipeline/la_6a_graphdump.py` 從專案中**實際的 Blueprint 圖表**讀出節點類型、輸入輸出腳位、連線與常數值，存成 `_data/*.json`。
- **繪圖方式**：`la_6a_graphsvg.py` 依照這些資料畫成 Unreal 風格的節點圖，放在 `svg/`（向量）與 `png/`（點陣）。
- **第五階段 E 修正**：繪圖腳本的一個字串錯誤，曾讓含「Get b…」節點的兩張圖（PlayerController EventGraph、AudioManager LA_CheckMission）出現錯誤橫幅，而且只畫出一部分。已修正腳本並重新輸出這兩張圖。
- **與編輯器的差異**：節點、腳位、連線和數值都和專案一致，只有**節點的排列位置是重新計算的**（依連線深度由左到右排列）。原因是這些圖表大多用 Blueprint DSL 建立，存檔中的節點座標會互相重疊。
- **為何不是編輯器截圖**：編輯器視窗在背景時不會重繪，無法安全截圖。我沒有使用曾造成崩潰的 Slate 截圖功能，也沒有抓取整個桌面。
- **顏色**：
  - 白色線是執行流程。
  - 紅色是 Boolean，綠色是 Float，青色是 Integer，粉紅色是 String，藍色是物件參考。
  - 節點標題：紫色是函式入口，紅色是事件，藍色是函式呼叫，綠色是純函式或變數，灰色是流程控制。

## 1. 任務核心：BP_LA_MissionManager

MissionManager 是全部任務數值唯一的資料來源。數值包括：持有火種、累計收集、點亮路燈數、死亡次數、倒數時間、完成與失敗旗標，以及重生點。

### AddSeed（收集火種）
![AddSeed](png/BP_LA_MissionManager__AddSeed.png)

- 依序執行：
  1. TotalCollectedSeeds +1
  2. CurrentSeeds +1
  3. 顯示「獲得火種！」1.5 秒
  4. 呼叫 CheckMission
- 入口另外接 `LA_PlaySFX(SFX_LA_Collect)`，這是第五階段 C 插入的單一節點，不影響原本流程。

### TryConsumeSeed（嘗試消耗火種）
![TryConsumeSeed](png/BP_LA_MissionManager__TryConsumeSeed.png)

- CurrentSeeds ≥ 1：數量 −1，回傳 Success = true。
- 否則回傳 false。
- 路燈只透過這個函式扣火種，所以火種數不會變成負數。

### AddLitLantern（路燈點亮）／SetCheckpoint（啟用重生點）
![AddLitLantern](png/BP_LA_MissionManager__AddLitLantern.png)
![SetCheckpoint](png/BP_LA_MissionManager__SetCheckpoint.png)

- **AddLitLantern**：
  1. 播放 Lantern 音效
  2. LitLanternCount +1
  3. 顯示「路燈已點亮！」
  4. 呼叫 CheckMission
- **SetCheckpoint**：
  1. 播放重生點音效（SFX_LA_Checkpoint）
  2. 記錄 RespawnLocation
  3. bHasCheckpoint = true
  4. 顯示「已啟用重生點」2 秒（第五階段 D 起的文字；節點圖已重新匯出）

### CheckMission（判斷任務完成）
![CheckMission](png/BP_LA_MissionManager__CheckMission.png)

- 條件：尚未完成，而且 TotalCollectedSeeds ≥ RequiredSeeds，而且 LitLanternCount ≥ RequiredLanterns。
- 條件成立後：
  1. bMissionComplete = true
  2. 顯示「任務完成！出口已開啟」
  3. 找出所有 BP_LA_Goal，逐一呼叫 OpenGoal
- **兩關共用同一份 Blueprint**，差別只在實例參數：
  - 第一關：5 顆火種、3 盞路燈。
  - 第二關：RequiredSeeds = 0、3 盞路燈，並啟用 60 秒倒數。

## 2. 互動物件

### BP_LA_FireSeed：EventGraph（火種）
![FireSeed](png/BP_LA_FireSeed__EventGraph.png)

1. ActorBeginOverlap 時，只在「尚未被收集」而且「碰到的是玩家角色」時繼續。
2. 設 bCollected = true，並關閉碰撞，所以同一顆火種只會被算一次。
3. 找到 MissionManager，呼叫 AddSeed。
4. 放大到 1.8 倍，Delay 0.15 秒後 DestroyActor，作為收集的視覺回饋。

### BP_LA_Lantern：TryLight（按 E 點燈）
![TryLight](png/BP_LA_Lantern__TryLight.png)

1. 只在 bLit 為 false 時繼續，已點亮的路燈再按 E 不會有反應。
2. 找到 MissionManager，呼叫 TryConsumeSeed。
3. **成功**時依序：
   1. bLit = true
   2. 換成點亮的圖（S_LA_HD_Lantern_On）
   3. 顯示光暈
   4. AddLitLantern
   5. 清除提示文字
4. **失敗**時顯示「火種不足！先去收集火種」2 秒。

### BP_LA_Goal：OpenGoal（開啟出口／燈塔）
![OpenGoal](png/BP_LA_Goal__OpenGoal.png)

1. bOpen = true，阻擋用的碰撞改為 NoCollision。
2. 如果有設定 OpenSprite，就把門換成開啟的圖。
3. 入口另接 Gate 音效。
4. 只由 CheckMission 在任務首次完成時呼叫，不在 Tick 中。

## 3. 玩家與控制器

### BP_LA_Player：EventGraph（角色）
![Player](png/BP_LA_Player__EventGraph.png)

- **動畫**：Tick 讀取速度。
  - |Vz| > 5：跳躍或下落的 Flipbook（FB_LA_HD_Player_Jump）。
  - 否則 |Vx| > 10：跑步的 Flipbook（FB_LA_HD_Player_Run）。
  - 其他情況：待機的 Flipbook（FB_LA_HD_Player_Idle）。
- **輸入**（Enhanced Input）：
  - IA_LA_Move → LA_HandleMove
  - IA_LA_Jump → Jump／StopJumping
  - IA_LA_Interact → LA_Interact
  - IA_LA_Restart → LA_Restart
- **死亡 LA_Die**：以 bIsDead 防止重複觸發。
  1. 呼叫 MissionManager.RegisterDeath。
  2. 停止移動並隱藏角色。
  3. 0.6 秒後傳送到 RespawnLocation，恢復移動、取消隱藏。
  4. bIsDead 改回 false。
- **音效**：
  - 死亡音效插在 `Set bIsDead = true` 之後。
  - 跳躍音效使用角色內建的 `Event On Jumped`，只有真正離地才觸發；JumpMaxCount = 1，所以空中按跳不會觸發。

### BP_LA_PlayerController：EventGraph（關卡控制器）
![PlayerController](png/BP_LA_PlayerController__EventGraph.png)

- **BeginPlay**：
  1. 生成 BP_LA_AudioManager。
  2. 確保遊戲未暫停，設定 Game Only 輸入並隱藏游標。
  3. 建立 Instructions 與 HUD 介面，HUD 加到畫面上。
  4. 加入 IMC_LA_Default 輸入對應。
- **Tick**：取得 MissionManager。如果結算畫面還沒出現，而且「失敗」或「完成而且沒有下一關」，就呼叫一次 LA_ShowResult。
- **沒有暫停功能**（第五階段 E 起）：遊戲中按 Esc 不會暫停，也不會開啟任何選單，讓第二關 60 秒挑戰保持連續。
  - IMC_LA_Default 已移除 Esc 對應；EventGraph 已刪除 IA_LA_Pause 事件；BeginPlay 不再建立 WBP_LA_Pause。
  - LA_Pause、LA_TogglePause 保留為空函式。IA_LA_Pause 與 WBP_LA_Pause 資產保留但不再使用，避免其他引用失效。
  - 結算流程 LA_ShowResult 保持原樣：顯示結算畫面、切換為 Game and UI 輸入並顯示游標。只移除了「關閉暫停選單」這一步，因為暫停選單已不存在。
- 本節節點圖已依目前的 Blueprint 重新匯出（第五階段 E）。

## 4. 音訊：BP_LA_AudioManager

### EventGraph
![AudioManager EventGraph](png/BP_LA_AudioManager__EventGraph.png)

- **BeginPlay**：
  1. 設定暫停時仍會 Tick。
  2. 用 GetCurrentLevelName 選曲：L_MainMenu → Menu，L_Forest → Forest，L_Village → Village。
  3. 呼叫 LA_StartMusic。
- **Tick**：
  1. 呼叫 LA_UpdatePause。
  2. 如果已經取得 MissionManager，就呼叫 LA_CheckMission；否則用 GetActorOfClass 取得 MissionManager。

### LA_StartMusic／LA_UpdatePause
![LA_StartMusic](png/BP_LA_AudioManager__LA_StartMusic.png)
![LA_UpdatePause](png/BP_LA_AudioManager__LA_UpdatePause.png)

- **LA_StartMusic**：只在 MusicComp 還沒建立時，才 `CreateSound2D` 一次，再 `FadeIn(MusicFadeTime = 0.8 秒)`。這樣不會重複建立音樂。
- **LA_UpdatePause**：偵測 `IsGamePaused` 的變化，對同一個 MusicComp 呼叫 `SetPaused(true/false)`。這是通用的保護機制，維持原樣未修改。第五階段 E 移除玩家暫停後，正常遊玩不會讓遊戲進入暫停，因此背景音樂會持續播放。

### LA_CheckMission（倒數警告與結算音效）
![LA_CheckMission](png/BP_LA_AudioManager__LA_CheckMission.png)

- **警告**：
  - 條件：尚未警告，而且使用倒數、計時中，而且 RemainingTime ≤ WarningTime（15 秒）。
  - 動作：bWarned = true，播放 Warning。
- **結算**：
  - 條件：尚未播放結算音，而且「失敗」或「完成而且沒有下一關」。
  - 動作：
    1. bResultPlayed = true
    2. 音樂 FadeOut 0.8 秒
    3. 失敗播放 Failure，通關播放 Victory
- 兩個旗標都屬於這個 Actor。按 R 或重新挑戰會重新載入關卡，產生新的 AudioManager，旗標自然重設，每一輪都只播放一次。

## 檔案

| 項目 | 位置 |
|---|---|
| PNG（14 張） | `png/` |
| SVG（同內容，可無限放大） | `svg/` |
| 原始節點資料 | `_data/` |
