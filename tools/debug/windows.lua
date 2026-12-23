-- What the text windows hold in each saved scene state: position, size, alignment and text, one log line per window.
--   emu.py ROM --out work/qa/windows --script tools/debug/windows.lua --var "STATES={'cook','cook_item'}" --frames 9000
-- Loads work/states/<name>.dst (scene_states.py regen of the same ROM) one after the other. Align (bits 4-5 of +10h):
-- 0 left, 1 centred, 2 right. Text drawn straight on a canvas (02035D08, memo screens) has no window.
local r8, r16 = memory.readbyte, memory.readword
local at, since = 0, 0

local function s16(a) local v = r16(a); return v < 0x8000 and v or v - 0x10000 end
local function text(a)
  local out = {}
  for i = 0, 0x1FF do
    local u = r16(a + 2 * i)
    if u == 0 then break end
    out[#out + 1] = u >= 0x20 and u < 0x7F and string.char(u) or string.format("[%X]", u)
  end
  return table.concat(out)
end

L.on_frame(function()
  since = since + 1
  if at > 0 and since == 4 then
    for n = 0, 31 do
      local w = 0x02093F70 + 0x430 * n
      if r16(w + 0x18) ~= 0 then
        L.log(string.format("WIN\t%s\t%d\t%d,%d %dx%d\talign %d\tflags %02X %02X\tpen %d,%d\t%s", STATES[at], n, s16(w + 4),
          s16(w + 6), s16(w + 8), s16(w + 10), math.floor(r8(w + 0x10) / 16) % 4, r8(w), r8(w + 1), s16(w + 12), s16(w + 14),
          text(w + 0x18)))
      end
    end
  end
  if at == 0 or since == 4 then
    at, since = at + 1, 0
    if not STATES[at] then L.stop(); return end
    L.load_state(ROOT .. "work/states/" .. STATES[at] .. ".dst")
  end
end)
