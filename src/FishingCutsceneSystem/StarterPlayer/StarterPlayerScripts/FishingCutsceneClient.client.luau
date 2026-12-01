--!strict
--[[
	FishingCutsceneClient.client.luau
	Client entrypoint (StarterPlayer/StarterPlayerScripts):
	  1. Listens to `ReplicatedStorage.FishingCutsceneSystem.Remotes.TriggerFishingReveal`
	     fired by the server after a validated catch roll.
	  2. Binds instant Studio manual debug hotkeys (respecting gameProcessedEvent!) so you can
	     test every rarity tier immediately without automated playtesting:
	       [G] = Full 10-second 1 IN 100,000 CELESTIAL!! Celestial Koi Leviathan roll
	       [H] = Mid-tier 1 IN 1,000 EPIC!! Gilded Razor Swordfish roll
	       [J] = Common 1 IN 10 UNCOMMON! Sunlit Valley Bass roll
	       [K] = Ultra-Secret 1 IN 100Qi CELESTIAL!! showcase roll
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local UserInputService = game:GetService("UserInputService")

local SystemRoot = ReplicatedStorage:WaitForChild("FishingCutsceneSystem")
local Modules = SystemRoot:WaitForChild("Modules")
local Remotes = SystemRoot:WaitForChild("Remotes")

local CutsceneController = require(Modules:WaitForChild("CutsceneController"))
local TriggerFishingReveal = Remotes:WaitForChild("TriggerFishingReveal") :: RemoteEvent

-- Toggle false before publishing to disable keyboard debug hotkeys in live servers!
local ENABLE_DEBUG_HOTKEYS = true

-- 1. Production Server -> Client Reveal Event Listener
TriggerFishingReveal.OnClientEvent:Connect(function(fishId: any, rolledOdds: any, weightKg: any)
	if type(fishId) ~= "string" or type(rolledOdds) ~= "number" then
		return
	end
	local safeWeight = if type(weightKg) == "number" and weightKg > 0 then weightKg else nil
	task.spawn(function()
		CutsceneController.PlayRoll(fishId, rolledOdds, {
			WeightKg = safeWeight,
		})
	end)
end)

-- 2. Manual Studio Test Hotkeys (zero automated playtest overhead!)
if ENABLE_DEBUG_HOTKEYS then
	UserInputService.InputBegan:Connect(function(input: InputObject, gameProcessed: boolean)
		if gameProcessed then
			return
		end
		if CutsceneController.IsPlaying() then
			return
		end

		if input.KeyCode == Enum.KeyCode.G then
			-- Full 10-second 1 IN 100,000 CELESTIAL!! Celestial Koi Leviathan roll
			task.spawn(function()
				CutsceneController.PlayRoll("CelestialKoi", 100_000, { WeightKg = 482.5 })
			end)
		elseif input.KeyCode == Enum.KeyCode.H then
			-- Mid-tier 1 IN 1,000 EPIC!! Gilded Razor Swordfish roll
			task.spawn(function()
				CutsceneController.PlayRoll("EpicSwordfish", 1_000, { WeightKg = 114.2 })
			end)
		elseif input.KeyCode == Enum.KeyCode.J then
			-- Quick low-tier 1 IN 10 UNCOMMON! Bass roll
			task.spawn(function()
				CutsceneController.PlayRoll("UncommonBass", 10, { WeightKg = 5.4 })
			end)
		elseif input.KeyCode == Enum.KeyCode.K then
			-- Ultra-Secret 1 IN 100Qi CELESTIAL!! showcase (matches reference image!)
			task.spawn(function()
				CutsceneController.PlayRoll("CelestialKoi", 1e20, { WeightKg = 999.9 })
			end)
		end
	end)
end
