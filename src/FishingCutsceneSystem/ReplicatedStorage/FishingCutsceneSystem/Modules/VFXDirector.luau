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
