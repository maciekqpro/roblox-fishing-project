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
