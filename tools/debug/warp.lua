-- Debug warp: from a cold boot, start a new game and land on one scene by name. Addresses: docs/re/debug.md.
--   emu.py ROM --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='shop_sell_item'" --frames 1800 --sheet
--   all scenes, each from its own cold boot, proven by its flag: scene_states.py regen (command in AGENTS.md)
--   quick look at many in one run: --var "TOUR={'cook','cook_item'}" (or "TOUR='all'") --frames 100000
-- SCENE_FLAG/SCENE_VAL (from scenes.tsv, via scene_states.py): the byte proving the scene; its row in OK is
-- checked as well. Logs "SCENE_OK <scene>" / "SCENE_FAIL <scene>" each time the result flips; the run ends at SCENE_OK,
-- so the frame budget in scenes.tsv only limits a warp that fails.
local r8, r16, r32 = memory.readbyte, memory.readword, memory.readdword
local w8, w16, w32 = memory.writebyte, memory.writeword, memory.writedword

local MGR = 0x02093920        -- scene manager: +0x24 current scene, +0x20 previous one
local VARS = 0x0209077C       -- script variables, u16 each; ids from 0x1000 are bits, 16 per word, from word 0x170
local ITEMS = 0x02148164      -- owned count, one byte per item id (1..510)
local POINTS = 0x02141670
local TITLE, EVENT = 0x18, 0x11
-- Title overlay, new game: `mov r1, #0` (event number) and `mov r3, #2` (scene the event returns to).
local EV_AT, BACK_AT = 0x0214C3F8, 0x0214C410
local NO_EVENT = 0x20         -- past the end of GAVA_Boot's event table: the event scene ends at once

local function in_ram(a) return a >= 0x02000000 and a < 0x02400000 end
local function flag(id, on)
  local b = id - 0x1000
  local a, m = VARS + 2 * (0x170 + math.floor(b / 16)), 2 ^ (b % 16)
  local v = r16(a)
  local set = math.floor(v / m) % 2 == 1
  if set ~= on then w16(a, on and v + m or v - m) end
end
local function rich() w32(POINTS, 9999999) end
local function all_items() for i = 1, 510 do w8(ITEMS + i, 1) end; rich() end
local function games()  -- unlocked, new, cleared: three flags for each of the eight games
  for id = 0x1245, 0x125C do flag(id, true) end
end
local function shops()  -- a shop opens only while it has unlocked stock: every flag its lists in overlay 7 name
  rich(); games()
  for _, id in ipairs({ 0x100E, 0x1021, 0x1023, 0x104B }) do flag(id, true) end  -- 100E: the field
  for id = 0x102F, 0x1035 do flag(id, true) end
  w16(VARS + 2 * 0x29, 1); w16(VARS + 2 * 0x2C, 1)
end
local function menus()  -- cooking, move and items in the room's menu
  all_items()
  for id = 0x1020, 0x102F do flag(id, true) end
end
local function drag(x0, y0, x1, y1)  -- route steps
  local r = string.format("8 t%d,%d;", x0, y0)
  for k = 1, 10 do r = r .. string.format("3 t%d,%d;", x0 + (x1 - x0) * k / 10, y0 + (y1 - y0) * k / 10) end
  return r .. string.format("10 t%d,%d", x1, y1)
end
local ITEMS_MENU = "60 -;6 t236,16;100 -;6 t230,18;150 -"
local SEED = "60 -;6 t236,20;200 -;6 t30,50;60 -"
local PLANTED = SEED .. ";" .. drag(30, 50, 128, 130) .. ";150 -"
local CHAIRS = "60 -;6 t236,20;200 -;6 t230,20;100 -"  -- the last tab of the furniture list
local function recipes() all_items(); for id = 0x125D, 0x1290 do flag(id, true) end end

-- id = scene the warp lands on; ev = event number (id = EVENT); setup = RAM writes before the scene loads;
-- route = presses after it ("frames buttons;.."); to = scene id at the end when the route leaves id;
-- poke = {address, u16 it holds once loaded, u16 to put there, ..}: a mini-game's goal set to 0, so that any score wins.
-- OK below = {{address, byte}, ..}, checked at the end besides the scene id: tells screens of one overlay apart;
-- an address below 0x02000000 is an offset into the scene's object
SCENES = {
  title = { id = TITLE },
  title_files = { id = TITLE, route = "6 t128,96;150 -;6 t128,96;150 -" },

  -- events: GAVA_Boot's table (script variable 5)
  ev_opening = { id = EVENT, ev = 0 },
  ev_mg_pizza = { id = EVENT, ev = 1 },
  ev_mg_omusubi = { id = EVENT, ev = 2 },
  ev_mg_hotcake = { id = EVENT, ev = 3 },
  ev_mg_melonpan = { id = EVENT, ev = 4 },
  ev_mg_toast = { id = EVENT, ev = 5 },
  ev_mg_dango = { id = EVENT, ev = 6 },
  ev_mg_applepie = { id = EVENT, ev = 7 },
  ev_mg_oyatsu = { id = EVENT, ev = 8 },
  ev_ending = { id = EVENT, ev = 9 },
  ev_staff = { id = EVENT, ev = 10 },
  ev_after_ending = { id = EVENT, ev = 11 },
  ev_tokutest = { id = EVENT, ev = 12 },
  ev_testevent = { id = EVENT, ev = 13 },

  room = { id = 2 },
  room_menu = { id = 2, setup = all_items, route = "60 -;6 t236,16;200 -" },
  room_zoom = { id = 2, route = "60 -;6 t200,16;200 -" },
  room_menu_all = { id = 2, setup = menus, route = "60 -;6 t236,16;200 -" },
  room_items = { id = 2, setup = menus, route = ITEMS_MENU },
  room_snacks = { id = 2, setup = menus, route = ITEMS_MENU .. ";6 t56,102;150 -" },
  dressup = { id = 3, setup = all_items },
  dressup_list = { id = 3, setup = all_items, route = "60 -;6 t30,130;200 -" },
  dressup_item = { id = 3, setup = all_items, route = "60 -;6 t30,130;200 -;6 t100,80;100 -" },

  game_menu = { id = 12, setup = games },
  game_menu_pick = { id = 12, setup = games, route = "6 t30,110;200 -" },

  field = { id = 13, setup = all_items },
  field_menu = { id = 13, setup = all_items, route = "60 -;6 t236,16;200 -" },
  plant = { id = 14, setup = all_items },
  plant_list = { id = 14, setup = all_items, route = "60 -;6 t236,20;200 -" },
  plant_item = { id = 14, setup = all_items, route = SEED .. ";60 -" },
  plant_planted = { id = 14, setup = all_items, route = PLANTED },
  plant_cut = { id = 14, setup = all_items, route = PLANTED .. ";6 t171,24;100 -" },
  memo = { id = 15, setup = all_items },
  memo_draw = { id = 15, setup = all_items, route = "6 t30,110;250 -" },
  memo_draw_paper = { id = 15, setup = all_items, route = "6 t30,110;250 -;6 t40,112;200 -" },
  memo_draw_sticker = { id = 15, setup = all_items, route = "6 t30,110;250 -;6 t96,112;200 -" },
  memo_draw_pen = { id = 15, setup = all_items, route = "6 t30,110;250 -;6 t160,112;200 -" },
  memo_draw_title = { id = 15, setup = all_items, route = "6 t30,110;250 -;6 t220,112;200 -" },
  memo_draw_keep = { id = 15, setup = all_items, route = "6 t30,110;250 -;6 t156,176;200 -" },
  memo_wireless = { id = 15, setup = all_items, route = "6 t90,110;250 -" },
  memo_wireless_send = { id = 15, setup = all_items, route = "6 t90,110;250 -;6 t60,110;250 -" },
  memo_wireless_get = { id = 15, setup = all_items, route = "6 t90,110;250 -;6 t190,110;250 -" },
  memo_mine = { id = 15, setup = all_items, route = "6 t160,110;250 -" },
  memo_mine_list = { id = 15, setup = all_items, route = "6 t30,110;250 -;6 t156,176;500 -;6 t160,110;250 -" },
  memo_mine_open = { id = 15, setup = all_items, route = "6 t30,110;250 -;6 t156,176;500 -;6 t160,110;250 -;6 t100,60;250 -" },
  memo_received = { id = 15, setup = all_items, route = "6 t226,110;250 -" },
  furniture = { id = 16, setup = all_items },
  furniture_list = { id = 16, setup = all_items, route = "60 -;6 t236,20;200 -" },
  furniture_item = { id = 16, setup = all_items, route = CHAIRS .. ";6 t30,50;100 -" },
  furniture_placed = { id = 16, setup = all_items, route = CHAIRS .. ";" .. drag(30, 50, 128, 130) .. ";150 -" },

  move_menu = { id = 18, setup = shops },
  shop_store = { id = 18, to = 19, setup = shops, route = "60 -;6 t124,78;300 -" },
  shop_furniture = { id = 18, to = 19, setup = shops, route = "60 -;6 t200,78;300 -" },
  shop_clothes = { id = 18, to = 19, setup = shops, route = "60 -;6 t124,138;300 -" },
  shop_deco = { id = 18, to = 19, setup = shops, route = "60 -;6 t200,138;300 -" },
  shop_store_item = { id = 18, to = 19, setup = shops, route = "60 -;6 t124,78;300 -;6 t50,60;200 -" },
  shop_furniture_list = { id = 18, to = 19, setup = shops, route = "60 -;6 t200,78;300 -;6 t50,60;200 -" },
  shop_furniture_item = { id = 18, to = 19, setup = shops, route = "60 -;6 t200,78;300 -;6 t50,60;200 -;6 t100,60;200 -" },
  shop_clothes_item = { id = 18, to = 19, setup = shops, route = "60 -;6 t124,138;300 -;6 t50,60;200 -" },
  shop_deco_list = { id = 18, to = 19, setup = shops, route = "60 -;6 t200,138;300 -;6 t50,60;200 -" },
  shop_deco_item = { id = 18, to = 19, setup = shops, route = "60 -;6 t200,138;300 -;6 t50,60;200 -;6 t100,60;200 -" },
  shop_soldout = { id = 18, setup = all_items, route = "6 t200,138;40 -" },
  shop_nothing_new = { id = 18, setup = rich, route = "6 t200,138;40 -" },
  shop_sell = { id = 18, to = 20, setup = all_items, route = "6 t64,134;300 -" },
  shop_sell_list = { id = 18, to = 20, setup = all_items, route = "6 t64,134;300 -;6 t90,50;150 -" },
  shop_sell_item = { id = 18, to = 20, setup = all_items, route = "6 t64,134;300 -;6 t90,50;150 -;6 t60,60;100 -" },

  cook = { id = 21, setup = all_items },
  cook_pick = { id = 21, setup = all_items, route = "100 -;6 t60,120;200 -" },
  cook_item = { id = 21, setup = all_items, route = "100 -;6 t60,120;200 -;6 t30,40;100 -" },
  cook_result = { id = 21, setup = all_items, route = "100 -;6 t60,120;200 -;6 t30,40;60 -;6 t70,40;60 -;6 t70,40;60 -;"
    .. "6 t225,165;100 -" },  -- the result message, gone 40 frames later
  cook_no_recipes = { id = 21, setup = all_items, route = "100 -;6 t190,110;200 -" },
  cook_recipes = { id = 21, setup = recipes, route = "100 -;6 t190,110;200 -" },
  cook_recipe_item = { id = 21, setup = recipes, route = "100 -;6 t190,110;200 -;6 t100,60;200 -" },
  password = { id = 22 },
  password_ok = { id = 22, poke = { 0x02149D2C, 0x3080, 0x3042, 0x02149D2E, 0x30AD, 0 },  -- the first password becomes one letter
    route = "6 t50,41;40 -;6 t16,58;40 -;6 t180,172;200 -" },  -- the hiragana page, then its first key
  password_wrong = { id = 22, route = "6 t16,58;40 -;6 t180,172;200 -" },
  system = { id = 23 },
  system_save = { id = 23, route = "6 t64,90;150 -" },
  system_saved = { id = 23, route = "6 t64,90;150 -;6 t90,146;400 -" },
  system_title = { id = 23, route = "6 t190,90;150 -" },
}
for name, g in pairs({ omusubi = 4, pizza = 5, hotcake = 6, applepie = 7, dango = 8, toast = 9, oyatsu = 10, melonpan = 11 }) do
  SCENES["game_" .. name] = { id = g, setup = games }
  SCENES["game_" .. name .. "_play"] = { id = g, setup = games, route = "100 -;6 t64,180;300 -" }
  -- the result screen: five games run out of time, the others need their turns used up
  SCENES["game_" .. name .. "_end"] = { id = g, setup = games, route = "100 -;6 t64,180;" .. (({
    omusubi = "200 -" .. (";6 t24,60;24 -;6 t88,60;24 -;6 t152,60;24 -;6 t216,60;24 -"
      .. ";6 t24,140;24 -;6 t88,140;24 -;6 t152,140;24 -;6 t216,140;24 -"):rep(16) .. ";600 -",
    pizza = "200 -" .. (";3 t128,70;1 t128,55;1 t128,40;1 t128,25;1 t128,10;300 -"):rep(14) .. ";400 -",
    oyatsu = "200 -" .. (";6 t33,90;114 -"):rep(30) .. ";600 -",  -- no A or B: they leave the result screen
  })[name] or "4500 -") }
end
for name, goal in pairs({ omusubi = 0x0214B42A, melonpan = 0x0214C854 }) do  -- the easy level's goal, 200 points
  SCENES["game_" .. name .. "_win"] = { id = SCENES["game_" .. name].id, setup = games, poke = { goal, 200, 0 },
    route = SCENES["game_" .. name .. "_end"].route }
end
-- the best banner, for an empty board: the code that gives the plain one (ov015 0214961C: movls r0, #1) gives 2
SCENES.game_omusubi_best = { id = 4, setup = games, poke = { 0x0214B42A, 200, 0, 0x0214961C, 1, 2 }, route = SCENES.game_omusubi_end.route }
-- pictures only a good player sees (bonus, fever, seconds lost), in the place of the game's start banner: name pointers swapped
for name, p in pairs({ melonpan_fever = { 11, 0x0214D5C4, 0xCA00, 0xC9F0 }, dango_minus = { 8, 0x0214C440, 0xB9B8, 0xB9E0 },
                       hotcake_times = { 6, 0x0214C000, 0xB870, 0xB850 }, hotcake_bonus = { 6, 0x0214C000, 0xB870, 0xB840 } }) do
  SCENES["game_" .. name] = { id = p[1], setup = games, poke = { p[2], p[3], p[4] }, route = "100 -;6 t64,180;" .. (p[1] == 6 and 145 or 180) .. " -" }
end
-- Scenes for the pictures the ones above don't show (tools/debug/gfxcover.py finds them).
local function own(t, points)  -- these items only
  return function()
    shops()
    for i = 1, 510 do w8(ITEMS + i, t[i] or 0) end
    w32(POINTS, points or 9999999)
  end
end
local function add(name, id, setup, route, more)
  local s = { id = id, setup = setup, route = route }
  for k, v in pairs(more or {}) do s[k] = v end
  SCENES[name] = s
end
add("title_touch", TITLE, nil, "6 t128,96;150 -")
add("room_zoom2", 2, nil, "60 -;6 t200,16;200 -;6 t200,16;200 -")
add("room_items_furniture", 2, menus, ITEMS_MENU .. ";6 t128,102;250 -")
for i, x in ipairs({ 123, 190 }) do
  add("dressup_tab" .. i, 3, all_items, "60 -;6 t30,130;200 -;6 t" .. x .. ",44;100 -")
end
for i, x in ipairs({ 54, 88, 123, 158, 199 }) do
  add("furniture_tab" .. i, 16, all_items, "60 -;6 t236,20;200 -;6 t" .. x .. ",20;100 -")
end
add("furniture_reset", 16, all_items, CHAIRS .. ";" .. drag(30, 50, 128, 130) .. ";150 -;6 t79,24;150 -")
add("furniture_posters", 16, own({ [153] = 1, [154] = 1 }), "60 -;6 t236,20;200 -;6 t158,20;100 -;" .. drag(30, 50, 128, 90) .. ";150 -")
add("furniture_poster2", 16, own({ [153] = 1 }), "60 -;6 t236,20;200 -;6 t158,20;100 -;" .. drag(30, 50, 128, 90) .. ";150 -")
add("plant_trees", 14, all_items, "60 -;6 t236,20;200 -;6 t128,20;100 -")
add("plant_other", 14, all_items, "60 -;6 t236,20;200 -;6 t200,20;100 -")
-- one crop each: its sign in the planting scene, then the small one in the field
for name, item in pairs({ lemon = 491, apple = 492, cacao = 493, chili = 494, azuki = 495, melon = 496, berry = 497,
                          legend = 498, sprinkler = 510, auto = 501 }) do
  local tab = (item > 498 and "6 t200,20;100 -;") or (item < 494 and "6 t128,20;100 -;") or ""
  local route = "60 -;6 t236,20;200 -;" .. tab .. "6 t30,50;60 -;" .. drag(30, 50, 128, 130) .. ";150 -"
  add("plant_" .. name, 14, own({ [item] = 9 }), route)
  -- by the field's own menu: the planting scene goes back to the scene it was opened from
  -- (planted left of the sprinkler that stands in the middle, then tapped)
  add("field_" .. name, 13, own({ [item] = 9 }), "60 -;6 t236,16;200 -;6 t232,24;600 -;60 -;6 t236,20;200 -;" .. tab
    .. "6 t30,50;60 -;" .. drag(30, 50, 60, 130) .. ";150 -;" .. (item > 498 and "6 t228,52;100 -;" or "")  -- tools: close the list
    .. "6 t30,20;700 -;6 t" .. (item > 498 and "128,140" or "46,150") .. ";60 -")
end
local WRITE = "6 t30,110;250 -"
add("memo_draw_take", 15, all_items, WRITE .. ";6 t96,112;200 -;6 t215,20;200 -")
for i = 1, 5 do
  add("memo_draw_take" .. i, 15, all_items, WRITE .. ";6 t96,112;200 -;6 t215,20;200 -;6 t" .. 30 + 38 * i .. ",20;100 -")
end
for i, x in ipairs({ 97, 140, 190 }) do
  add("memo_draw_keys" .. i, 15, all_items, WRITE .. ";6 t160,112;200 -;6 t" .. x .. ",42;100 -")
  add("memo_title_keys" .. i, 15, all_items, WRITE .. ";6 t220,112;200 -;6 t" .. x .. ",42;100 -")
end
add("memo_draw_vertical", 15, all_items, WRITE .. ";6 t160,112;200 -", { poke = { 0x02068608, 0xBF6C, 0xBF5C, 0x0206860C, 0xBE5C, 0xBE6C } })  -- heading "Vertical" (file, then texture)
local KEPT = WRITE .. ";6 t156,176;500 -"
add("memo_mine_delete", 15, all_items, KEPT .. ";6 t160,110;250 -;6 t100,60;250 -;6 t128,130;200 -")
add("memo_send_list", 15, all_items, KEPT .. ";6 t90,110;250 -;6 t60,110;250 -")
add("memo_send_ask", 15, all_items, KEPT .. ";6 t90,110;250 -;6 t60,110;250 -;6 t100,60;250 -")
add("memo_send_wait", 15, all_items, KEPT .. ";6 t90,110;250 -;6 t60,110;250 -;6 t100,60;250 -;6 t80,135;400 -")
add("memo_get_wait", 15, all_items, "6 t90,110;250 -;6 t190,110;250 -;6 t80,135;400 -")
-- shops: 481 is flour, 100 points
local STORE = "60 -;6 t124,78;300 -"
add("shop_buy_many", 18, own({}), STORE .. ";6 t50,105;200 -", { to = 19 })
add("shop_buy_done", 18, own({}), STORE .. ";6 t50,105;200 -;6 t80,150;60 -", { to = 19 })
add("shop_buy_poor", 18, own({}, 50), STORE .. ";6 t50,105;60 -", { to = 19 })
add("shop_buy_last_point", 18, own({}, 100), STORE .. ";6 t50,105;200 -;6 t104,110;60 -", { to = 19 })
add("shop_buy_full", 18, own({ [481] = 99 }), STORE .. ";6 t50,105;200 -;6 t80,150;60 -", { to = 19 })
add("shop_buy_no_points", 18, own({}, 50), STORE .. ";6 t50,105;200 -;6 t80,150;60 -", { to = 19 })
add("shop_buy_almost_full", 18, own({ [481] = 98 }), STORE .. ";6 t50,105;200 -;6 t104,110;60 -", { to = 19 })
-- the notices inside a shop: a category with everything bought (all but a memo owned), or with nothing unlocked yet
add("shop_deco_soldout", 18, function() shops(); all_items(); w8(ITEMS + 396, 0) end, "60 -;6 t200,138;300 -;6 t50,60;60 -", { to = 19 })
add("shop_deco_on_way", 18, SCENES.shop_deco_soldout.setup, SCENES.shop_deco_soldout.route,  -- its notice in that one's place
  { to = 19, poke = { 0x0214FE58, 0xEFC8, 0xF088, 0x0215003C, 0xF110, 0xF0F0 } })
local SOLD = "6 t64,134;300 -;6 t90,50;150 -;6 t60,60;100 -;6 t80,150;60 -"
add("shop_sell_sold", 18, all_items, SOLD, { to = 20 })
-- "can't be sold while in the room", in the place of the sold notice; headings for received memos (a second DS), in the place
-- of the one for made memos: the last digits of its file name
add("shop_sell_placed", 18, all_items, SOLD, { to = 20, poke = { 0x0214DBE4, 0xCEC0, 0xCE58 } })
for name, digits in pairs({ received_list = 0x3132, send = 0x3332, view = 0x3333 }) do
  add("memo_head_" .. name, 15, all_items, SCENES.memo_mine_list.route, { poke = { 0x0215C1BA, 0x3032, digits } })
end
add("shop_sell_none", 18, own({}), "6 t64,134;60 -")
add("shop_sell_none_in", 18, own({ [481] = 1 }), "6 t64,134;300 -;6 t90,50;60 -", { to = 20 })
local MAKE = "100 -;6 t190,110;200 -;6 t100,60;200 -"
local function recipes_only() own({})(); for id = 0x125D, 0x1290 do flag(id, true) end end
add("cook_short", 21, recipes_only, MAKE)
add("cook_short_ask", 21, recipes_only, MAKE .. ";6 t80,150;60 -")
add("cook_full", 21, function() recipes(); w8(ITEMS + 427, 99) end, MAKE)
add("cook_full_ask", 21, function() recipes(); w8(ITEMS + 427, 99) end, MAKE .. ";6 t80,150;60 -")
-- the name keyboard of the opening, and the password cards for a used password and a full shelf
add("ev_opening_name", EVENT, nil, ("6 a;34 -;"):rep(45) .. "200 -", { ev = 0 })
add("password_full", 22, function() for i = 1, 510 do w8(ITEMS + i, r8(0x02087660 + 24 * i + 20)) end end,
  SCENES.password_ok.route, { poke = SCENES.password_ok.poke })
add("password_used", 22, nil, "6 t50,41;40 -;6 t16,58;40 -;6 t180,172;300 -;6 t128,90;200 -;6 t50,41;40 -;6 t16,58;40 -;6 t180,172;200 -",
  { poke = SCENES.password_ok.poke })
-- the games' banners, and the levels before they are open
for i, g in ipairs({ "omusubi", "hotcake", "oyatsu", "dango", "pizza", "applepie", "toast", "melonpan" }) do
  add("game_menu_" .. g, 12, games, "6 t" .. 30 + 57 * ((i - 1) % 4) .. "," .. (i < 5 and 80 or 130) .. ";200 -")
end
add("game_menu_locked", 12, function() rich(); for id = 0x1245, 0x125C, 3 do flag(id, true) end end, "6 t30,130;200 -")
for name, g in pairs({ omusubi = 4, pizza = 5, hotcake = 6, applepie = 7, dango = 8, toast = 9, oyatsu = 10, melonpan = 11 }) do
  add("game_" .. name .. "_start", g, games, "100 -;6 t64,180;130 -")
  add("game_" .. name .. "_pause", g, games, "100 -;6 t64,180;400 -;6 start;60 -")
  if g > 6 and g ~= 10 then add("game_" .. name .. "_over", g, games, "100 -;6 t64,180;" .. (name == "toast" and 1515 or 2110) .. " -") end  -- time is up: "End"
end
add("game_pizza_points", 5, games, "100 -;6 t64,180;200 -;3 t128,70;1 t128,55;1 t128,40;1 t128,25;1 t128,10;135 -")  -- pop-up score
add("game_oyatsu_pick", 10, games, "100 -;6 t64,180;200 -" .. (";6 t33,90;114 -"):rep(5) .. ";40 -")  -- "touch a container"
-- the clock shuffles the rice balls, so the same taps can also clear the board and win: one turn instead of 7 always loses
SCENES.game_omusubi_end.poke = { 0x0214B428, 7, 1 }
-- okfields.py's output, events left out (their number is checked). Alike but for their text, so only the tap tells them
-- apart: memo_draw_pen/_title, memo_mine/_received, memo_wireless_send/_get, system_save/_title.
local OK = {
  room = { { 0x208CAC0, 16 } }, room_menu = { { 0x208CBCC, 26 } }, room_zoom = { { 0x208CBCC, 29 } },
  dressup = { { 0x208CAC4, 31 } }, dressup_list = { { 0x208CAC4, 32 } }, dressup_item = { { 0x208CAC4, 33 } },
  game_omusubi = { { 0x208CAC4, 31 } }, game_omusubi_play = { { 0x208CAC4, 34 } },
  -- 208CA41 = 2 is the result screen; the other byte is the turns or the goal (sprite bytes follow the random score)
  game_omusubi_end = { { 0x208CA41, 2 }, { 0x214B428, 1 } }, game_omusubi_win = { { 0x208CA41, 2 }, { 0x214B42A, 0 } },
  game_pizza = { { 0x208CAC4, 30 } }, game_pizza_play = { { 0x208CAC4, 33 } }, game_pizza_end = { { 0x208CA41, 3 } },
  game_hotcake = { { 0x208CAC4, 30 } }, game_hotcake_play = { { 0x208E5A8, 8 } },
  game_hotcake_end = { { 0x208CA41, 2 } },
  game_applepie = { { 0x208CAC4, 30 } }, game_applepie_play = { { 0x208CAC4, 39 } },
  game_applepie_end = { { 0x208C821, 0 } },
  game_dango = { { 0x208CAC4, 30 } }, game_dango_play = { { 0x208CAC4, 39 } }, game_dango_end = { { 0x208CA41, 2 } },
  game_toast = { { 0x208CAC4, 30 } }, game_toast_play = { { 0x208CB04, 48 } }, game_toast_end = { { 0x208CA41, 2 } },
  game_oyatsu = { { 0x208CAC4, 30 } }, game_oyatsu_play = { { 0x208CAC4, 55 } },
  game_oyatsu_end = { { 0x208CA41, 2 } },
  game_melonpan = { { 0x208CAE4, 56 } }, game_melonpan_play = { { 0x208C82F, 0 } },
  game_melonpan_end = { { 0x208CAD4, 0 } }, game_melonpan_win = { { 0x208CAD4, 1 } },
  game_menu = { { 0x208CAC0, 16 } }, game_menu_pick = { { 0x208CAC0, 112 } },
  field = { { 0x208CBCC, 0 } }, field_menu = { { 0x208CBCC, 26 } },  -- 208CAC4 counts sprites: a cloud adds one here
  plant = { { 0x208CAC4, 31 } }, plant_list = { { 0x208CAC4, 33 } },
  memo = { { 0x208CAC4, 30 } }, memo_draw = { { 0x208CAC4, 31 }, { 0x2091D7A, 1 }, { 0x213D3AA, 27 } },
  memo_draw_paper = { { 0x213D3AA, 30 } }, memo_draw_sticker = { { 0x213D39E, 26 }, { 0x208C700, 9 } },
  memo_draw_pen = { { 0x20919E9, 95 } }, memo_draw_title = { { 0x2091EA4, 1 }, { 0x213D3AA, 27 } },
  memo_draw_keep = { { 0x2090B35, 13 }, { 0x208CC80, 0 } },
  memo_wireless = { { 0x208CAC4, 31 }, { 0x213D3AA, 28 } },
  memo_wireless_send = { { 0x208CAC4, 33 } }, memo_wireless_get = { { 0x208CAC4, 33 } },
  memo_mine = { { 0x208CBF0, 17 } }, memo_received = { { 0x208CBF0, 17 } },
  memo_mine_list = { { 0x208CAC4, 57 } }, memo_mine_open = { { 0x208CAC4, 59 } },
  furniture = { { 0x208CAC4, 31 } }, furniture_list = { { 0x208CAC4, 33 } },
  move_menu = { { 0x208CAC4, 31 } }, shop_nothing_new = { { 0x208CAC4, 33 }, { 0x2148165, 0 } },
  shop_soldout = { { 0x2148165, 1 } },
  shop_store = { { 0x214803D, 8 }, { 0x208CAC4, 35 } }, shop_store_item = { { 0x214F84D, 96 } },
  shop_furniture = { { 0x214803D, 16 }, { 0x208CAC4, 35 } }, shop_furniture_list = { { 0x214803D, 16 }, { 0x208CAC4, 36 } },
  shop_furniture_item = { { 0x208CAC4, 37 }, { 0x214803D, 16 } },
  shop_clothes = { { 0x214803D, 64 }, { 0x208CAC4, 35 } },
  shop_clothes_item = { { 0x214803D, 64 }, { 0x208CAC4, 36 } },
  shop_deco = { { 0x214803D, 128 }, { 0x208CAC4, 35 } }, shop_deco_list = { { 0x214803D, 128 }, { 0x208CAC4, 36 } },
  shop_deco_item = { { 0x208CAC4, 37 }, { 0x214803D, 128 } },
  shop_sell = { { 0x208CAC4, 35 } }, shop_sell_list = { { 0x208CAC4, 36 } }, shop_sell_item = { { 0x208CAC4, 37 } },
  cook = { { 0x208CDA4, 29 } }, cook_pick = { { 0x208CAC4, 92 } }, cook_item = { { 0x208CAC4, 94 } },
  cook_result = { { 0x208D824, 2 } }, cook_no_recipes = { { 0x208CAD4, 8 } },
  cook_recipes = { { 0x208CAC4, 87 } }, cook_recipe_item = { { 0x208CAC4, 88 } },
  password = { { 0x208CAC0, 16 } }, password_wrong = { { 0x208CAC0, 48 } },
  system = { { 0x208CAC4, 31 } }, system_save = { { 0x208CAC4, 33 } }, system_saved = { { 0x208C700, 10 } },
  system_title = { { 0x208CAC4, 33 } },
  title = { { 0x208CAC4, 4 } }, title_files = { { 0x208CAC4, 11 } },
}
if EXTRA then EXTRA(SCENES) end  -- experiments: a second --script, loaded first, that adds scenes
if LIST_SCENES then  -- tour.py --list writes scenes.tsv from these lines
  for k, s in pairs(SCENES) do
    local n = 1400
    for f in (s.route or ""):gmatch("(%d+) [^;]+") do n = n + f end
    L.log(string.format("SCENE %s 0x%02X %d", k, s.to or s.id, n))
  end
  L.stop()
end

local sc, phase, since, last, patched

local function current() return r32(MGR + 0x24) end
local function object() return r32(0x02148044) end  -- the running scene's own state (the manager's +0x10 is a stub)
local function clear_text_layer()  -- the title's text stays in the text tiles until something draws over it
  for a = 0x06001760, 0x0600775C, 4 do w32(a, 0) end
end
local function go(p) phase, since = p, 0; L.log("WARP " .. p .. " frame " .. L.frame) end
local function begin(name)
  sc = SCENES[name] or error("warp.lua: no scene " .. tostring(name))
  SCENE, phase, since, last, patched = name, "title", 0, nil, false
end
local function title_ready()  -- the title overlay is loaded and not patched yet
  return current() == TITLE and r32(BACK_AT) == 0xE3A03002 and r32(EV_AT) == 0xE3A01000
end

local step = {}
function step.title()
  if since > 3000 then error("warp.lua: no new game after 3000 frames (title overlay changed? see EV_AT, BACK_AT)") end
  if not patched then
    if not title_ready() then return end
    patched, since = true, 0
    w32(BACK_AT, 0xE3A03000 + (sc.id == EVENT and 2 or sc.id))
    w32(EV_AT, 0xE3A01000 + (sc.ev or NO_EVENT))
  elseif sc.id == TITLE then
    if since > 60 then go("arrived") end
  elseif current() ~= TITLE then
    if sc.setup then sc.setup() end  -- now: scenes read flags and items once, while loading
    go("event")
  elseif since % 60 == 59 then
    L.press("t128,60", 6)  -- title, "touch to start", first save slot
  end
end
function step.event()
  if current() == sc.id and in_ram(object()) then go("arrived") end
end
function step.arrived()
  if since == 1 and sc.id ~= TITLE then clear_text_layer() end
  if since == 90 then
    for n, spec in (sc.route or ""):gmatch("(%d+) ([^;]+)") do L.press(spec, tonumber(n)) end
    go("done")
  end
end
function step.done() end
function WARP_DONE() return phase == "done" and since > 0 and L.route_done() end  -- for strview.lua

local function reached(id)
  local o = object()
  if not WARP_DONE() or current() ~= id or not in_ram(o) then return false end
  for _, c in ipairs(OK[SCENE] or {}) do
    if r8(c[1] < 0x02000000 and o + c[1] or c[1]) ~= c[2] then return false end
  end
  return sc.id ~= EVENT or r16(VARS + 10) == sc.ev
end

-- TOUR: every scene in one run from a state taken at the title. Writes <scene>.png and, for okfields.py, two dumps
-- (<scene>.a.ram, .b.ram: OBJ_DUMP bytes of the scene object, then static RAM; NODUMP=true: none, as tour.py wants).
-- The proof stays scene_states.py's cold boots.
local OBJ_DUMP = 0x800
local tour, at, ready
if TOUR then
  if TOUR == "all" then
    tour = {}
    for k in pairs(SCENES) do tour[#tour + 1] = k end
    table.sort(tour)
  else
    tour = TOUR
  end
  local first  -- frame of the scene's first dump; the second, 97 frames on, weeds out timers and animation
  local function dump(ext)
    if NODUMP then return end
    local b = {}
    local function add(from, to)
      for a = from, to - 4, 4 do
        local v = in_ram(a) and r32(a) or 0
        b[#b + 1] = string.char(v % 256, math.floor(v / 256) % 256, math.floor(v / 65536) % 256, math.floor(v / 16777216))
      end
    end
    add(object(), object() + OBJ_DUMP)
    add(0x0208C620, 0x0215FE60)
    L.write_file(SCENE .. ext, table.concat(b))
  end
  L.on_frame(function()
    if not ready then
      if title_ready() then ready, at = true, 1; L.save_state("title.dst"); begin(tour[1]) end
      return
    end
    if first and since == first + (NODUMP and 1 or 97) then
      dump(".b.ram")
      first, at = nil, at + 1
      if not tour[at] then L.stop(); return end
      L.load_state("title.dst")
      begin(tour[at])
    elseif not first and WARP_DONE() then
      first = since
      L.shot(SCENE .. ".png")
      L.log((reached(sc.to or sc.id) and "TOUR_OK " or "TOUR_MISS ") .. SCENE .. string.format(" scene %x", current()))
      dump(".a.ram")
    end
  end)
elseif SCENE and SCENE ~= "" then
  begin(SCENE)
end

L.on_frame(function(n)
  if not sc then  -- no scene: only the flag check (scene_states.py --sav-cases)
    if not SCENE_FLAG then return end
    local ok = r8(SCENE_FLAG) == SCENE_VAL
    if ok ~= last then L.log((ok and "SCENE_OK - frame " or "SCENE_FAIL - frame ") .. n); last = ok end
    return
  end
  since = since + 1
  local p = sc.poke or {}
  for k = 1, #p, 3 do
    if (current() == sc.id or current() == sc.to) and r16(p[k]) == p[k + 1] then w16(p[k], p[k + 2]) end
  end
  step[phase]()
  if SCENE_FLAG then
    if SCENE_FLAG ~= MGR + 0x24 or SCENE_VAL ~= (sc.to or sc.id) then
      error("scenes.tsv and warp.lua disagree about " .. SCENE)
    end
    local ok = reached(SCENE_VAL)
    if ok ~= last then
      L.log((ok and "SCENE_OK " or "SCENE_FAIL ") .. SCENE .. " frame " .. n)
      last = ok
    end
    if ok then L.stop() end  -- final shot and state here: some notices are gone a second later
  end
end)
