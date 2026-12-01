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
