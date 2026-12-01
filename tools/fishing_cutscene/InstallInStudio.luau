--!strict
--[[
  ONE-CLICK ROBLOX STUDIO INSTALLER (Paste in Studio Command Bar -> Enter)
  Installs the entire FishingCutsceneSystem cleanly into ReplicatedStorage,
  ServerScriptService, and StarterPlayerScripts. Press Play -> Press G / H / J / K!
]]
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")
local StarterPlayer = game:GetService("StarterPlayer")
local StarterPlayerScripts = StarterPlayer:WaitForChild("StarterPlayerScripts")

local function getOrCreate(parent: Instance, className: string, name: string): Instance
	local existing = parent:FindFirstChild(name)
	if existing and existing.ClassName == className then
		return existing
	end
	if existing then
		existing:Destroy()
	end
	local inst = Instance.new(className)
	inst.Name = name
	inst.Parent = parent
	return inst
end

local root = getOrCreate(ReplicatedStorage, "Folder", "FishingCutsceneSystem")
local cfgFolder = getOrCreate(root, "Folder", "Config")
local modFolder = getOrCreate(root, "Folder", "Modules")
local assetsFolder = getOrCreate(root, "Folder", "Assets")
getOrCreate(assetsFolder, "Folder", "FishModels")
getOrCreate(assetsFolder, "Folder", "VFXMeshes")
getOrCreate(assetsFolder, "Folder", "UI")
local remFolder = getOrCreate(root, "Folder", "Remotes")
getOrCreate(remFolder, "RemoteEvent", "TriggerFishingReveal")
getOrCreate(remFolder, "BindableEvent", "ServerFireReveal")

local function writeScript(parent: Instance, className: string, name: string, src: string)
	local sc = getOrCreate(parent, className, name) :: LuaSourceContainer
	(sc :: any).Source = src
end

writeScript(cfgFolder, "ModuleScript", "RarityTiersConfig", [=[
--!strict
--[[
	RarityTiersConfig.luau
	Complete escalating rarity ladder (Tier 1: 1/1 -> Tier 6: 1/100,000+ & Celestial / 100Qi),
	including colors, UI gradients, stroke tints, timeline windows, lighting escalation profiles,
	VFX intensities, lightning counts, and audio pitch curves.
]]

export type LightingProfile = {
	ClockTime: number,
	Brightness: number,
	Ambient: Color3,
	OutdoorAmbient: Color3,
	ColorShiftTop: Color3,
	BloomIntensity: number,
	BloomSize: number,
	BloomThreshold: number,
	Saturation: number,
	Contrast: number,
	TintColor: Color3,
	AtmosphereDensity: number,
	AtmosphereHaze: number,
	AtmosphereColor: Color3,
	AtmosphereDecay: Color3,
	AtmosphereGlare: number,
}

export type RarityTier = {
	Index: number,
	Id: string,
	DisplayTitle: string,
	Subtitle: string,
	MinOdds: number,
	TargetOdds: number,
	StartTime: number,
	EndTime: number,
	CounterColor: Color3,
	CounterGradientTop: Color3,
	CounterGradientBottom: Color3,
	StrokeColor: Color3,
	TitleGradientTop: Color3,
	TitleGradientBottom: Color3,
	RimOutlineColor: Color3,
	PuddleCoreColor: Color3,
	PuddleOuterColor: Color3,
	OrbColor: Color3,
	LightningColor: Color3,
	LightningCount: number,
	ExtraStrikeTimes: { number },
	CameraDistance: number,
	CameraFOV: number,
	CameraShakeTrauma: number,
	CameraPunchFOV: number,
	ImpactFlashDuration: number,
	SilhouetteHoverHeight: number,
	SilhouetteWobbleSpeed: number,
	SilhouetteWobbleAmp: number,
	PuddleScale: number,
	TickInterval: number,
	AudioBasePitch: number,
	DefaultFishId: string,
	Lighting: LightingProfile,
}

local RarityTiersConfig = {}

-- Master 10-second timeline landmarks (matches specification Phases 0-7)
RarityTiersConfig.TIMELINE = table.freeze({
	CAST_TRANSITION_END = 0.60,
	IMPLOSION_START = 9.20,
	IMPLOSION_FREEZE_DURATION = 0.10,
	REVEAL_TIME = 9.75,
	IMPACT_FLASH_HOLD = 0.08,
	IMPACT_FLASH_FADE = 0.45,
	CLICK_UNLOCK_DELAY = 2.00, -- unlocks "Click anywhere to claim" 2.0s after reveal
	REVEAL_AUTO_END_DELAY = 6.50, -- generous auto-end fallback if player doesn't click
	RESTORE_LIGHTING_DURATION = 0.80,
})

-- Triumphant Phase 7 Reveal Lighting (matches watermarked_img_7478829569669355988.jpg)
RarityTiersConfig.REVEAL_LIGHTING = table.freeze({
	ClockTime = 13.4,
	Brightness = 4.2,
	Ambient = Color3.fromRGB(142, 178, 224),
	OutdoorAmbient = Color3.fromRGB(165, 205, 245),
	ColorShiftTop = Color3.fromRGB(255, 244, 198),
	BloomIntensity = 1.10,
	BloomSize = 28,
	BloomThreshold = 0.90,
	Saturation = 0.24,
	Contrast = 0.12,
	TintColor = Color3.fromRGB(255, 252, 242),
	AtmosphereDensity = 0.20,
	AtmosphereHaze = 0.35,
	AtmosphereColor = Color3.fromRGB(122, 215, 255),
	AtmosphereDecay = Color3.fromRGB(18, 148, 255),
	AtmosphereGlare = 0.65,
}) :: LightingProfile

-- Ordered escalating ladder (Index 1 -> 6)
RarityTiersConfig.TIERS = {
	-- TIER 1 (0.60s - 2.20s): 1 IN 1 -> 1 IN 10
	{
		Index = 1,
		Id = "Common",
		DisplayTitle = "COMMON!",
		Subtitle = "YOU CAUGHT A FISH",
		MinOdds = 1,
		TargetOdds = 10,
		StartTime = 0.60,
		EndTime = 2.20,
		CounterColor = Color3.fromRGB(76, 255, 94), -- #4CFF5E
		CounterGradientTop = Color3.fromRGB(175, 255, 165),
		CounterGradientBottom = Color3.fromRGB(52, 224, 78),
		StrokeColor = Color3.fromRGB(18, 36, 18),
		TitleGradientTop = Color3.fromRGB(150, 255, 160),
		TitleGradientBottom = Color3.fromRGB(48, 210, 74),
		RimOutlineColor = Color3.fromRGB(108, 255, 138),
		PuddleCoreColor = Color3.fromRGB(108, 92, 231), -- #6C5CE7
		PuddleOuterColor = Color3.fromRGB(74, 185, 255),
		OrbColor = Color3.fromRGB(150, 225, 255),
		LightningColor = Color3.fromRGB(180, 245, 255),
		LightningCount = 0,
		ExtraStrikeTimes = {},
		CameraDistance = 14.0,
		CameraFOV = 68,
		CameraShakeTrauma = 0.12,
		CameraPunchFOV = 70,
		ImpactFlashDuration = 0.0,
		SilhouetteHoverHeight = 3.0,
		SilhouetteWobbleSpeed = 3.5,
		SilhouetteWobbleAmp = 0.18,
		PuddleScale = 1.00,
		TickInterval = 0.11,
		AudioBasePitch = 0.92,
		DefaultFishId = "CommonMinnow",
		Lighting = {
			ClockTime = 13.5,
			Brightness = 3.1,
			Ambient = Color3.fromRGB(122, 152, 195),
			OutdoorAmbient = Color3.fromRGB(145, 182, 225),
			ColorShiftTop = Color3.fromRGB(255, 248, 228),
			BloomIntensity = 0.40,
			BloomSize = 18,
			BloomThreshold = 1.20,
			Saturation = 0.08,
			Contrast = 0.04,
			TintColor = Color3.fromRGB(255, 255, 255),
			AtmosphereDensity = 0.24,
			AtmosphereHaze = 0.40,
			AtmosphereColor = Color3.fromRGB(130, 215, 255),
			AtmosphereDecay = Color3.fromRGB(61, 174, 255),
			AtmosphereGlare = 0.20,
		},
	},

	-- TIER 2 (2.20s - 3.80s): 1 IN 10 -> 1 IN 100
	{
		Index = 2,
		Id = "Uncommon",
		DisplayTitle = "UNCOMMON!",
		Subtitle = "SOMETHING IS BITING...",
		MinOdds = 10,
		TargetOdds = 100,
		StartTime = 2.20,
		EndTime = 3.80,
		CounterColor = Color3.fromRGB(0, 229, 255), -- #00E5FF
		CounterGradientTop = Color3.fromRGB(168, 248, 255),
		CounterGradientBottom = Color3.fromRGB(0, 194, 255),
		StrokeColor = Color3.fromRGB(8, 34, 48),
		TitleGradientTop = Color3.fromRGB(145, 248, 255),
		TitleGradientBottom = Color3.fromRGB(0, 182, 255),
		RimOutlineColor = Color3.fromRGB(36, 232, 255),
		PuddleCoreColor = Color3.fromRGB(155, 81, 224), -- #9B51E0
		PuddleOuterColor = Color3.fromRGB(0, 218, 255),
		OrbColor = Color3.fromRGB(166, 118, 255),
		LightningColor = Color3.fromRGB(145, 245, 255),
		LightningCount = 0,
		ExtraStrikeTimes = {},
		CameraDistance = 13.7,
		CameraFOV = 68,
		CameraShakeTrauma = 0.25,
		CameraPunchFOV = 73,
		ImpactFlashDuration = 0.03,
		SilhouetteHoverHeight = 3.25,
		SilhouetteWobbleSpeed = 4.6,
		SilhouetteWobbleAmp = 0.22,
		PuddleScale = 1.20,
		TickInterval = 0.095,
		AudioBasePitch = 1.05,
		DefaultFishId = "UncommonBass",
		Lighting = {
			ClockTime = 14.2,
			Brightness = 3.0,
			Ambient = Color3.fromRGB(110, 146, 205),
			OutdoorAmbient = Color3.fromRGB(130, 174, 232),
			ColorShiftTop = Color3.fromRGB(220, 248, 255),
			BloomIntensity = 0.52,
			BloomSize = 20,
			BloomThreshold = 1.12,
			Saturation = 0.15,
			Contrast = 0.06,
			TintColor = Color3.fromRGB(246, 252, 255),
			AtmosphereDensity = 0.27,
			AtmosphereHaze = 0.55,
			AtmosphereColor = Color3.fromRGB(92, 198, 255),
			AtmosphereDecay = Color3.fromRGB(38, 146, 255),
			AtmosphereGlare = 0.28,
		},
	},

	-- TIER 3 (3.80s - 5.50s): 1 IN 100 -> 1 IN 1,000 (FIRST SKY LIGHTNING!)
	{
		Index = 3,
		Id = "Rare",
		DisplayTitle = "RARE!!",
		Subtitle = "THE DEPTHS ARE STIRRING",
		MinOdds = 100,
		TargetOdds = 1_000,
		StartTime = 3.80,
		EndTime = 5.50,
		CounterColor = Color3.fromRGB(217, 102, 255), -- #D966FF
		CounterGradientTop = Color3.fromRGB(255, 190, 255),
		CounterGradientBottom = Color3.fromRGB(204, 62, 255),
		StrokeColor = Color3.fromRGB(38, 10, 52),
		TitleGradientTop = Color3.fromRGB(255, 175, 255),
		TitleGradientBottom = Color3.fromRGB(192, 46, 255),
		RimOutlineColor = Color3.fromRGB(232, 92, 255),
		PuddleCoreColor = Color3.fromRGB(255, 0, 204), -- #FF00CC
		PuddleOuterColor = Color3.fromRGB(138, 43, 226), -- #8A2BE2
		OrbColor = Color3.fromRGB(224, 56, 255),
		LightningColor = Color3.fromRGB(238, 180, 255),
		LightningCount = 1,
		ExtraStrikeTimes = {},
		CameraDistance = 12.6,
		CameraFOV = 69,
		CameraShakeTrauma = 0.45,
		CameraPunchFOV = 75,
		ImpactFlashDuration = 0.05,
		SilhouetteHoverHeight = 3.65,
		SilhouetteWobbleSpeed = 6.2,
		SilhouetteWobbleAmp = 0.25,
		PuddleScale = 1.38,
		TickInterval = 0.08,
		AudioBasePitch = 1.18,
		DefaultFishId = "RareAnglerfish",
		Lighting = {
			ClockTime = 16.4,
			Brightness = 2.45,
			Ambient = Color3.fromRGB(88, 104, 196),
			OutdoorAmbient = Color3.fromRGB(98, 128, 225),
			ColorShiftTop = Color3.fromRGB(190, 175, 255),
			BloomIntensity = 0.30,
			BloomSize = 16,
			BloomThreshold = 1.45,
			Saturation = 0.18,
			Contrast = 0.08,
			TintColor = Color3.fromRGB(242, 236, 255),
			AtmosphereDensity = 0.28,
			AtmosphereHaze = 0.70,
			AtmosphereColor = Color3.fromRGB(62, 132, 255),
			AtmosphereDecay = Color3.fromRGB(26, 102, 255), -- #1A66FF royal-cobalt
			AtmosphereGlare = 0.25,
		},
	},

	-- TIER 4 (5.50s - 7.30s): 1 IN 1,000 -> 1 IN 10,000 (DOUBLE GOLDEN LIGHTNING!)
	{
		Index = 4,
		Id = "Epic",
		DisplayTitle = "EPIC!!",
		Subtitle = "GOLDEN ENERGY SURGES",
		MinOdds = 1_000,
		TargetOdds = 10_000,
		StartTime = 5.50,
		EndTime = 7.30,
		CounterColor = Color3.fromRGB(255, 214, 51), -- #FFD633
		CounterGradientTop = Color3.fromRGB(255, 248, 168),
		CounterGradientBottom = Color3.fromRGB(255, 196, 22),
		StrokeColor = Color3.fromRGB(46, 28, 6),
		TitleGradientTop = Color3.fromRGB(255, 246, 148),
		TitleGradientBottom = Color3.fromRGB(255, 184, 18),
		RimOutlineColor = Color3.fromRGB(255, 224, 72),
		PuddleCoreColor = Color3.fromRGB(255, 36, 206),
		PuddleOuterColor = Color3.fromRGB(168, 52, 255),
		OrbColor = Color3.fromRGB(255, 212, 68),
		LightningColor = Color3.fromRGB(255, 230, 77), -- #FFE64D
		LightningCount = 2,
		ExtraStrikeTimes = { 6.45 },
		CameraDistance = 12.1,
		CameraFOV = 70,
		CameraShakeTrauma = 0.65,
		CameraPunchFOV = 78,
		ImpactFlashDuration = 0.06,
		SilhouetteHoverHeight = 4.20,
		SilhouetteWobbleSpeed = 8.4,
		SilhouetteWobbleAmp = 0.28,
		PuddleScale = 1.56,
		TickInterval = 0.068,
		AudioBasePitch = 1.32,
		DefaultFishId = "EpicSwordfish",
		Lighting = {
			ClockTime = 16.8,
			Brightness = 2.50,
			Ambient = Color3.fromRGB(115, 118, 178),
			OutdoorAmbient = Color3.fromRGB(140, 145, 204),
			ColorShiftTop = Color3.fromRGB(255, 224, 148),
			BloomIntensity = 0.32,
			BloomSize = 16,
			BloomThreshold = 1.48,
			Saturation = 0.20,
			Contrast = 0.10,
			TintColor = Color3.fromRGB(255, 248, 236),
			AtmosphereDensity = 0.28,
			AtmosphereHaze = 0.75,
			AtmosphereColor = Color3.fromRGB(88, 162, 255),
			AtmosphereDecay = Color3.fromRGB(48, 116, 255),
			AtmosphereGlare = 0.28,
		},
	},

	-- TIER 5 (7.30s - 9.20s): 1 IN 10,000 -> 1 IN 100,000 (OVERDRIVE TRIPLE LIGHTNING BARRAGE!)
	{
		Index = 5,
		Id = "Legendary",
		DisplayTitle = "LEGENDARY!!",
		Subtitle = "THE SKY IS SPLITTING OPEN",
		MinOdds = 10_000,
		TargetOdds = 100_000,
		StartTime = 7.30,
		EndTime = 9.20,
		CounterColor = Color3.fromRGB(255, 122, 0), -- #FF7A00
		CounterGradientTop = Color3.fromRGB(255, 230, 0), -- #FFE600
		CounterGradientBottom = Color3.fromRGB(255, 108, 0), -- #FF6C00
		StrokeColor = Color3.fromRGB(38, 14, 4),
		TitleGradientTop = Color3.fromRGB(255, 238, 92),
		TitleGradientBottom = Color3.fromRGB(255, 112, 0),
		RimOutlineColor = Color3.fromRGB(255, 178, 36),
		PuddleCoreColor = Color3.fromRGB(255, 28, 224),
		PuddleOuterColor = Color3.fromRGB(255, 152, 24),
		OrbColor = Color3.fromRGB(255, 172, 46),
		LightningColor = Color3.fromRGB(255, 198, 62),
		LightningCount = 3,
		ExtraStrikeTimes = { 8.10, 8.75 },
		CameraDistance = 11.4,
		CameraFOV = 60, -- tension zoom-in!
		CameraShakeTrauma = 0.75,
		CameraPunchFOV = 79,
		ImpactFlashDuration = 0.065,
		SilhouetteHoverHeight = 4.65,
		SilhouetteWobbleSpeed = 12.5,
		SilhouetteWobbleAmp = 0.32,
		PuddleScale = 1.78,
		TickInterval = 0.055,
		AudioBasePitch = 1.48,
		DefaultFishId = "LegendaryManta",
		Lighting = {
			ClockTime = 17.2,
			Brightness = 2.55,
			Ambient = Color3.fromRGB(125, 114, 172),
			OutdoorAmbient = Color3.fromRGB(160, 142, 198),
			ColorShiftTop = Color3.fromRGB(255, 212, 128),
			BloomIntensity = 0.35,
			BloomSize = 17,
			BloomThreshold = 1.48,
			Saturation = 0.22,
			Contrast = 0.10,
			TintColor = Color3.fromRGB(255, 246, 230),
			AtmosphereDensity = 0.30,
			AtmosphereHaze = 0.80,
			AtmosphereColor = Color3.fromRGB(96, 168, 255),
			AtmosphereDecay = Color3.fromRGB(36, 98, 242),
			AtmosphereGlare = 0.30,
		},
	},

	-- TIER 6 (9.75s+ GRAND REVEAL): 1 IN 100,000+ / CELESTIAL!!
	{
		Index = 6,
		Id = "Celestial",
		DisplayTitle = "CELESTIAL!!",
		Subtitle = "THE HEAVENS HAVE CHOSEN YOU",
		MinOdds = 100_000,
		TargetOdds = 100_000,
		StartTime = 9.75,
		EndTime = 13.50,
		CounterColor = Color3.fromRGB(255, 233, 138), -- #FFE98A
		CounterGradientTop = Color3.fromRGB(255, 255, 255),
		CounterGradientBottom = Color3.fromRGB(255, 233, 138),
		StrokeColor = Color3.fromRGB(20, 14, 31), -- #140E1F
		TitleGradientTop = Color3.fromRGB(255, 241, 118), -- #FFF176
		TitleGradientBottom = Color3.fromRGB(255, 145, 0), -- #FF9100
		RimOutlineColor = Color3.fromRGB(255, 244, 150),
		PuddleCoreColor = Color3.fromRGB(255, 51, 238), -- #FF33EE
		PuddleOuterColor = Color3.fromRGB(139, 66, 255), -- #8B42FF
		OrbColor = Color3.fromRGB(212, 0, 255), -- #D400FF
		LightningColor = Color3.fromRGB(255, 242, 128),
		LightningCount = 3,
		ExtraStrikeTimes = { 10.35, 11.40 },
		CameraDistance = 13.5,
		CameraFOV = 72,
		CameraShakeTrauma = 1.00,
		CameraPunchFOV = 84,
		ImpactFlashDuration = 0.08,
		SilhouetteHoverHeight = 4.40,
		SilhouetteWobbleSpeed = 2.4,
		SilhouetteWobbleAmp = 0.45,
		PuddleScale = 1.95,
		TickInterval = 0.05,
		AudioBasePitch = 1.65,
		DefaultFishId = "CelestialKoi",
		Lighting = {
			ClockTime = 13.4,
			Brightness = 2.45,
			Ambient = Color3.fromRGB(128, 158, 202),
			OutdoorAmbient = Color3.fromRGB(148, 184, 224),
			ColorShiftTop = Color3.fromRGB(255, 240, 195),
			BloomIntensity = 0.34,
			BloomSize = 16,
			BloomThreshold = 1.50,
			Saturation = 0.20,
			Contrast = 0.10,
			TintColor = Color3.fromRGB(255, 252, 246),
			AtmosphereDensity = 0.20,
			AtmosphereHaze = 0.30,
			AtmosphereColor = Color3.fromRGB(110, 204, 255),
			AtmosphereDecay = Color3.fromRGB(18, 140, 255),
			AtmosphereGlare = 0.25,
		},
	},
} :: { RarityTier }

function RarityTiersConfig.GetTierByIndex(index: number): RarityTier
	local clamped = math.clamp(math.floor(index), 1, #RarityTiersConfig.TIERS)
	return RarityTiersConfig.TIERS[clamped]
end

function RarityTiersConfig.GetTierForOdds(odds: number): RarityTier
	local best = RarityTiersConfig.TIERS[1]
	for _, tier in RarityTiersConfig.TIERS do
		if odds >= tier.MinOdds then
			best = tier
		end
	end
	return best
end

-- Formats dynamic Roblox RNG numbers cleanly: 1, 10, 371, 3.6K, 100,000, 110.52M, 4.45B, 17.08Qa, 100Qi
local SUFFIXES = {
	{ Value = 1e18, Suffix = "Qi" },
	{ Value = 1e15, Suffix = "Qa" },
	{ Value = 1e12, Suffix = "T" },
	{ Value = 1e9, Suffix = "B" },
	{ Value = 1e6, Suffix = "M" },
	{ Value = 1e3, Suffix = "K" },
}

function RarityTiersConfig.FormatOdds(odds: number, exactBelowMillion: boolean?): string
	local val = math.max(1, odds)
	if exactBelowMillion and val < 1_000_000 then
		-- Insert crisp comma separators: e.g. 100,000 or 1,000
		local intStr = tostring(math.floor(val + 0.5))
		local formatted = intStr:reverse():gsub("(%d%d%d)", "%1,"):reverse():gsub("^,", "")
		return formatted
	end

	for _, entry in SUFFIXES do
		if val >= entry.Value then
			local scaled = val / entry.Value
			if scaled >= 100 then
				return string.format("%.0f%s", scaled, entry.Suffix)
			elseif scaled >= 10 then
				local s = string.format("%.2f", scaled):gsub("0+$", ""):gsub("%.$", "")
				return `{s}{entry.Suffix}`
			else
				local s = string.format("%.2f", scaled):gsub("0+$", ""):gsub("%.$", "")
				return `{s}{entry.Suffix}`
			end
		end
	end

	return tostring(math.floor(val + 0.5))
end

return RarityTiersConfig

]=])
writeScript(cfgFolder, "ModuleScript", "FishCatalogConfig", [=[
--!strict
--[[
	FishCatalogConfig.luau
	Fish species catalog mapping each escalating tier (1 -> 6) to its distinct 3D silhouette/reveal
	model asset name (exported as .glb in assets/models/fishing_cutscene/glb/ AND matched by
	procedural 3D fallbacks in AssetFactory.luau), display title, weight range, scale, and swim motion.
]]

export type FishEntry = {
	Id: string,
	DisplayName: string,
	TierIndex: number,
	DefaultOdds: number,
	ModelAssetName: string,
	CustomMeshId: string, -- optional rbxassetid:// override if imported as single MeshPart
	ScaleMultiplier: number,
	HoverOffsetY: number,
	RevealYawOffsetDeg: number,
	WeightRangeKg: { number },
	SwimSpeed: number,
	SwimAmplitude: number,
	PrimaryColor: Color3,
	AccentColor: Color3,
}

local FishCatalogConfig = {}

FishCatalogConfig.CATALOG = {
	CommonMinnow = {
		Id = "CommonMinnow",
		DisplayName = "EMERALD RIVER MINNOW",
		TierIndex = 1,
		DefaultOdds = 10,
		ModelAssetName = "Fish_T1_CommonMinnow",
		CustomMeshId = "",
		ScaleMultiplier = 1.0,
		HoverOffsetY = 3.8,
		RevealYawOffsetDeg = -90,
		WeightRangeKg = { 0.4, 1.8 },
		SwimSpeed = 5.5,
		SwimAmplitude = 0.14,
		PrimaryColor = Color3.fromRGB(92, 214, 116),
		AccentColor = Color3.fromRGB(140, 232, 178),
	},

	UncommonBass = {
		Id = "UncommonBass",
		DisplayName = "SUNLIT VALLEY BASS",
		TierIndex = 2,
		DefaultOdds = 100,
		ModelAssetName = "Fish_T2_UncommonBass",
		CustomMeshId = "",
		ScaleMultiplier = 1.0,
		HoverOffsetY = 4.2,
		RevealYawOffsetDeg = -90,
		WeightRangeKg = { 3.2, 8.5 },
		SwimSpeed = 4.8,
		SwimAmplitude = 0.18,
		PrimaryColor = Color3.fromRGB(46, 168, 84),
		AccentColor = Color3.fromRGB(255, 148, 54),
	},

	RareAnglerfish = {
		Id = "RareAnglerfish",
		DisplayName = "ABYSSAL LANTERN ANGLER",
		TierIndex = 3,
		DefaultOdds = 1_000,
		ModelAssetName = "Fish_T3_RareAnglerfish",
		CustomMeshId = "",
		ScaleMultiplier = 1.0,
		HoverOffsetY = 4.8,
		RevealYawOffsetDeg = -80,
		WeightRangeKg = { 18.0, 42.5 },
		SwimSpeed = 4.2,
		SwimAmplitude = 0.22,
		PrimaryColor = Color3.fromRGB(74, 32, 120),
		AccentColor = Color3.fromRGB(56, 248, 255),
	},

	EpicSwordfish = {
		Id = "EpicSwordfish",
		DisplayName = "GILDED RAZOR SWORDFISH",
		TierIndex = 4,
		DefaultOdds = 10_000,
		ModelAssetName = "Fish_T4_EpicSwordfish",
		CustomMeshId = "",
		ScaleMultiplier = 1.0,
		HoverOffsetY = 5.5,
		RevealYawOffsetDeg = -85,
		WeightRangeKg = { 78.0, 165.0 },
		SwimSpeed = 3.8,
		SwimAmplitude = 0.25,
		PrimaryColor = Color3.fromRGB(20, 96, 230),
		AccentColor = Color3.fromRGB(255, 216, 56),
	},

	LegendaryManta = {
		Id = "LegendaryManta",
		DisplayName = "CROWNED ABYSSAL MANTA-LEVIATHAN",
		TierIndex = 5,
		DefaultOdds = 50_000,
		ModelAssetName = "Fish_T5_LegendaryManta",
		CustomMeshId = "",
		ScaleMultiplier = 1.0,
		HoverOffsetY = 5.8,
		RevealYawOffsetDeg = 0,
		WeightRangeKg = { 210.0, 340.0 },
		SwimSpeed = 3.1,
		SwimAmplitude = 0.30,
		PrimaryColor = Color3.fromRGB(36, 22, 74),
		AccentColor = Color3.fromRGB(255, 132, 24),
	},

	CelestialKoi = {
		Id = "CelestialKoi",
		DisplayName = "CELESTIAL KOI LEVIATHAN",
		TierIndex = 6,
		DefaultOdds = 100_000,
		ModelAssetName = "Fish_T6_CelestialKoi",
		CustomMeshId = "",
		ScaleMultiplier = 1.08,
		HoverOffsetY = 6.0,
		RevealYawOffsetDeg = -82,
		WeightRangeKg = { 420.0, 580.0 },
		SwimSpeed = 2.6,
		SwimAmplitude = 0.36,
		PrimaryColor = Color3.fromRGB(255, 216, 59),
		AccentColor = Color3.fromRGB(28, 232, 255),
	},
} :: { [string]: FishEntry }

-- Escalating silhouette sequence used during Phases 1 -> 5 before final reveal
FishCatalogConfig.TIER_SILHOUETTE_IDS = table.freeze({
	[1] = "CommonMinnow",
	[2] = "UncommonBass",
	[3] = "RareAnglerfish",
	[4] = "EpicSwordfish",
	[5] = "LegendaryManta",
	[6] = "CelestialKoi",
})

function FishCatalogConfig.GetFish(fishId: string): FishEntry
	return FishCatalogConfig.CATALOG[fishId] or FishCatalogConfig.CATALOG.CelestialKoi
end

function FishCatalogConfig.GetFishForTier(tierIndex: number): FishEntry
	local id = FishCatalogConfig.TIER_SILHOUETTE_IDS[math.clamp(tierIndex, 1, 6)] or "CelestialKoi"
	return FishCatalogConfig.CATALOG[id]
end

function FishCatalogConfig.RollWeightKg(fish: FishEntry): number
	local lo = fish.WeightRangeKg[1] or 1.0
	local hi = fish.WeightRangeKg[2] or 10.0
	local raw = lo + math.random() * (hi - lo)
	return math.floor(raw * 10 + 0.5) / 10
end

return FishCatalogConfig

]=])
writeScript(modFolder, "ModuleScript", "AssetFactory", [=[
--!strict
--[[
	AssetFactory.luau
	Resolves imported Blender `.glb` 3D assets placed inside:
	  - ReplicatedStorage.FishingCutsceneSystem.Assets.FishModels.<ModelAssetName>
	  - ReplicatedStorage.FishingCutsceneSystem.Assets.VFXMeshes.<MeshName>
	AND ships crisp, distinct, multi-part stylized 3D Roblox fallback models for ALL 6
	escalating fish silhouettes (Minnow -> Bass -> Spiky Angler -> Swordfish -> Winged Manta
	-> Hero Celestial Koi) and ALL 7 3D VFX meshes so manual hotkey tests (`G`/`H`/`J`) look
	stunning immediately in Studio even before importing the exported `.glb` files!
]]

local FishCatalogConfig = require(script.Parent.Parent.Config.FishCatalogConfig)

local AssetFactory = {}

local ASSETS_FOLDER = script.Parent.Parent:FindFirstChild("Assets")

local function makePart(props: {
	Name: string?,
	Shape: Enum.PartType?,
	Size: Vector3,
	CFrame: CFrame,
	Color: Color3,
	Material: Enum.Material?,
	Transparency: number?,
	Reflectance: number?,
	CastShadow: boolean?,
	Parent: Instance,
}): Part
	local p = Instance.new("Part")
	p.Name = props.Name or "Part"
	local wantShape = props.Shape or Enum.PartType.Block
	local isEllipsoid = wantShape == Enum.PartType.Ball
		and (math.abs(props.Size.X - props.Size.Y) > 0.01 or math.abs(props.Size.Y - props.Size.Z) > 0.01)
	if isEllipsoid then
		-- Roblox clamps PartType.Ball to min(X,Y,Z); SpecialMesh(Sphere) preserves exact 3-axis fish proportions!
		p.Shape = Enum.PartType.Block
		local sm = Instance.new("SpecialMesh")
		sm.MeshType = Enum.MeshType.Sphere
		sm.Parent = p
	else
		p.Shape = wantShape
	end
	p.Size = props.Size
	p.CFrame = props.CFrame
	p.Color = props.Color
	p.Material = props.Material or Enum.Material.SmoothPlastic
	p.Transparency = props.Transparency or 0
	p.Reflectance = props.Reflectance or 0
	p.Anchored = true
	p.CanCollide = false
	p.CanTouch = false
	p.CanQuery = false
	p.CastShadow = if props.CastShadow ~= nil then props.CastShadow else false
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	p.Parent = props.Parent
	return p
end

local function makeWedge(props: {
	Name: string?,
	Size: Vector3,
	CFrame: CFrame,
	Color: Color3,
	Material: Enum.Material?,
	Transparency: number?,
	Parent: Instance,
}): WedgePart
	local w = Instance.new("WedgePart")
	w.Name = props.Name or "Fin"
	w.Size = props.Size
	w.CFrame = props.CFrame
	w.Color = props.Color
	w.Material = props.Material or Enum.Material.SmoothPlastic
	w.Transparency = props.Transparency or 0
	w.Anchored = true
	w.CanCollide = false
	w.CanTouch = false
	w.CanQuery = false
	w.CastShadow = false
	w.Parent = props.Parent
	return w
end

local function finalizeModel(model: Model, rootPart: BasePart): Model
	model.PrimaryPart = rootPart
	model.WorldPivot = rootPart.CFrame
	return model
end

-- =============================================================================
-- 1. PROCEDURAL 3D FALLBACK FISH BUILDERS (6 DISTINCT ESCALATING SILHOUETTES!)
-- =============================================================================

local function buildFallbackFish(fishId: string): Model
	local model = Instance.new("Model")
	model.Name = `Fish_{fishId}`

	local root = makePart({
		Name = "Root",
		Size = Vector3.new(0.4, 0.4, 0.4),
		CFrame = CFrame.new(0, 0, 0),
		Color = Color3.fromRGB(255, 255, 255),
		Transparency = 1,
		Parent = model,
	})

	if fishId == "CommonMinnow" then
		-- Tier 1 (~1.3 studs): compact cute minnow
		makePart({ Name = "Body", Shape = Enum.PartType.Ball, Size = Vector3.new(0.45, 0.55, 1.15), CFrame = CFrame.new(0, 0, 0), Color = Color3.fromRGB(92, 214, 116), Parent = model })
		makeWedge({ Name = "TailTop", Size = Vector3.new(0.08, 0.34, 0.40), CFrame = CFrame.new(0, 0.14, 0.72) * CFrame.Angles(math.rad(-20), 0, 0), Color = Color3.fromRGB(140, 232, 178), Parent = model })
		makeWedge({ Name = "TailBot", Size = Vector3.new(0.08, 0.34, 0.40), CFrame = CFrame.new(0, -0.14, 0.72) * CFrame.Angles(math.rad(20), math.rad(180), math.rad(180)), Color = Color3.fromRGB(140, 232, 178), Parent = model })
		makeWedge({ Name = "Dorsal", Size = Vector3.new(0.08, 0.28, 0.42), CFrame = CFrame.new(0, 0.34, 0.05), Color = Color3.fromRGB(140, 232, 178), Parent = model })
	elseif fishId == "UncommonBass" then
		-- Tier 2 (~2.3 studs): chunkier bass with dual dorsals & wider swept tail
		makePart({ Name = "Body", Shape = Enum.PartType.Ball, Size = Vector3.new(0.75, 0.96, 1.95), CFrame = CFrame.new(0, 0, 0), Color = Color3.fromRGB(46, 168, 84), Parent = model })
		makeWedge({ Name = "DorsalFront", Size = Vector3.new(0.12, 0.45, 0.65), CFrame = CFrame.new(0, 0.56, -0.22), Color = Color3.fromRGB(255, 148, 54), Parent = model })
		makeWedge({ Name = "DorsalRear", Size = Vector3.new(0.11, 0.36, 0.52), CFrame = CFrame.new(0, 0.48, 0.44), Color = Color3.fromRGB(255, 148, 54), Parent = model })
		makeWedge({ Name = "TailTop", Size = Vector3.new(0.11, 0.58, 0.68), CFrame = CFrame.new(0, 0.26, 1.18) * CFrame.Angles(math.rad(-24), 0, 0), Color = Color3.fromRGB(255, 148, 54), Parent = model })
		makeWedge({ Name = "TailBot", Size = Vector3.new(0.11, 0.58, 0.68), CFrame = CFrame.new(0, -0.26, 1.18) * CFrame.Angles(math.rad(24), math.rad(180), math.rad(180)), Color = Color3.fromRGB(255, 148, 54), Parent = model })
		for _, s in { -1, 1 } do
			makeWedge({ Name = "PecFin", Size = Vector3.new(0.10, 0.48, 0.55), CFrame = CFrame.new(s * 0.46, -0.18, -0.25) * CFrame.Angles(0, math.rad(s * 28), math.rad(-s * 55)), Color = Color3.fromRGB(255, 148, 54), Parent = model })
		end
	elseif fishId == "RareAnglerfish" then
		-- Tier 3 (~3.6 studs): jagged spiky abyssal anglerfish with huge jaw & glowing cyan lure!
		makePart({ Name = "Body", Shape = Enum.PartType.Ball, Size = Vector3.new(1.75, 1.85, 2.65), CFrame = CFrame.new(0, 0, 0), Color = Color3.fromRGB(74, 32, 120), Parent = model })
		makePart({ Name = "LowerJaw", Size = Vector3.new(1.25, 0.42, 0.95), CFrame = CFrame.new(0, -0.58, -1.25) * CFrame.Angles(math.rad(14), 0, 0), Color = Color3.fromRGB(43, 18, 72), Parent = model })
		-- Spikes along back & sides
		for i = 1, 4 do
			makeWedge({ Name = `Spine_{i}`, Size = Vector3.new(0.22, 0.95, 0.42), CFrame = CFrame.new(0, 0.95 + (i % 2) * 0.14, -0.85 + i * 0.52) * CFrame.Angles(math.rad(-18), 0, 0), Color = Color3.fromRGB(217, 75, 255), Material = Enum.Material.Neon, Parent = model })
		end
		-- Glowing angler lure antenna arcing forward!
		makePart({ Name = "LureStalk1", Size = Vector3.new(0.12, 1.15, 0.12), CFrame = CFrame.new(0, 1.32, -0.95) * CFrame.Angles(math.rad(-25), 0, 0), Color = Color3.fromRGB(58, 28, 96), Parent = model })
		makePart({ Name = "LureStalk2", Size = Vector3.new(0.10, 0.95, 0.10), CFrame = CFrame.new(0, 1.56, -1.62) * CFrame.Angles(math.rad(-75), 0, 0), Color = Color3.fromRGB(58, 28, 96), Parent = model })
		makePart({ Name = "LureBulb", Shape = Enum.PartType.Ball, Size = Vector3.new(0.48, 0.48, 0.48), CFrame = CFrame.new(0, 1.24, -2.02), Color = Color3.fromRGB(56, 248, 255), Material = Enum.Material.Neon, Parent = model })
		-- Ragged spiky tail
		makeWedge({ Name = "TailTop", Size = Vector3.new(0.16, 0.92, 0.95), CFrame = CFrame.new(0, 0.42, 1.65) * CFrame.Angles(math.rad(-26), 0, 0), Color = Color3.fromRGB(217, 75, 255), Parent = model })
		makeWedge({ Name = "TailBot", Size = Vector3.new(0.16, 0.92, 0.95), CFrame = CFrame.new(0, -0.42, 1.65) * CFrame.Angles(math.rad(26), math.rad(180), math.rad(180)), Color = Color3.fromRGB(217, 75, 255), Parent = model })
	elseif fishId == "EpicSwordfish" then
		-- Tier 4 (~5.1 studs): sleek apex swordfish with razor rostrum, towering sail & scythe tail!
		makePart({ Name = "Body", Shape = Enum.PartType.Ball, Size = Vector3.new(1.02, 1.28, 3.45), CFrame = CFrame.new(0, 0, 0), Color = Color3.fromRGB(20, 96, 230), Parent = model })
		makePart({ Name = "SwordBlade", Size = Vector3.new(0.18, 0.22, 1.95), CFrame = CFrame.new(0, 0.06, -2.45), Color = Color3.fromRGB(255, 216, 56), Material = Enum.Material.Neon, Parent = model })
		makeWedge({ Name = "SailDorsal", Size = Vector3.new(0.16, 1.65, 1.65), CFrame = CFrame.new(0, 1.18, -0.18) * CFrame.Angles(math.rad(-14), 0, 0), Color = Color3.fromRGB(36, 224, 255), Parent = model })
		makeWedge({ Name = "TailTop", Size = Vector3.new(0.16, 1.38, 1.12), CFrame = CFrame.new(0, 0.68, 2.08) * CFrame.Angles(math.rad(-32), 0, 0), Color = Color3.fromRGB(255, 216, 56), Parent = model })
		makeWedge({ Name = "TailBot", Size = Vector3.new(0.16, 1.38, 1.12), CFrame = CFrame.new(0, -0.68, 2.08) * CFrame.Angles(math.rad(32), math.rad(180), math.rad(180)), Color = Color3.fromRGB(255, 216, 56), Parent = model })
		for _, s in { -1, 1 } do
			makeWedge({ Name = "PecBlade", Size = Vector3.new(0.14, 1.15, 0.88), CFrame = CFrame.new(s * 0.92, -0.34, -0.42) * CFrame.Angles(0, math.rad(s * 24), math.rad(-s * 68)), Color = Color3.fromRGB(20, 96, 230), Parent = model })
		end
	elseif fishId == "LegendaryManta" then
		-- Tier 5 (~6.8 studs, 7.6 wingspan): huge winged abyssal manta-leviathan with 3-prong crown!
		makePart({ Name = "Body", Shape = Enum.PartType.Ball, Size = Vector3.new(2.05, 1.65, 4.45), CFrame = CFrame.new(0, 0, 0), Color = Color3.fromRGB(36, 22, 74), Parent = model })
		-- Massive angular wing-like pectoral fins!
		for _, s in { -1, 1 } do
			makeWedge({ Name = "WingMain", Size = Vector3.new(0.28, 3.15, 2.35), CFrame = CFrame.new(s * 2.25, 0.45, 0.18) * CFrame.Angles(math.rad(-14), math.rad(-s * 24), math.rad(-s * 72)), Color = Color3.fromRGB(108, 40, 217), Parent = model })
			makeWedge({ Name = "WingTip", Size = Vector3.new(0.20, 1.45, 0.85), CFrame = CFrame.new(s * 3.45, 1.18, 0.52) * CFrame.Angles(math.rad(-18), math.rad(-s * 18), math.rad(-s * 55)), Color = Color3.fromRGB(255, 132, 24), Material = Enum.Material.Neon, Parent = model })
		end
		-- 3-Prong Regal Dorsal Crown Spikes!
		makeWedge({ Name = "CrownCenter", Size = Vector3.new(0.32, 1.55, 0.48), CFrame = CFrame.new(0, 1.38, -0.85), Color = Color3.fromRGB(255, 230, 72), Material = Enum.Material.Neon, Parent = model })
		for _, s in { -1, 1 } do
			makeWedge({ Name = "CrownSide", Size = Vector3.new(0.24, 1.25, 0.42), CFrame = CFrame.new(s * 0.56, 1.18, -0.68) * CFrame.Angles(0, 0, math.rad(-s * 22)), Color = Color3.fromRGB(255, 132, 24), Material = Enum.Material.Neon, Parent = model })
		end
		-- Long twin-streamer tail
		makeWedge({ Name = "TailTop", Size = Vector3.new(0.18, 1.65, 1.55), CFrame = CFrame.new(0, 0.72, 2.85) * CFrame.Angles(math.rad(-28), 0, 0), Color = Color3.fromRGB(255, 132, 24), Parent = model })
		makeWedge({ Name = "TailBot", Size = Vector3.new(0.18, 1.65, 1.55), CFrame = CFrame.new(0, -0.72, 2.85) * CFrame.Angles(math.rad(28), math.rad(180), math.rad(180)), Color = Color3.fromRGB(255, 230, 72), Parent = model })
	else
		-- TIER 6 HERO: CELESTIAL KOI / GOLDEN LEVIATHAN (~8.6 studs, arched S-curve!)
		-- Directly echoes watermarked_img_7478829569669355988.jpg
		local goldMain = Color3.fromRGB(255, 216, 59)
		local goldBright = Color3.fromRGB(255, 241, 153)
		local cyanShimmer = Color3.fromRGB(28, 232, 255)
		local finCrimson = Color3.fromRGB(255, 42, 109)
		local finOrange = Color3.fromRGB(255, 136, 0)

		-- Segmented arched Koi torso (tagged for smooth sin(t) swim undulation!)
		local segs = {
			{ Name = "SegHead",  Pos = Vector3.new(0.0,  0.18, -2.55), Size = Vector3.new(1.52, 1.62, 1.95), Color = goldMain },
			{ Name = "SegChest", Pos = Vector3.new(0.12, 0.44, -1.10), Size = Vector3.new(1.92, 2.18, 2.15), Color = goldBright },
			{ Name = "SegMid",   Pos = Vector3.new(0.06, 0.28,  0.42), Size = Vector3.new(1.62, 1.90, 2.05), Color = goldMain },
			{ Name = "SegTailA", Pos = Vector3.new(-0.14,-0.06, 1.72), Size = Vector3.new(1.08, 1.32, 1.75), Color = goldBright },
			{ Name = "SegTailB", Pos = Vector3.new(-0.34,-0.36, 2.75), Size = Vector3.new(0.62, 0.85, 1.25), Color = goldMain },
		}
		for _, s in segs do
			makePart({ Name = s.Name, Shape = Enum.PartType.Ball, Size = s.Size, CFrame = CFrame.new(s.Pos), Color = s.Color, Reflectance = 0.15, Parent = model })
		end
		-- Iridescent Cyan Dorsal Scale Shimmer Gems along upper back!
		for i = 0, 4 do
			makePart({
				Name = `CyanScale_{i}`,
				Shape = Enum.PartType.Ball,
				Size = Vector3.new(0.88 - i * 0.08, 0.42, 0.82),
				CFrame = CFrame.new(0.06 - i * 0.06, 1.28 - i * 0.14, -1.45 + i * 0.82),
				Color = cyanShimmer,
				Material = Enum.Material.Neon,
				Parent = model,
			})
		end
		-- Glowing Pure-White/Cyan Celestial Eyes + Golden Flowing Barbels (Whiskers)!
		for _, s in { -1, 1 } do
			makePart({ Name = `Eye_{s}`, Shape = Enum.PartType.Ball, Size = Vector3.new(0.42, 0.42, 0.42), CFrame = CFrame.new(s * 0.62, 0.46, -2.92), Color = Color3.fromRGB(235, 255, 255), Material = Enum.Material.Neon, Parent = model })
			makePart({ Name = `BarbelA_{s}`, Size = Vector3.new(0.14, 0.14, 1.15), CFrame = CFrame.new(s * 0.64, -0.22, -3.15) * CFrame.Angles(math.rad(-22), math.rad(s * 34), 0), Color = goldBright, Material = Enum.Material.Neon, Parent = model })
			makePart({ Name = `BarbelB_{s}`, Size = Vector3.new(0.10, 0.10, 0.95), CFrame = CFrame.new(s * 1.08, -0.62, -2.42) * CFrame.Angles(math.rad(-32), math.rad(s * 16), 0), Color = goldMain, Parent = model })
			-- Multi-striped sweeping Pectoral Wing-Fins (Cyan + Crimson + Orange!)
			makeWedge({ Name = `PecCyan_{s}`, Size = Vector3.new(0.16, 1.85, 1.55), CFrame = CFrame.new(s * 1.48, -0.58, -0.95) * CFrame.Angles(math.rad(-16), math.rad(-s * 18), math.rad(-s * 64)), Color = cyanShimmer, Material = Enum.Material.Neon, Parent = model })
			makeWedge({ Name = `PecCrim_{s}`, Size = Vector3.new(0.14, 1.55, 1.20), CFrame = CFrame.new(s * 1.68, -0.76, -0.45) * CFrame.Angles(math.rad(-18), math.rad(-s * 24), math.rad(-s * 68)), Color = finCrimson, Parent = model })
		end
		-- Towering Striped Dorsal Sail Fin
		makeWedge({ Name = "DorsalCrimson", Size = Vector3.new(0.18, 1.75, 2.35), CFrame = CFrame.new(0.06, 1.78, -0.42) * CFrame.Angles(math.rad(-16), 0, 0), Color = finCrimson, Parent = model })
		makeWedge({ Name = "DorsalCyan", Size = Vector3.new(0.15, 1.35, 1.85), CFrame = CFrame.new(0.06, 1.62, 0.12) * CFrame.Angles(math.rad(-18), 0, 0), Color = cyanShimmer, Material = Enum.Material.Neon, Parent = model })
		-- Massive Twin-Lobed Flowing Ribbon Tail Fin (tagged TailFin for swim wave!)
		makeWedge({ Name = "TailFinTop", Size = Vector3.new(0.18, 2.15, 2.10), CFrame = CFrame.new(-0.56, 0.72, 4.05) * CFrame.Angles(math.rad(-26), math.rad(-12), 0), Color = finOrange, Parent = model })
		makeWedge({ Name = "TailFinMid", Size = Vector3.new(0.15, 1.75, 1.75), CFrame = CFrame.new(-0.54, 0.35, 3.85) * CFrame.Angles(math.rad(-14), math.rad(-12), 0), Color = cyanShimmer, Material = Enum.Material.Neon, Parent = model })
		makeWedge({ Name = "TailFinBot", Size = Vector3.new(0.18, 2.15, 2.10), CFrame = CFrame.new(-0.56, -1.25, 4.05) * CFrame.Angles(math.rad(28), math.rad(168), math.rad(180)), Color = finCrimson, Parent = model })
	end

	return finalizeModel(model, root)
end

function AssetFactory.CloneFishModel(fishId: string): Model
	local entry = FishCatalogConfig.GetFish(fishId)
	-- 1. Prefer user-imported Blender .glb model inside Assets/FishModels/!
	if ASSETS_FOLDER then
		local fishFolder = ASSETS_FOLDER:FindFirstChild("FishModels")
		if fishFolder then
			local imported = fishFolder:FindFirstChild(entry.ModelAssetName) or fishFolder:FindFirstChild(fishId)
			if imported then
				if imported:IsA("Model") then
					local clone = imported:Clone()
					for _, desc in clone:GetDescendants() do
						if desc:IsA("BasePart") then
							desc.Anchored = true
							desc.CanCollide = false
							desc.CanTouch = false
							desc.CanQuery = false
						end
					end
					return clone
				elseif imported:IsA("BasePart") then
					local wrap = Instance.new("Model")
					wrap.Name = imported.Name
					local pc = imported:Clone()
					pc.Anchored = true
					pc.CanCollide = false
					pc.CanTouch = false
					pc.CanQuery = false
					pc.Parent = wrap
					wrap.PrimaryPart = pc
					return wrap
				end
			end
		end
	end
	-- 2. Crisp stylized multi-part fallback so Studio testing works instantly!
	return buildFallbackFish(entry.Id)
end

-- =============================================================================
-- 2. VFX MESH RESOLVER + PROCEDURAL 3D FALLBACKS (ZERO BLURRY FLAT BILLBOARDS!)
-- =============================================================================

function AssetFactory.CloneVFXMesh(meshName: string): Model?
	if ASSETS_FOLDER then
		local vfxFolder = ASSETS_FOLDER:FindFirstChild("VFXMeshes")
		if vfxFolder then
			local found = vfxFolder:FindFirstChild(meshName)
			if found then
				if found:IsA("Model") then
					local clone = found:Clone()
					for _, desc in clone:GetDescendants() do
						if desc:IsA("BasePart") then
							desc.Anchored = true
							desc.CanCollide = false
							desc.CanTouch = false
							desc.CanQuery = false
							desc.CastShadow = false
						end
					end
					return clone
				elseif found:IsA("BasePart") then
					local wrap = Instance.new("Model")
					wrap.Name = meshName
					local pc = found:Clone()
					pc.Anchored = true
					pc.CanCollide = false
					pc.CanTouch = false
					pc.CanQuery = false
					pc.CastShadow = false
					pc.Parent = wrap
					wrap.PrimaryPart = pc
					return wrap
				end
			end
		end
	end
	return nil
end

function AssetFactory.CreateAuraPuddle(coreColor: Color3, outerColor: Color3): Model
	local imported = AssetFactory.CloneVFXMesh("VFX_AuraPuddle")
	if imported then
		return imported
	end
	local m = Instance.new("Model")
	m.Name = "VFX_AuraPuddle"
	-- Unrotated floor pivot so Model:PivotTo() never tips the Z-rotated Cylinder puddle upright!
	local pivot = makePart({
		Name = "PuddlePivot",
		Size = Vector3.new(0.2, 0.2, 0.2),
		CFrame = CFrame.new(0, 0, 0),
		Color = coreColor,
		Transparency = 1,
		Parent = m,
	})
	-- Vault Rule ("one dark layer per bright stack"): deep indigo-black ink backing makes bright neon pop!
	makePart({
		Name = "PuddleDarkRim",
		Shape = Enum.PartType.Cylinder,
		Size = Vector3.new(0.06, 10.6, 10.6),
		CFrame = CFrame.new(0, 0.02, 0) * CFrame.Angles(0, 0, math.rad(90)),
		Color = Color3.fromRGB(20, 8, 42),
		Material = Enum.Material.SmoothPlastic,
		Transparency = 0.14,
		Parent = m,
	})
	-- Layered stylized irregular ink splatter puddle (core neon disc + glowing rim + radiating tendrils!)
	makePart({
		Name = "PuddleCore",
		Shape = Enum.PartType.Cylinder,
		Size = Vector3.new(0.12, 5.8, 5.8),
		CFrame = CFrame.new(0, 0.08, 0) * CFrame.Angles(0, 0, math.rad(90)),
		Color = coreColor,
		Material = Enum.Material.Neon,
		Transparency = 0.20,
		Parent = m,
	})
	makePart({
		Name = "PuddleOuter",
		Shape = Enum.PartType.Cylinder,
		Size = Vector3.new(0.09, 9.2, 9.2),
		CFrame = CFrame.new(0, 0.05, 0) * CFrame.Angles(0, 0, math.rad(90)),
		Color = outerColor,
		Material = Enum.Material.Neon,
		Transparency = 0.34,
		Parent = m,
	})
	-- 10 radiating splatter tendrils & detached outer droplets matching reference frames!
	for i = 1, 10 do
		local ang = (i / 10) * math.pi * 2 + (i % 2) * 0.14
		local dist = 4.4 + (i % 3) * 0.75
		local len = 2.4 + (i % 2) * 1.15
		local cf = CFrame.Angles(0, ang, 0) * CFrame.new(0, 0.05, dist)
		makePart({
			Name = `Tendril_{i}`,
			Size = Vector3.new(0.75 + (i % 2) * 0.3, 0.09, len),
			CFrame = cf,
			Color = outerColor,
			Material = Enum.Material.Neon,
			Transparency = 0.28,
			Parent = m,
		})
		makePart({
			Name = `SplashDrop_{i}`,
			Shape = Enum.PartType.Cylinder,
			Size = Vector3.new(0.08, 0.85 + (i % 3) * 0.28, 0.85 + (i % 3) * 0.28),
			CFrame = CFrame.Angles(0, ang + 0.25, 0) * CFrame.new(0, 0.04, dist + len * 0.65) * CFrame.Angles(0, 0, math.rad(90)),
			Color = coreColor,
			Material = Enum.Material.Neon,
			Transparency = 0.22,
			Parent = m,
		})
	end
	return finalizeModel(m, pivot)
end

function AssetFactory.CreateWaterSplashCrown(): Model
	local imported = AssetFactory.CloneVFXMesh("VFX_WaterSplashCrown")
	if imported then
		return imported
	end
	local m = Instance.new("Model")
	m.Name = "VFX_WaterSplashCrown"
	local pivot = makePart({
		Name = "CrownPivot",
		Size = Vector3.new(0.2, 0.2, 0.2),
		CFrame = CFrame.new(0, 0, 0),
		Color = Color3.fromRGB(108, 238, 255),
		Transparency = 1,
		Parent = m,
	})
	makePart({
		Name = "CrownCenter",
		Shape = Enum.PartType.Cylinder,
		Size = Vector3.new(0.28, 7.2, 7.2),
		CFrame = CFrame.new(0, 0.16, 0) * CFrame.Angles(0, 0, math.rad(90)),
		Color = Color3.fromRGB(108, 238, 255),
		Material = Enum.Material.Glass,
		Transparency = 0.25,
		Parent = m,
	})
	-- 16 sculpted jagged cresting water spikes & foamy white tips bursting outward 360 deg!
	for i = 1, 16 do
		local ang = (i / 16) * math.pi * 2
		local h = 1.6 + (i % 3) * 0.55
		local r = 3.25 + (i % 2) * 0.35
		local cf = CFrame.Angles(0, ang, 0) * CFrame.new(0, h * 0.42, r) * CFrame.Angles(math.rad(28 + (i % 3) * 6), 0, 0)
		makeWedge({
			Name = `WaveSpike_{i}`,
			Size = Vector3.new(0.82, h, 0.55),
			CFrame = cf,
			Color = if i % 2 == 0 then Color3.fromRGB(108, 238, 255) else Color3.fromRGB(238, 252, 255),
			Material = Enum.Material.SmoothPlastic,
			Transparency = if i % 2 == 0 then 0.15 else 0.25,
			Parent = m,
		})
	end
	return finalizeModel(m, pivot)
end

function AssetFactory.CreateLightningBolt(color: Color3, height: number): Model
	local imported = AssetFactory.CloneVFXMesh("VFX_LightningSegment")
	if imported then
		for _, d in imported:GetDescendants() do
			if d:IsA("BasePart") then
				d.Color = color
				d.Material = Enum.Material.Neon
			end
		end
		return imported
	end
	local m = Instance.new("Model")
	m.Name = "VFX_LightningSegment"
	local pts = {
		Vector3.new(0, 0, 0),
		Vector3.new(0.85, height * 0.15, -0.35),
		Vector3.new(-0.95, height * 0.30, 0.42),
		Vector3.new(1.25, height * 0.48, -0.25),
		Vector3.new(-0.80, height * 0.66, 0.48),
		Vector3.new(1.35, height * 0.84, -0.38),
		Vector3.new(-0.45, height, 0.15),
	}
	local root = makePart({
		Name = "BoltPivot",
		Size = Vector3.new(0.2, 0.2, 0.2),
		CFrame = CFrame.new(0, 0, 0),
		Color = color,
		Transparency = 1,
		Parent = m,
	})
	for i = 1, #pts - 1 do
		local a, b = pts[i], pts[i + 1]
		local len = (b - a).Magnitude
		local mid = (a + b) * 0.5
		local thickness = 0.18 + (i / #pts) * 0.16
		-- Dual-sheath AAA lightning: white-hot thin core + wider colored translucent aura sheath!
		makePart({
			Name = `BoltCore_{i}`,
			Size = Vector3.new(thickness, thickness, len + 0.18),
			CFrame = CFrame.lookAt(mid, b),
			Color = Color3.fromRGB(255, 255, 250),
			Material = Enum.Material.Neon,
			Parent = m,
		})
		makePart({
			Name = `BoltGlow_{i}`,
			Size = Vector3.new(thickness * 2.35, thickness * 2.35, len + 0.24),
			CFrame = CFrame.lookAt(mid, b),
			Color = color,
			Material = Enum.Material.Neon,
			Transparency = 0.45,
			Parent = m,
		})
		-- Branching fork off segments 3 & 5!
		if i == 3 or i == 5 then
			local sign = if i == 3 then 1 else -1
			local forkEnd = b + Vector3.new(sign * 3.1, -3.5, sign * 0.9)
			local fMid = (b + forkEnd) * 0.5
			makePart({
				Name = `BoltFork_{i}`,
				Size = Vector3.new(0.14, 0.14, (forkEnd - b).Magnitude),
				CFrame = CFrame.lookAt(fMid, forkEnd),
				Color = Color3.fromRGB(255, 252, 235),
				Material = Enum.Material.Neon,
				Parent = m,
			})
			makePart({
				Name = `BoltForkGlow_{i}`,
				Size = Vector3.new(0.36, 0.36, (forkEnd - b).Magnitude),
				CFrame = CFrame.lookAt(fMid, forkEnd),
				Color = color,
				Material = Enum.Material.Neon,
				Transparency = 0.48,
				Parent = m,
			})
		end
	end
	return finalizeModel(m, root)
end

function AssetFactory.CreateShockwaveRing(color: Color3): Model
	local imported = AssetFactory.CloneVFXMesh("VFX_ShockwaveRing")
	if imported then
		for _, d in imported:GetDescendants() do
			if d:IsA("BasePart") then
				d.Color = color
				d.Material = Enum.Material.Neon
			end
		end
		return imported
	end
	local m = Instance.new("Model")
	m.Name = "VFX_ShockwaveRing"
	local root = makePart({
		Name = "RingPivot",
		Size = Vector3.new(0.2, 0.2, 0.2),
		CFrame = CFrame.new(0, 0.15, 0),
		Color = color,
		Transparency = 1,
		Parent = m,
	})
	local segs = 16
	local radius = 2.8
	local segLen = (2 * math.pi * radius) / segs + 0.22
	for i = 1, segs do
		local ang = (i / segs) * math.pi * 2
		local cf = CFrame.Angles(0, ang, 0) * CFrame.new(0, 0.15, radius)
		makePart({
			Name = `Arc_{i}`,
			Size = Vector3.new(segLen, 0.22, 0.45),
			CFrame = cf,
			Color = color,
			Material = Enum.Material.Neon,
			Transparency = 0.12,
			Parent = m,
		})
	end
	return finalizeModel(m, root)
end

function AssetFactory.CreateStar4Point(color: Color3, size: number): Model
	local m = Instance.new("Model")
	m.Name = "VFX_Star4Point"
	local pA = makePart({
		Name = "SpikeV",
		Size = Vector3.new(size * 0.22, size, size * 0.22),
		CFrame = CFrame.new(0, 0, 0),
		Color = color,
		Material = Enum.Material.Neon,
		Parent = m,
	})
	makePart({
		Name = "SpikeH",
		Size = Vector3.new(size, size * 0.22, size * 0.22),
		CFrame = CFrame.new(0, 0, 0),
		Color = color,
		Material = Enum.Material.Neon,
		Parent = m,
	})
	return finalizeModel(m, pA)
end

return AssetFactory

]=])
writeScript(modFolder, "ModuleScript", "AudioDirector", [=[
--!strict
--[[
	AudioDirector.luau
	Layered SoundGroup-routed SFX director for the 10-second escalating RNG fishing cutscene.
	All Sound IDs live cleanly in `AudioDirector.SOUND_IDS` at the top so you can swap any
	custom uploaded audio asset in seconds without touching logic.
	Zero deprecated APIs; every transient sound cleans itself up cleanly on stop/end.
]]

local SoundService = game:GetService("SoundService")
local TweenService = game:GetService("TweenService")

local AudioDirector = {}
AudioDirector.__index = AudioDirector

-- Swap any rbxassetid:// here with your own uploaded Roblox audio assets!
AudioDirector.SOUND_IDS = {
	WaterCastSplash = "rbxassetid://9114221580",     -- crisp water splash on cast/reel snap
	RollTick = "rbxassetid://9119713951",            -- snappy marimba/wooden tick per number climb
	TierUpChime = "rbxassetid://9114488653",         -- rising arcane chime on tier-up
	LightningThunder = "rbxassetid://9114224721",    -- sharp sky thunder crack
	TensionDrone = "rbxassetid://9113880141",        -- rising atmospheric synth tension bed
	HeartbeatThump = "rbxassetid://9114222045",      -- deep sub-bass heartbeat pulse
	VacuumImplosion = "rbxassetid://9114221735",     -- "VWOOM-shhh" suction before climax
	ClimaxBassDrop = "rbxassetid://9114224721",      -- massive impact sub-boom (pitched low)
	HeavenlyChoir = "rbxassetid://9113880141",       -- radiant angelic chord layer
	CrystalChimes = "rbxassetid://9114488653",       -- sparkling reveal chimes
}

export type AudioDirectorImpl = typeof(setmetatable(
	{} :: {
		_group: SoundGroup,
		_activeSounds: { Sound },
		_droneSound: Sound?,
	},
	AudioDirector
))

function AudioDirector.new(): AudioDirectorImpl
	local group = Instance.new("SoundGroup")
	group.Name = "FishingCutsceneAudioGroup"
	group.Volume = 0.85

	local reverb = Instance.new("ReverbSoundEffect")
	reverb.DecayTime = 1.6
	reverb.WetLevel = -12
	reverb.DryLevel = 0
	reverb.Parent = group

	group.Parent = SoundService

	return setmetatable({
		_group = group,
		_activeSounds = {},
		_droneSound = nil,
	}, AudioDirector)
end

function AudioDirector._playOneShot(self: AudioDirectorImpl, soundId: string, volume: number, pitch: number, extraReverb: boolean?): Sound?
	if soundId == "" then
		return nil
	end
	local s = Instance.new("Sound")
	s.SoundId = soundId
	s.Volume = volume
	s.PlaybackSpeed = pitch
	s.SoundGroup = self._group
	if extraReverb then
		local r = Instance.new("ReverbSoundEffect")
		r.DecayTime = 3.2
		r.WetLevel = -4
		r.Parent = s
	end
	s.Parent = self._group
	table.insert(self._activeSounds, s)
	s:Play()
	s.Ended:Once(function()
		if s.Parent then
			s:Destroy()
		end
	end)
	return s
end

function AudioDirector.PlayCastSplash(self: AudioDirectorImpl)
	self:_playOneShot(AudioDirector.SOUND_IDS.WaterCastSplash, 0.75, 1.05)
end

function AudioDirector.PlayRollTick(self: AudioDirectorImpl, tierIndex: number, progress01: number)
	-- Pitch smoothly ascends across every tier and counter tick!
	local pitch = 0.85 + (tierIndex - 1) * 0.16 + progress01 * 0.22
	self:_playOneShot(AudioDirector.SOUND_IDS.RollTick, 0.36 + tierIndex * 0.04, pitch)
end

function AudioDirector.PlayTierUp(self: AudioDirectorImpl, tierIndex: number, hasLightning: boolean)
	local chimePitch = 0.90 + (tierIndex - 1) * 0.15
	self:_playOneShot(AudioDirector.SOUND_IDS.TierUpChime, 0.62, chimePitch, tierIndex >= 4)
	if hasLightning then
		self:_playOneShot(AudioDirector.SOUND_IDS.LightningThunder, 0.72 + tierIndex * 0.06, 1.15 - tierIndex * 0.04)
	end
end

function AudioDirector.StartOrEscalateDrone(self: AudioDirectorImpl, tierIndex: number)
	if not self._droneSound or not self._droneSound.Parent then
		local d = Instance.new("Sound")
		d.Name = "TensionDrone"
		d.SoundId = AudioDirector.SOUND_IDS.TensionDrone
		d.Looped = true
		d.Volume = 0.01
		d.PlaybackSpeed = 0.75
		d.SoundGroup = self._group
		d.Parent = self._group
		d:Play()
		self._droneSound = d
		table.insert(self._activeSounds, d)
	end

	local drone = self._droneSound
	if drone then
		local targetVol = math.clamp(0.18 + tierIndex * 0.11, 0.18, 0.72)
		local targetPitch = 0.78 + tierIndex * 0.16 -- rising Shepard-like pitch build!
		TweenService:Create(drone, TweenInfo.new(0.85, Enum.EasingStyle.Sine, Enum.EasingDirection.Out), {
			Volume = targetVol,
			PlaybackSpeed = targetPitch,
		}):Play()
	end
end

function AudioDirector.PlayHeartbeat(self: AudioDirectorImpl, intensity: number, reverberant: boolean?)
	self:_playOneShot(AudioDirector.SOUND_IDS.HeartbeatThump, math.clamp(0.55 + intensity * 0.35, 0.4, 1.0), 0.72, reverberant)
end

function AudioDirector.PlayImplosionSilence(self: AudioDirectorImpl)
	-- Abruptly cut rolling drone & play deep vacuum suction + lone reverberating heartbeat!
	if self._droneSound and self._droneSound.Parent then
		TweenService:Create(self._droneSound, TweenInfo.new(0.12, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), {
			Volume = 0,
		}):Play()
	end
	self:_playOneShot(AudioDirector.SOUND_IDS.VacuumImplosion, 0.85, 0.65, true)
	task.delay(0.16, function()
		if self._group.Parent then
			self:PlayHeartbeat(1.0, true)
		end
	end)
end

function AudioDirector.PlayGrandRevealClimax(self: AudioDirectorImpl, tierIndex: number)
	-- Massive sub-bass boom + triumphant heavenly choir chord + crystal chimes + celebratory splash!
	self:_playOneShot(AudioDirector.SOUND_IDS.ClimaxBassDrop, 1.0, 0.55, true)
	self:_playOneShot(AudioDirector.SOUND_IDS.WaterCastSplash, 0.85, 0.88)
	if tierIndex >= 5 then
		-- Layered angelic chord (root + perfect 5th + octave!)
		self:_playOneShot(AudioDirector.SOUND_IDS.HeavenlyChoir, 0.68, 1.00, true)
		self:_playOneShot(AudioDirector.SOUND_IDS.HeavenlyChoir, 0.45, 1.50, true)
		task.delay(0.18, function()
			if self._group.Parent then
				self:_playOneShot(AudioDirector.SOUND_IDS.CrystalChimes, 0.65, 1.35, true)
			end
		end)
		task.delay(0.42, function()
			if self._group.Parent then
				self:_playOneShot(AudioDirector.SOUND_IDS.CrystalChimes, 0.52, 1.68, true)
			end
		end)
	else
		self:_playOneShot(AudioDirector.SOUND_IDS.CrystalChimes, 0.65, 1.15, true)
	end
end

function AudioDirector.StopAll(self: AudioDirectorImpl)
	for _, s in self._activeSounds do
		if s.Parent then
			pcall(function()
				s:Stop()
				s:Destroy()
			end)
		end
	end
	table.clear(self._activeSounds)
	self._droneSound = nil
	if self._group.Parent then
		self._group:Destroy()
	end
end

return AudioDirector

]=])
writeScript(modFolder, "ModuleScript", "CameraDirector", [=[
--!strict
--[[
	CameraDirector.luau
	Cinematic low-angle hero camera controller for the 10-second escalating fishing reveal:
	  - Saves & cleanly restores original player CameraType, CFrame, and FieldOfView
	  - Smooth cubic-ease cast transition into Hero Low-Angle Framing (14 studs back, +2.5 up, +10 deg pitch)
	  - True Perlin-noise Trauma Shake (trauma^2 * math.noise) — weighty AAA hits, never math.random jitter
	  - Critically-damped FOV spring punch (e.g. 52 -> 84 -> 72 on climax)
	  - Progressive pull-in, subtle horizontal drift (+/-4 deg), and triumphant Phase 7 orbit (+/-8 deg)
]]

local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")

local CameraDirector = {}
CameraDirector.__index = CameraDirector

export type CameraDirectorImpl = typeof(setmetatable(
	{} :: {
		_camera: Camera,
		_savedType: Enum.CameraType,
		_savedCFrame: CFrame,
		_savedFOV: number,
		_active: boolean,
		_conn: RBXScriptConnection?,
		_stageOrigin: CFrame,
		_elapsed: number,
		_trauma: number,
		_traumaDecay: number,
		_baseDistance: number,
		_targetDistance: number,
		_baseHeight: number,
		_targetPitchDeg: number,
		_currentFOV: number,
		_targetFOV: number,
		_fovVelocity: number,
		_driftAmpDeg: number,
		_driftFreq: number,
		_orbitMode: boolean,
		_transitionAlpha: number,
		_transitionStartCF: CFrame,
		_transitionDuration: number,
		_seedA: number,
		_seedB: number,
		_seedC: number,
	},
	CameraDirector
))

local function cubicEaseOut(t: number): number
	local inv = 1 - math.clamp(t, 0, 1)
	return 1 - inv * inv * inv
end

function CameraDirector.new(): CameraDirectorImpl
	local cam = workspace.CurrentCamera
	assert(cam ~= nil, "CameraDirector requires workspace.CurrentCamera")

	local self = setmetatable({
		_camera = cam,
		_savedType = cam.CameraType,
		_savedCFrame = cam.CFrame,
		_savedFOV = cam.FieldOfView,
		_active = false,
		_conn = nil,
		_stageOrigin = CFrame.new(),
		_elapsed = 0,
		_trauma = 0,
		_traumaDecay = 1.45,
		_baseDistance = 14.0,
		_targetDistance = 14.0,
		_baseHeight = 2.5,
		_targetPitchDeg = 10.0,
		_currentFOV = cam.FieldOfView,
		_targetFOV = 68,
		_fovVelocity = 0,
		_driftAmpDeg = 0.0,
		_driftFreq = 0.55,
		_orbitMode = false,
		_transitionAlpha = 0,
		_transitionStartCF = cam.CFrame,
		_transitionDuration = 0.45,
		_seedA = math.random() * 100 + 11.3,
		_seedB = math.random() * 100 + 37.7,
		_seedC = math.random() * 100 + 73.1,
	}, CameraDirector)

	return self
end

function CameraDirector.Start(self: CameraDirectorImpl, stageOrigin: CFrame)
	local cam = workspace.CurrentCamera
	if not cam then
		return
	end
	self._camera = cam
	self._savedType = cam.CameraType
	self._savedCFrame = cam.CFrame
	self._savedFOV = cam.FieldOfView

	self._stageOrigin = stageOrigin
	self._elapsed = 0
	self._trauma = 0
	self._baseDistance = 14.0
	self._targetDistance = 14.0
	self._baseHeight = 2.5
	self._targetPitchDeg = 10.0
	self._currentFOV = cam.FieldOfView
	self._targetFOV = 68
	self._fovVelocity = 0
	self._driftAmpDeg = 0.0
	self._orbitMode = false
	self._transitionAlpha = 0
	self._transitionStartCF = cam.CFrame
	self._transitionDuration = 0.45
	self._active = true

	cam.CameraType = Enum.CameraType.Scriptable

	if self._conn then
		self._conn:Disconnect()
	end
	self._conn = RunService.RenderStepped:Connect(function(dt: number)
		self:_step(math.min(dt, 0.05))
	end)
end

function CameraDirector._computeHeroCFrame(self: CameraDirectorImpl): CFrame
	local yawDeg = 0
	if self._orbitMode then
		-- Triumphant Phase 7 hero sway (+/-8 deg gentle cinematic orbit)
		yawDeg = math.sin(self._elapsed * 0.72) * 8.0
	elseif self._driftAmpDeg > 0 then
		yawDeg = math.sin(self._elapsed * self._driftFreq) * self._driftAmpDeg
	end

	-- Position ~14 studs back along stage +Z (looking toward -Z), 2.5 studs above water/stage
	local orbitRot = CFrame.Angles(0, math.rad(yawDeg), 0)
	local localOffset = Vector3.new(0, self._baseHeight, self._baseDistance)
	local camPos = (self._stageOrigin * orbitRot):PointToWorldSpace(localOffset)

	-- Look slightly upward (+10 deg heroic angle) toward the suspended reveal target
	local lookTarget = self._stageOrigin:PointToWorldSpace(Vector3.new(0, self._baseHeight + math.tan(math.rad(self._targetPitchDeg)) * self._baseDistance, 0))
	return CFrame.lookAt(camPos, lookTarget)
end

function CameraDirector._step(self: CameraDirectorImpl, dt: number)
	if not self._active then
		return
	end
	self._elapsed += dt

	-- Smooth distance & spring-damped FOV integration
	self._baseDistance += (self._targetDistance - self._baseDistance) * math.min(1, dt * 4.5)
	local stiffness = 140.0
	local damping = 16.5
	local accel = (self._targetFOV - self._currentFOV) * stiffness - self._fovVelocity * damping
	self._fovVelocity += accel * dt
	self._currentFOV = math.clamp(self._currentFOV + self._fovVelocity * dt, 38, 105)

	-- Decay Perlin trauma smoothly
	if self._trauma > 0 then
		self._trauma = math.max(0, self._trauma - self._traumaDecay * dt)
	end

	local heroCF = self:_computeHeroCFrame()

	-- Phase 0 smooth cubic swoosh from player's live camera into low-angle hero framing
	local baseCF: CFrame
	if self._transitionAlpha < 1 then
		self._transitionAlpha = math.min(1, self._transitionAlpha + dt / math.max(0.05, self._transitionDuration))
		baseCF = self._transitionStartCF:Lerp(heroCF, cubicEaseOut(self._transitionAlpha))
	else
		baseCF = heroCF
	end

	-- Perlin-noise trauma shake: angle = maxAngle * (trauma^2) * math.noise(t * freq, seed)
	local finalCF = baseCF
	if self._trauma > 0.001 then
		local shakeSq = self._trauma * self._trauma
		local freq = 22.0
		local maxRot = math.rad(4.2)
		local maxPos = 0.65

		local nPitch = math.noise(self._elapsed * freq, self._seedA)
		local nYaw = math.noise(self._elapsed * freq, self._seedB)
		local nRoll = math.noise(self._elapsed * freq, self._seedC)
		local nPosX = math.noise(self._elapsed * freq * 0.85, self._seedA + 5.1)
		local nPosY = math.noise(self._elapsed * freq * 0.85, self._seedB + 9.4)

		finalCF = baseCF
			* CFrame.new(nPosX * maxPos * shakeSq, nPosY * maxPos * shakeSq, 0)
			* CFrame.Angles(nPitch * maxRot * shakeSq, nYaw * maxRot * shakeSq, nRoll * maxRot * 1.35 * shakeSq)
	end

	self._camera.CFrame = finalCF
	self._camera.FieldOfView = self._currentFOV
end

function CameraDirector.AddTrauma(self: CameraDirectorImpl, amount: number, decayRate: number?)
	self._trauma = math.clamp(math.max(self._trauma, amount), 0, 1)
	if decayRate then
		self._traumaDecay = decayRate
	end
end

function CameraDirector.SetContinuousShake(self: CameraDirectorImpl, floorTrauma: number)
	self._trauma = math.max(self._trauma, math.clamp(floorTrauma, 0, 1))
	self._traumaDecay = 0.9
end

function CameraDirector.PunchFOV(self: CameraDirectorImpl, peakFOV: number, settleFOV: number)
	self._currentFOV = peakFOV
	self._targetFOV = settleFOV
	self._fovVelocity = 0
end

function CameraDirector.SetTargetFOV(self: CameraDirectorImpl, fov: number)
	self._targetFOV = math.clamp(fov, 40, 100)
end

function CameraDirector.SetTargetDistance(self: CameraDirectorImpl, distance: number)
	self._targetDistance = math.clamp(distance, 8.0, 22.0)
end

function CameraDirector.SetDrift(self: CameraDirectorImpl, ampDeg: number, freq: number?)
	self._driftAmpDeg = ampDeg
	if freq then
		self._driftFreq = freq
	end
end

function CameraDirector.EnableRevealOrbit(self: CameraDirectorImpl, enabled: boolean)
	self._orbitMode = enabled
end

function CameraDirector.Stop(self: CameraDirectorImpl, smoothRestore: boolean?)
	self._active = false
	if self._conn then
		self._conn:Disconnect()
		self._conn = nil
	end

	local cam = self._camera
	if not cam then
		return
	end

	if smoothRestore then
		local restoreTween = TweenService:Create(
			cam,
			TweenInfo.new(0.45, Enum.EasingStyle.Quad, Enum.EasingDirection.Out),
			{ CFrame = self._savedCFrame, FieldOfView = self._savedFOV }
		)
		restoreTween:Play()
		restoreTween.Completed:Once(function()
			cam.CameraType = self._savedType
			cam.FieldOfView = self._savedFOV
		end)
	else
		cam.CameraType = self._savedType
		cam.FieldOfView = self._savedFOV
	end
end

return CameraDirector

]=])
writeScript(modFolder, "ModuleScript", "CutsceneController", [=[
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

]=])
writeScript(modFolder, "ModuleScript", "EnvironmentDirector", [=[
--!strict
--[[
	EnvironmentDirector.luau
	Snapshots ALL pre-existing Lighting, Bloom, ColorCorrection, and Atmosphere settings before
	the cutscene starts, smoothly tweens progressive per-tier atmospheric escalation (Tier 1 ->
	Tier 6 + triumphant Phase 7 reveal lighting), triggers crisp impact exposure spikes, and
	cleanly restores original sunlit map lighting over 0.8s when the cutscene concludes.
]]

local Lighting = game:GetService("Lighting")
local TweenService = game:GetService("TweenService")

local RarityTiersConfig = require(script.Parent.Parent.Config.RarityTiersConfig)

local EnvironmentDirector = {}
EnvironmentDirector.__index = EnvironmentDirector

export type EnvironmentDirectorImpl = typeof(setmetatable(
	{} :: {
		_savedLighting: { [string]: any },
		_savedBloom: { Instance: BloomEffect, Enabled: boolean, Intensity: number, Size: number, Threshold: number }?,
		_savedCC: { Instance: ColorCorrectionEffect, Enabled: boolean, Saturation: number, Contrast: number, Brightness: number, TintColor: Color3 }?,
		_savedAtmo: { Instance: Atmosphere, Density: number, Haze: number, Color: Color3, Decay: Color3, Glare: number }?,
		_createdBloom: BloomEffect?,
		_createdCC: ColorCorrectionEffect?,
		_createdAtmo: Atmosphere?,
		_activeTweens: { Tween },
		_snapshotted: boolean,
	},
	EnvironmentDirector
))

function EnvironmentDirector.new(): EnvironmentDirectorImpl
	return setmetatable({
		_savedLighting = {},
		_savedBloom = nil,
		_savedCC = nil,
		_savedAtmo = nil,
		_createdBloom = nil,
		_createdCC = nil,
		_createdAtmo = nil,
		_activeTweens = {},
		_snapshotted = false,
	}, EnvironmentDirector)
end

function EnvironmentDirector._trackTween(self: EnvironmentDirectorImpl, tw: Tween): Tween
	table.insert(self._activeTweens, tw)
	tw:Play()
	return tw
end

function EnvironmentDirector._cancelTweens(self: EnvironmentDirectorImpl)
	for _, tw in self._activeTweens do
		pcall(function()
			tw:Cancel()
		end)
	end
	table.clear(self._activeTweens)
end

function EnvironmentDirector.Snapshot(self: EnvironmentDirectorImpl)
	if self._snapshotted then
		return
	end
	self._snapshotted = true
	self._savedLighting = {
		ClockTime = Lighting.ClockTime,
		Brightness = Lighting.Brightness,
		Ambient = Lighting.Ambient,
		OutdoorAmbient = Lighting.OutdoorAmbient,
		ColorShift_Top = Lighting.ColorShift_Top,
		ExposureCompensation = Lighting.ExposureCompensation,
		FogEnd = Lighting.FogEnd,
	}

	local bloom = Lighting:FindFirstChildOfClass("BloomEffect")
	if bloom then
		self._savedBloom = {
			Instance = bloom,
			Enabled = bloom.Enabled,
			Intensity = bloom.Intensity,
			Size = bloom.Size,
			Threshold = bloom.Threshold,
		}
		bloom.Enabled = true
	else
		local b = Instance.new("BloomEffect")
		b.Name = "CutsceneBloom"
		b.Intensity = 0.4
		b.Size = 18
		b.Threshold = 1.15
		b.Parent = Lighting
		self._createdBloom = b
	end

	local cc = Lighting:FindFirstChildOfClass("ColorCorrectionEffect")
	if cc then
		self._savedCC = {
			Instance = cc,
			Enabled = cc.Enabled,
			Saturation = cc.Saturation,
			Contrast = cc.Contrast,
			Brightness = cc.Brightness,
			TintColor = cc.TintColor,
		}
		cc.Enabled = true
	else
		local c = Instance.new("ColorCorrectionEffect")
		c.Name = "CutsceneColorCorrection"
		c.Parent = Lighting
		self._createdCC = c
	end

	local atmo = Lighting:FindFirstChildOfClass("Atmosphere")
	if atmo then
		self._savedAtmo = {
			Instance = atmo,
			Density = atmo.Density,
			Haze = atmo.Haze,
			Color = atmo.Color,
			Decay = atmo.Decay,
			Glare = atmo.Glare,
		}
	else
		local a = Instance.new("Atmosphere")
		a.Name = "CutsceneAtmosphere"
		a.Density = 0.24
		a.Parent = Lighting
		self._createdAtmo = a
	end
end

function EnvironmentDirector._getFX(self: EnvironmentDirectorImpl): (BloomEffect?, ColorCorrectionEffect?, Atmosphere?)
	local bloom = if self._savedBloom then self._savedBloom.Instance else self._createdBloom
	local cc = if self._savedCC then self._savedCC.Instance else self._createdCC
	local atmo = if self._savedAtmo then self._savedAtmo.Instance else self._createdAtmo
	return bloom, cc, atmo
end

function EnvironmentDirector.ApplyProfile(self: EnvironmentDirectorImpl, profile: RarityTiersConfig.LightingProfile, duration: number)
	self:_cancelTweens()
	local info = TweenInfo.new(math.max(0.05, duration), Enum.EasingStyle.Quad, Enum.EasingDirection.Out)

	self:_trackTween(TweenService:Create(Lighting, info, {
		ClockTime = profile.ClockTime,
		Brightness = profile.Brightness,
		Ambient = profile.Ambient,
		OutdoorAmbient = profile.OutdoorAmbient,
		ColorShift_Top = profile.ColorShiftTop,
	}))

	local bloom, cc, atmo = self:_getFX()
	if bloom then
		self:_trackTween(TweenService:Create(bloom, info, {
			Intensity = profile.BloomIntensity,
			Size = profile.BloomSize,
			Threshold = profile.BloomThreshold,
		}))
	end
	if cc then
		self:_trackTween(TweenService:Create(cc, info, {
			Saturation = profile.Saturation,
			Contrast = profile.Contrast,
			TintColor = profile.TintColor,
		}))
	end
	if atmo then
		self:_trackTween(TweenService:Create(atmo, info, {
			Density = profile.AtmosphereDensity,
			Haze = profile.AtmosphereHaze,
			Color = profile.AtmosphereColor,
			Decay = profile.AtmosphereDecay,
			Glare = profile.AtmosphereGlare,
		}))
	end
end

function EnvironmentDirector.TriggerImpactSpike(self: EnvironmentDirectorImpl, peakBrightness: number, peakExposure: number, holdSec: number)
	local _, cc = self:_getFX()
	local prevExp = Lighting.ExposureCompensation
	Lighting.ExposureCompensation = prevExp + peakExposure
	if cc then
		cc.Brightness = peakBrightness
	end
	task.delay(math.max(0.02, holdSec), function()
		if not self._snapshotted then
			return
		end
		local fadeInfo = TweenInfo.new(0.18, Enum.EasingStyle.Quad, Enum.EasingDirection.Out)
		TweenService:Create(Lighting, fadeInfo, { ExposureCompensation = prevExp }):Play()
		if cc then
			TweenService:Create(cc, fadeInfo, { Brightness = 0 }):Play()
		end
	end)
end

function EnvironmentDirector.Restore(self: EnvironmentDirectorImpl, duration: number?)
	if not self._snapshotted then
		return
	end
	self:_cancelTweens()
	local dur = duration or RarityTiersConfig.TIMELINE.RESTORE_LIGHTING_DURATION
	local info = TweenInfo.new(dur, Enum.EasingStyle.Quad, Enum.EasingDirection.Out)

	if next(self._savedLighting) ~= nil then
		TweenService:Create(Lighting, info, self._savedLighting):Play()
	end

	if self._savedBloom then
		local sb = self._savedBloom
		local tw = TweenService:Create(sb.Instance, info, {
			Intensity = sb.Intensity,
			Size = sb.Size,
			Threshold = sb.Threshold,
		})
		tw:Play()
		tw.Completed:Once(function()
			if sb.Instance.Parent then
				sb.Instance.Enabled = sb.Enabled
			end
		end)
	elseif self._createdBloom then
		local cb = self._createdBloom
		self._createdBloom = nil
		local tw = TweenService:Create(cb, info, { Intensity = 0 })
		tw:Play()
		tw.Completed:Once(function()
			cb:Destroy()
		end)
	end

	if self._savedCC then
		local sc = self._savedCC
		local tw = TweenService:Create(sc.Instance, info, {
			Saturation = sc.Saturation,
			Contrast = sc.Contrast,
			Brightness = sc.Brightness,
			TintColor = sc.TintColor,
		})
		tw:Play()
		tw.Completed:Once(function()
			if sc.Instance.Parent then
				sc.Instance.Enabled = sc.Enabled
			end
		end)
	elseif self._createdCC then
		local cc = self._createdCC
		self._createdCC = nil
		cc:Destroy()
	end

	if self._savedAtmo then
		local sa = self._savedAtmo
		TweenService:Create(sa.Instance, info, {
			Density = sa.Density,
			Haze = sa.Haze,
			Color = sa.Color,
			Decay = sa.Decay,
			Glare = sa.Glare,
		}):Play()
	elseif self._createdAtmo then
		local ca = self._createdAtmo
		self._createdAtmo = nil
		ca:Destroy()
	end

	self._snapshotted = false
end

return EnvironmentDirector

]=])
writeScript(modFolder, "ModuleScript", "SilhouetteDirector", [=[
--!strict
--[[
	SilhouetteDirector.luau
	Handles true pitch-black 3D fish silhouettes during Phases 1-6 and the radiant full-color
	reveal burst in Phase 7:
	  - True pitch-black conversion (RGB(5,5,10), SmoothPlastic, stripped textures/decals +
	    pitch-black Fill Highlight with razor-sharp tier-colored rim OutlineColor so bright
	    lightning flashes never leak color!)
	  - Critically damped spring scale-pop (0.3 -> 1.15 -> 1.0) on every tier silhouette swap
	  - Escalating hover bob & vibrational energy wiggle
	  - Phase 6 implosion shrink (1.0 -> 0.72) with blinding white-gold internal core glow
	  - Phase 7 elastic leap burst reveal + continuous smooth sin(t) tail/fin swimming undulation!
]]

local RunService = game:GetService("RunService")

local AssetFactory = require(script.Parent.AssetFactory)
local FishCatalogConfig = require(script.Parent.Parent.Config.FishCatalogConfig)
local RarityTiersConfig = require(script.Parent.Parent.Config.RarityTiersConfig)

local SilhouetteDirector = {}
SilhouetteDirector.__index = SilhouetteDirector

export type SilhouetteDirectorImpl = typeof(setmetatable(
	{} :: {
		_container: Folder,
		_stageOrigin: CFrame,
		_activeModel: Model?,
		_highlight: Highlight?,
		_coreLight: PointLight?,
		_coreOrb: Part?,
		_conn: RBXScriptConnection?,
		_isRevealed: boolean,
		_isImploding: boolean,
		_elapsed: number,
		_baseScale: number,
		_curScale: number,
		_targetScale: number,
		_scaleVel: number,
		_hoverHeight: number,
		_targetHoverHeight: number,
		_wobbleSpeed: number,
		_wobbleAmp: number,
		_yawOffsetRad: number,
		_swimSpeed: number,
		_swimAmp: number,
		_revealLeapOffset: number,
		_basePartOffsets: { { Part: BasePart, LocalCF: CFrame, Phase: number, Weight: number } },
	},
	SilhouetteDirector
))

function SilhouetteDirector.new(container: Folder, stageOrigin: CFrame): SilhouetteDirectorImpl
	local self = setmetatable({
		_container = container,
		_stageOrigin = stageOrigin,
		_activeModel = nil,
		_highlight = nil,
		_coreLight = nil,
		_coreOrb = nil,
		_conn = nil,
		_isRevealed = false,
		_isImploding = false,
		_elapsed = 0,
		_baseScale = 1.0,
		_curScale = 0.05,
		_targetScale = 1.0,
		_scaleVel = 0,
		_hoverHeight = 3.0,
		_targetHoverHeight = 3.0,
		_wobbleSpeed = 3.5,
		_wobbleAmp = 0.18,
		_yawOffsetRad = math.rad(-90),
		_swimSpeed = 2.6,
		_swimAmp = 0.35,
		_revealLeapOffset = 0,
		_basePartOffsets = {},
	}, SilhouetteDirector)

	self._conn = RunService.RenderStepped:Connect(function(dt: number)
		self:_step(math.min(dt, 0.05))
	end)

	return self
end

local function convertModelToPitchBlackSilhouette(model: Model, rimColor: Color3): Highlight
	for _, desc in model:GetDescendants() do
		if desc:IsA("BasePart") then
			desc.Color = Color3.fromRGB(5, 5, 10)
			desc.Material = Enum.Material.SmoothPlastic
			desc.Reflectance = 0
			desc.CastShadow = false
			desc.Anchored = true
			desc.CanCollide = false
			desc.CanTouch = false
			desc.CanQuery = false
		elseif desc:IsA("Texture") or desc:IsA("Decal") or desc:IsA("SurfaceAppearance") then
			desc:Destroy()
		elseif desc:IsA("ParticleEmitter") or desc:IsA("Beam") or desc:IsA("Trail") then
			desc.Enabled = false
		end
	end

	-- Deep obsidian mystery silhouette with razor-bright tier-colored energy rim around sculpted 3D fins!
	local hl = Instance.new("Highlight")
	hl.Name = "SilhouetteHighlight"
	hl.FillColor = Color3.fromRGB(10, 6, 22)
	hl.FillTransparency = 0.04
	hl.OutlineColor = rimColor
	hl.OutlineTransparency = 0.05
	hl.DepthMode = Enum.HighlightDepthMode.Occluded
	hl.Parent = model
	return hl
end

function SilhouetteDirector._clearActiveModel(self: SilhouetteDirectorImpl)
	table.clear(self._basePartOffsets)
	self._highlight = nil
	if self._activeModel then
		self._activeModel:Destroy()
		self._activeModel = nil
	end
	if self._coreOrb then
		self._coreOrb:Destroy()
		self._coreOrb = nil
		self._coreLight = nil
	end
end

function SilhouetteDirector.ShowSilhouetteForTier(self: SilhouetteDirectorImpl, tier: RarityTiersConfig.RarityTier, overrideFishId: string?)
	self:_clearActiveModel()
	self._isRevealed = false
	self._isImploding = false

	local fishId = overrideFishId or tier.DefaultFishId
	local fish = FishCatalogConfig.GetFish(fishId)
	local model = AssetFactory.CloneFishModel(fish.Id)

	self._highlight = convertModelToPitchBlackSilhouette(model, tier.RimOutlineColor)
	self._baseScale = fish.ScaleMultiplier
	self._curScale = math.max(0.05, self._baseScale * 0.30)
	self._targetScale = self._baseScale
	self._scaleVel = self._baseScale * 7.5 -- juicy elastic pop overshoot (~1.15x -> 1.0x)!
	self._targetHoverHeight = tier.SilhouetteHoverHeight
	self._hoverHeight = tier.SilhouetteHoverHeight - 0.85
	self._wobbleSpeed = tier.SilhouetteWobbleSpeed
	self._wobbleAmp = tier.SilhouetteWobbleAmp
	self._yawOffsetRad = math.rad(fish.RevealYawOffsetDeg)

	model:ScaleTo(self._curScale)
	model:PivotTo(self._stageOrigin * CFrame.new(0, self._hoverHeight, 0) * CFrame.Angles(0, self._yawOffsetRad, 0))
	model.Parent = self._container
	self._activeModel = model
end

function SilhouetteDirector.StartImplosion(self: SilhouetteDirectorImpl)
	self._isImploding = true
	self._targetScale = self._baseScale * 0.72
	self._scaleVel = 0

	if self._highlight then
		-- Blinding pure white-gold energy cracking through the compressed silhouette!
		self._highlight.OutlineColor = Color3.fromRGB(255, 250, 210)
		self._highlight.OutlineTransparency = 0
		self._highlight.FillColor = Color3.fromRGB(255, 248, 220)
		self._highlight.FillTransparency = 0.55
	end

	-- Blinding internal golden-white energy core piercing out of the silhouette chest
	local orb = Instance.new("Part")
	orb.Name = "ImplosionCore"
	orb.Shape = Enum.PartType.Ball
	orb.Size = Vector3.new(1.2, 1.2, 1.2)
	orb.Color = Color3.fromRGB(255, 252, 232)
	orb.Material = Enum.Material.Neon
	orb.Anchored = true
	orb.CanCollide = false
	orb.CanTouch = false
	orb.CanQuery = false
	orb.CastShadow = false
	orb.CFrame = self._stageOrigin * CFrame.new(0, self._hoverHeight, 0)

	local pl = Instance.new("PointLight")
	pl.Color = Color3.fromRGB(255, 242, 170)
	pl.Range = 28
	pl.Brightness = 6.5
	pl.Parent = orb

	orb.Parent = self._container
	self._coreOrb = orb
	self._coreLight = pl
end

function SilhouetteDirector.RevealFullFish(self: SilhouetteDirectorImpl, fishId: string, tier: RarityTiersConfig.RarityTier)
	self:_clearActiveModel()
	self._isRevealed = true
	self._isImploding = false

	local fish = FishCatalogConfig.GetFish(fishId)
	local model = AssetFactory.CloneFishModel(fish.Id)

	self._baseScale = fish.ScaleMultiplier
	self._curScale = math.max(0.05, self._baseScale * 0.40)
	self._targetScale = self._baseScale
	self._scaleVel = self._baseScale * 8.8 -- explosive elastic leap burst (0.4 -> 1.18 -> 1.0)!
	self._targetHoverHeight = fish.HoverOffsetY
	self._hoverHeight = fish.HoverOffsetY - 2.4 -- leaps dramatically upward out of the water splash!
	self._revealLeapOffset = -2.4
	self._yawOffsetRad = math.rad(fish.RevealYawOffsetDeg)
	self._swimSpeed = fish.SwimSpeed
	self._swimAmp = fish.SwimAmplitude

	-- Subtle radiant heavenly rim Highlight on the full-color sculpted 3D fish (fill 100% transparent so true textures pop!)
	local hl = Instance.new("Highlight")
	hl.Name = "CelestialRimHighlight"
	hl.FillTransparency = 1
	hl.OutlineColor = tier.RimOutlineColor
	hl.OutlineTransparency = 0.55
	hl.DepthMode = Enum.HighlightDepthMode.Occluded
	hl.Parent = model
	self._highlight = hl

	-- Crisp shimmering golden star-dust halo radiating gently behind the revealed fish!
	if model.PrimaryPart then
		local aura = Instance.new("ParticleEmitter")
		aura.Name = "RevealFishShimmer"
		aura.Color = ColorSequence.new({
			ColorSequenceKeypoint.new(0, Color3.fromRGB(255, 255, 235)),
			ColorSequenceKeypoint.new(0.5, tier.RimOutlineColor),
			ColorSequenceKeypoint.new(1, tier.PuddleCoreColor),
		})
		aura.Size = NumberSequence.new({
			NumberSequenceKeypoint.new(0, 0),
			NumberSequenceKeypoint.new(0.25, 0.32),
			NumberSequenceKeypoint.new(1, 0),
		})
		aura.Transparency = NumberSequence.new({
			NumberSequenceKeypoint.new(0, 0.15),
			NumberSequenceKeypoint.new(0.7, 0.35),
			NumberSequenceKeypoint.new(1, 1),
		})
		aura.Lifetime = NumberRange.new(0.7, 1.3)
		aura.Speed = NumberRange.new(1.5, 4.5)
		aura.SpreadAngle = Vector2.new(180, 180)
		aura.Drag = 2.2
		aura.Rate = 24
		aura.LightEmission = 0.85
		aura.LightInfluence = 0
		aura.ZOffset = -1.5
		aura.Parent = model.PrimaryPart
	end

	-- Cache local part offsets for smooth continuous sin(t) swimming tail/fin undulation!
	local pivot = model:GetPivot()
	for _, desc in model:GetDescendants() do
		if desc:IsA("BasePart") and desc ~= model.PrimaryPart then
			local rel = pivot:ToObjectSpace(desc.CFrame)
			local isTailOrFin = string.find(desc.Name, "Tail") ~= nil or string.find(desc.Name, "Fin") ~= nil or string.find(desc.Name, "Pec") ~= nil or string.find(desc.Name, "Barbel") ~= nil
			local weight = if isTailOrFin then 1.0 else math.clamp(math.abs(rel.Position.Z) * 0.14, 0, 0.35)
			table.insert(self._basePartOffsets, {
				Part = desc,
				LocalCF = rel,
				Phase = rel.Position.Z * 0.9,
				Weight = weight,
			})
		end
	end

	model:ScaleTo(self._curScale)
	model:PivotTo(self._stageOrigin * CFrame.new(0, self._hoverHeight, 0) * CFrame.Angles(0, self._yawOffsetRad, 0))
	model.Parent = self._container
	self._activeModel = model
end

function SilhouetteDirector._step(self: SilhouetteDirectorImpl, dt: number)
	self._elapsed += dt
	local model = self._activeModel
	if not model or not model.Parent then
		return
	end

	-- Critically-damped spring scale animation
	local stiffness = if self._isImploding then 45.0 else 160.0
	local damping = if self._isImploding then 11.0 else 13.5
	local accel = (self._targetScale - self._curScale) * stiffness - self._scaleVel * damping
	self._scaleVel += accel * dt
	self._curScale = math.max(0.05, self._curScale + self._scaleVel * dt)
	model:ScaleTo(self._curScale)

	-- Smooth hover height & upward leap interpolation
	self._hoverHeight += (self._targetHoverHeight - self._hoverHeight) * math.min(1, dt * 6.5)

	local posOffset: Vector3
	local rotOffset: CFrame

	if self._isRevealed then
		-- Triumphant graceful mid-air hover & gentle arching pitch
		local bobY = math.sin(self._elapsed * self._swimSpeed) * self._swimAmp
		local yawSway = math.sin(self._elapsed * 1.45) * math.rad(7.5)
		local pitchArch = math.rad(10) + math.sin(self._elapsed * self._swimSpeed * 0.7) * math.rad(4.5)
		local rollBank = math.cos(self._elapsed * 1.6) * math.rad(5.0)
		posOffset = Vector3.new(0, self._hoverHeight + bobY, 0)
		rotOffset = CFrame.Angles(0, self._yawOffsetRad + yawSway, 0) * CFrame.Angles(pitchArch, 0, rollBank)
	elseif self._isImploding then
		-- Intense breathless micro-vibration before detonation
		local vib = 0.08
		posOffset = Vector3.new(
			math.noise(self._elapsed * 45, 1.3) * vib,
			self._hoverHeight + math.noise(self._elapsed * 45, 7.9) * vib,
			0
		)
		rotOffset = CFrame.Angles(0, self._yawOffsetRad, math.noise(self._elapsed * 40, 3.7) * math.rad(5))
		if self._coreOrb then
			local pulse = 1.6 + math.sin(self._elapsed * 28) * 0.45
			self._coreOrb.Size = Vector3.new(pulse, pulse, pulse)
			self._coreOrb.CFrame = self._stageOrigin * CFrame.new(posOffset)
		end
	else
		-- Escalating silhouette bob & pent-up energy wobble
		local bobY = math.sin(self._elapsed * self._wobbleSpeed) * self._wobbleAmp
		local rotZ = math.sin(self._elapsed * self._wobbleSpeed * 1.3) * math.rad(4.5 + self._wobbleSpeed * 0.45)
		local rotY = math.cos(self._elapsed * self._wobbleSpeed * 0.75) * math.rad(9.0)
		posOffset = Vector3.new(0, self._hoverHeight + bobY, 0)
		rotOffset = CFrame.Angles(0, self._yawOffsetRad + rotY, rotZ)
	end

	local targetPivot = self._stageOrigin * CFrame.new(posOffset) * rotOffset
	model:PivotTo(targetPivot)

	-- Continuous procedural sin(t) tail/fin swimming undulation on multi-part models during reveal!
	if self._isRevealed and #self._basePartOffsets > 0 then
		local scaleRatio = self._curScale / math.max(0.05, self._baseScale)
		for _, item in self._basePartOffsets do
			if item.Part.Parent and item.Weight > 0.01 then
				local wave = math.sin(self._elapsed * (self._swimSpeed * 2.1) - item.Phase) * item.Weight
				local scaledPos = item.LocalCF.Position * scaleRatio
				local scaledLocal = CFrame.new(scaledPos) * (item.LocalCF - item.LocalCF.Position)
				local wag = CFrame.Angles(0, wave * math.rad(14), wave * math.rad(8))
				item.Part.CFrame = targetPivot * scaledLocal * wag
			end
		end
	end
end

function SilhouetteDirector.Destroy(self: SilhouetteDirectorImpl)
	if self._conn then
		self._conn:Disconnect()
		self._conn = nil
	end
	self:_clearActiveModel()
end

return SilhouetteDirector

]=])
writeScript(modFolder, "ModuleScript", "UIDirector", [=[
--!strict
--[[
	UIDirector.luau
	Responsive CutsceneScreenGui controller matching the exact viral Roblox RNG roll & Celestial reveal UI:
	  - IgnoreGuiInset = true, ResetOnSpawn = false, clean Scale-based framing for PC, ultrawide & mobile
	  - Subtle curved dark cinematic frame border + radial anime/Roblox speed-lines vignette (Phase 5)
	  - Top-center bold escalating "1 IN <odds>" rolling counter with logarithmic interpolation,
	    per-tier color gradients, thick dark strokes, bounce punches & high-tier tremble!
	  - Pure White-Gold Impact Flash overlay (#FFFDF0, 0.08s hold -> 0.45s smooth fade)
	  - Phase 7 Epic 3-Line Stacked Reveal Typography (staggered 0.06s Back/Elastic spring bounce):
	      Line 1: THE HEAVENS HAVE CHOSEN YOU
	      Line 2: 1 IN 100,000  (or dynamic rolled rarity e.g. 1 IN 100Qi)
	      Line 3: CELESTIAL!!   (sunburst yellow->orange gradient + animated diagonal white shine sweep!)
	  - Bottom-center Fish Info Pill ([CELESTIAL KOI LEVIATHAN] — 482.5 kg + pulsing [Click anywhere to claim])
	  - Subtle bottom-right Skip pill
]]

local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")

local RarityTiersConfig = require(script.Parent.Parent.Config.RarityTiersConfig)

local UIDirector = {}
UIDirector.__index = UIDirector

export type UIDirectorImpl = typeof(setmetatable(
	{} :: {
		_gui: ScreenGui,
		_frameBorder: Frame,
		_speedLinesFrame: Frame,
		_flashFrame: Frame,
		_counterContainer: Frame,
		_counterScale: UIScale,
		_inLabel: TextLabel,
		_oddsLabel: TextLabel,
		_oddsGradient: UIGradient,
		_oddsStroke: UIStroke,
		_revealStack: Frame,
		_line1: TextLabel,
		_line1Scale: UIScale,
		_line2: TextLabel,
		_line2Scale: UIScale,
		_line3: TextLabel,
		_line3Scale: UIScale,
		_line3Grad: UIGradient,
		_line3Shine: UIGradient?,
		_fishPill: Frame,
		_fishNameLabel: TextLabel,
		_claimPrompt: TextLabel,
		_claimOverlayBtn: TextButton,
		_skipBtn: TextButton,
		_conn: RBXScriptConnection?,
		_elapsed: number,
		_trembleAmp: number,
		_revealVisible: boolean,
		_onSkip: (() -> ())?,
		_onClaim: (() -> ())?,
	},
	UIDirector
))

local function makeStroke(parent: Instance, color: Color3, thickness: number): UIStroke
	local st = Instance.new("UIStroke")
	st.Color = color
	st.Thickness = thickness
	st.ApplyStrokeMode = Enum.ApplyStrokeMode.Contextual
	st.LineJoinMode = Enum.LineJoinMode.Round
	st.Parent = parent
	return st
end

local function makeLabel(props: {
	Name: string,
	Text: string,
	Font: Enum.Font,
	Color: Color3,
	Size: UDim2,
	Position: UDim2,
	AnchorPoint: Vector2?,
	StrokeColor: Color3,
	StrokeThickness: number,
	ZIndex: number?,
	Parent: Instance,
}): (TextLabel, UIStroke)
	local lbl = Instance.new("TextLabel")
	lbl.Name = props.Name
	lbl.Text = props.Text
	lbl.Font = props.Font
	lbl.TextColor3 = props.Color
	lbl.TextScaled = true
	lbl.BackgroundTransparency = 1
	lbl.Size = props.Size
	lbl.Position = props.Position
	lbl.AnchorPoint = props.AnchorPoint or Vector2.new(0.5, 0.5)
	lbl.ZIndex = props.ZIndex or 10
	lbl.Parent = props.Parent
	local st = makeStroke(lbl, props.StrokeColor, props.StrokeThickness)
	return lbl, st
end

function UIDirector.new(onSkip: (() -> ())?, onClaim: (() -> ())?): UIDirectorImpl
	local localPlayer = Players.LocalPlayer
	local playerGui = localPlayer:WaitForChild("PlayerGui")

	local gui = Instance.new("ScreenGui")
	gui.Name = "FishingCutsceneUI"
	gui.IgnoreGuiInset = true
	gui.ResetOnSpawn = false
	gui.DisplayOrder = 50
	gui.ZIndexBehavior = Enum.ZIndexBehavior.Sibling

	-- 1. Subtle Curved Cinematic Frame Border (echoing viral reference framing!)
	local border = Instance.new("Frame")
	border.Name = "CinematicFrameBorder"
	border.Size = UDim2.fromScale(1.0, 1.0)
	border.BackgroundTransparency = 1
	border.ZIndex = 2
	border.Parent = gui

	local corner = Instance.new("UICorner")
	corner.CornerRadius = UDim.new(0.025, 0)
	corner.Parent = border

	local borderStroke = Instance.new("UIStroke")
	borderStroke.Color = Color3.fromRGB(8, 8, 12)
	borderStroke.Thickness = 18
	borderStroke.Transparency = 1
	borderStroke.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
	borderStroke.Parent = border

	-- Subtle top & bottom thin cinematic letterbox bars
	for _, barInfo in {
		{ Name = "TopBar", Pos = UDim2.fromScale(0.5, 0), Anchor = Vector2.new(0.5, 0) },
		{ Name = "BotBar", Pos = UDim2.fromScale(0.5, 1), Anchor = Vector2.new(0.5, 1) },
	} do
		local bar = Instance.new("Frame")
		bar.Name = barInfo.Name
		bar.Size = UDim2.fromScale(1, 0.045)
		bar.Position = barInfo.Pos
		bar.AnchorPoint = barInfo.Anchor
		bar.BackgroundColor3 = Color3.fromRGB(6, 6, 10)
		bar.BackgroundTransparency = 0.25
		bar.BorderSizePixel = 0
		bar.ZIndex = 3
		bar.Parent = border
	end

	-- 2. Radial Anime/Roblox Speed Lines Overlay (fades in at Phase 5 overdrive!)
	local speedFrame = Instance.new("Frame")
	speedFrame.Name = "SpeedLinesOverlay"
	speedFrame.Size = UDim2.fromScale(1, 1)
	speedFrame.BackgroundTransparency = 1
	speedFrame.Visible = false
	speedFrame.ZIndex = 4
	speedFrame.Parent = gui

	for i = 1, 24 do
		local ang = (i / 24) * 360
		local ray = Instance.new("Frame")
		ray.Name = `SpeedLine_{i}`
		ray.Size = UDim2.fromScale(0.004 + (i % 3) * 0.002, 0.34)
		ray.AnchorPoint = Vector2.new(0.5, 0)
		local rad = math.rad(ang)
		ray.Position = UDim2.fromScale(0.5 + math.cos(rad) * 0.44, 0.5 + math.sin(rad) * 0.44)
		ray.Rotation = ang + 90
		ray.BackgroundColor3 = Color3.fromRGB(255, 255, 255)
		ray.BackgroundTransparency = 0.78
		ray.BorderSizePixel = 0
		ray.Parent = speedFrame
	end

	-- 3. Escalating Top-Center "1 IN <ODDS>" Counter (TOP-anchored at Y=0.075 so NEVER clipped!)
	local counterBox = Instance.new("Frame")
	counterBox.Name = "EscalatingCounter"
	counterBox.Size = UDim2.fromScale(0.68, 0.115)
	counterBox.Position = UDim2.fromScale(0.5, 0.075)
	counterBox.AnchorPoint = Vector2.new(0.5, 0)
	counterBox.BackgroundTransparency = 1
	counterBox.Visible = false
	counterBox.ZIndex = 12
	counterBox.Parent = gui

	local counterScale = Instance.new("UIScale")
	counterScale.Scale = 1
	counterScale.Parent = counterBox

	local counterLayout = Instance.new("UIListLayout")
	counterLayout.FillDirection = Enum.FillDirection.Horizontal
	counterLayout.HorizontalAlignment = Enum.HorizontalAlignment.Center
	counterLayout.VerticalAlignment = Enum.VerticalAlignment.Center
	counterLayout.Padding = UDim.new(0.015, 0)
	counterLayout.Parent = counterBox

	local inLabel = Instance.new("TextLabel")
	inLabel.Name = "Prefix1IN"
	inLabel.Text = "1 IN"
	inLabel.Font = Enum.Font.FredokaOne
	inLabel.TextColor3 = Color3.fromRGB(255, 255, 255)
	inLabel.TextScaled = true
	inLabel.BackgroundTransparency = 1
	inLabel.Size = UDim2.fromScale(0.24, 0.88)
	inLabel.TextXAlignment = Enum.TextXAlignment.Right
	inLabel.Parent = counterBox
	makeStroke(inLabel, Color3.fromRGB(16, 12, 24), 4.5)

	local oddsLabel = Instance.new("TextLabel")
	oddsLabel.Name = "OddsNumber"
	oddsLabel.Text = "1"
	oddsLabel.Font = Enum.Font.FredokaOne
	oddsLabel.TextColor3 = Color3.fromRGB(255, 255, 255)
	oddsLabel.TextScaled = true
	oddsLabel.BackgroundTransparency = 1
	oddsLabel.Size = UDim2.fromScale(0.52, 1.0)
	oddsLabel.TextXAlignment = Enum.TextXAlignment.Left
	oddsLabel.Parent = counterBox

	local oddsGrad = Instance.new("UIGradient")
	oddsGrad.Rotation = 90
	oddsGrad.Color = ColorSequence.new(Color3.fromRGB(175, 255, 165), Color3.fromRGB(52, 224, 78))
	oddsGrad.Parent = oddsLabel
	local oddsStroke = makeStroke(oddsLabel, Color3.fromRGB(18, 36, 18), 5.0)

	-- 4. Phase 7 Epic 3-Line Stacked Reveal Banner (TOP-anchored at Y=0.065 so NEVER clipped!)
	local revealStack = Instance.new("Frame")
	revealStack.Name = "CelestialRevealBanner"
	revealStack.Size = UDim2.fromScale(0.84, 0.25)
	revealStack.Position = UDim2.fromScale(0.5, 0.065)
	revealStack.AnchorPoint = Vector2.new(0.5, 0)
	revealStack.BackgroundTransparency = 1
	revealStack.Visible = false
	revealStack.ZIndex = 18
	revealStack.Parent = gui

	local line1 = makeLabel({
		Name = "Line1_Subtitle",
		Text = "THE HEAVENS HAVE CHOSEN YOU",
		Font = Enum.Font.FredokaOne,
		Color = Color3.fromRGB(255, 255, 255),
		Size = UDim2.fromScale(0.95, 0.17),
		Position = UDim2.fromScale(0.5, 0.12),
		StrokeColor = Color3.fromRGB(26, 20, 38), -- #1A1426
		StrokeThickness = 3.5,
		ZIndex = 19,
		Parent = revealStack,
	})
	local line1Scale = Instance.new("UIScale")
	line1Scale.Scale = 0.01
	line1Scale.Parent = line1

	local line2 = makeLabel({
		Name = "Line2_Odds",
		Text = "1 IN 100,000",
		Font = Enum.Font.FredokaOne,
		Color = Color3.fromRGB(255, 255, 255),
		Size = UDim2.fromScale(0.95, 0.34),
		Position = UDim2.fromScale(0.5, 0.40),
		StrokeColor = Color3.fromRGB(20, 14, 31), -- #140E1F
		StrokeThickness = 5.5,
		ZIndex = 20,
		Parent = revealStack,
	})
	local line2Grad = Instance.new("UIGradient")
	line2Grad.Rotation = 90
	line2Grad.Color = ColorSequence.new(Color3.fromRGB(255, 255, 255), Color3.fromRGB(255, 233, 138))
	line2Grad.Parent = line2
	local line2Scale = Instance.new("UIScale")
	line2Scale.Scale = 0.01
	line2Scale.Parent = line2

	local line3 = makeLabel({
		Name = "Line3_Title",
		Text = "CELESTIAL!!",
		Font = Enum.Font.FredokaOne,
		Color = Color3.fromRGB(255, 255, 255),
		Size = UDim2.fromScale(0.98, 0.44),
		Position = UDim2.fromScale(0.5, 0.77),
		StrokeColor = Color3.fromRGB(20, 14, 31),
		StrokeThickness = 6.5,
		ZIndex = 21,
		Parent = revealStack,
	})
	local line3Grad = Instance.new("UIGradient")
	line3Grad.Rotation = 90
	line3Grad.Color = ColorSequence.new(Color3.fromRGB(255, 241, 118), Color3.fromRGB(255, 145, 0))
	line3Grad.Parent = line3
	local line3Scale = Instance.new("UIScale")
	line3Scale.Scale = 0.01
	line3Scale.Parent = line3

	-- Animated diagonal white shine sweep overlaid cleanly on Line 3 every 1.8s!
	local line3ShineLabel = Instance.new("TextLabel")
	line3ShineLabel.Name = "Line3_ShineOverlay"
	line3ShineLabel.Text = "CELESTIAL!!"
	line3ShineLabel.Font = Enum.Font.FredokaOne
	line3ShineLabel.TextColor3 = Color3.fromRGB(255, 255, 255)
	line3ShineLabel.TextScaled = true
	line3ShineLabel.BackgroundTransparency = 1
	line3ShineLabel.Size = UDim2.fromScale(1, 1)
	line3ShineLabel.Position = UDim2.fromScale(0.5, 0.5)
	line3ShineLabel.AnchorPoint = Vector2.new(0.5, 0.5)
	line3ShineLabel.ZIndex = 22
	line3ShineLabel.Parent = line3

	local shineGrad = Instance.new("UIGradient")
	shineGrad.Rotation = 25
	shineGrad.Offset = Vector2.new(-1.3, 0)
	shineGrad.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0.00, 1),
		NumberSequenceKeypoint.new(0.42, 1),
		NumberSequenceKeypoint.new(0.50, 0.18),
		NumberSequenceKeypoint.new(0.58, 1),
		NumberSequenceKeypoint.new(1.00, 1),
	})
	shineGrad.Parent = line3ShineLabel

	-- 5. Bottom-Center Fish Info Pill ([CELESTIAL KOI LEVIATHAN] — 482.5 kg + Click to claim)
	local pill = Instance.new("Frame")
	pill.Name = "FishInfoPill"
	pill.Size = UDim2.fromScale(0.48, 0.115)
	pill.Position = UDim2.fromScale(0.5, 0.87)
	pill.AnchorPoint = Vector2.new(0.5, 0.5)
	pill.BackgroundColor3 = Color3.fromRGB(14, 12, 24)
	pill.BackgroundTransparency = 0.32
	pill.Visible = false
	pill.ZIndex = 22
	pill.Parent = gui

	local pillCorner = Instance.new("UICorner")
	pillCorner.CornerRadius = UDim.new(0.32, 0)
	pillCorner.Parent = pill
	makeStroke(pill, Color3.fromRGB(255, 224, 96), 3.0)

	local fishNameLbl = makeLabel({
		Name = "FishNameWeight",
		Text = "[CELESTIAL KOI LEVIATHAN] — 482.5 kg",
		Font = Enum.Font.GothamBlack,
		Color = Color3.fromRGB(255, 248, 212),
		Size = UDim2.fromScale(0.92, 0.48),
		Position = UDim2.fromScale(0.5, 0.34),
		StrokeColor = Color3.fromRGB(20, 14, 28),
		StrokeThickness = 2.5,
		ZIndex = 23,
		Parent = pill,
	})

	local claimPrompt = makeLabel({
		Name = "ClaimPrompt",
		Text = "Click anywhere to claim",
		Font = Enum.Font.GothamBold,
		Color = Color3.fromRGB(208, 232, 255),
		Size = UDim2.fromScale(0.75, 0.32),
		Position = UDim2.fromScale(0.5, 0.76),
		StrokeColor = Color3.fromRGB(12, 16, 28),
		StrokeThickness = 2.0,
		ZIndex = 23,
		Parent = pill,
	})
	claimPrompt.Visible = false

	-- Invisible full-screen click-to-claim button (enabled 2.0s after reveal)
	local claimBtn = Instance.new("TextButton")
	claimBtn.Name = "ClickToClaimOverlay"
	claimBtn.Size = UDim2.fromScale(1, 1)
	claimBtn.BackgroundTransparency = 1
	claimBtn.Text = ""
	claimBtn.Visible = false
	claimBtn.ZIndex = 30
	claimBtn.Parent = gui

	-- Subtle bottom-right Skip Pill
	local skipBtn = Instance.new("TextButton")
	skipBtn.Name = "SkipButton"
	skipBtn.Size = UDim2.fromScale(0.095, 0.048)
	skipBtn.Position = UDim2.fromScale(0.94, 0.935)
	skipBtn.AnchorPoint = Vector2.new(0.5, 0.5)
	skipBtn.BackgroundColor3 = Color3.fromRGB(16, 16, 26)
	skipBtn.BackgroundTransparency = 0.35
	skipBtn.Text = "SKIP >>"
	skipBtn.Font = Enum.Font.GothamBlack
	skipBtn.TextColor3 = Color3.fromRGB(238, 242, 255)
	skipBtn.TextScaled = true
	skipBtn.ZIndex = 35
	skipBtn.Parent = gui
	local skipCorner = Instance.new("UICorner")
	skipCorner.CornerRadius = UDim.new(0.35, 0)
	skipCorner.Parent = skipBtn
	makeStroke(skipBtn, Color3.fromRGB(115, 130, 165), 2.0)

	-- 6. Pure White-Gold Impact Flash Overlay (topmost ZIndex!)
	local flash = Instance.new("Frame")
	flash.Name = "ImpactFlash"
	flash.Size = UDim2.fromScale(1, 1)
	flash.BackgroundColor3 = Color3.fromRGB(255, 253, 240) -- #FFFDF0
	flash.BackgroundTransparency = 1
	flash.BorderSizePixel = 0
	flash.ZIndex = 45
	flash.Parent = gui

	gui.Parent = playerGui

	local self = setmetatable({
		_gui = gui,
		_frameBorder = border,
		_speedLinesFrame = speedFrame,
		_flashFrame = flash,
		_counterContainer = counterBox,
		_counterScale = counterScale,
		_inLabel = inLabel,
		_oddsLabel = oddsLabel,
		_oddsGradient = oddsGrad,
		_oddsStroke = oddsStroke,
		_revealStack = revealStack,
		_line1 = line1,
		_line1Scale = line1Scale,
		_line2 = line2,
		_line2Scale = line2Scale,
		_line3 = line3,
		_line3Scale = line3Scale,
		_line3Grad = line3Grad,
		_line3Shine = shineGrad,
		_fishPill = pill,
		_fishNameLabel = fishNameLbl,
		_claimPrompt = claimPrompt,
		_claimOverlayBtn = claimBtn,
		_skipBtn = skipBtn,
		_conn = nil,
		_elapsed = 0,
		_trembleAmp = 0,
		_revealVisible = false,
		_onSkip = onSkip,
		_onClaim = onClaim,
	}, UIDirector)

	-- Fade subtle cinematic border in
	TweenService:Create(borderStroke, TweenInfo.new(0.35, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), {
		Transparency = 0.15,
	}):Play()

	skipBtn.Activated:Connect(function()
		if self._onSkip then
			self._onSkip()
		end
	end)
	claimBtn.Activated:Connect(function()
		if self._onClaim then
			self._onClaim()
		end
	end)

	self._conn = RunService.RenderStepped:Connect(function(dt: number)
		self:_step(math.min(dt, 0.05))
	end)

	return self
end

function UIDirector.ShowCounter(self: UIDirectorImpl)
	self._counterContainer.Visible = true
end

function UIDirector.SetCounterTier(self: UIDirectorImpl, tier: RarityTiersConfig.RarityTier)
	self._oddsGradient.Color = ColorSequence.new(tier.CounterGradientTop, tier.CounterGradientBottom)
	self._oddsStroke.Color = tier.StrokeColor
	self._trembleAmp = if tier.Index >= 5 then 0.0085 elseif tier.Index == 4 then 0.004 else 0

	-- Punchy upward scale bounce (+12%..+22%) on every tier escalation!
	self._counterScale.Scale = 1.18 + tier.Index * 0.025
	TweenService:Create(self._counterScale, TweenInfo.new(0.28, Enum.EasingStyle.Back, Enum.EasingDirection.Out), {
		Scale = 1.0,
	}):Play()
end

function UIDirector.UpdateRollingOdds(self: UIDirectorImpl, currentOdds: number, exactBelowMillion: boolean?)
	self._oddsLabel.Text = RarityTiersConfig.FormatOdds(currentOdds, exactBelowMillion)
end

function UIDirector.SetSpeedLinesVisible(self: UIDirectorImpl, visible: boolean)
	self._speedLinesFrame.Visible = visible
end

function UIDirector.TriggerImpactFlash(self: UIDirectorImpl, peakAlpha: number, holdSec: number, fadeSec: number, tintColor: Color3?)
	self._flashFrame.BackgroundColor3 = tintColor or Color3.fromRGB(255, 253, 240)
	self._flashFrame.BackgroundTransparency = math.clamp(1 - peakAlpha, 0, 1)
	task.delay(math.max(0.01, holdSec), function()
		if self._flashFrame.Parent then
			TweenService:Create(self._flashFrame, TweenInfo.new(fadeSec, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), {
				BackgroundTransparency = 1,
			}):Play()
		end
	end)
end

function UIDirector.ShowGrandRevealBanner(self: UIDirectorImpl, tier: RarityTiersConfig.RarityTier, rolledOdds: number, fishName: string, weightKg: number)
	self._counterContainer.Visible = false
	self._speedLinesFrame.Visible = false
	self._skipBtn.Visible = false
	self._trembleAmp = 0
	self._revealVisible = true

	local formattedOdds = RarityTiersConfig.FormatOdds(rolledOdds, true)
	self._line1.Text = tier.Subtitle
	self._line2.Text = `1 IN {formattedOdds}`
	self._line3.Text = tier.DisplayTitle
	local shineLbl = self._line3:FindFirstChild("Line3_ShineOverlay")
	if shineLbl and shineLbl:IsA("TextLabel") then
		shineLbl.Text = tier.DisplayTitle
	end
	self._line3Grad.Color = ColorSequence.new(tier.TitleGradientTop, tier.TitleGradientBottom)
	self._fishNameLabel.Text = `[{fishName}] — {string.format("%.1f", weightKg)} kg`

	self._revealStack.Visible = true

	-- Staggered 0.06s spring-bounce entrance (Back / Elastic feel!)
	local entries = {
		{ Scale = self._line1Scale, Delay = 0.00 },
		{ Scale = self._line2Scale, Delay = 0.06 },
		{ Scale = self._line3Scale, Delay = 0.12 },
	}
	for _, e in entries do
		e.Scale.Scale = 0.01
		task.delay(e.Delay, function()
			if e.Scale.Parent then
				TweenService:Create(e.Scale, TweenInfo.new(0.42, Enum.EasingStyle.Back, Enum.EasingDirection.Out), {
					Scale = 1.0,
				}):Play()
			end
		end)
	end

	-- Fade bottom Fish Info Pill in cleanly at +0.80s
	task.delay(0.80, function()
		if self._fishPill.Parent then
			self._fishPill.Visible = true
			self._fishPill.Position = UDim2.fromScale(0.5, 0.94)
			TweenService:Create(self._fishPill, TweenInfo.new(0.38, Enum.EasingStyle.Back, Enum.EasingDirection.Out), {
				Position = UDim2.fromScale(0.5, 0.87),
			}):Play()
		end
	end)
end

function UIDirector.UnlockClickToClaim(self: UIDirectorImpl)
	if self._claimPrompt.Parent then
		self._claimPrompt.Visible = true
	end
	if self._claimOverlayBtn.Parent then
		self._claimOverlayBtn.Visible = true
	end
end

function UIDirector._step(self: UIDirectorImpl, dt: number)
	self._elapsed += dt

	-- High-tier counter tremble (Tiers 4 & 5!)
	if self._trembleAmp > 0 and self._counterContainer.Visible then
		local ox = (math.noise(self._elapsed * 42, 2.1)) * self._trembleAmp
		local oy = (math.noise(self._elapsed * 42, 8.7)) * self._trembleAmp
		self._counterContainer.Position = UDim2.fromScale(0.5 + ox, 0.15 + oy)
	elseif self._counterContainer.Visible then
		self._counterContainer.Position = UDim2.fromScale(0.5, 0.15)
	end

	-- Speed lines subtle pulse
	if self._speedLinesFrame.Visible then
		self._speedLinesFrame.Rotation = math.sin(self._elapsed * 22) * 3.5
	end

	-- Diagonal white shine sweep across "CELESTIAL!!" every 1.8s + pulsing claim prompt!
	if self._revealVisible then
		if self._line3Shine then
			local cycle = (self._elapsed % 1.8) / 1.8
			local sweep = -1.35 + math.clamp(cycle / 0.42, 0, 1) * 2.70
			self._line3Shine.Offset = Vector2.new(sweep, 0)
		end
		if self._claimPrompt.Visible then
			self._claimPrompt.TextTransparency = 0.15 + 0.35 * (0.5 + 0.5 * math.sin(self._elapsed * 4.5))
		end
	end
end

function UIDirector.Destroy(self: UIDirectorImpl)
	if self._conn then
		self._conn:Disconnect()
		self._conn = nil
	end
	if self._gui.Parent then
		self._gui:Destroy()
	end
end

return UIDirector

]=])
writeScript(modFolder, "ModuleScript", "VFXDirector", [=[
--!strict
--[[
	VFXDirector.luau
	World-class AAA Roblox stylized VFX orchestrator for the 10-second escalating fishing reveal:
	  - Phase 0: Layered VFX_AuraPuddle (dark contrast rim + neon core + irregular tendrils) pops open
	  - Phases 1-5: Progressive puddle scaling & color shift, 3 animated swirling spiral vortex Beam
	    ribbons, perimeter orbiting orbs with luminous comet Trails (never blocking fish center!),
	    VelocityParallel stretched rising sparks, dark contrast ink motes (Vault contrast rule),
	    twinkling 4-point sky stars, dual-sheath forked 3D lightning bolts + impact shockwaves!
	  - Phase 6: 0.10s dramatic freeze, then inward vortex + orb implosion into the chest!
	  - Phase 7 (Grand Celestial Reveal): Sculpted 3D VFX_WaterSplashCrown eruption + turquoise/foam
	    ballistic spray + 3D droplets, volumetric golden God-Rays locked cleanly BEHIND the fish
	    (Z = -6.5), crackling golden sky lightning, balanced back-rim key lighting (zero white-out!),
	    and explosive golden star-glint bursts!
]]

local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")

local AssetFactory = require(script.Parent.AssetFactory)
local RarityTiersConfig = require(script.Parent.Parent.Config.RarityTiersConfig)

local VFXDirector = {}
VFXDirector.__index = VFXDirector

type OrbitOrb = {
	Part: Part,
	Trail: Trail,
	Angle: number,
	Radius: number,
	Height: number,
	Speed: number,
	BobPhase: number,
}

type SkyStar = {
	Model: Model,
	BasePos: Vector3,
	Phase: number,
	BaseScale: number,
}

type FlyingDrop = {
	Part: Part,
	Vel: Vector3,
	Life: number,
	MaxLife: number,
}

export type VFXDirectorImpl = typeof(setmetatable(
	{} :: {
		_container: Folder,
		_stageOrigin: CFrame,
		_conn: RBXScriptConnection?,
		_elapsed: number,
		_puddle: Model?,
		_puddleLight: PointLight?,
		_rimKeyLight: PointLight?,
		_puddleScaleCur: number,
		_puddleScaleTarget: number,
		_orbs: { OrbitOrb },
		_skyStars: { SkyStar },
		_flyingDrops: { FlyingDrop },
		_vortexModel: Model?,
		_vortexBeams: { Beam },
		_godRaysModel: Model?,
		_splashCrown: Model?,
		_ambientEmitterPart: Part?,
		_ambientEmitter: ParticleEmitter?,
		_darkMoteEmitter: ParticleEmitter?,
		_burstSparkEmitter: ParticleEmitter?,
		_waterSprayEmitter: ParticleEmitter?,
		_vortexMode: boolean,
		_frozen: boolean,
		_imploding: boolean,
		_implodeAlpha: number,
		_revealActive: boolean,
		_currentOrbColor: Color3,
	},
	VFXDirector
))

function VFXDirector.new(container: Folder, stageOrigin: CFrame): VFXDirectorImpl
	local self = setmetatable({
		_container = container,
		_stageOrigin = stageOrigin,
		_conn = nil,
		_elapsed = 0,
		_puddle = nil,
		_puddleLight = nil,
		_rimKeyLight = nil,
		_puddleScaleCur = 0.05,
		_puddleScaleTarget = 1.0,
		_orbs = {},
		_skyStars = {},
		_flyingDrops = {},
		_vortexModel = nil,
		_vortexBeams = {},
		_godRaysModel = nil,
		_splashCrown = nil,
		_ambientEmitterPart = nil,
		_ambientEmitter = nil,
		_darkMoteEmitter = nil,
		_burstSparkEmitter = nil,
		_waterSprayEmitter = nil,
		_vortexMode = false,
		_frozen = false,
		_imploding = false,
		_implodeAlpha = 0,
		_revealActive = false,
		_currentOrbColor = Color3.fromRGB(150, 225, 255),
	}, VFXDirector)

	self._conn = RunService.RenderStepped:Connect(function(dt: number)
		self:_step(math.min(dt, 0.05))
	end)

	return self
end

function VFXDirector._spawnVortexRibbons(self: VFXDirectorImpl, colorA: Color3, colorB: Color3)
	if self._vortexModel and self._vortexModel.Parent then
		return
	end
	local vm = Instance.new("Model")
	vm.Name = "VFX_SpiralVortexRibbons"

	local pivot = Instance.new("Part")
	pivot.Name = "VortexPivot"
	pivot.Size = Vector3.new(0.4, 0.4, 0.4)
	pivot.Transparency = 1
	pivot.Anchored = true
	pivot.CanCollide = false
	pivot.CanTouch = false
	pivot.CanQuery = false
	pivot.CastShadow = false
	pivot.CFrame = self._stageOrigin * CFrame.new(0, 0.25, 0)
	pivot.Parent = vm

	local beams: { Beam } = {}
	for i = 1, 3 do
		local ang0 = (i / 3) * math.pi * 2
		local ang1 = ang0 + math.rad(135)
		local rBot = 6.6
		local rTop = 5.0

		local a0 = Instance.new("Attachment")
		a0.Name = `VBot_{i}`
		a0.Position = Vector3.new(math.cos(ang0) * rBot, 0.2, math.sin(ang0) * rBot)
		a0.Axis = Vector3.new(-math.sin(ang0), 0.35, math.cos(ang0)).Unit
		a0.Parent = pivot

		local a1 = Instance.new("Attachment")
		a1.Name = `VTop_{i}`
		a1.Position = Vector3.new(math.cos(ang1) * rTop, 8.8, math.sin(ang1) * rTop)
		a1.Axis = Vector3.new(-math.sin(ang1), 0.35, math.cos(ang1)).Unit
		a1.Parent = pivot

		local beam = Instance.new("Beam")
		beam.Name = `VortexRibbon_{i}`
		beam.Attachment0 = a0
		beam.Attachment1 = a1
		beam.Color = ColorSequence.new({
			ColorSequenceKeypoint.new(0, colorB),
			ColorSequenceKeypoint.new(0.5, colorA),
			ColorSequenceKeypoint.new(1, Color3.fromRGB(255, 255, 255)),
		})
		beam.Transparency = NumberSequence.new({
			NumberSequenceKeypoint.new(0, 1),
			NumberSequenceKeypoint.new(0.22, 0.72),
			NumberSequenceKeypoint.new(0.75, 0.78),
			NumberSequenceKeypoint.new(1, 1),
		})
		beam.Width0 = 0.85
		beam.Width1 = 0.22
		beam.CurveSize0 = 4.2
		beam.CurveSize1 = -4.2
		beam.Segments = 18
		beam.FaceCamera = true
		beam.LightEmission = 0.65
		beam.LightInfluence = 0
		beam.Parent = pivot
		table.insert(beams, beam)
	end

	vm.PrimaryPart = pivot
	vm.Parent = self._container
	self._vortexModel = vm
	self._vortexBeams = beams
end

function VFXDirector._recolorVortex(self: VFXDirectorImpl, colorA: Color3, colorB: Color3, opacityPeak: number)
	for _, beam in self._vortexBeams do
		if beam.Parent then
			beam.Color = ColorSequence.new({
				ColorSequenceKeypoint.new(0, colorB),
				ColorSequenceKeypoint.new(0.55, colorA),
				ColorSequenceKeypoint.new(1, Color3.fromRGB(255, 255, 240)),
			})
			beam.Transparency = NumberSequence.new({
				NumberSequenceKeypoint.new(0, 1),
				NumberSequenceKeypoint.new(0.20, opacityPeak),
				NumberSequenceKeypoint.new(0.78, math.min(0.92, opacityPeak + 0.12)),
				NumberSequenceKeypoint.new(1, 1),
			})
		end
	end
end

function VFXDirector.SpawnStagePuddle(self: VFXDirectorImpl, tier1: RarityTiersConfig.RarityTier)
	local puddle = AssetFactory.CreateAuraPuddle(tier1.PuddleCoreColor, tier1.PuddleOuterColor)
	puddle:ScaleTo(0.05)
	puddle:PivotTo(self._stageOrigin * CFrame.new(0, 0.05, 0))
	puddle.Parent = self._container
	self._puddle = puddle
	self._puddleScaleCur = 0.05
	self._puddleScaleTarget = tier1.PuddleScale

	-- Emitter & soft ground bounce light host (ring disc emitter frames the fish without blocking its face!)
	local lightHost = Instance.new("Part")
	lightHost.Name = "PuddleFXHost"
	lightHost.Size = Vector3.new(9.5, 0.2, 9.5)
	lightHost.Transparency = 1
	lightHost.Anchored = true
	lightHost.CanCollide = false
	lightHost.CanTouch = false
	lightHost.CanQuery = false
	lightHost.CastShadow = false
	lightHost.CFrame = self._stageOrigin * CFrame.new(0, 0.45, 0)

	local pl = Instance.new("PointLight")
	pl.Color = tier1.PuddleCoreColor
	pl.Range = 22
	pl.Brightness = 1.65
	pl.Parent = lightHost

	-- Back-rim hero key light positioned above & behind the fish so 3D scales shimmer without white-out!
	local rimHost = Instance.new("Part")
	rimHost.Name = "RimKeyLightHost"
	rimHost.Size = Vector3.new(0.4, 0.4, 0.4)
	rimHost.Transparency = 1
	rimHost.Anchored = true
	rimHost.CanCollide = false
	rimHost.CanTouch = false
	rimHost.CanQuery = false
	rimHost.CastShadow = false
	rimHost.CFrame = self._stageOrigin * CFrame.new(0, 9.5, -5.5)

	local rimLight = Instance.new("PointLight")
	rimLight.Color = Color3.fromRGB(255, 240, 196)
	rimLight.Range = 32
	rimLight.Brightness = 1.6
	rimLight.Parent = rimHost
	rimHost.Parent = self._container
	self._rimKeyLight = rimLight

	-- Layer A: Velocity-stretched rising anime speed-sparks emitted around the outer ring perimeter
	local em = Instance.new("ParticleEmitter")
	em.Name = "RisingEnergyStreaks"
	em.Color = ColorSequence.new({
		ColorSequenceKeypoint.new(0, Color3.fromRGB(255, 255, 255)),
		ColorSequenceKeypoint.new(0.35, tier1.OrbColor),
		ColorSequenceKeypoint.new(1, tier1.PuddleOuterColor),
	})
	em.Size = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 0.10),
		NumberSequenceKeypoint.new(0.3, 0.22),
		NumberSequenceKeypoint.new(1, 0),
	})
	em.Squash = NumberSequence.new(1.55)
	em.Orientation = Enum.ParticleOrientation.VelocityParallel
	em.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 0.85),
		NumberSequenceKeypoint.new(0.2, 0.12),
		NumberSequenceKeypoint.new(0.8, 0.35),
		NumberSequenceKeypoint.new(1, 1),
	})
	em.Lifetime = NumberRange.new(0.65, 1.15)
	em.Speed = NumberRange.new(9, 17)
	em.Drag = 2.4
	em.Rate = 22
	em.SpreadAngle = Vector2.new(14, 14)
	em.LightEmission = 0.65
	em.LightInfluence = 0
	em.ZOffset = -3.0
	em.Shape = Enum.ParticleEmitterShape.Disc
	em.ShapePartial = 0.85
	em.ShapeInOut = Enum.ParticleEmitterShapeInOut.Outward
	em.Parent = lightHost

	-- Layer B: Dark contrast obsidian-violet energy shards (Vault rule: one dark layer per bright stack!)
	local darkEm = Instance.new("ParticleEmitter")
	darkEm.Name = "DarkContrastMotes"
	darkEm.Color = ColorSequence.new(Color3.fromRGB(16, 6, 36), Color3.fromRGB(48, 12, 86))
	darkEm.Size = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 0.14),
		NumberSequenceKeypoint.new(0.45, 0.24),
		NumberSequenceKeypoint.new(1, 0),
	})
	darkEm.Squash = NumberSequence.new(1.1)
	darkEm.Orientation = Enum.ParticleOrientation.VelocityParallel
	darkEm.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 0.9),
		NumberSequenceKeypoint.new(0.25, 0.30),
		NumberSequenceKeypoint.new(1, 1),
	})
	darkEm.Lifetime = NumberRange.new(0.55, 1.0)
	darkEm.Speed = NumberRange.new(6, 13)
	darkEm.Drag = 2.0
	darkEm.Rate = 0
	darkEm.SpreadAngle = Vector2.new(22, 22)
	darkEm.LightEmission = 0
	darkEm.LightInfluence = 0
	darkEm.ZOffset = -2.8
	darkEm.Shape = Enum.ParticleEmitterShape.Disc
	darkEm.ShapePartial = 0.82
	darkEm.Parent = lightHost

	-- Layer C: One-shot radial star-glint & spark burst emitter (ZOffset = -3.2 so NEVER covers fish!)
	local burstEm = Instance.new("ParticleEmitter")
	burstEm.Name = "ImpactSparkBurst"
	burstEm.Color = ColorSequence.new(Color3.fromRGB(255, 255, 240), Color3.fromRGB(255, 215, 72))
	burstEm.Size = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 0.22),
		NumberSequenceKeypoint.new(0.35, 0.14),
		NumberSequenceKeypoint.new(1, 0),
	})
	burstEm.Squash = NumberSequence.new(0.85)
	burstEm.Orientation = Enum.ParticleOrientation.VelocityParallel
	burstEm.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 0.15),
		NumberSequenceKeypoint.new(0.75, 0.45),
		NumberSequenceKeypoint.new(1, 1),
	})
	burstEm.Lifetime = NumberRange.new(0.40, 0.85)
	burstEm.Speed = NumberRange.new(16, 30)
	burstEm.Drag = 4.2
	burstEm.Acceleration = Vector3.new(0, -14, 0)
	burstEm.SpreadAngle = Vector2.new(75, 75)
	burstEm.Rate = 0
	burstEm.LightEmission = 0.65
	burstEm.LightInfluence = 0
	burstEm.ZOffset = -3.2
	burstEm.Parent = lightHost

	-- Layer D: Crisp turquoise droplet spray (LightEmission=0, ZOffset=-3.5 so ZERO white cloud over fish!)
	local sprayEm = Instance.new("ParticleEmitter")
	sprayEm.Name = "WaterFoamSpray"
	sprayEm.Color = ColorSequence.new({
		ColorSequenceKeypoint.new(0, Color3.fromRGB(165, 242, 255)),
		ColorSequenceKeypoint.new(0.45, Color3.fromRGB(52, 206, 255)),
		ColorSequenceKeypoint.new(1, Color3.fromRGB(22, 136, 224)),
	})
	sprayEm.Size = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 0.14),
		NumberSequenceKeypoint.new(0.45, 0.22),
		NumberSequenceKeypoint.new(1, 0.04),
	})
	sprayEm.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 0.25),
		NumberSequenceKeypoint.new(0.65, 0.55),
		NumberSequenceKeypoint.new(1, 1),
	})
	sprayEm.Lifetime = NumberRange.new(0.65, 1.15)
	sprayEm.Speed = NumberRange.new(14, 24)
	sprayEm.Drag = 1.6
	sprayEm.Acceleration = Vector3.new(0, -30, 0)
	sprayEm.SpreadAngle = Vector2.new(64, 64)
	sprayEm.Rate = 0
	sprayEm.LightEmission = 0
	sprayEm.LightInfluence = 0.85
	sprayEm.ZOffset = -3.5
	sprayEm.Shape = Enum.ParticleEmitterShape.Disc
	sprayEm.ShapePartial = 0.85
	sprayEm.Parent = lightHost

	lightHost.Parent = self._container
	self._puddleLight = pl
	self._ambientEmitterPart = lightHost
	self._ambientEmitter = em
	self._darkMoteEmitter = darkEm
	self._burstSparkEmitter = burstEm
	self._waterSprayEmitter = sprayEm

	-- Pop puddle open cleanly with elastic overshoot
	task.spawn(function()
		local elapsed = 0
		local dur = 0.42
		while elapsed < dur and puddle.Parent do
			elapsed += RunService.RenderStepped:Wait()
			local t = math.clamp(elapsed / dur, 0, 1)
			local c1 = 1.70158
			local c3 = c1 + 1
			local eased = 1 + c3 * ((t - 1) ^ 3) + c1 * ((t - 1) ^ 2)
			self._puddleScaleCur = math.max(0.05, self._puddleScaleTarget * eased)
			puddle:ScaleTo(self._puddleScaleCur)
		end
	end)
end

function VFXDirector._ensureOrbs(self: VFXDirectorImpl, targetCount: number, colorA: Color3, colorB: Color3)
	self._currentOrbColor = colorA
	for i, orb in self._orbs do
		if orb.Part.Parent then
			local col = if i % 2 == 0 then colorA else colorB
			orb.Part.Color = col
			orb.Trail.Color = ColorSequence.new(col, Color3.fromRGB(255, 255, 255))
		end
	end

	while #self._orbs < targetCount do
		local idx = #self._orbs + 1
		local rad = 0.24 + (idx % 3) * 0.08
		local col = if idx % 2 == 0 then colorA else colorB
		local p = Instance.new("Part")
		p.Name = `VFX_Orb_{idx}`
		p.Shape = Enum.PartType.Ball
		p.Size = Vector3.new(rad * 2, rad * 2, rad * 2)
		p.Color = col
		p.Material = Enum.Material.Neon
		p.Anchored = true
		p.CanCollide = false
		p.CanTouch = false
		p.CanQuery = false
		p.CastShadow = false

		-- Luminous tapered comet Trail orbiting cleanly around the outer puddle perimeter!
		local t0 = Instance.new("Attachment")
		t0.Position = Vector3.new(0, rad * 0.75, 0)
		t0.Parent = p
		local t1 = Instance.new("Attachment")
		t1.Position = Vector3.new(0, -rad * 0.75, 0)
		t1.Parent = p

		local trail = Instance.new("Trail")
		trail.Attachment0 = t0
		trail.Attachment1 = t1
		trail.Color = ColorSequence.new(col, Color3.fromRGB(255, 255, 255))
		trail.Transparency = NumberSequence.new({
			NumberSequenceKeypoint.new(0, 0.28),
			NumberSequenceKeypoint.new(0.6, 0.65),
			NumberSequenceKeypoint.new(1, 1),
		})
		trail.WidthScale = NumberSequence.new({
			NumberSequenceKeypoint.new(0, 1),
			NumberSequenceKeypoint.new(1, 0),
		})
		trail.Lifetime = 0.36
		trail.MinLength = 0.08
		trail.FaceCamera = true
		trail.LightEmission = 0.85
		trail.LightInfluence = 0
		trail.Parent = p

		p.Parent = self._container

		table.insert(self._orbs, {
			Part = p,
			Trail = trail,
			Angle = (idx / math.max(1, targetCount)) * math.pi * 2 + math.random() * 0.4,
			Radius = 4.9 + (idx % 4) * 0.85,
			Height = 0.55 + (idx % 3) * 0.50,
			Speed = (1.7 + (idx % 3) * 0.55) * (if idx % 2 == 0 then 1 else -1),
			BobPhase = math.random() * math.pi * 2,
		})
	end
end

function VFXDirector._ensureSkyStars(self: VFXDirectorImpl, count: number, starColor: Color3)
	while #self._skyStars < count do
		local baseScale = 0.55 + math.random() * 0.65
		local star = AssetFactory.CreateStar4Point(starColor, baseScale)
		local side = if #self._skyStars % 2 == 0 then 1 else -1
		local pos = Vector3.new(
			side * (5.5 + math.random() * 12.5),
			6.5 + math.random() * 11.5,
			-8.0 - math.random() * 14.0
		)
		star:PivotTo(self._stageOrigin * CFrame.new(pos))
		star.Parent = self._container
		table.insert(self._skyStars, {
			Model = star,
			BasePos = pos,
			Phase = math.random() * math.pi * 2,
			BaseScale = baseScale,
		})
	end
end

function VFXDirector.SpawnShockwave(self: VFXDirectorImpl, color: Color3, maxScale: number, duration: number)
	local ring = AssetFactory.CreateShockwaveRing(color)
	ring:ScaleTo(0.25)
	ring:PivotTo(self._stageOrigin * CFrame.new(0, 0.2, 0))
	ring.Parent = self._container

	task.spawn(function()
		local t = 0
		while t < duration and ring.Parent do
			t += RunService.RenderStepped:Wait()
			local alpha = math.clamp(t / duration, 0, 1)
			local eased = 1 - (1 - alpha) ^ 3
			local s = math.max(0.1, 0.25 + (maxScale - 0.25) * eased)
			ring:ScaleTo(s)
			for _, d in ring:GetDescendants() do
				if d:IsA("BasePart") then
					d.Transparency = math.clamp(0.15 + alpha * 0.85, 0, 1)
				end
			end
		end
		if ring.Parent then
			ring:Destroy()
		end
	end)
end

function VFXDirector.SpawnLightningStrike(self: VFXDirectorImpl, color: Color3, count: number, targetHeight: number)
	if self._burstSparkEmitter then
		self._burstSparkEmitter.Color = ColorSequence.new(Color3.fromRGB(255, 255, 240), color)
		self._burstSparkEmitter:Emit(22)
	end

	for i = 1, count do
		local bolt = AssetFactory.CreateLightningBolt(color, 28)
		local spreadX = if count == 1 then (if math.random() > 0.5 then 3.2 else -3.2) else ((i - (count + 1) * 0.5) * 4.2)
		local spreadZ = -2.2 - math.random() * 2.5
		local yaw = math.random() * math.pi * 2
		bolt:PivotTo(self._stageOrigin * CFrame.new(spreadX, math.max(0.5, targetHeight * 0.25), spreadZ) * CFrame.Angles(0, yaw, 0))
		bolt.Parent = self._container

		local flPart = Instance.new("Part")
		flPart.Size = Vector3.new(0.2, 0.2, 0.2)
		flPart.Transparency = 1
		flPart.Anchored = true
		flPart.CanCollide = false
		flPart.CanTouch = false
		flPart.CanQuery = false
		flPart.CFrame = self._stageOrigin * CFrame.new(spreadX, targetHeight + 3.0, spreadZ)
		local fl = Instance.new("PointLight")
		fl.Color = color
		fl.Brightness = 4.2
		fl.Range = 30
		fl.Parent = flPart
		flPart.Parent = self._container

		task.delay(0.09, function()
			if bolt.Parent then
				for _, d in bolt:GetDescendants() do
					if d:IsA("BasePart") then
						TweenService:Create(d, TweenInfo.new(0.11, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), {
							Transparency = 1,
						}):Play()
					end
				end
			end
		end)
		task.delay(0.22, function()
			if bolt.Parent then
				bolt:Destroy()
			end
			if flPart.Parent then
				flPart:Destroy()
			end
		end)
	end
end

function VFXDirector.EscalateToTier(self: VFXDirectorImpl, tier: RarityTiersConfig.RarityTier)
	self._puddleScaleTarget = tier.PuddleScale

	-- Recolor puddle layers smoothly while preserving dark contrast backing rim!
	if self._puddle and self._puddle.Parent then
		for _, d in self._puddle:GetDescendants() do
			if d:IsA("BasePart") and d.Name ~= "PuddlePivot" and d.Name ~= "PuddleDarkRim" then
				local targetCol = if string.find(d.Name, "Core") or string.find(d.Name, "Drop") then tier.PuddleCoreColor else tier.PuddleOuterColor
				TweenService:Create(d, TweenInfo.new(0.35, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), {
					Color = targetCol,
				}):Play()
			end
		end
	end
	if self._puddleLight then
		TweenService:Create(self._puddleLight, TweenInfo.new(0.35), {
			Color = tier.PuddleCoreColor,
			Brightness = 1.45 + tier.Index * 0.20,
			Range = 18 + tier.Index * 2.2,
		}):Play()
	end
	if self._ambientEmitter then
		self._ambientEmitter.Color = ColorSequence.new({
			ColorSequenceKeypoint.new(0, Color3.fromRGB(255, 255, 255)),
			ColorSequenceKeypoint.new(0.35, tier.OrbColor),
			ColorSequenceKeypoint.new(1, tier.PuddleOuterColor),
		})
		self._ambientEmitter.Rate = 20 + tier.Index * 10
		self._ambientEmitter.Speed = NumberRange.new(9 + tier.Index * 1.8, 17 + tier.Index * 2.5)
	end
	if self._darkMoteEmitter then
		self._darkMoteEmitter.Rate = if tier.Index >= 3 then (10 + tier.Index * 4) else 0
	end

	-- Progressive orb + comet trail + spiral vortex ribbon buildup across tiers
	if tier.Index == 2 then
		self:_spawnVortexRibbons(tier.OrbColor, tier.PuddleOuterColor)
		self:_recolorVortex(tier.OrbColor, tier.PuddleOuterColor, 0.72)
		self:_ensureOrbs(4, tier.OrbColor, Color3.fromRGB(255, 255, 255))
		self:SpawnShockwave(tier.PuddleOuterColor, 2.2, 0.45)
	elseif tier.Index == 3 then
		self:_spawnVortexRibbons(Color3.fromRGB(224, 56, 255), Color3.fromRGB(138, 43, 226))
		self:_recolorVortex(Color3.fromRGB(224, 56, 255), Color3.fromRGB(138, 43, 226), 0.60)
		self:_ensureOrbs(7, Color3.fromRGB(224, 56, 255), Color3.fromRGB(255, 255, 255))
		self:_ensureSkyStars(8, Color3.fromRGB(255, 255, 255))
		self:SpawnShockwave(tier.PuddleCoreColor, 2.8, 0.50)
	elseif tier.Index == 4 then
		self:_spawnVortexRibbons(Color3.fromRGB(255, 214, 51), Color3.fromRGB(224, 56, 255))
		self:_recolorVortex(Color3.fromRGB(255, 214, 51), Color3.fromRGB(224, 56, 255), 0.52)
		self:_ensureOrbs(10, Color3.fromRGB(255, 214, 51), Color3.fromRGB(224, 56, 255))
		self:_ensureSkyStars(14, Color3.fromRGB(255, 244, 160))
		self:SpawnShockwave(Color3.fromRGB(255, 230, 77), 3.4, 0.55)
		task.delay(0.08, function()
			if self._container.Parent then
				self:SpawnShockwave(Color3.fromRGB(255, 42, 206), 2.9, 0.50)
			end
		end)
	elseif tier.Index >= 5 then
		self._vortexMode = true
		self:_spawnVortexRibbons(Color3.fromRGB(255, 168, 36), Color3.fromRGB(224, 56, 255))
		self:_recolorVortex(Color3.fromRGB(255, 168, 36), Color3.fromRGB(255, 42, 206), 0.44)
		self:_ensureOrbs(12, Color3.fromRGB(255, 168, 36), Color3.fromRGB(224, 56, 255))
		self:_ensureSkyStars(20, Color3.fromRGB(255, 240, 120))
		self:SpawnShockwave(Color3.fromRGB(255, 178, 36), 4.0, 0.55)
	end

	if tier.LightningCount > 0 then
		self:SpawnLightningStrike(tier.LightningColor, tier.LightningCount, tier.SilhouetteHoverHeight)
	end
end

function VFXDirector.TriggerImplosion(self: VFXDirectorImpl)
	self._frozen = true
	self._vortexMode = false
	if self._ambientEmitter then
		self._ambientEmitter.Enabled = false
	end
	if self._darkMoteEmitter then
		self._darkMoteEmitter.Enabled = false
	end
	task.delay(RarityTiersConfig.TIMELINE.IMPLOSION_FREEZE_DURATION, function()
		if not self._container.Parent then
			return
		end
		self._frozen = false
		self._imploding = true
		self._implodeAlpha = 0
	end)
end

function VFXDirector._spawnHeavenlyGodRays(self: VFXDirectorImpl)
	-- 5 soft golden volumetric light shafts permanently behind the fish (Z = -6.5) so fish colors pop!
	local raysModel = Instance.new("Model")
	raysModel.Name = "VFX_HeavenlyGodRays"
	local pivot = Instance.new("Part")
	pivot.Name = "RaysPivot"
	pivot.Size = Vector3.new(0.5, 0.5, 0.5)
	pivot.Transparency = 1
	pivot.Anchored = true
	pivot.CanCollide = false
	pivot.CanTouch = false
	pivot.CanQuery = false
	pivot.CastShadow = false
	pivot.CFrame = self._stageOrigin * CFrame.new(0, 0.5, -6.5)
	pivot.Parent = raysModel

	local rayConfigs = {
		{ Top = Vector3.new(0, 36, -1.5),    Bot = Vector3.new(0, 0, -0.5),    W0 = 4.6, W1 = 7.2 },
		{ Top = Vector3.new(-10, 36, -2.5),  Bot = Vector3.new(-3.6, 0, -1.0), W0 = 2.8, W1 = 4.8 },
		{ Top = Vector3.new(10.5, 36, -2.5), Bot = Vector3.new(3.6, 0, -1.0),  W0 = 3.0, W1 = 5.0 },
		{ Top = Vector3.new(-5.0, 36, -1.0), Bot = Vector3.new(-1.8, 0, -0.5), W0 = 2.2, W1 = 3.6 },
		{ Top = Vector3.new(5.5, 36, -1.0),  Bot = Vector3.new(2.0, 0, -0.5),  W0 = 2.2, W1 = 3.6 },
	}

	for i, cfg in rayConfigs do
		local a0 = Instance.new("Attachment")
		a0.Name = `Top_{i}`
		a0.Position = cfg.Top
		a0.Parent = pivot

		local a1 = Instance.new("Attachment")
		a1.Name = `Bot_{i}`
		a1.Position = cfg.Bot
		a1.Parent = pivot

		local beam = Instance.new("Beam")
		beam.Name = `GodRay_{i}`
		beam.Attachment0 = a0
		beam.Attachment1 = a1
		beam.Color = ColorSequence.new({
			ColorSequenceKeypoint.new(0, Color3.fromRGB(255, 244, 175)),
			ColorSequenceKeypoint.new(0.5, Color3.fromRGB(255, 224, 118)),
			ColorSequenceKeypoint.new(1, Color3.fromRGB(255, 248, 200)),
		})
		beam.Transparency = NumberSequence.new({
			NumberSequenceKeypoint.new(0, 0.95),
			NumberSequenceKeypoint.new(0.35, 0.72),
			NumberSequenceKeypoint.new(0.85, 0.80),
			NumberSequenceKeypoint.new(1, 0.98),
		})
		beam.Width0 = cfg.W0
		beam.Width1 = cfg.W1
		beam.FaceCamera = true
		beam.LightEmission = 0.85
		beam.LightInfluence = 0
		beam.Segments = 1
		beam.Parent = pivot
	end

	raysModel.PrimaryPart = pivot
	raysModel.Parent = self._container
	self._godRaysModel = raysModel
end

function VFXDirector._spawnSplashDropletsBurst(self: VFXDirectorImpl, count: number)
	for i = 1, count do
		local p = Instance.new("Part")
		p.Name = `WaterDrop_{i}`
		p.Shape = Enum.PartType.Ball
		local sz = 0.22 + math.random() * 0.30
		p.Size = Vector3.new(sz, sz, sz)
		p.Color = if i % 3 == 0 then Color3.fromRGB(240, 252, 255) else Color3.fromRGB(56, 214, 255)
		p.Material = Enum.Material.SmoothPlastic
		p.Anchored = true
		p.CanCollide = false
		p.CanTouch = false
		p.CanQuery = false
		p.CastShadow = false
		local ang = math.random() * math.pi * 2
		local r0 = 2.6 + math.random() * 1.4
		p.CFrame = self._stageOrigin * CFrame.new(math.cos(ang) * r0, 1.0, math.sin(ang) * r0)
		p.Parent = self._container

		local horiz = 6.5 + math.random() * 8.5
		table.insert(self._flyingDrops, {
			Part = p,
			Vel = Vector3.new(math.cos(ang) * horiz, 11.5 + math.random() * 10.5, math.sin(ang) * horiz),
			Life = 0,
			MaxLife = 1.10 + math.random() * 0.50,
		})
	end
end

function VFXDirector.TriggerGrandReveal(self: VFXDirectorImpl, tier: RarityTiersConfig.RarityTier)
	self._frozen = false
	self._imploding = false
	self._vortexMode = false
	self._revealActive = true

	-- 1. Erupt Sculpted 3D 360-deg Water Splash Crown cleanly flat on the floor!
	local crown = AssetFactory.CreateWaterSplashCrown()
	crown:ScaleTo(0.20)
	crown:PivotTo(self._stageOrigin * CFrame.new(0, 0.12, 0))
	crown.Parent = self._container
	self._splashCrown = crown

	task.spawn(function()
		local t = 0
		local dur = 0.36
		while t < dur and crown.Parent do
			t += RunService.RenderStepped:Wait()
			local a = math.clamp(t / dur, 0, 1)
			local c1 = 1.70158
			local c3 = c1 + 1
			local back = 1 + c3 * ((a - 1) ^ 3) + c1 * ((a - 1) ^ 2)
			crown:ScaleTo(math.max(0.1, 1.08 * back))
		end
	end)

	-- 2. Burst crisp droplets + modest non-blocking spark burst + double shockwaves!
	self:_spawnSplashDropletsBurst(24)
	if self._waterSprayEmitter then
		self._waterSprayEmitter:Emit(16)
	end
	if self._burstSparkEmitter then
		self._burstSparkEmitter.Color = ColorSequence.new(Color3.fromRGB(255, 252, 215), tier.RimOutlineColor)
		self._burstSparkEmitter:Emit(20)
	end
	self:SpawnShockwave(Color3.fromRGB(255, 240, 120), 4.6, 0.65)
	self:SpawnShockwave(Color3.fromRGB(255, 51, 238), 3.6, 0.58)

	-- 3. Heavenly God-Rays (behind fish!) + Golden Sky Lightning Arcs (for Tier 4+ / Celestial!)
	if tier.Index >= 4 then
		self:_spawnHeavenlyGodRays()
		self:SpawnLightningStrike(Color3.fromRGB(255, 245, 138), 2, 5.5)
	end

	-- 4. Clear spiral vortex beams on reveal so NOTHING crosses in front of the hero fish!
	if self._vortexModel and self._vortexModel.Parent then
		self._vortexModel:Destroy()
		self._vortexModel = nil
		table.clear(self._vortexBeams)
	end

	-- 5. Neon Magenta-Violet Puddle + Sleek Perimeter Orbs with Comet Trails + Golden Sparkles!
	self._puddleScaleTarget = tier.PuddleScale
	if self._puddle and self._puddle.Parent then
		for _, d in self._puddle:GetDescendants() do
			if d:IsA("BasePart") and d.Name ~= "PuddlePivot" and d.Name ~= "PuddleDarkRim" then
				d.Color = if string.find(d.Name, "Core") then tier.PuddleCoreColor else tier.PuddleOuterColor
			end
		end
	end
	self:_ensureOrbs(10, Color3.fromRGB(212, 0, 255), Color3.fromRGB(255, 218, 68))
	self:_ensureSkyStars(18, Color3.fromRGB(255, 238, 96))

	if self._ambientEmitter then
		self._ambientEmitter.Enabled = true
		self._ambientEmitter.Color = ColorSequence.new({
			ColorSequenceKeypoint.new(0, Color3.fromRGB(255, 255, 235)),
			ColorSequenceKeypoint.new(0.45, Color3.fromRGB(255, 224, 78)),
			ColorSequenceKeypoint.new(1, Color3.fromRGB(212, 48, 255)),
		})
		self._ambientEmitter.Rate = 22
		self._ambientEmitter.Speed = NumberRange.new(8, 16)
	end
	if self._darkMoteEmitter then
		self._darkMoteEmitter.Enabled = false
	end
	if self._puddleLight then
		self._puddleLight.Color = Color3.fromRGB(255, 212, 145)
		self._puddleLight.Brightness = 1.35
		self._puddleLight.Range = 22
	end
	if self._rimKeyLight then
		self._rimKeyLight.Color = Color3.fromRGB(255, 236, 178)
		self._rimKeyLight.Brightness = 1.4
	end
end

function VFXDirector._step(self: VFXDirectorImpl, dt: number)
	if self._frozen then
		return
	end
	self._elapsed += dt

	-- Smooth puddle scaling + subtle pulsing energy breath
	if self._puddle and self._puddle.Parent then
		self._puddleScaleCur += (self._puddleScaleTarget - self._puddleScaleCur) * math.min(1, dt * 6.0)
		local pulse = 1 + math.sin(self._elapsed * 4.2) * 0.035
		self._puddle:ScaleTo(math.max(0.05, self._puddleScaleCur * pulse))
		self._puddle:PivotTo(self._stageOrigin * CFrame.new(0, 0.05, 0) * CFrame.Angles(0, self._elapsed * 0.30, 0))
	end

	-- Swirling spiral vortex energy ribbons!
	if self._vortexModel and self._vortexModel.Parent then
		local spinSpeed = if self._vortexMode then 3.2 elseif self._imploding then 5.4 elseif self._revealActive then 1.05 else 1.6
		local vScale = if self._imploding then math.max(0.18, 1 - self._implodeAlpha * 0.8) elseif self._revealActive then 1.28 else 1.0
		self._vortexModel:ScaleTo(vScale)
		self._vortexModel:PivotTo(self._stageOrigin * CFrame.new(0, 0.25, 0) * CFrame.Angles(0, self._elapsed * spinSpeed, 0))
	end

	-- Orbiting / Vortex / Imploding / Reveal Perimeter Energy Orbs with Comet Trails
	if self._imploding then
		self._implodeAlpha = math.min(1, self._implodeAlpha + dt * 2.4)
	end
	local centerPos = self._stageOrigin:PointToWorldSpace(Vector3.new(0, 4.4, 0))
	for _, orb in self._orbs do
		if not orb.Part.Parent then
			continue
		end
		local speedMul = if self._vortexMode then 2.6 elseif self._revealActive then 1.15 else 1.0
		orb.Angle += orb.Speed * speedMul * dt
		if self._imploding then
			local rad = orb.Radius * (1 - self._implodeAlpha)
			local h = orb.Height + (4.4 - orb.Height) * self._implodeAlpha
			local p = self._stageOrigin:PointToWorldSpace(Vector3.new(math.cos(orb.Angle * 2.5) * rad, h, math.sin(orb.Angle * 2.5) * rad))
			orb.Part.CFrame = CFrame.new(p:Lerp(centerPos, self._implodeAlpha * 0.5))
		else
			local rad = if self._vortexMode then orb.Radius * (0.86 + 0.12 * math.sin(self._elapsed * 4 + orb.BobPhase)) else orb.Radius
			local h = orb.Height + math.sin(self._elapsed * 3.4 + orb.BobPhase) * 0.48
			if self._vortexMode then
				h += 1.0 + math.sin(self._elapsed * 2.5 + orb.Angle) * 0.85
			end
			orb.Part.CFrame = self._stageOrigin * CFrame.new(math.cos(orb.Angle) * rad, h, math.sin(orb.Angle) * rad)
		end
	end

	-- Twinkling 4-point cartoon sky stars flanking left & right sky
	for _, st in self._skyStars do
		if st.Model.Parent then
			local tw = 0.65 + 0.55 * math.abs(math.sin(self._elapsed * 3.8 + st.Phase))
			st.Model:ScaleTo(math.max(0.08, st.BaseScale * tw))
			st.Model:PivotTo(self._stageOrigin * CFrame.new(st.BasePos + Vector3.new(0, math.sin(self._elapsed * 1.5 + st.Phase) * 0.35, 0)) * CFrame.Angles(0, 0, self._elapsed * 0.6 + st.Phase))
		end
	end

	-- Gentle heavenly God-Ray rotation shimmer LOCKED BEHIND the fish (Z = -6.5)!
	if self._godRaysModel and self._godRaysModel.Parent then
		self._godRaysModel:PivotTo(self._stageOrigin * CFrame.new(0, 0.5, -6.5) * CFrame.Angles(0, math.sin(self._elapsed * 0.55) * 0.22, 0))
	end

	-- Ballistic 3D water splash droplets
	for i = #self._flyingDrops, 1, -1 do
		local drop = self._flyingDrops[i]
		drop.Life += dt
		if drop.Life >= drop.MaxLife or not drop.Part.Parent then
			if drop.Part.Parent then
				drop.Part:Destroy()
			end
			table.remove(self._flyingDrops, i)
		else
			drop.Vel += Vector3.new(0, -28 * dt, 0)
			drop.Part.Position += drop.Vel * dt
			drop.Part.Transparency = math.clamp((drop.Life / drop.MaxLife) ^ 2, 0, 1)
		end
	end
end

function VFXDirector.Destroy(self: VFXDirectorImpl)
	if self._conn then
		self._conn:Disconnect()
		self._conn = nil
	end
	table.clear(self._orbs)
	table.clear(self._skyStars)
	table.clear(self._flyingDrops)
	table.clear(self._vortexBeams)
	self._puddle = nil
	self._vortexModel = nil
	self._godRaysModel = nil
	self._splashCrown = nil
end

return VFXDirector

]=])
writeScript(ServerScriptService, "Script", "FishingCutsceneServer", [=[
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

]=])
writeScript(StarterPlayerScripts, "LocalScript", "FishingCutsceneClient", [=[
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

]=])
print("[FishingCutsceneSystem] Installed 100% cleanly! Press Play, then hit [G] Celestial 1/100k, [H] Epic 1/1k, [J] Uncommon 1/10, or [K] 1/100Qi!")
