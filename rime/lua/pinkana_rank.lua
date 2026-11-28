local native_words = require("pinkana_mozc")
local routing = require("mozc_v2_translator")
local convert_romaji_aliases = require("pinkana_romaji")

local function japanese(cand)
  return (cand.comment or ""):find("[[RIME_LANG:JA]]", 1, true) ~= nil
end

local function whole(cand, raw)
  return cand.start == 0 and cand._end == #raw
      and (cand.preedit or ""):gsub("[%s']+", "") == raw
end

local function conversation_ending(raw, text)
  return (raw:sub(-4) == "dayo" and text:sub(-#"だよ") == "だよ")
      or (raw:sub(-4) == "dane" and text:sub(-#"だね") == "だね")
      or (raw:sub(-2) == "no" and text:sub(-#"の") == "の"
          and not routing.is_complete_pinyin(raw))
end

local function rank(input, env, send)
  local raw = env.engine.context.input
  if not raw:match("^[a-z]+$") or not routing.is_complete_japanese(raw) then
    for cand in input:iter() do send(cand) end
    return
  end

  -- Keep the tail lazy. Longer lists can have thousands of completions.
  local iter, state, cursor = input:iter()
  cursor = iter(state, cursor)
  local first = cursor
  if not first then return end
  -- A Chinese phrase can cover every key via initials ("k you" for kyou).
  -- Search past those abbreviations for the first exact Japanese word.
  local abbreviated = first.type == "phrase" and whole(first, raw)
      and (first.comment or ""):find("[[RIME_LANG:ZH]]", 1, true)
      and (first.preedit or ""):find("%s") and not routing.is_complete_pinyin(raw)
  local head = {first}
  local exact_index
  for i = 2, abbreviated and 96 or 12 do
    cursor = iter(state, cursor)
    if not cursor then break end
    head[i] = cursor
    if abbreviated and not exact_index and cursor.type == "phrase"
        and japanese(cursor) and whole(cursor, raw) then
      exact_index = i
    end
    if exact_index and i >= 12 then break end
  end
  if exact_index then
    table.insert(head, 1, table.remove(head, exact_index))
  end
  local context = env.engine.context
  local active = context.composition:back()
  local words
  if active and active.start == 0 and active._end == #raw and context.caret_pos == #raw
      and (first.type == "sentence" or first._end < #raw) then
    words = native_words(raw)
  end
  if first.type == "sentence" and whole(first, raw) and not japanese(first) then
    for i, cand in ipairs(head) do
      if whole(cand, raw) and japanese(cand)
          and (routing.should_prefer_japanese(raw) or conversation_ending(raw, cand.text)) then
        table.insert(head, 1, table.remove(head, i))
        break
      end
    end
  end

  -- Offer the literal reading beside an exact Japanese dictionary hit.
  -- Uniquifier downstream merges it with any equivalent dictionary spelling.
  local reading = routing.romaji_to_hiragana(raw)
  -- A full native conversion may otherwise sit behind dozens of *partial*
  -- dictionary hits. Merge after upstream ranking, before deduplication.
  local function emit_conversion(text)
    local cand = Candidate("pinkana_mozc", 0, #raw, text, "[[RIME_LANG:JA]]")
    cand.preedit = raw
    send(cand)
  end
  if words then
    for i = 1, math.min(4, #words) do emit_conversion(words[i]) end
  end
  local add_reading = true
  for _, cand in ipairs(head) do
    send(cand)
    if add_reading and japanese(cand) and cand.type == "phrase" and whole(cand, raw) then
      add_reading = false
      if cand.text ~= reading then
        send(Candidate("pinkana_kana", 0, #raw, reading, "[[RIME_LANG:JA]]"))
      end
    end
  end
  if words then
    for i = 5, #words do emit_conversion(words[i]) end
    emit_conversion(reading)
  end
  if cursor then
    for cand in iter, state, cursor do send(cand) end
  end
end

return function(input, env)
  if not convert_romaji_aliases(input, env, rank) then rank(input, env, yield) end
end
