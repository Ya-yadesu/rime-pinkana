-- Keep the dictionary spelling of Japanese candidates in a mixed abc segment.
local M = {}

function M.init(env)
  env.converter = Component.Filter(env.engine, "traditionalize", "simplifier@traditionalize")
end

function M.tags_match(seg, env)
  return env.engine.context:get_option("traditionalization") and env.converter:applies_to_segment(seg)
end

local function is_japanese(cand)
  local comment = cand.comment
  if comment:find("[[RIME_LANG:JA]]", 1, true) or comment:find("[JP:PREFIX]", 1, true) then
    return true
  end
  -- Native exact, learned and fuzzy candidates may still be unannotated here.
  local phrase = cand:get_genuine():to_phrase()
  return phrase and phrase.lang_name == "japanese"
end

function M.func(input, env, candidates)
  for cand in input:iter() do
    if is_japanese(cand) then
      yield(cand)
    else
      -- Let Squirrel's own OpenCC filter handle phrases and one-to-many forms.
      local original = Translation(function() yield(cand) end)
      for form in env.converter:apply(original, candidates):iter() do yield(form) end
    end
  end
end

return M
