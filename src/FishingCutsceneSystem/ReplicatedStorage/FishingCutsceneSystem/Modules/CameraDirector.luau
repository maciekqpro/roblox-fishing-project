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
