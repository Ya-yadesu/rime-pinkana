local routing = require("mozc_v2_translator")
local input_table = require("japanese_input_table")
local native_words = require("pinkana_mozc")

-- Dictionary keys use one n per nasal. Segment ends, however, are offsets
-- into the physical keystrokes. Record the positions inside each two-key nasal.
local function normalize(raw, start)
  local split = {}
  local spelling = raw:gsub("()(nn+)()", function(at, run, after)
    local onset = raw:sub(after, after):match("[aeiouy]") and 1 or 0
    local ambiguous = onset == 1 and #run % 2 == 0
    local nasal_keys = #run - onset
    for offset = 0, (ambiguous and #run or nasal_keys) - 2, 2 do
      split[start + at + offset] = true
    end
    local nasals = string.rep("n", math.ceil(nasal_keys / 2))
    if ambiguous then return nasals .. "|" end
    return nasals .. string.rep("n", onset)
  end)
  spelling = spelling:gsub("sy([auo])", "sh%1"):gsub("tu", "tsu")
  return (spelling:gsub("|", "n")), split, spelling
end

local nasal_words

local function lookup_nasal_reading(reading)
  if not nasal_words then
    nasal_words = {}
    local path = rime_api.get_user_data_dir() .. "/pinkana_nasal_readings.tsv"
    local file = assert(io.open(path, "r"))
    for line in file:lines() do
      local kana, words = line:match("^([^#\t]+)\t(.+)$")
      if kana then nasal_words[kana] = words end
    end
    file:close()
  end
  return nasal_words[reading]
end

-- At each marker nn can end the nasal or supply the onset of na/nya.
-- Keep the explicit-nn path first and bound the work for long inputs.
local function nasal_candidates(marked)
  local matches, tried, literal = {}, 0, nil
  local function visit(rest, prefix)
    if tried >= 16 then return end
    local at = rest:find("|", 1, true)
    if at then
      local left, right = rest:sub(1, at - 1), rest:sub(at + 1)
      visit(right, prefix .. routing.romaji_to_hiragana(left))
      visit(left .. "n" .. right, prefix)
    elseif prefix ~= "" then
      tried = tried + 1
      local reading = prefix .. routing.romaji_to_hiragana(rest)
      literal = literal or reading
      local words = lookup_nasal_reading(reading)
      if words then
        local group = {reading = reading}
        for word in words:gmatch("[^\t]+") do group[#group + 1] = word end
        matches[#matches + 1] = group
      end
    end
  end
  if #marked <= 128 and marked:find("|", 1, true) then visit(marked, "") end
  return matches, literal
end

local function yield_with_boundary(cand, raw, split)
  if split[cand._end] and (cand.comment or ""):find("[[RIME_LANG:JA]]", 1, true) then
    local copy = ShadowCandidate(cand, cand.type, cand.text, cand.comment)
    copy._end = cand._end + 1
    copy.preedit = raw:sub(cand.start + 1, copy._end)
    yield(copy)
  else
    yield(cand)
  end
end

return function(input, env, rank)
  local ctx = env.engine.context
  local raw = ctx.input
  if ctx:get_option("japanese_input_table_enabled") then return false end
  local seg = ctx.composition:back()
  if not seg then return false end
  local start, finish = seg.start, seg._end
  local typed = raw:sub(start + 1, finish)
  local small = typed:find("[xl]") ~= nil
  local has_tu = typed:find("tu", 1, true) ~= nil
  if not (small or has_tu or typed:find("nn", 1, true) or typed:find("sy[auo]"))
      or not typed:match("^[a-z]+$") then return false end
  local spelling, split, marked = normalize(typed, start)
  local complete = ctx.caret_pos == finish and routing.is_complete_japanese(spelling)
  local prefix_length
  if small and typed:match("^[xl]") and ctx.caret_pos == finish then
    prefix_length = routing.first_mora_length(typed)
  end
  local has_prefix = prefix_length and prefix_length < #typed
      and routing.is_complete_japanese(typed:sub(1, prefix_length))
  if not complete and not has_prefix and (small or has_tu) and not next(split) then return false end
  local alternatives, literal = {}, nil
  if complete then alternatives, literal = nasal_candidates(marked) end
  if not small and spelling == typed and #alternatives == 0 then
    if not marked:find("|", 1, true) or routing.is_complete_pinyin(typed) then return false end
    -- An unknown word can still be typed in kana. Keep the ordinary first
    -- candidate, including any Japanese sentence or learned Chinese phrase.
    rank(input, env, function(cand)
      yield_with_boundary(cand, raw, split)
      if literal then
        local kana = Candidate("pinkana_kana", start, finish, literal, "[[RIME_LANG:JA]]")
        kana.preedit = typed
        literal = nil
        yield(kana)
      end
    end)
    return true
  end

  local function emit_prefix()
    if not has_prefix then return end
    local keys = typed:sub(1, prefix_length)
    local kana = routing.romaji_to_hiragana(keys)
    for _, text in ipairs({kana, routing.hiragana_to_katakana(kana)}) do
      local cand = Candidate("pinkana_kana", start, start + prefix_length, text, "[[RIME_LANG:JA]]")
      cand.preedit = keys
      yield(cand)
    end
  end
  local iter, state, cursor = input:iter()
  if complete then
    env.alias_memory = env.alias_memory or Memory(env.engine, Schema("japanese"))
    local function lookup(code)
      return routing.exact_japanese_entries(code:gsub("q", "-"), env.alias_memory)
    end
    local reading = routing.romaji_to_hiragana(spelling)
    local emitted = {}
    local function emit(text, kana, kind)
      if not text or emitted[text] then return end
      emitted[text] = true
      local cand = Candidate(kind, start, finish, text, "[[RIME_LANG:JA]][[RIME_JR:" .. kana .. "]]")
      cand.preedit = typed
      yield(cand)
    end
    local words = {}
    if not small then words = lookup(spelling) end
    if #words == 0 and (small or has_tu) then
      local code = input_table.dictionary_spelling(reading)
      if code and code ~= spelling then words = lookup(code) end
    end
    -- A short spelling can also be a complete Chinese word (tu, xi, la).
    -- Keep its leading full-pinyin choice while offering both kana on page one.
    local first
    if (small or has_tu) and routing.is_complete_pinyin(typed) then
      first = iter(state, cursor)
      cursor = first
      if first and (first.type ~= "sentence" or #words == 0) and first._end == finish
          and (first.comment or ""):find("[[RIME_LANG:ZH]]", 1, true) then
        yield_with_boundary(first, raw, split)
        first = nil
        -- Leave common Chinese alternatives immediately accessible. With no
        -- Japanese dictionary match, a long pinyin word keeps its whole page.
        local keep = #typed > 2 and #words == 0 and utf8.len(reading) > 1 and 6 or 3
        for _ = 2, keep do
          cursor = iter(state, cursor)
          if not cursor then break end
          yield_with_boundary(cursor, raw, split)
        end
      end
    end
    if #words == 0 and #alternatives == 0 then words = native_words(spelling) or {} end
    if typed:match("^n+$") or ((small or has_tu) and utf8.len(reading) == 1) then
      emit(reading, reading, "pinkana_kana")
    end
    emit(words[1], reading, "pinkana_romaji")
    for _, group in ipairs(alternatives) do
      emit(group[1], group.reading, "pinkana_romaji")
      emit(group.reading, group.reading, "pinkana_kana")
    end
    emit(reading, reading, "pinkana_kana")
    if (small or has_tu) and literal then emit(literal, literal, "pinkana_kana") end
    if small or has_tu then emit(routing.hiragana_to_katakana(reading), reading, "pinkana_kana") end
    -- A short shu is exact as typed. Offer one attested long-vowel alternative
    -- alongside it, without changing the literal reading or consuming another key.
    if spelling:sub(-3) == "shu" and ctx:get_option("japanese_fuzzy_long_u") then
      emit(lookup(spelling .. "u")[1], reading .. "う", "pinkana_long_u")
    end
    for i = 2, math.min(4, #words) do emit(words[i], reading, "pinkana_romaji") end
    -- Keep mixed-language candidates within reach, including Chinese nn abbreviations.
    -- Remaining dictionary alternatives follow the original stream's first page.
    if first then yield_with_boundary(first, raw, split) end
    for _ = 1, 6 do
      cursor = iter(state, cursor)
      if not cursor then break end
      yield_with_boundary(cursor, raw, split)
    end
    for _, group in ipairs(alternatives) do
      for i = 2, #group do emit(group[i], group.reading, "pinkana_romaji") end
    end
    for i = 5, #words do emit(words[i], reading, "pinkana_romaji") end
    emit_prefix()
    if not cursor then return true end
  elseif has_prefix then
    cursor = iter(state, cursor)
    if cursor then yield_with_boundary(cursor, raw, split) end
    emit_prefix()
    if not cursor then return true end
  end
  for cand in iter, state, cursor do yield_with_boundary(cand, raw, split) end
  return true
end
