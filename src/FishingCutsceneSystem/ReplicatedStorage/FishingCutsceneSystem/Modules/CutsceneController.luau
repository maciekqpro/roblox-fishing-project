--!strict
--[[
	CutsceneController.luau
	Master state-machine orchestrator for the AAA 10-Second Escalating Fishing RNG Cutscene
	("THE HEAVENS HAVE CHOSEN YOU" / 1 IN 1 -> 1 IN 100,000+ & CELESTIAL!!).

	Features:
	  - Strict debounce guard (`isPlaying`) preventing double-triggers
	  - Dynamic stop-at-rolled-tier scaling (common catches stay snappy while 1/100,000+
	    unleashes the complete 7-phase 10.0s escalation + 3.5s grand reveal!)
	  - Full Maid/Trove cleanup guaranteeing ZERO leaked connections, threads, models,
	    lights, tweens, highlights, or sounds on normal end, skip, or character death/reset!
	  - Clean public API: `CutsceneController.PlayRoll(fishId: string, rolledOdds: number, options?)`
]]

local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local StarterGui = game:GetService("StarterGui")

local RarityTiersConfig = require(script.Parent.Parent.Config.RarityTiersConfig)
local FishCatalogConfig = require(script.Parent.Parent.Config.FishCatalogConfig)
local CameraDirector = require(script.Parent.CameraDirector)
local EnvironmentDirector = require(script.Parent.EnvironmentDirector)
local SilhouetteDirector = require(script.Parent.SilhouetteDirector)
local VFXDirector = require(script.Parent.VFXDirector)
local UIDirector = require(script.Parent.UIDirector)
local AudioDirector = require(script.Parent.AudioDirector)

export type RollOptions = {
	StageCFrame: CFrame?,
	WeightKg: number?,
	ExactTimeline: boolean?, -- force full 10s build even if testing custom odds
}

local CutsceneController = {}

local _isPlaying = false
local _cancelRequested = false
local _claimRequested = false

-- Lightweight Maid / Trove cleanup registry (zero external dependencies)
type CleanupTask = RBXScriptConnection | Instance | thread | (() -> ())

local function createMaid()
	local tasks: { CleanupTask } = {}
	return {
		Add = function(item: CleanupTask)
			table.insert(tasks, item)
			return item
		end,
		DoCleaning = function()
			for i = #tasks, 1, -1 do
				local t = tasks[i]
				tasks[i] = nil
				if typeof(t) == "RBXScriptConnection" then
					t:Disconnect()
				elseif typeof(t) == "Instance" then
					if t.Parent then
						t:Destroy()
					end
				elseif typeof(t) == "thread" then
					pcall(task.cancel, t)
				elseif type(t) == "function" then
					pcall(t)
				end
			end
		end,
	}
end

local function computeStageOrigin(customCF: CFrame?): CFrame
	if customCF then
		return customCF
	end
	-- Optional dedicated Studio stage anchor named "FishingRevealStage" in Workspace!
	local anchor = workspace:FindFirstChild("FishingRevealStage", true)
	if anchor and anchor:IsA("BasePart") then
		return CFrame.new(anchor.Position) * (anchor.CFrame - anchor.CFrame.Position)
	end

	-- Otherwise stage cleanly 16 studs in front of the player looking toward bright open sky/lake!
	local player = Players.LocalPlayer
	local char = if player then player.Character else nil
	local hrp = if char then char:FindFirstChild("HumanoidRootPart") else nil
	if hrp and hrp:IsA("BasePart") then
		local lookXZ = Vector3.new(hrp.CFrame.LookVector.X, 0, hrp.CFrame.LookVector.Z)
		if lookXZ.Magnitude < 0.01 then
			lookXZ = Vector3.new(0, 0, -1)
		else
			lookXZ = lookXZ.Unit
		end
		local stagePos = hrp.Position + lookXZ * 16 - Vector3.new(0, 2.5, 0)
		-- Face camera (-Z points away from camera toward horizon so camera sits at +Z looking at stage)
		return CFrame.lookAt(stagePos, stagePos + lookXZ)
	end

	return CFrame.new(0, 2, 0)
end

local function setCharacterAnchored(anchored: boolean): (() -> ())
	local player = Players.LocalPlayer
	local char = if player then player.Character else nil
	local hrp = if char then char:FindFirstChild("HumanoidRootPart") else nil
	if hrp and hrp:IsA("BasePart") then
		local prevAnchored = hrp.Anchored
		hrp.Anchored = anchored
		return function()
			if hrp.Parent then
				hrp.Anchored = prevAnchored
			end
		end
	end
	return function() end
end

local function logLerp(startVal: number, endVal: number, alpha: number): number
	local a = math.log10(math.max(1, startVal))
	local b = math.log10(math.max(1, endVal))
	return 10 ^ (a + (b - a) * math.clamp(alpha, 0, 1))
end

function CutsceneController.IsPlaying(): boolean
	return _isPlaying
end

function CutsceneController.Cancel()
	_cancelRequested = true
	_claimRequested = true
end

function CutsceneController.PlayRoll(fishId: string, rolledOdds: number, options: RollOptions?)
	if _isPlaying then
		return
	end
	_isPlaying = true
	_cancelRequested = false
	_claimRequested = false

	local opts: RollOptions = options or {}
	local finalFish = FishCatalogConfig.GetFish(fishId)
	local safeOdds = math.max(1, rolledOdds or finalFish.DefaultOdds)
	local finalTier = RarityTiersConfig.GetTierForOdds(safeOdds)
	local weightKg = opts.WeightKg or FishCatalogConfig.RollWeightKg(finalFish)

	-- Number of anticipation escalation phases (1..5):
	-- Tier 1 -> 1 phase; Tier 2 -> 2; Tier 3 -> 3; Tier 4 -> 4; Tier 5 & 6 -> full 5 escalating phases (~9.2s)!
	local maxEscalationIndex = math.clamp(finalTier.Index, 1, 5)
	local stageOrigin = computeStageOrigin(opts.StageCFrame)

	local maid = createMaid()

	-- Dedicated workspace container guaranteed destroyed cleanly on end/reset
	local stageFolder = Instance.new("Folder")
	stageFolder.Name = "FishingCutsceneActiveStage"
	stageFolder.Parent = workspace
	maid.Add(stageFolder)

	-- Anchor player safely & hide default Roblox CoreGui clutter cleanly
	maid.Add(setCharacterAnchored(true))
	pcall(function()
		StarterGui:SetCoreGuiEnabled(Enum.CoreGuiType.Backpack, false)
		StarterGui:SetCoreGuiEnabled(Enum.CoreGuiType.PlayerList, false)
	end)
	maid.Add(function()
		pcall(function()
			StarterGui:SetCoreGuiEnabled(Enum.CoreGuiType.Backpack, true)
			StarterGui:SetCoreGuiEnabled(Enum.CoreGuiType.PlayerList, true)
		end)
	end)

	-- Safety guard: auto-clean if player dies/resets mid-cutscene!
	local player = Players.LocalPlayer
	if player and player.Character then
		local hum = player.Character:FindFirstChildOfClass("Humanoid")
		if hum then
			maid.Add(hum.Died:Connect(function()
				_cancelRequested = true
				_claimRequested = true
			end))
		end
	end

	-- Spin up all 6 specialized directors
	local camDir = CameraDirector.new()
	local envDir = EnvironmentDirector.new()
	local silDir = SilhouetteDirector.new(stageFolder, stageOrigin)
	local vfxDir = VFXDirector.new(stageFolder, stageOrigin)
	local audDir = AudioDirector.new()
	local uiDir = UIDirector.new(
		function()
			_cancelRequested = true
		end,
		function()
			_claimRequested = true
		end
	)

	maid.Add(function()
		camDir:Stop(true)
	end)
	maid.Add(function()
		envDir:Restore(RarityTiersConfig.TIMELINE.RESTORE_LIGHTING_DURATION)
	end)
	maid.Add(function()
		silDir:Destroy()
	end)
	maid.Add(function()
		vfxDir:Destroy()
	end)
	maid.Add(function()
		audDir:StopAll()
	end)
	maid.Add(function()
		uiDir:Destroy()
	end)

	local function waitCancellable(seconds: number): boolean
		local t = 0
		while t < seconds do
			if _cancelRequested then
				return false
			end
			t += RunService.RenderStepped:Wait()
		end
		return true
	end

	local ok, err = pcall(function()
		-- =====================================================================
		-- PHASE 0: CAST TRANSITION & STAGE LOCK (0.00s - 0.60s)
		-- =====================================================================
		envDir:Snapshot()
		camDir:Start(stageOrigin)
		audDir:PlayCastSplash()
		vfxDir:SpawnStagePuddle(RarityTiersConfig.GetTierByIndex(1))
		envDir:ApplyProfile(RarityTiersConfig.GetTierByIndex(1).Lighting, 0.45)

		if not waitCancellable(RarityTiersConfig.TIMELINE.CAST_TRANSITION_END) then
			return
		end

		-- =====================================================================
		-- PHASES 1 -> maxEscalationIndex: LOGARITHMIC ESCALATING ROLL (0.60s -> 9.20s)
		-- =====================================================================
		uiDir:ShowCounter()

		for tierIdx = 1, maxEscalationIndex do
			if _cancelRequested then
				break
			end

			local tier = RarityTiersConfig.GetTierByIndex(tierIdx)
			local isFinalEscalationStep = (tierIdx == maxEscalationIndex)
			local phaseDuration = tier.EndTime - tier.StartTime

			-- Target odds for this phase: climbs cleanly to actual rolledOdds on the final escalation phase!
			local phaseStartOdds = tier.MinOdds
			local phaseEndOdds = if isFinalEscalationStep then safeOdds else tier.TargetOdds

			-- 1. Tier-Up Impact!
			silDir:ShowSilhouetteForTier(tier)
			uiDir:SetCounterTier(tier)
			vfxDir:EscalateToTier(tier)
			envDir:ApplyProfile(tier.Lighting, 0.55)
			audDir:PlayTierUp(tierIdx, tier.LightningCount > 0)
			if tierIdx >= 2 then
				audDir:StartOrEscalateDrone(tierIdx)
			end

			-- Camera punch, pull-in, drift & trauma per tier
			camDir:SetTargetDistance(tier.CameraDistance)
			camDir:PunchFOV(tier.CameraPunchFOV, tier.CameraFOV)
			camDir:AddTrauma(tier.CameraShakeTrauma, if tierIdx >= 5 then 0.85 else 1.55)
			if tierIdx >= 3 then
				camDir:SetDrift(4.0, 0.7 + tierIdx * 0.12)
			end
			if tier.ImpactFlashDuration > 0 then
				uiDir:TriggerImpactFlash(0.45 + tierIdx * 0.08, tier.ImpactFlashDuration, 0.18, tier.LightningColor)
				envDir:TriggerImpactSpike(0.28, 0.55, tier.ImpactFlashDuration)
			end
			if tierIdx >= 5 then
				uiDir:SetSpeedLinesVisible(true)
			end

			-- Schedule extra lightning barrage strikes inside Phases 4 & 5 (e.g. 8.10s & 8.75s!)
			for _, strikeAbsTime in tier.ExtraStrikeTimes do
				local relDelay = strikeAbsTime - tier.StartTime
				if relDelay > 0.05 and relDelay < phaseDuration then
					maid.Add(task.delay(relDelay, function()
						if _cancelRequested then
							return
						end
						vfxDir:SpawnLightningStrike(tier.LightningColor, 2, tier.SilhouetteHoverHeight)
						vfxDir:SpawnShockwave(tier.LightningColor, 3.6, 0.45)
						camDir:AddTrauma(0.72, 1.3)
						uiDir:TriggerImpactFlash(0.55, 0.04, 0.14, tier.LightningColor)
						audDir:PlayTierUp(tierIdx, true)
					end))
				end
			end

			-- Smooth logarithmic counter roll + rhythmic marimba/tick audio + heartbeat pulses
			local phaseElapsed = 0
			local nextTickAt = 0
			local nextBeatAt = 0.40
			while phaseElapsed < phaseDuration do
				if _cancelRequested then
					break
				end
				local dt = RunService.RenderStepped:Wait()
				phaseElapsed += dt
				local alpha = math.clamp(phaseElapsed / phaseDuration, 0, 1)
				-- Slight ease-out acceleration feel
				local curvedAlpha = alpha ^ 0.92
				local displayVal = logLerp(phaseStartOdds, phaseEndOdds, curvedAlpha)
				uiDir:UpdateRollingOdds(displayVal, phaseEndOdds <= 100_000)

				if phaseElapsed >= nextTickAt then
					audDir:PlayRollTick(tierIdx, alpha)
					nextTickAt += tier.TickInterval
				end
				if tierIdx >= 4 and phaseElapsed >= nextBeatAt then
					audDir:PlayHeartbeat(0.55 + alpha * 0.4, false)
					nextBeatAt += if tierIdx == 5 then 0.28 else 0.40
				end
				if tierIdx >= 5 then
					camDir:SetContinuousShake(0.35 + alpha * 0.40)
				end
			end
		end

		if not _cancelRequested then
			-- Lock final counter cleanly onto exact rolled odds
			uiDir:UpdateRollingOdds(safeOdds, safeOdds <= 100_000)

			-- =================================================================
			-- PHASE 6: THE TENSION SILENCE / IMPLOSION (9.20s - 9.75s)
			-- =================================================================
			local implosionDuration = if finalTier.Index >= 4 then (RarityTiersConfig.TIMELINE.REVEAL_TIME - RarityTiersConfig.TIMELINE.IMPLOSION_START) else 0.30
			audDir:PlayImplosionSilence()
			vfxDir:TriggerImplosion()
			silDir:StartImplosion()
			camDir:SetTargetFOV(52) -- tight breathless zoom-in!
			camDir:SetTargetDistance(10.8)

			waitCancellable(implosionDuration)
		end

		-- =====================================================================
		-- PHASE 7: THE GRAND HEAVENLY REVEAL (9.75s - 13.50s+)
		-- (Always runs even if user hit Skip so they still see & claim their fish!)
		-- =====================================================================
		_cancelRequested = false

		-- Pure White-Gold Impact Flash Frame (0.08s hold -> 0.45s fade)
		uiDir:TriggerImpactFlash(
			1.0,
			RarityTiersConfig.TIMELINE.IMPACT_FLASH_HOLD,
			RarityTiersConfig.TIMELINE.IMPACT_FLASH_FADE,
			Color3.fromRGB(255, 253, 240)
		)
		envDir:TriggerImpactSpike(0.55, 1.15, RarityTiersConfig.TIMELINE.IMPACT_FLASH_HOLD)

		-- Explosive FOV Punch (52 -> 84 -> 72 spring settle) + Max Trauma 1.0 decaying over 0.85s!
		camDir:PunchFOV(finalTier.CameraPunchFOV, finalTier.CameraFOV)
		camDir:SetTargetDistance(finalTier.CameraDistance)
		camDir:AddTrauma(finalTier.CameraShakeTrauma, 1.15)
		camDir:EnableRevealOrbit(true)

		-- Swap silhouette -> Full-color Radiant 3D Fish + AAA VFX Explosion + Triumphant Sky!
		silDir:RevealFullFish(finalFish.Id, finalTier)
		vfxDir:TriggerGrandReveal(finalTier)
		envDir:ApplyProfile(if finalTier.Index >= 5 then RarityTiersConfig.REVEAL_LIGHTING else finalTier.Lighting, 0.40)
		audDir:PlayGrandRevealClimax(finalTier.Index)

		-- Pop Epic 3-Line Stacked Reveal Typography ("THE HEAVENS HAVE CHOSEN YOU" / "1 IN X" / "CELESTIAL!!")
		uiDir:ShowGrandRevealBanner(finalTier, safeOdds, finalFish.DisplayName, weightKg)

		-- Extra dramatic crackling golden sky bolts during Celestial showcase
		if finalTier.Index >= 6 then
			maid.Add(task.delay(0.75, function()
				if not _claimRequested then
					vfxDir:SpawnLightningStrike(Color3.fromRGB(255, 245, 140), 2, 6.0)
				end
			end))
			maid.Add(task.delay(1.85, function()
				if not _claimRequested then
					vfxDir:SpawnLightningStrike(Color3.fromRGB(255, 240, 120), 1, 6.5)
				end
			end))
		end

		-- Hold showcase for 2.0s before unlocking "Click anywhere to claim", auto-closing cleanly if idle
		local revealElapsed = 0
		local unlocked = false
		while revealElapsed < RarityTiersConfig.TIMELINE.REVEAL_AUTO_END_DELAY do
			if unlocked and _claimRequested then
				break
			end
			revealElapsed += RunService.RenderStepped:Wait()
			if not unlocked and revealElapsed >= RarityTiersConfig.TIMELINE.CLICK_UNLOCK_DELAY then
				unlocked = true
				uiDir:UnlockClickToClaim()
			end
		end
	end)

	if not ok then
		warn(`[FishingCutsceneSystem] Cutscene error recovered cleanly: {err}`)
	end

	-- Guaranteed zero-leak Maid cleanup
	maid.DoCleaning()
	_isPlaying = false
end

return CutsceneController
