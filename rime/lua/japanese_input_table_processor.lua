local table_processor = require("japanese_input_table").processor
local candidate_step = { Tab = 1, bracketleft = -1, bracketright = 1 }
-- These always use Chinese punctuation, even with an imported romaji table.
local direct_punctuation = {
  [string.byte("^")] = true, [string.byte("_")] = true,
  [string.byte(";")] = true, [string.byte("\\")] = true,
}

return function(key, env)
  local context = env.engine.context
  if not context:get_option("ascii_mode") then
    local name = key:repr()
    local step = candidate_step[name]
    if step and context:has_menu() then
      local segment = context.composition:back()
      context:highlight(math.max(0, segment.selected_index + step))
      return 1
    end
    if (name == "Return" or name == "KP_Enter") and context:has_menu() then
      local segment = context.composition:back()
      if segment.start == 0 and segment.selected_index == 0 then
        env.engine:commit_text(context.input)
        context:clear()
        return 1
      end
    end
    -- Let Rime's punctuator apply the scheme's Chinese punctuation mappings.
    if name == "grave" and not context:get_option("ascii_punct") then
      -- Inside preedit the speller would consume grave as a lookup delimiter.
      if context:is_composing() then context:commit() end
      return 2
    end
    if direct_punctuation[key.keycode] and not context:get_option("ascii_punct") then
      return 2
    end
  end
  return table_processor(key, env, not context:get_option("ascii_punct"))
end
