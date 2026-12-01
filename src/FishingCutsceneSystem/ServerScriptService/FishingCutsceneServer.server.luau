--!strict
--[[
	FishingCutsceneServer.server.luau
	Server-authoritative bridge ensuring `TriggerFishingReveal` RemoteEvent exists and exposing
	a clean BindableFunction / helper pattern so your existing server fishing rod script can
	trigger validated RNG reveal cutscenes safely without ever trusting client odds.
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local SystemRoot = ReplicatedStorage:WaitForChild("FishingCutsceneSystem")
local ConfigFolder = SystemRoot:WaitForChild("Config")
local FishCatalogConfig = require(ConfigFolder:WaitForChild("FishCatalogConfig"))

local remotesFolder = SystemRoot:FindFirstChild("Remotes")
if not remotesFolder then
	remotesFolder = Instance.new("Folder")
	remotesFolder.Name = "Remotes"
	remotesFolder.Parent = SystemRoot
end

local triggerRemote = remotesFolder:FindFirstChild("TriggerFishingReveal") :: RemoteEvent?
if not triggerRemote then
	local r = Instance.new("RemoteEvent")
	r.Name = "TriggerFishingReveal"
	r.Parent = remotesFolder
	triggerRemote = r
end

-- Server-to-Server BindableEvent so any existing ServerScript (e.g. FishingRodServer) can fire:
--   ReplicatedStorage.FishingCutsceneSystem.Remotes.ServerFireReveal:Fire(player, "CelestialKoi", 100000)
local serverBindable = remotesFolder:FindFirstChild("ServerFireReveal") :: BindableEvent?
if not serverBindable then
	local b = Instance.new("BindableEvent")
	b.Name = "ServerFireReveal"
	b.Parent = remotesFolder
	serverBindable = b
end

-- Simple per-player cooldown to prevent accidental double-triggers from rapid casts
local lastTriggerAt: { [Player]: number } = {}
local MIN_INTERVAL_SEC = 1.0

if serverBindable and triggerRemote then
	serverBindable.Event:Connect(function(player: any, fishId: any, rolledOdds: any, weightKg: any)
		if typeof(player) ~= "Instance" or not player:IsA("Player") then
			return
		end
		if type(fishId) ~= "string" then
			return
		end
		local now = os.clock()
		if lastTriggerAt[player] and (now - lastTriggerAt[player]) < MIN_INTERVAL_SEC then
			return
		end
		lastTriggerAt[player] = now

		local fish = FishCatalogConfig.GetFish(fishId)
		local safeOdds = if type(rolledOdds) == "number" and rolledOdds >= 1 and rolledOdds == rolledOdds
			then rolledOdds
			else fish.DefaultOdds
		local safeWeight = if type(weightKg) == "number" and weightKg > 0 and weightKg == weightKg
			then weightKg
			else FishCatalogConfig.RollWeightKg(fish)

		triggerRemote:FireClient(player, fish.Id, safeOdds, safeWeight)
	end)
end
