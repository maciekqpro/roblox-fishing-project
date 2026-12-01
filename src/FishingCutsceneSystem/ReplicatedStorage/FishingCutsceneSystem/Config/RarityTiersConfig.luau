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
			Brightness = 2.65,
			Ambient = Color3.fromRGB(88, 104, 196),
			OutdoorAmbient = Color3.fromRGB(98, 128, 225),
			ColorShiftTop = Color3.fromRGB(190, 175, 255),
			BloomIntensity = 0.68,
			BloomSize = 23,
			BloomThreshold = 1.05,
			Saturation = 0.20,
			Contrast = 0.09,
			TintColor = Color3.fromRGB(242, 236, 255),
			AtmosphereDensity = 0.30,
			AtmosphereHaze = 0.85,
			AtmosphereColor = Color3.fromRGB(62, 132, 255),
			AtmosphereDecay = Color3.fromRGB(26, 102, 255), -- #1A66FF royal-cobalt
			AtmosphereGlare = 0.40,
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
			ClockTime = 17.1,
			Brightness = 2.95,
			Ambient = Color3.fromRGB(122, 118, 182),
			OutdoorAmbient = Color3.fromRGB(150, 148, 210),
			ColorShiftTop = Color3.fromRGB(255, 224, 138),
			BloomIntensity = 0.85,
			BloomSize = 25,
			BloomThreshold = 0.96,
			Saturation = 0.25,
			Contrast = 0.12,
			TintColor = Color3.fromRGB(255, 248, 232),
			AtmosphereDensity = 0.32,
			AtmosphereHaze = 1.05,
			AtmosphereColor = Color3.fromRGB(88, 162, 255),
			AtmosphereDecay = Color3.fromRGB(48, 116, 255),
			AtmosphereGlare = 0.65,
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
			ClockTime = 17.4,
			Brightness = 3.25,
			Ambient = Color3.fromRGB(132, 116, 176),
			OutdoorAmbient = Color3.fromRGB(172, 146, 205),
			ColorShiftTop = Color3.fromRGB(255, 208, 108),
			BloomIntensity = 0.98,
			BloomSize = 27,
			BloomThreshold = 0.88,
			Saturation = 0.28,
			Contrast = 0.14,
			TintColor = Color3.fromRGB(255, 244, 224),
			AtmosphereDensity = 0.34,
			AtmosphereHaze = 1.15,
			AtmosphereColor = Color3.fromRGB(96, 168, 255),
			AtmosphereDecay = Color3.fromRGB(36, 98, 242),
			AtmosphereGlare = 0.85,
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
			Brightness = 2.65,
			Ambient = Color3.fromRGB(132, 162, 208),
			OutdoorAmbient = Color3.fromRGB(152, 188, 228),
			ColorShiftTop = Color3.fromRGB(255, 240, 190),
			BloomIntensity = 0.46,
			BloomSize = 18,
			BloomThreshold = 1.28,
			Saturation = 0.22,
			Contrast = 0.10,
			TintColor = Color3.fromRGB(255, 252, 244),
			AtmosphereDensity = 0.20,
			AtmosphereHaze = 0.32,
			AtmosphereColor = Color3.fromRGB(110, 204, 255),
			AtmosphereDecay = Color3.fromRGB(18, 140, 255),
			AtmosphereGlare = 0.35,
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
