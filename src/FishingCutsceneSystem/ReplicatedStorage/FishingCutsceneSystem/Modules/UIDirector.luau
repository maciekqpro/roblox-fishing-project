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
