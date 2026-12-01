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
