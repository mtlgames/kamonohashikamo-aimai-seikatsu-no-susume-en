-- String viewer, emulator side: runs after warp.lua and shows every string of LIST (written by strview.py) in the
-- game's own box, one shot each (<id with : as _>.png) plus a "TEXT <address>" line for textcover.py.
--   scripts  (SCENE ev_opening)     the game loads the script file itself (its op 02); then the file's code in RAM is
--                                   replaced by one message or choice op at a time, so text comes from the ROM
--   items    (SCENE shop_sell_list) the item on sale gets the name and description pointers of the wanted item
--   code     (any scene)            the string is typed in one of the scene's own text windows
local r8, r16, r32 = memory.readbyte, memory.readword, memory.readdword
local w8, w16, w32 = memory.writebyte, memory.writeword, memory.writedword
local WINDOWS, WINDOW_NO, WSIZE = 0x02093F70, 0x02090AF8, 0x430
local TYPING, WAITING = 3, 6  -- the script VM's states

local co, wait
local function frames(n) for _ = 1, n do coroutine.yield() end end
local function until_(what, limit, fn)
  for _ = 1, limit do if fn() then return end; coroutine.yield() end
  L.shot("timeout.png")
  error("strview: timeout: " .. what)
end
local TILES, TILES_END = 0x06001760, 0x0600775C  -- the text layer: 32x24 tiles, 4bpp
local function blank() for a = TILES, TILES_END, 4 do w32(a, 0) end end
local function ink()
  local s = 0
  for a = TILES, TILES_END, 4 do s = (s * 3 + r32(a)) % 4294967291 end
  return s
end
-- The proof that a string is on screen: text tiles appeared since blank() and stopped changing.
local function shown(job)
  local before, same = 0, 0
  until_("no text drawn for " .. job.ids[1], 300, function()
    local now = ink()
    same = now ~= 0 and now == before and same + 1 or 0
    before = now
    return same >= 4
  end)
  L.shot(job.ids[1]:gsub(":", "_") .. ".png")
  for i, id in ipairs(job.ids) do L.log("TEXT " .. job.addrs[i] .. " " .. id) end
end

local function vm() return r32(r32(0x02090768) + 0x1C) end
local function script() return r32(vm() + 0x14) end
local function put(words)
  local code = r32(script() + 0x1C)
  for i, w in ipairs(words) do w16(code + 2 * (i - 1), w) end
  w32(vm() + 0x18, code)
  w8(vm(), 0)
end
local function hurry()  -- the flag the game sets when a press skips the typing
  local a = WINDOWS + WSIZE * r8(WINDOW_NO) + 1
  if r8(a) % 2 == 0 then w8(a, r8(a) + 1) end
end

local function scripts()
  until_("first message", 600, function() return r8(vm()) == WAITING end)
  for n = 0, 50 do  -- the $NNN words (the player's name and what they teach): empty in a new game, 7 wide letters here
    for k = 0, 7 do w16(0x0207C664 + 0x26 * n + 0x10 + 2 * k, k < 7 and 0xFF37 or 0) end
  end
  local loaded = "GAVA_opening"  -- by the scene itself; the game doesn't reload a file it already has
  for _, file in ipairs(LIST) do
    if file.name ~= loaded then
      local old, text = script(), r32(script() + 0x20)
      for i = 1, #file.name do w16(text + 2 * (i - 1), file.name:byte(i)) end
      w16(text + 2 * #file.name, 0)
      put({ 0x0202, 0 })
      until_("load " .. file.name, 120, function() return script() ~= old end)
      loaded = file.name
    end
    for _, m in ipairs(file) do
      for i, id in ipairs(m.ids) do  -- the text about to be shown is the ROM's text for this id
        local at = r32(script() + 0x20) + 2 * (tonumber(m.addrs[i], 16) % 0x10000)
        for k, u in ipairs(m.texts[i]) do
          if r16(at + 2 * (k - 1)) ~= u then error("strview: RAM holds another text for " .. id) end
        end
      end
      blank()
      put(m.words)
      if m.choice then
        until_("choice " .. m.ids[1], 300, function() return r8(vm()) ~= 0 end)
        frames(40)  -- the options slide in
        shown(m)
        local key = "down"  -- nothing is selected at first
        until_("answer " .. m.ids[1], 60, function()  -- every answer leads to a jump to itself: state 0 again
          if r8(vm()) == 0 then frames(30); return true end  -- the menu has slid out
          L.press(key, 5); L.press("-", 10); frames(15)
          key = key == "down" and "a" or "down"
        end)
      else
        until_("message " .. m.ids[1], 900, function()
          if r8(vm()) == TYPING then hurry() end
          return r8(vm()) == WAITING
        end)
        shown(m)
      end
    end
  end
end

local function items()
  local rec = ITEM_REC
  for _, it in ipairs(LIST) do
    w32(rec + 8, it.name); w32(rec + 16, it.desc)
    blank()
    L.press("t60,60", 6)
    frames(70)  -- the dialog, then the name and description plates slide in
    shown(it)
    L.press("t176,150", 6)
    frames(70)
  end
end

local function code()
  local w = WINDOWS + WSIZE * WINDOW
  if r16(w + 8) == 0 then error("strview: window " .. WINDOW .. " has no size in " .. SCENE) end
  for _, s in ipairs(LIST) do
    blank()
    -- starts with a newline, one line (14 pixels) up: the game centres a line when it reaches the newline before it
    w16(w + 0x18, 10)
    for i, u in ipairs(s.units) do w16(w + 0x18 + 2 * i, u) end
    w16(w + 0x1A + 2 * #s.units, 0)
    w16(w + 0xC, r16(w + 4)); w16(w + 0xE, r16(w + 6) - 14)
    w32(w + 0x14, 0)
    w32(w + 0x418, w + 0x18)
    shown(s)
  end
end

L.on_frame(function()
  if not co then
    if not (WARP_DONE and WARP_DONE()) then return end
    co = coroutine.create(({ scripts = scripts, items = items, code = code })[MODE])
  end
  local ok, err = coroutine.resume(co)
  if not ok then error(err) end
  if coroutine.status(co) == "dead" then L.log("STRVIEW done"); L.stop() end
end)
