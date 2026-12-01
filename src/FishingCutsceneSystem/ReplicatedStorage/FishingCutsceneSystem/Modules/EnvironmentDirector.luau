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
