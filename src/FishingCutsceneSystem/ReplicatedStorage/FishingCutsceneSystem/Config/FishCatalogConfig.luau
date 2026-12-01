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
		HoverOffsetY = 2.8,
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
		HoverOffsetY = 3.2,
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
		HoverOffsetY = 3.5,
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
		HoverOffsetY = 3.9,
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
		HoverOffsetY = 4.4,
		RevealYawOffsetDeg = -75,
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
		ScaleMultiplier = 1.05,
		HoverOffsetY = 4.2,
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
