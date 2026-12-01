--!strict
--[[
	VFXDirector.luau
	Spawns & animates EVERY 3D stylized VFX layer across the 10-second escalating fishing reveal:
	  - Phase 0: VFX_AuraPuddle pops open with Back ease directly beneath the reveal point
	  - Phases 1-5: Progressive puddle scaling & color shifting, orbiting glossy neon energy orbs,
	    rising water droplets & wind streaks, twinkling 4-point sky stars (Tier 3+),
	    sky-to-target 3D jagged lightning strikes (single purple -> double gold -> triple barrage!),
	    expanding horizontal VFX_ShockwaveRing blasts, and Phase 5 inward spiral vortex!
	  - Phase 6: 0.10s dramatic freeze, then explosive inward implosion of every orb into the center!
	  - Phase 7 (Grand Celestial Reveal): 5 rotating glowing golden-white volumetric God-Ray shafts
	    descending from upper sky, erupting 3D VFX_WaterSplashCrown + flying water droplets,
	    crackling golden sky lightning arcs, bouncing neon magenta/purple orbs, golden sparkles,
	    and dynamic PointLight glow!
]]

local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")

local AssetFactory = require(script.Parent.AssetFactory)
local RarityTiersConfig = require(script.Parent.Parent.Config.RarityTiersConfig)

local VFXDirector = {}
VFXDirector.__index = VFXDirector

type OrbitOrb = {
	Part: Part,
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
		_puddleScaleCur: number,
		_puddleScaleTarget: number,
		_orbs: { OrbitOrb },
		_skyStars: { SkyStar },
		_flyingDrops: { FlyingDrop },
		_godRaysModel: Model?,
		_splashCrown: Model?,
		_ambientEmitterPart: Part?,
		_ambientEmitter: ParticleEmitter?,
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
		_puddleScaleCur = 0.05,
		_puddleScaleTarget = 1.0,
		_orbs = {},
		_skyStars = {},
		_flyingDrops = {},
		_godRaysModel = nil,
		_splashCrown = nil,
		_ambientEmitterPart = nil,
		_ambientEmitter = nil,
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

function VFXDirector.SpawnStagePuddle(self: VFXDirectorImpl, tier1: RarityTiersConfig.RarityTier)
	local puddle = AssetFactory.CreateAuraPuddle(tier1.PuddleCoreColor, tier1.PuddleOuterColor)
	puddle:ScaleTo(0.05)
	puddle:PivotTo(self._stageOrigin * CFrame.new(0, 0.05, 0))
	puddle.Parent = self._container
	self._puddle = puddle
	self._puddleScaleCur = 0.05
	self._puddleScaleTarget = tier1.PuddleScale

	-- Dynamic neon bounce light radiating from puddle onto silhouette & surrounding ground
	local lightHost = Instance.new("Part")
	lightHost.Name = "PuddleLightHost"
	lightHost.Size = Vector3.new(0.5, 0.5, 0.5)
	lightHost.Transparency = 1
	lightHost.Anchored = true
	lightHost.CanCollide = false
	lightHost.CanTouch = false
	lightHost.CanQuery = false
	lightHost.CFrame = self._stageOrigin * CFrame.new(0, 1.4, 0)

	local pl = Instance.new("PointLight")
	pl.Color = tier1.PuddleCoreColor
	pl.Range = 22
	pl.Brightness = 2.6
	pl.Parent = lightHost

	-- Rising stylized droplets / wind streaks emitter (fill-rate conscious per roblox-vfx!)
	local em = Instance.new("ParticleEmitter")
	em.Name = "RisingEnergyStreaks"
	em.Color = ColorSequence.new(tier1.OrbColor, Color3.fromRGB(255, 255, 255))
	em.Size = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 0.25),
		NumberSequenceKeypoint.new(0.5, 0.18),
		NumberSequenceKeypoint.new(1, 0),
	})
	em.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 0.2),
		NumberSequenceKeypoint.new(0.75, 0.35),
		NumberSequenceKeypoint.new(1, 1),
	})
	em.Lifetime = NumberRange.new(0.8, 1.4)
	em.Speed = NumberRange.new(7, 15)
	em.Rate = 18
	em.SpreadAngle = Vector2.new(28, 28)
	em.LightEmission = 1
	em.LightInfluence = 0
	em.Shape = Enum.ParticleEmitterShape.Disc
	em.ShapeInOut = Enum.ParticleEmitterShapeInOut.Outward
	em.Parent = lightHost

	lightHost.Parent = self._container
	self._puddleLight = pl
	self._ambientEmitterPart = lightHost
	self._ambientEmitter = em

	-- Pop puddle open cleanly with overshoot
	task.spawn(function()
		local elapsed = 0
		local dur = 0.42
		while elapsed < dur and puddle.Parent do
			elapsed += RunService.RenderStepped:Wait()
			local t = math.clamp(elapsed / dur, 0, 1)
			-- Back-out ease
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
			orb.Part.Color = if i % 2 == 0 then colorA else colorB
		end
	end

	while #self._orbs < targetCount do
		local idx = #self._orbs + 1
		local rad = 0.42 + (idx % 3) * 0.16
		local p = Instance.new("Part")
		p.Name = `VFX_Orb_{idx}`
		p.Shape = Enum.PartType.Ball
		p.Size = Vector3.new(rad * 2, rad * 2, rad * 2)
		p.Color = if idx % 2 == 0 then colorA else colorB
		p.Material = Enum.Material.Neon
		p.Anchored = true
		p.CanCollide = false
		p.CanTouch = false
		p.CanQuery = false
		p.CastShadow = false
		p.Parent = self._container

		table.insert(self._orbs, {
			Part = p,
			Angle = (idx / math.max(1, targetCount)) * math.pi * 2 + math.random() * 0.4,
			Radius = 3.2 + (idx % 4) * 0.95,
			Height = 0.65 + (idx % 3) * 0.55,
			Speed = (1.6 + (idx % 3) * 0.55) * (if idx % 2 == 0 then 1 else -1),
			BobPhase = math.random() * math.pi * 2,
		})
	end
end

function VFXDirector._ensureSkyStars(self: VFXDirectorImpl, count: number, starColor: Color3)
	while #self._skyStars < count do
		local idx = #self._skyStars + 1
		local baseScale = 0.65 + math.random() * 0.85
		local star = AssetFactory.CreateStar4Point(starColor, baseScale)
		local pos = Vector3.new(
			(math.random() - 0.5) * 26,
			8.5 + math.random() * 11.5,
			-6.0 - math.random() * 14.0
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
					d.Transparency = math.clamp(0.10 + alpha * 0.90, 0, 1)
				end
			end
		end
		if ring.Parent then
			ring:Destroy()
		end
	end)
end

function VFXDirector.SpawnLightningStrike(self: VFXDirectorImpl, color: Color3, count: number, targetHeight: number)
	for i = 1, count do
		local bolt = AssetFactory.CreateLightningBolt(color, 26)
		local spreadX = if count == 1 then 0 else ((i - (count + 1) * 0.5) * 2.8)
		local spreadZ = (math.random() - 0.5) * 1.8
		local yaw = math.random() * math.pi * 2
		bolt:PivotTo(self._stageOrigin * CFrame.new(spreadX, targetHeight * 0.35, spreadZ) * CFrame.Angles(0, yaw, 0))
		bolt.Parent = self._container

		-- Instant bright bolt light flash!
		local flPart = Instance.new("Part")
		flPart.Size = Vector3.new(0.2, 0.2, 0.2)
		flPart.Transparency = 1
		flPart.Anchored = true
		flPart.CanCollide = false
		flPart.CanTouch = false
		flPart.CanQuery = false
		flPart.CFrame = self._stageOrigin * CFrame.new(spreadX, targetHeight + 1.5, spreadZ)
		local fl = Instance.new("PointLight")
		fl.Color = color
		fl.Brightness = 8.5
		fl.Range = 36
		fl.Parent = flPart
		flPart.Parent = self._container

		-- Crisp 0.14s Roblox Stud lightning strike flash & fade!
		task.delay(0.08, function()
			if bolt.Parent then
				for _, d in bolt:GetDescendants() do
					if d:IsA("BasePart") then
						TweenService:Create(d, TweenInfo.new(0.10, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), {
							Transparency = 1,
						}):Play()
					end
				end
			end
		end)
		task.delay(0.20, function()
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

	-- Recolor puddle layers smoothly to match current rarity escalation
	if self._puddle and self._puddle.Parent then
		for _, d in self._puddle:GetDescendants() do
			if d:IsA("BasePart") then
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
			Brightness = 1.6 + tier.Index * 0.25,
			Range = 18 + tier.Index * 2.5,
		}):Play()
	end
	if self._ambientEmitter then
		self._ambientEmitter.Color = ColorSequence.new(tier.OrbColor, Color3.fromRGB(255, 255, 255))
		self._ambientEmitter.Rate = 16 + tier.Index * 14
		self._ambientEmitter.Speed = NumberRange.new(8 + tier.Index * 2, 16 + tier.Index * 3)
	end

	-- Progressive orb & sky star buildup across tiers
	if tier.Index == 2 then
		self:_ensureOrbs(4, tier.OrbColor, Color3.fromRGB(255, 255, 255))
		self:SpawnShockwave(tier.PuddleOuterColor, 2.1, 0.45)
	elseif tier.Index == 3 then
		self:_ensureOrbs(8, Color3.fromRGB(224, 56, 255), Color3.fromRGB(255, 255, 255))
		self:_ensureSkyStars(8, Color3.fromRGB(255, 255, 255))
		self:SpawnShockwave(tier.PuddleCoreColor, 2.8, 0.50)
	elseif tier.Index == 4 then
		self:_ensureOrbs(12, Color3.fromRGB(255, 214, 51), Color3.fromRGB(224, 56, 255))
		self:_ensureSkyStars(14, Color3.fromRGB(255, 244, 160))
		self:SpawnShockwave(Color3.fromRGB(255, 230, 77), 3.4, 0.55)
		task.delay(0.08, function()
			if self._container.Parent then
				self:SpawnShockwave(Color3.fromRGB(255, 42, 206), 2.9, 0.50)
			end
		end)
	elseif tier.Index >= 5 then
		self._vortexMode = true
		self:_ensureOrbs(16, Color3.fromRGB(255, 168, 36), Color3.fromRGB(224, 56, 255))
		self:_ensureSkyStars(22, Color3.fromRGB(255, 240, 120))
		self:SpawnShockwave(Color3.fromRGB(255, 178, 36), 4.0, 0.55)
	end

	if tier.LightningCount > 0 then
		self:SpawnLightningStrike(tier.LightningColor, tier.LightningCount, tier.SilhouetteHoverHeight)
	end
end

function VFXDirector.TriggerImplosion(self: VFXDirectorImpl)
	-- Brief 0.10s dramatic freeze, then rapidly pull every orb inward into the center!
	self._frozen = true
	self._vortexMode = false
	if self._ambientEmitter then
		self._ambientEmitter.Enabled = false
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
	-- Build 5 overlapping glowing golden-white volumetric light shafts descending from upper sky!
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
	pivot.CFrame = self._stageOrigin * CFrame.new(0, 0.5, -5.0)
	pivot.Parent = raysModel

	local rayConfigs = {
		{ Top = Vector3.new(0, 34, -1.5),   Bot = Vector3.new(0, 0, -0.5),    W0 = 4.5, W1 = 7.0 },
		{ Top = Vector3.new(-9, 34, -2.5),  Bot = Vector3.new(-3.2, 0, -1.0), W0 = 2.8, W1 = 4.6 },
		{ Top = Vector3.new(9.5, 34, -2.5), Bot = Vector3.new(3.2, 0, -1.0),  W0 = 3.0, W1 = 4.8 },
		{ Top = Vector3.new(-4.5, 34, -1.0),Bot = Vector3.new(-1.6, 0, -0.5), W0 = 2.2, W1 = 3.6 },
		{ Top = Vector3.new(5.0, 34, -1.0), Bot = Vector3.new(1.8, 0, -0.5),  W0 = 2.2, W1 = 3.6 },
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
			ColorSequenceKeypoint.new(0.5, Color3.fromRGB(255, 228, 128)),
			ColorSequenceKeypoint.new(1, Color3.fromRGB(255, 248, 200)),
		})
		beam.Transparency = NumberSequence.new({
			NumberSequenceKeypoint.new(0, 0.94),
			NumberSequenceKeypoint.new(0.35, 0.68),
			NumberSequenceKeypoint.new(0.85, 0.76),
			NumberSequenceKeypoint.new(1, 0.98),
		})
		beam.Width0 = cfg.W0
		beam.Width1 = cfg.W1
		beam.FaceCamera = true
		beam.LightEmission = 1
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
		local sz = 0.24 + math.random() * 0.34
		p.Size = Vector3.new(sz, sz * 1.25, sz)
		p.Color = if i % 3 == 0 then Color3.fromRGB(240, 252, 255) else Color3.fromRGB(82, 232, 255)
		p.Material = if i % 3 == 0 then Enum.Material.Neon else Enum.Material.SmoothPlastic
		p.Anchored = true
		p.CanCollide = false
		p.CanTouch = false
		p.CanQuery = false
		p.CastShadow = false
		p.CFrame = self._stageOrigin * CFrame.new((math.random() - 0.5) * 3.0, 1.2, (math.random() - 0.5) * 3.0)
		p.Parent = self._container

		local ang = math.random() * math.pi * 2
		local horiz = 6.5 + math.random() * 8.5
		table.insert(self._flyingDrops, {
			Part = p,
			Vel = Vector3.new(math.cos(ang) * horiz, 12.0 + math.random() * 11.0, math.sin(ang) * horiz),
			Life = 0,
			MaxLife = 1.15 + math.random() * 0.55,
		})
	end
end

function VFXDirector.TriggerGrandReveal(self: VFXDirectorImpl, tier: RarityTiersConfig.RarityTier)
	self._frozen = false
	self._imploding = false
	self._vortexMode = false
	self._revealActive = true

	-- 1. Erupt Sculpted 360-deg Water Splash Crown!
	local crown = AssetFactory.CreateWaterSplashCrown()
	crown:ScaleTo(0.20)
	crown:PivotTo(self._stageOrigin * CFrame.new(0, 0.1, 0))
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
			crown:ScaleTo(math.max(0.1, 1.15 * back))
		end
	end)

	-- 2. Burst 3D water droplets outward + expanding shockwaves!
	self:_spawnSplashDropletsBurst(34)
	self:SpawnShockwave(Color3.fromRGB(255, 240, 120), 4.6, 0.65)
	self:SpawnShockwave(Color3.fromRGB(255, 51, 238), 3.6, 0.58)

	-- 3. Heavenly God-Rays + Golden Sky Lightning Arcs (for Tier 4+ / Celestial!)
	if tier.Index >= 4 then
		self:_spawnHeavenlyGodRays()
		self:SpawnLightningStrike(Color3.fromRGB(255, 245, 138), 2, 5.5)
	end

	-- 4. Neon Magenta-Violet Puddle + Bouncing Glossy Magenta Orbs + Golden Sparkles!
	self._puddleScaleTarget = tier.PuddleScale
	if self._puddle and self._puddle.Parent then
		for _, d in self._puddle:GetDescendants() do
			if d:IsA("BasePart") then
				d.Color = if string.find(d.Name, "Core") then tier.PuddleCoreColor else tier.PuddleOuterColor
			end
		end
	end
	self:_ensureOrbs(14, Color3.fromRGB(212, 0, 255), Color3.fromRGB(255, 232, 85))
	self:_ensureSkyStars(20, Color3.fromRGB(255, 238, 96))

	if self._ambientEmitter then
		self._ambientEmitter.Enabled = true
		self._ambientEmitter.Color = ColorSequence.new(Color3.fromRGB(255, 236, 98), Color3.fromRGB(255, 110, 245))
		self._ambientEmitter.Rate = 48
		self._ambientEmitter.Speed = NumberRange.new(8, 18)
	end
	if self._puddleLight then
		self._puddleLight.Color = Color3.fromRGB(255, 224, 145)
		self._puddleLight.Brightness = 7.2
		self._puddleLight.Range = 46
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
		self._puddle:PivotTo(self._stageOrigin * CFrame.new(0, 0.05, 0) * CFrame.Angles(0, self._elapsed * 0.28, 0))
	end

	-- Orbiting / Vortex / Imploding / Reveal Bouncing Energy Orbs
	if self._imploding then
		self._implodeAlpha = math.min(1, self._implodeAlpha + dt * 2.4)
	end
	local centerPos = self._stageOrigin:PointToWorldSpace(Vector3.new(0, 4.2, 0))
	for _, orb in self._orbs do
		if not orb.Part.Parent then
			continue
		end
		local speedMul = if self._vortexMode then 2.8 elseif self._revealActive then 1.15 else 1.0
		orb.Angle += orb.Speed * speedMul * dt
		if self._imploding then
			-- Rapidly spiral inward straight into silhouette chest!
			local rad = orb.Radius * (1 - self._implodeAlpha)
			local h = orb.Height + (4.2 - orb.Height) * self._implodeAlpha
			local p = self._stageOrigin:PointToWorldSpace(Vector3.new(math.cos(orb.Angle * 2.5) * rad, h, math.sin(orb.Angle * 2.5) * rad))
			orb.Part.CFrame = CFrame.new(p:Lerp(centerPos, self._implodeAlpha * 0.5))
		else
			local rad = if self._vortexMode then orb.Radius * (0.78 + 0.16 * math.sin(self._elapsed * 4 + orb.BobPhase)) else orb.Radius
			local h = orb.Height + math.sin(self._elapsed * 3.4 + orb.BobPhase) * 0.65
			if self._vortexMode then
				h += 1.6 + math.sin(self._elapsed * 2.5 + orb.Angle) * 1.4
			end
			orb.Part.CFrame = self._stageOrigin * CFrame.new(math.cos(orb.Angle) * rad, h, math.sin(orb.Angle) * rad)
		end
	end

	-- Twinkling 4-point cartoon sky stars
	for _, st in self._skyStars do
		if st.Model.Parent then
			local tw = 0.65 + 0.55 * math.abs(math.sin(self._elapsed * 3.8 + st.Phase))
			st.Model:ScaleTo(math.max(0.08, st.BaseScale * tw))
			st.Model:PivotTo(self._stageOrigin * CFrame.new(st.BasePos + Vector3.new(0, math.sin(self._elapsed * 1.5 + st.Phase) * 0.35, 0)) * CFrame.Angles(0, 0, self._elapsed * 0.6 + st.Phase))
		end
	end

	-- Gentle heavenly God-Ray rotation shimmer in Phase 7
	if self._godRaysModel and self._godRaysModel.Parent then
		self._godRaysModel:PivotTo(self._stageOrigin * CFrame.new(0, 0.5, -1.0) * CFrame.Angles(0, math.sin(self._elapsed * 0.55) * 0.25, 0))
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
	self._puddle = nil
	self._godRaysModel = nil
	self._splashCrown = nil
end

return VFXDirector
